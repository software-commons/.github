"""Supplemental SCES migration checks. All claims and review events are synthetic."""

from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_validation import Fixture, Invalid, canonical, digest, ref
import validate


class MultipartMigrationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        f = self.f = Fixture(Path(folder.name))
        f.reviews()
        # Two claims, each with its own dependency and review records.
        claim, edge, research, review, status = deepcopy(
            (f.claim, f.edge, f.research, f.review, f.disposition))
        claim.update(id="observed-property-b", subject="example-feature-b")
        edge["id"] += "-b"
        target = ref("claim", claim["id"])
        edge["claim"] = status["target"] = target
        for record in (research, review):
            record["id"] += "-b"
            record["claim"] = target
            record["claim_sha256"] = digest(canonical(claim))
            for item in record["acquisitions"] + record["assessments"]:
                item["dependency"] = ref("dependency", edge["id"])
        status.update(id="claim-status-b", research=ref("verification", research["id"]),
                      review=ref("verification", review["id"]))
        f.records.extend([claim, edge, research, review, status])
        f.freeze()
        self.base = f.selection["source_commit"]
        f.selection["claims"].append(target)
        f.put("sces/publication.json", canonical(f.selection))
        self.rows = [{"claim": c, "dependencies": [e]} for c, e in ((f.claim, f.edge), (claim, edge))]
        self.limit = max(len(canonical([r])) for r in self.rows)
        self.enterContext(patch("validate.CLAIM_FILE_BYTES", self.limit))
        self.path = "sces/releases/fixture-v1/qualification.json"

    def publish(self):
        f = self.f
        f.check(base=self.base)
        f.check(write=False, base=self.base)
        report = json.loads((f.root / self.path).read_bytes())
        self.assertEqual(len(report["artifacts"]), 2)
        for part, row in zip(report["artifacts"], self.rows, strict=True):
            self.assertEqual((f.root / part["path"]).read_bytes(), canonical([row]))
        f.git("add", "sces")
        f.git("commit", "-qm", "Freeze synthetic multipart publication")
        return report, f.git("rev-parse", "HEAD")

    def test_linked_successor_preserves_multipart_history(self):
        f = self.f
        _, prior = self.publish()
        frozen = (f.root / self.path).read_bytes()
        f.selection.update(release="fixture-v2", previous_report={"path": self.path, "sha256": digest(frozen)})
        f.put("sces/publication.json", canonical(f.selection))
        f.check(base=prior)
        f.check(write=False, base=prior)
        self.assertEqual((f.root / self.path).read_bytes(), frozen)
        successor = json.loads((f.root / self.path.replace("v1", "v2")).read_bytes())
        self.assertEqual(successor["previous_report"], f.selection["previous_report"])
        self.assertEqual(len(successor["artifacts"]), 2)

    def test_substitute_dependency_with_unchanged_references(self):
        f = self.f
        report, prior = self.publish()
        part = report["artifacts"][0]
        original = (f.root / part["path"]).read_bytes()
        rows = json.loads(original)
        citation = rows[0]["dependencies"][0]["citation"]
        citation["locator"] = "Section 2"
        changed = canonical(rows)
        self.assertEqual(len(original), len(changed))
        self.assertNotEqual(original, changed)
        f.put(part["path"], changed)
        with self.assertRaisesRegex(Invalid, "artifact-digest"):
            f.check(write=False, base=self.base)
        part["sha256"] = digest(changed)
        f.put(self.path, canonical(report))
        with self.assertRaisesRegex(Invalid, "publication-digest"):
            f.check(write=False, base=self.base)
        with self.assertRaisesRegex(Invalid, "history-rewrite"):
            f.check(write=False, base=prior)

    def test_source_and_history_modes_through_publication(self):
        f = self.f
        path = "sces/records/source/controlling-source--1.json"
        oid = f.git("rev-parse", f"HEAD:{path}")
        f.git("update-index", "--cacheinfo", f"120000,{oid},{path}")
        f.git("commit", "-qm", "Synthetic source with a nonregular entry")
        bad = f.git("rev-parse", "HEAD")
        self.assertFalse((f.root / path).is_symlink())
        f.selection.update(source_commit=bad)
        f.put("sces/publication.json", canonical(f.selection))
        for base in (self.base, bad):
            with self.subTest(base=base), self.assertRaisesRegex(Invalid, "tree-blob"):
                f.check(base=base)

    def test_build_rechecks_the_source_for_each_pass(self):
        original = validate.tree_blobs
        reads = []

        def observe(root, commit, *paths, **options):
            entries = original(root, commit, *paths, **options)
            if "sces/adoption.json" in paths:
                self.assertEqual(commit, self.base)
                reads.append(entries)
                if len(reads) == 2:
                    entries["sces/adoption.json"] = entries["sces/records/source/controlling-source--1.json"]
            return entries

        with patch("validate.tree_blobs", side_effect=observe), self.assertRaisesRegex(Invalid, "unpinned-input"):
            self.f.check(base=self.base)
        self.assertEqual(len(reads), 2)
        self.assertFalse((self.f.root / self.path).exists())

    def test_legacy_single_file_exact_limit_and_one_byte_over(self):
        f = self.f
        legacy_bytes = canonical(self.rows)
        single = self.path.replace("qualification", "claims")
        with patch("validate.CLAIM_FILE_BYTES", len(legacy_bytes)):
            f.check(base=self.base)
            self.assertEqual((f.root / single).read_bytes(), legacy_bytes)
            f.check(write=False, base=self.base)
        f.git("add", "sces")
        f.git("commit", "-qm", "Freeze legacy artifact")
        prior = f.git("rev-parse", "HEAD")
        frozen = (f.root / self.path).read_bytes()
        with patch("validate.CLAIM_FILE_BYTES", len(legacy_bytes) - 1):
            with self.assertRaisesRegex(Invalid, "missing-file: .*claims-0001"):
                f.check(write=False, base=prior)
            f.selection.update(release="fixture-v2", previous_report={"path": self.path, "sha256": digest(frozen)})
            f.put("sces/publication.json", canonical(f.selection))
            f.check(base=prior)
            f.check(write=False, base=prior)
            self.assertTrue((f.root / "sces/releases/fixture-v2/claims-0002.json").is_file())
        self.assertEqual((f.root / self.path).read_bytes(), frozen)
        self.assertEqual((f.root / single).read_bytes(), legacy_bytes)


