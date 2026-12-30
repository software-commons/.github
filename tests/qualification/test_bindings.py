import copy
import json
import unittest

from tools.qualification.bindings import REGISTER, fingerprint_of, plan, register, unique

RAW = REGISTER.read_bytes()
START = "2026-12-01T00:00:00Z"
END = "2027-01-01T00:00:00Z"


def fixture(key, edges):
    consumer, output = key
    pins = {owner: dict(dataset=owner, edition="1.0.0", record="example", revision="1",
                        document="1"*64, digest="2"*64, rights="3"*64, evidence="4"*64,
                        applicability="5"*64) for owner in edges}
    reviews = {owner: {"pin": copy.deepcopy(pin), "from": START, "until": END, "withdrawn": None}
               for owner, pin in pins.items()}
    scope = dict(register=fingerprint_of(RAW), consumer=consumer, output=output)
    conditions = {owner: True for owner, edge in edges.items() if edge["gate"] == "C"}
    return dict(scope, inputs=pins, conditions=conditions), dict(scope, reviews=reviews)


class BindingPlan(unittest.TestCase):
    def setUp(self):
        self.edges = register(RAW)
        key = ("software-atlas", "combined scenario comparison")
        self.request, self.decisions = fixture(key, self.edges[key])

    def test_every_binding(self):
        checked = required = 0
        for key, group in self.edges.items():
            request, decisions = fixture(key, group)
            positive = plan(RAW, request, decisions, START)
            self.assertFalse(positive["blocked"])
            self.assertFalse(positive["qualified"])
            for owner, edge in group.items():
                with self.subTest(owner=owner, consumer=key):
                    checked += 1
                    required += edge["gate"] == "R"
                    altered = copy.deepcopy(request)
                    pin = altered["inputs"].pop(owner)
                    missing = plan(RAW, altered, decisions, START)
                    self.assertTrue(missing["blocked"])
                    self.assertEqual(missing["inputs"][owner]["failures"], ["missing"])
                    altered["inputs"][owner] = dict(pin, revision="2")
                    history = copy.deepcopy(decisions)
                    history["reviews"][owner]["withdrawn"] = START
                    result = plan(RAW, altered, history, END)
                    self.assertEqual(result["inputs"][owner]["failures"],
                                     ["incompatible", "expired", "withdrawn"])
                    result = plan(RAW, request, history, START)
                    self.assertEqual(result["inputs"][owner]["failures"], ["withdrawn"])
                    for peer in set(group) - {owner}:
                        self.assertEqual(result["inputs"][peer], positive["inputs"][peer])
        self.assertEqual((checked, required), (102, 19))

    def test_reports_retain_independent_input_pins(self):
        pin = self.request["inputs"]["task-index"]
        accepted = plan(RAW, self.request, self.decisions, START)
        pin["revision"] = "2"
        replay = plan(RAW, self.request, self.decisions, START)
        self.assertFalse(accepted["blocked"])
        self.assertEqual(accepted["inputs"]["task-index"]["pin"]["revision"], "1")
        self.assertTrue(replay["blocked"])
        self.assertEqual(replay["inputs"]["task-index"]["failures"], ["incompatible"])
        replay["inputs"]["task-index"]["pin"]["revision"] = "3"
        self.assertEqual(pin["revision"], "2")

    def test_explicit_activation(self):
        self.request["conditions"] = dict.fromkeys(self.request["conditions"], False)
        for owner in self.request["conditions"]:
            self.request["inputs"].pop(owner)
        result = plan(RAW, self.request, self.decisions, START)
        self.assertEqual(len(result["inputs"]), 8)
        self.assertEqual(len(result["inactive"]), 21)
        self.request["conditions"].popitem()
        with self.assertRaises(ValueError):
            plan(RAW, self.request, self.decisions, START)

    def test_time_and_identity(self):
        owner = "task-index"
        for timestamp, expected in [("2026-11-30T23:59:59Z", ["premature"]),
                                    (START, []), ("2026-12-31T23:59:59Z", []),
                                    (END, ["expired"]), ("2027-01-01T00:00:01Z", ["expired"])]:
            result = plan(RAW, self.request, self.decisions, timestamp)
            self.assertEqual(result["inputs"][owner]["failures"], expected)
        for key in self.request["inputs"][owner]:
            changed = copy.deepcopy(self.request)
            changed["inputs"][owner][key] = "2.0.0" if key == "edition" else "a" * 64
            self.assertTrue(plan(RAW, changed, self.decisions, START)["blocked"])
        with self.assertRaises(ValueError):
            plan(RAW, self.request, self.decisions, "2026-02-29T00:00:00Z")
        self.decisions["reviews"].pop(owner)
        self.assertTrue(plan(RAW, self.request, self.decisions, START)["blocked"])

    def test_register_and_scope(self):
        lf = RAW.replace(b"\r\n", b"\n")
        self.assertEqual(fingerprint_of(lf), fingerprint_of(lf.replace(b"\n", b"\r\n")))
        with self.assertRaises(ValueError):
            plan(RAW + b" ", self.request, self.decisions, START)
        with self.assertRaises(ValueError):
            register(lf.replace(b"| R |", b"| X |", 1))
        with self.assertRaises(ValueError):
            json.loads('{"key":1,"key":2}', object_pairs_hook=unique)
        self.decisions["consumer"] = "runtime-index"
        with self.assertRaises(ValueError):
            plan(RAW, self.request, self.decisions, START)
