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