class MultipartBoundaryTests(unittest.TestCase):
    def test_equal_length_parts_isolate_order_and_shape_errors(self):
        rows = [dict(claim=ref("claim", key), dependencies=[]) for key in ("a", "b")]
        paths = validate.claim_paths("example", 2)
        names = {"qualification.json", "claims-0001.json", "claims-0002.json"}
        parts = [canonical([row]) for row in rows]
        self.assertEqual(len(parts[0]), len(parts[1]))

        def verify(blobs, descriptors):
            files = dict(zip(paths, blobs, strict=True))
            report = dict(claims=[r["claim"] for r in rows],
                          artifacts=[dict(path=p, sha256=digest(b))
                                     for p, b in zip(descriptors, blobs, strict=True)])

            def read(entry, prefix):
                data = files[entry["path"]]
                self.assertEqual(digest(data), entry["sha256"])
                return data

            validate.check_claim_files("example", names, report, read)

        with patch("validate.CLAIM_FILE_BYTES", len(parts[0])):
            verify(parts, paths)
            for bad in (parts[::-1], [parts[0]] * 2):
                with self.assertRaisesRegex(Invalid, "release-part-order"):
                    verify(bad, paths)
            with self.assertRaisesRegex(Invalid, "release-part-row"):
                verify([canonical([{"claim": rows[0]["claim"]}]), parts[1]], paths)
            for bad in ([paths[0]] * 2, [paths[0], paths[1].replace("0002", "0003")]):
                with self.assertRaisesRegex(Invalid, "release-artifacts"):
                    verify(parts, bad)

    def test_batch_reader_rejects_trailing_output_and_nonzero_exit(self):
        for tail, status in ((b"x", 0), (b"", 1)):
            with self.subTest(tail=tail, status=status), patch("validate.subprocess.Popen") as spawn:
                process = spawn.return_value.__enter__.return_value
                process.stdin, process.stdout = BytesIO(), BytesIO(tail)
                process.wait.return_value = status
                with self.assertRaisesRegex(Invalid, "blob-exit"), validate.blob_reader(Path.cwd(), {}):
                    pass

    def test_summary_uniqueness_uses_each_field(self):
        from jsonschema import Draft202012Validator
        summary = dict(record=ref("verification", "alpha"), phase="research",
                       execution="one", result="supported", record_sha256="a" * 64)
        schema = {"uniqueItems": True}
        reference = Draft202012Validator(schema)
        candidate = validate.RegistryValidator(schema)
        for field, value in (("phase", "independent-review"), ("execution", "two"),
                             ("result", "unknown"), ("record_sha256", "b" * 64),
                             ("record", ref("verification", "beta"))):
            different = dict(summary, **{field: value})
            for rows in ([summary, different], [summary, different, dict(summary)]):
                with self.subTest(field=field, count=len(rows)):
                    self.assertEqual(reference.is_valid(rows), candidate.is_valid(rows))
