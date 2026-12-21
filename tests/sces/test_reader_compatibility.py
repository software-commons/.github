"""Public PR #5 regression cases adapted to the multipart reader API.

These supplemental tests exercise the same history and source checks as the
batch-reader proposal. Only synthetic fixtures are created.
"""

import subprocess
import unittest

import test_validation
from test_validation import NOW
from validate import Invalid, Registry, blob_reader, canonical, tree_blobs


class ReaderCompatibilityTests(unittest.TestCase):
    fixture = test_validation.EvidenceQualification.fixture

    def test_selected_input_bytes_must_match_source_commit(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        path = "sces/adoption.json"
        f.put(path, (f.root / path).read_bytes() + b"\n")
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "unpinned-input"):
            registry.pinned_inputs(f.selection)

    def test_batch_reader_matches_exact_git_blobs(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        commit = f.git("rev-parse", "HEAD")
        entries = tree_blobs(f.root, commit, "sces/records", "sces/artifacts")
        self.assertTrue(entries)
        with blob_reader(f.root, entries) as blobs:
            for path in entries:
                self.assertTrue(entries[path])
                self.assertEqual(blobs(path),
                                 subprocess.check_output(["git", "-C", str(f.root),
                                                          "show", f"{commit}:{path}"]))

    def test_missing_retained_artifact_is_rejected(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        path = "sces/artifacts/retained-extra.txt"
        f.put(path, b"retained artifact\n")
        f.git("add", "sces")
        f.git("commit", "-qm", "Retain extra artifact")
        base = f.git("rev-parse", "HEAD")
        (f.root / path).unlink()
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "missing-file"):
            registry.check_history(base)

    def test_added_unselected_artifact_does_not_rewrite_history(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        base = f.git("rev-parse", "HEAD")
        f.put("sces/artifacts/new-after-base.txt", b"new unselected artifact\n")
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        previous, releases = registry.check_history(base)
        self.assertIsNone(previous)
        self.assertEqual(releases, set())

    def test_symlinked_retained_artifact_is_rejected(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        path = "sces/artifacts/retained-extra.txt"
        f.put(path, b"retained artifact\n")
        f.git("add", "sces")
        f.git("commit", "-qm", "Retain extra artifact")
        base = f.git("rev-parse", "HEAD")
        target = f.root / path
        target.unlink()
        try:
            target.symlink_to(f.root / "sces/adoption.json")
        except OSError as error:
            self.skipTest(f"symlinks unavailable on this host: {error}")
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "unsafe-path"):
            registry.check_history(base)

    def test_frozen_symlink_mode_is_rejected_with_regular_worktree_bytes(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        path = "sces/records/source/controlling-source--1.json"
        oid = f.git("hash-object", "-w", path)
        f.git("update-index", "--cacheinfo", f"120000,{oid},{path}")
        f.git("commit", "-qm", "Freeze misleading symlink tree mode")
        base = f.git("rev-parse", "HEAD")
        f.selection["source_commit"] = base
        self.assertEqual(f.git("ls-tree", "HEAD", path).split()[0], "120000")
        self.assertFalse((f.root / path).is_symlink())
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "tree-blob"):
            registry.check_history(base)
        with self.assertRaisesRegex(Invalid, "tree-blob"):
            registry.build(f.selection, canonical(f.selection))

    def test_old_release_blob_must_remain_exact(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        f.check()
        f.git("add", "sces")
        f.git("commit", "-qm", "Freeze synthetic release")
        base = f.git("rev-parse", "HEAD")
        path = "sces/releases/fixture-v1/qualification.json"
        f.put(path, (f.root / path).read_bytes() + b"\n")
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "history-rewrite"):
            registry.check_history(base)

    def test_unused_frozen_entries_are_checked_even_with_clean_base(self):
        for mode in ("100644", "120000", "160000"):
            with self.subTest(mode=mode):
                f = self.fixture()
                f.reviews()
                f.freeze()
                path = "sces/artifacts/unused"
                oid = (f.git("rev-parse", "HEAD") if mode == "160000"
                       else f.git("hash-object", "-w", "sces/adoption.json"))
                f.git("update-index", "--add", "--cacheinfo", f"{mode},{oid},{path}")
                f.git("commit", "-qm", "Freeze unused source entry")
                source = f.git("rev-parse", "HEAD")
                f.git("update-index", "--force-remove", "--", path)
                f.git("commit", "-qm", "Remove unused entry from later base")
                registry = Registry(f.root, f.policy, NOW, synthetic=True)
                registry.check_history(f.git("rev-parse", "HEAD"))
                selection = dict(f.selection, source_commit=source)
                if mode == "100644":
                    self.assertEqual(registry.pinned_inputs(selection),
                                     registry.pinned_inputs(f.selection))
                else:
                    with self.assertRaisesRegex(Invalid, "tree-blob"):
                        registry.pinned_inputs(selection)

    def test_snapshot_alone_cannot_detect_committed_history_loss(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        path = "sces/artifacts/retained-extra.txt"
        f.put(path, b"retained artifact\n")
        f.git("add", path)
        f.git("commit", "-qm", "Retain artifact")
        base = f.git("rev-parse", "HEAD")
        f.git("rm", "-q", path)
        f.git("commit", "-qm", "Simulate committed deletion")
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        registry.check_history(None)
        with self.assertRaisesRegex(Invalid, "missing-file"):
            registry.check_history(base)

    def test_fresh_reader_rechecks_live_bytes_after_snapshot(self):
        f = self.fixture()
        f.reviews()
        f.freeze()
        registry = Registry(f.root, f.policy, NOW, synthetic=True)
        registry.pinned_inputs(f.selection)
        path = "sces/adoption.json"
        f.put(path, (f.root / path).read_bytes() + b"\n")
        fresh = Registry(f.root, f.policy, NOW, synthetic=True)
        with self.assertRaisesRegex(Invalid, "unpinned-input"):
            fresh.pinned_inputs(f.selection)
