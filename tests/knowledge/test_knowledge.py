from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from commons_engine import DataError, digest, encode, parse
from tools.qualification.knowledge import active, check

EXAMPLE = Path(__file__).resolve().parents[2] / "knowledge/v1/example"


class ActionQualification(unittest.TestCase):
    def setUp(self):
        self.doc = parse((EXAMPLE / "knowledge.json").read_bytes())
        self.cases = parse((EXAMPLE / "cases.json").read_bytes())

    def test_shared_fixture(self):
        report = check(self.doc, self.cases)
        self.assertEqual(report["cases"], 4)
        self.assertFalse(report["published"])
        self.assertIsNone(report["selected_bindings"])

    def test_fresh_selection_and_declared_coverage(self):
        # Structural stand-in only. This local unit test cannot issue a receipt.
        raw = encode({"dataset": self.doc["dataset"], "dataset_version": self.doc["edition"],
                      "source_commit": self.doc["source"], "policy_sha256": "a" * 64,
                      "coverage": {"selected": 1}, "synthetic": False,
                      "outcome": "structure-and-recorded-review-qualified",
                      "claims": [{"kind": "claim", "id": "fixture-observation", "revision": 1}]})
        def validate(raw_report):
            return check(self.doc, self.cases, report=raw_report, report_sha256=digest(raw),
                         policy_sha256="a" * 64)
        self.assertEqual(validate(raw)["selected_bindings"], 1)
        self.doc["attachments"] = {"selection/qualification.json": digest(raw + b" ")}
        with self.assertRaisesRegex(DataError, "embedded SCES"):
            validate(raw)
        self.doc["attachments"]["selection/qualification.json"] = digest(raw)
        self.assertEqual(validate(raw)["selected_bindings"], 1)
        with self.assertRaisesRegex(DataError, "digest"):
            validate(raw + b" ")
        self.doc["evidence"]["second-label"] = dict(self.doc["evidence"]["observation"])
        with self.assertRaisesRegex(DataError, "duplicate SCES"):
            validate(raw)
        del self.doc["evidence"]["second-label"]
        self.doc["evidence"]["observation"]["revision"] = "2"
        with self.assertRaisesRegex(DataError, "unsupported evidence"):
            validate(raw)

    def test_invalid_or_partial_cases(self):
        for change in ["wrong", "missing", "duplicate", "unsupported", "conflict"]:
            doc, cases = deepcopy(self.doc), deepcopy(self.cases)
            if change == "wrong":
                cases[0]["expect"]["value"] = False
            elif change == "missing":
                cases.pop()
            elif change == "duplicate":
                cases[0]["inputs"] = cases[1]["inputs"]
            elif change == "unsupported":
                doc["rules"]["operations"]["within"]["expression"] = {"future": []}
            else:
                doc["evidence"]["dispute"]["status"] = "supported"
            with self.subTest(change=change), self.assertRaises(DataError):
                check(doc, cases)

    def test_broken_evidence_and_schema(self):
        self.doc["records"][0]["facts"]["limit"]["evidence"] = ["missing"]
        with self.assertRaisesRegex(DataError, "unknown evidence"):
            check(self.doc, self.cases)
        self.doc["records"][0]["facts"]["limit"]["value"] = "twenty"
        with self.assertRaisesRegex(DataError, "unknown evidence|type mismatch"):
            check(self.doc, self.cases)

    def test_only_the_same_active_selection_can_be_used(self):
        with TemporaryDirectory() as directory:
            index = Path(directory)
            sces = index / "sces"
            target = sces / "releases/example/qualification.json"
            target.parent.mkdir(parents=True)
            publication = {"dataset": self.doc["dataset"], "dataset_version": self.doc["edition"],
                           "release": "example", "source_commit": self.doc["source"],
                           "claims": [{"id": "fixture-observation", "revision": 1, "kind": "claim"}]}
            adoption = {"repository": "owner/index", "policy_sha256": "a" * 64}
            raw = encode(dict(publication, **adoption))
            target.write_bytes(raw)
            (sces / "adoption.json").write_bytes(encode(adoption))
            with self.assertRaisesRegex(DataError, "missing SCES"):
                active(index)
            for changed in ({"release": "../example"}, {"claims": []},
                            {"dataset_version": "1.0.1"}, {"source_commit": "b" * 40}):
                (sces / "publication.json").write_bytes(encode(dict(publication, **changed)))
                with self.subTest(changed=changed), self.assertRaises(DataError):
                    active(index)
            (sces / "publication.json").write_bytes(encode(publication))
            self.assertEqual(active(index), (raw, "a" * 64))
            (sces / "advisories").mkdir()
            (sces / "advisories/example.json").write_bytes(b"{}")
            with self.assertRaisesRegex(DataError, "inactive"):
                active(index)
