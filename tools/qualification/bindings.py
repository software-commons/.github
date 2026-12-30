"""Plan precise cross-index bindings from the maintained dependency register.

The host supplies independently reviewed decisions. Matching one is a necessary
condition for reuse and does not authenticate a publisher or qualify an output.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from graphlib import TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "docs/DEPENDENCY_ARCHITECTURE.md"
PIN = {"dataset", "edition", "document", "record", "revision", "digest",
       "rights", "evidence", "applicability"}
REVIEW = {"pin", "from", "until", "withdrawn"}
SHA = re.compile("[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    row = dict(pairs)
    require(len(row) == len(pairs), "duplicate key")
    return row


def instant(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value),
            "use a whole-second UTC timestamp ending in Z")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def slug(name):
    require(re.fullmatch("[A-Z][A-Za-z]*(?: [A-Za-z]+)*", name), "invalid owner or consumer")
    return "software-atlas" if name == "Atlas" else name.lower().replace(" ", "-") + "-index"


def fingerprint_of(raw):
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def register(raw):
    rows = raw.replace(b"\r\n", b"\n").decode("utf-8").split("## Register\n")
    require(len(rows) == 2, "missing register")
    body = rows[1].split("\n## ", 1)[0].strip().splitlines()
    require(len(body) > 2 and body[0] == "| Owner | Consumer | Output | Gate | Claim requiring the input | Origin |"
            and body[1] == "| --- | --- | --- | --- | --- | --- |", "unknown register header")
    edges = {}
    graph = TopologicalSorter()
    for row in body[2:]:
        parts = [value.strip() for value in row.split("|")]
        require(len(parts) == 8 and parts[0] == parts[-1] == "" and all(parts[1:7]), "malformed edge")
        _, owner, consumer, output, gate, reason, origin, _ = parts
        key = (slug(consumer), output)
        src = slug(owner)
        require(gate in ("R", "C") and src not in edges.setdefault(key, {}), "unknown gate or duplicate edge")
        edges[key][src] = {"gate": gate, "reason": reason, "origin": origin}
        graph.add(key[0], src)
    list(graph.static_order())
    return edges


def check_pin(pin):
    require(type(pin) is dict and set(pin) == PIN and
            all(type(v) is str and v.strip() for v in pin.values()), "incomplete input pin")
    require(re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", pin["edition"]), "unversioned input")
    for key in ("document", "digest", "rights", "evidence", "applicability"):
        require(SHA.fullmatch(pin[key]), f"invalid {key} digest")


def plan(raw, request, decisions, at):
    """Compare one output's exact request with host review records at one instant."""
    timestamp = instant(at)
    require(type(request) is dict and set(request) == {"register", "consumer", "output", "conditions", "inputs"},
            "invalid request")
    fingerprint = fingerprint_of(raw)
    require(request["register"] == fingerprint, "dependency register changed")
    require(all(type(request[k]) is str for k in ("consumer", "output")), "invalid output key")
    key = request["consumer"], request["output"]
    edges = register(raw).get(key)
    require(edges, "unknown consumer output")
    conditional = {owner for owner, edge in edges.items() if edge["gate"] == "C"}
    conditions = request["conditions"]
    require(type(conditions) is dict and set(conditions) == conditional and
            all(type(v) is bool for v in conditions.values()), "state every conditional decision explicitly")
    active = {owner for owner in edges if conditions.get(owner, True)}
    inputs = request["inputs"]
    require(type(inputs) is dict and set(inputs) <= active, "unrequested input")
    require(type(decisions) is dict and set(decisions) == {"register", "consumer", "output", "reviews"} and
            all(decisions[k] == request[k] for k in ("register", "consumer", "output")),
            "review scope mismatch")
    reviews = decisions["reviews"]
    require(type(reviews) is dict and set(reviews) <= edges.keys(), "unknown review owner")
    results = {}
    for owner in sorted(active):
        failures = []
        pin = inputs.get(owner)
        if owner not in inputs:
            failures.append("missing")
        else:
            check_pin(pin)
            pin = pin.copy()
        if owner not in reviews:
            failures.append("unreviewed")
        else:
            review = reviews[owner]
            require(type(review) is dict and set(review) == REVIEW, "invalid review")
            check_pin(review["pin"])
            if pin is not None and pin != review["pin"]:
                failures.append("incompatible")
            start, end = instant(review["from"]), instant(review["until"])
            require(start < end, "invalid review interval")
            if timestamp < start:
                failures.append("premature")
            if timestamp >= end:
                failures.append("expired")
            if review["withdrawn"] is not None and timestamp >= instant(review["withdrawn"]):
                failures.append("withdrawn")
        results[owner] = dict(**edges[owner], failures=failures, pin=pin)
    return dict(register=fingerprint, consumer=key[0], output=key[1], at=at, inputs=results,
                inactive=sorted(set(edges)-active), blocked=any(r["failures"] for r in results.values()),
                qualified=False, published=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("decisions", type=Path)
    parser.add_argument("--at", help="replay at a whole-second UTC timestamp")
    args = parser.parse_args()
    try:
        payloads = [json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique)
                    for p in (args.request, args.decisions)]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        report = plan(REGISTER.read_bytes(), *payloads, now if args.at is None else args.at)
        print(json.dumps(report, indent=2, sort_keys=True))
        return int(report["blocked"])
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
