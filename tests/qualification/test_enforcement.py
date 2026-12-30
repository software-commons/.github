"""Synthetic inputs exercise main rules separately from individual check runs."""

from copy import deepcopy
from itertools import permutations
import unittest

from tools.qualification.enforcement import inspect_rules


REPO = "software-commons/example-index"
HEAD = "a" * 40
NAME = "Evidence / SCES validation"


def status_rule(name=NAME):
    return {
        "type": "required_status_checks",
        "parameters": {
            "strict_required_status_checks_policy": True,
            "required_status_checks": [{"context": name, "integration_id": 15368}],
        },
    }


class Inspection(unittest.TestCase):
    def setUp(self):
        self.rules = [
            {"type": "pull_request", "parameters": {"required_approving_review_count": 0}},
            {"type": "non_fast_forward"},
            {"type": "deletion"},
            status_rule(),
        ]
        self.run = {"name": NAME, "head": HEAD, "app_id": 15368, "conclusion": "success"}

    def inspect(self, rules=None, runs=None):
        result = inspect_rules(REPO, self.rules if rules is None else rules,
                               [self.run] if runs is None else runs, HEAD)
        self.assertEqual(result["missing"], sorted(set(result["configuration_missing"])
                                                 | set(result["observation_missing"])))
        self.assertIs(result["configured"], not result["configuration_missing"])
        self.assertIs(result["observed"], not result["observation_missing"])
        return result

    def test_aggregate_or_no_checks_never_proves_success(self):
        result = self.inspect(runs=[])
        self.assertTrue(result["configured"])
        self.assertEqual(result["missing"], ["sces_observation"])
        self.assertFalse(self.inspect(runs=[{"state": "SUCCESS"}])["observed"])
        result = self.inspect(rules=[])
        self.assertTrue(result["observed"])
        self.assertEqual(result["missing"], [
            "deletion", "non_fast_forward", "pull_request", "sces_requirement",
        ])

    def test_each_rule_needed_and_case_sensitive(self):
        for i, code in enumerate(["pull_request", "non_fast_forward", "deletion",
                                  "sces_requirement"]):
            rules = deepcopy(self.rules)
            rules[i]["type"] = rules[i]["type"].upper()
            self.assertEqual(self.inspect(rules)["missing"], [code])

    def test_effective_rules_can_span_sources(self):
        self.rules[0].update(ruleset_source_type="Organization", ruleset_source="software-commons")
        self.rules[1].update(ruleset_source_type="Repository", ruleset_source=REPO)
        self.rules += [{"type": "merge_queue"}, status_rule("Domain fixtures")]
        self.rules[-1]["parameters"]["strict_required_status_checks_policy"] = False
        result = self.inspect()
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["required_approving_review_counts"], [0])
        self.assertTrue(result["merge_queue"])
        self.rules[1]["ruleset_source"] = "software-commons/other-index"
        self.assertEqual(self.inspect()["missing"], ["non_fast_forward", "rule_source_mismatch"])

    def test_strict_applies_to_matched_rule(self):
        for strict in (False, 1, "true", None):
            self.rules[3]["parameters"]["strict_required_status_checks_policy"] = strict
            self.assertEqual(self.inspect(self.rules + [status_rule("Other")])["missing"],
                             ["sces_requirement_strict"])
        self.rules[3]["parameters"].pop("strict_required_status_checks_policy")
        self.assertFalse(self.inspect()["configured"])

    def test_short_or_approximate_job_names_do_not_match(self):
        for name in ("SCES validation", NAME.lower(), NAME + " ", "SCES / " + NAME):
            result = self.inspect(self.rules[:3] + [status_rule(name)], [dict(self.run, name=name)])
            self.assertEqual(result["missing"], ["sces_observation", "sces_requirement"])

    def test_wrong_or_unpinned_app_on_either_side(self):
        for bad in (0, -1, 17, 15368.0, "15368", False, None):
            self.rules[3]["parameters"]["required_status_checks"][0]["integration_id"] = bad
            result = self.inspect(runs=[dict(self.run, app_id=bad)])
            self.assertEqual(result["missing"], ["sces_observation_app", "sces_requirement_app"])
        self.rules[3]["parameters"]["required_status_checks"][0].pop("integration_id")
        self.run.pop("app_id")
        self.assertEqual(self.inspect()["missing"], ["sces_observation_app", "sces_requirement_app"])

    def test_identical_and_conflicting_duplicates(self):
        for app_id in (15368, 5):
            duplicate = status_rule()
            duplicate["parameters"]["required_status_checks"][0]["integration_id"] = app_id
            result = self.inspect(self.rules + [duplicate], [self.run, dict(self.run, app_id=app_id)])
            self.assertEqual(result["missing"], [
                "sces_observation_ambiguous", "sces_requirement_ambiguous",
            ])
            self.assertEqual((result["required_matches"], result["observed_matches"]), (2, 2))
        self.rules[3]["parameters"]["required_status_checks"] *= 2
        self.assertFalse(self.inspect()["configured"])
        self.assertFalse(self.inspect(runs=[dict(self.run, conclusion="failure"), self.run])["observed"])

    def test_stale_success_does_not_override_current_failure(self):
        stale = dict(self.run, head="b" * 40)
        self.assertEqual(self.inspect(runs=[stale])["missing"], ["sces_observation_head"])
        for conclusion in ("failure", None, "neutral", "skipped", "cancelled", "Success", []):
            result = self.inspect(runs=[dict(self.run, conclusion=conclusion), stale])
            self.assertEqual(result["missing"], ["sces_observation_success"])
            self.assertEqual((result["observed_matches"], result["off_head_matches"]), (1, 1))
        self.assertTrue(self.inspect(runs=[stale, dict(self.run, conclusion="SUCCESS")])["observed"])

    def test_malformed_rows_and_partial_lists_never_turn_green(self):
        for malformed in (None, [], {}, 1):
            result = self.inspect(self.rules + [malformed], [self.run, malformed])
            self.assertEqual(result["missing"], ["invalid_observation", "invalid_rule"])
            self.rules[-1]["parameters"]["required_status_checks"] = [malformed]
            self.assertIn("invalid_required_checks", self.inspect()["missing"])
            self.rules[-1] = status_rule()
        self.assertFalse(self.inspect(runs=[self.run, {"name": NAME}])["observed"])
        self.rules.append({"type": "required_status_checks", "parameters": {}})
        self.assertFalse(self.inspect()["configured"])

    def test_identity_and_collection_contract(self):
        for repo in (None, "elsewhere/example", "example", "software-commons/../a", REPO + "\n"):
            with self.assertRaises(ValueError):
                inspect_rules(repo, [], [], HEAD)
        for head in (HEAD[:12], "0" * 40, HEAD.upper(), None, HEAD + " ", "main"):
            with self.assertRaises(ValueError):
                inspect_rules(REPO, [], [], head)
        for rules, runs in (({}, []), ([], None)):
            with self.assertRaises(ValueError):
                inspect_rules(REPO, rules, runs, HEAD)

    def test_deterministic_pure_function(self):
        runs = [self.run, dict(self.run, name="Other", conclusion="failure")]
        original = deepcopy((self.rules, runs))
        expected = self.inspect(runs=runs)
        self.assertEqual(expected["missing"], [])
        for order in permutations(self.rules):
            self.assertEqual(self.inspect(list(order), runs[::-1]), expected)
        self.assertEqual((self.rules, runs), original)


if __name__ == "__main__":
    unittest.main()
