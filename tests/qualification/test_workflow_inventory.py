"""Offline checks for the historical workflow inventory."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.qualification import workflow_inventory as inventory


ROOT = Path(inventory.__file__).resolve().parents[2]
DATA = inventory.audit.decode((ROOT / "docs/workflow-inventory/2026-12-31.json").read_bytes())
ROWS = DATA["indexes"]


class WorkflowInventory(unittest.TestCase):
    def test_frozen_membership_and_distinct_checks(self):
        self.assertEqual(len(ROWS), 29)
        self.assertEqual(sum(r["sces"] == "sces-v1.0" for r in ROWS.values()), 28)
        self.assertEqual(ROWS["license-index"]["sces"], "sces-v1.0.1")
        self.assertEqual(ROWS["license-index"]["knowledge"]["path"], ".github/workflows/domain.yml")
        self.assertEqual(ROWS["language-index"]["scirs"]["edition"], "SCIRS-1.0")
        self.assertIsNone(ROWS["format-index"]["scirs"])
        shared = {n for n, r in ROWS.items() if r["knowledge"] and r["knowledge"]["path"] == inventory.CALL}
        self.assertEqual(len(shared), 7)
        self.assertIn("format-index", shared)
        self.assertEqual(sum(not r["knowledge"] and r["domain"]["fixture"] for r in ROWS.values()), 19)
        self.assertEqual({n for n, r in ROWS.items() if not r["knowledge"] and not r["domain"]["fixture"]},
                         {"algorithm-index", "language-index"})
        self.assertIsNotNone(ROWS["measurement-index"]["selection"])
        self.assertIsNone(ROWS["measurement-index"]["knowledge"])

    def test_shared_caller_requires_exact_standard_and_report(self):
        template = (ROOT / inventory.TEMPLATE).read_bytes().replace(b"\r\n", b"\n")
        sha, report = b"a" * 40, "b" * 64
        raw = template.replace(b"REPLACE_STANDARD_SHA", sha).replace(b"REPLACE_SCES_REPORT_SHA256", report.encode())
        quoted = raw.replace(b"standard: " + sha, b'standard: "' + sha + b'"').replace(
            b"report-sha256: " + report.encode(), b'report-sha256: "' + report.encode() + b'"')
        for valid in (raw, quoted):
            self.assertEqual(inventory.shared_caller(valid, template, report), sha.decode())
        for invalid in (raw.replace(sha, b"c" * 40, 1), raw.replace(report.encode(), b"e" * 64),
                        raw.replace(sha, b"main"), raw + b"    if: false\n"):
            with self.assertRaises(ValueError):
                inventory.shared_caller(invalid, template, report)

    def test_ignore_history_reject_ambiguous_declaration(self):
        old = "Historical SCIRS-1.0 records retain " + "c" * 40 + ".\n"
        new = "This index adopts SCIRS-2.0 at organization commit " + "a" * 40 + ".\n"
        self.assertIsNone(inventory.declaration(old))
        self.assertEqual(inventory.declaration(old + new)["commit"], "a" * 40)
        for invalid in (new + new, new.replace("a" * 40, "main")):
            with self.assertRaises(ValueError):
                inventory.declaration(invalid)

    def test_literal_reader_checks(self):
        line = "  repository: software-commons/commons-engine\n  path: reader\n  ref: " + "f" * 40 + "\n"
        self.assertIsNone(inventory.domain_pins("")["engine"])
        self.assertEqual(inventory.domain_pins(line + line)["engine"], "f" * 40)
        for invalid in (line + line.replace("f" * 40, "e" * 40), line.replace("f" * 40, "main")):
            with self.assertRaises(ValueError):
                inventory.domain_pins(invalid)

    def test_selection_rejects_path_escape_and_wrong_policy(self):
        with patch.object(inventory, "listing", return_value=["sces/publication.json"]), \
             patch.object(inventory.adopt, "blob") as blob:
            blob.return_value = b'{"release":"../unexpected"}'
            with self.assertRaisesRegex(ValueError, "bad release"):
                inventory.selection(ROOT, "1" * 40, "test", "expected")
            blob.assert_called_once()
            blob.side_effect = [b'{"release":"v1"}',
                                b'{"repository":"test","release":"v1","policy_sha256":"other"}']
            with self.assertRaisesRegex(ValueError, "identity"):
                inventory.selection(ROOT, "1" * 40, "test", "expected")

    def test_omission_extra_and_type_change_fail(self):
        for update in (dict(indexes={}), dict(private=True)):
            with self.assertRaises(ValueError):
                inventory.verify(DATA | update, DATA)
        copy = deepcopy(DATA)
        copy["indexes"]["task-index"]["domain"]["fixture"] = 1
        with self.assertRaises(ValueError):
            inventory.verify(copy, DATA)

    def test_unknown_or_missing_index_fails_before_consumer_access(self):
        with patch.object(inventory, "governance", return_value=(DATA["organization"], {}, sorted(ROWS))), \
             patch.object(inventory, "consumer") as reader:
            with self.assertRaises(ValueError):
                inventory.replay(ROOT, ROOT, DATA, "../task-index")
            with self.assertRaises(ValueError):
                inventory.replay(ROOT, ROOT, DATA | {"indexes": {}})
            reader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
