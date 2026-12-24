import json
import unittest

from tools.qualification.impact import plan


class Impact(unittest.TestCase):
    def setUp(self):
        self.source = dict(kind="source", id="decision", revision=2)
        self.risk = dict(kind="claim", id="risk", revision=2)
        self.reuse = dict(kind="claim", id="reuse", revision=2)
        self.application = dict(kind="claim", id="composition", revision=2)
        self.other = dict(kind="claim", id="independent", revision=2)
        self.rows = [self.source, self.risk, self.reuse, self.application, self.other]
        for claim in self.rows[1:]:
            parent = self.reuse if claim == self.application else self.source
            self.rows.append(dict(kind="dependency", id=claim["id"], revision=2,
                                  basis=parent.copy(), claim=claim.copy()))

    def test_embedded_prerequisite_and_downstream(self):
        self.reuse["value"] = json.dumps({"requirements": [dict(self.risk, revision=1)]})
        result = plan(self.rows)
        self.assertEqual({x[1] for x in result["blocked"]}, {"reuse", "composition"})
        self.reuse["value"] = json.dumps({"requirements": [self.risk]})
        result = plan(reversed(self.rows))
        self.assertEqual([[x[1] for x in group] for group in result["proposed_batches"]],
                         [["independent", "risk"], ["reuse"], ["composition"]])
        self.assertEqual(len(result["embedded_only"]), 1)

    def test_cycle_preserves_independent_work(self):
        self.reuse["value"] = json.dumps(self.application)
        result = plan(self.rows)
        self.assertEqual({x[1] for x in result["cyclic_or_dependent"]}, {"composition", "reuse"})
        self.assertEqual([x[1] for x in result["proposed_batches"][0]], ["independent", "risk"])

    def test_stale_explicit_source_fails(self):
        self.rows[-1]["basis"]["revision"] = 1
        with self.assertRaisesRegex(ValueError, "unbound dependency"):
            plan(self.rows)
