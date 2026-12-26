"""Verify common projections against executable fixtures and a pinned SCES report.

The protected caller supplies the interpreter and this tool from reviewed commits.
No consumer code is imported. This check grants no release authority.
"""
import argparse
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator

from commons_engine import DataError, Engine, VERSION, digest, encode, parse, read_package
from commons_engine.algorithms import require

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "knowledge" / "v1"
CASES = {"positive", "negative", "boundary", "conflict"}


def contract(name, value):
    validator = Draft202012Validator(parse((PROFILE / name).read_bytes()))
    error = next(validator.iter_errors(value), None)
    if error:
        raise DataError(f"schema {error.json_path}: {error.message[:300]}")


def selection(document, raw, *, report_sha256, policy_sha256):
    require(digest(raw) == report_sha256, "unexpected SCES report digest")
    enclosed = document.get("attachments", {}).get("selection/qualification.json")
    require(enclosed is None or enclosed == report_sha256,
            "embedded SCES report differs from the checked selection")
    report = parse(raw)
    require(report["outcome"] == "structure-and-recorded-review-qualified"
            and report["synthetic"] is False and report["policy_sha256"] == policy_sha256,
            "wrong policy, synthetic or unqualified selection")
    require((report["dataset"], report["dataset_version"], report["source_commit"]) ==
            (document["dataset"], document["edition"], document["source"]),
            "document differs from SCES identity")
    refs = {(claim["id"], str(claim["revision"])) for claim in report["claims"]
            if claim["kind"] == "claim" and type(claim["revision"]) is int and claim["revision"] > 0}
    require(type(report["coverage"]["selected"]) is int and
            len(refs) == len(report["claims"]) == report["coverage"]["selected"],
            "ambiguous SCES selection")
    mapped = set()
    for item in document["evidence"].values():
        if item["status"] != "supported":
            continue
        claim = item["locator"].removeprefix("sces:claim/")
        key = (claim, item["revision"])
        require(item["locator"].startswith("sces:claim/") and key in refs,
                f"unsupported evidence binding {key}")
        require(key not in mapped, f"duplicate SCES evidence mapping {key}")
        mapped.add(key)
    require(mapped, "missing supported claim mappings")
    return len(mapped)


def exercise(engine, cases):
    require(type(cases) is list and cases, "missing conformance cases")
    tested = {key: set() for key in engine.describe()["operations"]}
    seen = set()
    for case in cases:
        require(isinstance(case, dict) and set(case) == {"operation", "case", "inputs", "expect"},
                "invalid fixture fields")
        name, kind, inputs = case["operation"], case["case"], case["inputs"]
        require(name in tested and kind in CASES and type(inputs) is dict, "invalid fixture target")
        unique = (name, digest(encode(inputs)))
        require(unique not in seen, f"{name}: duplicate test input")
        seen.add(unique)
        first = engine.run(name, **inputs)
        second = engine.run(name, **dict(reversed(list(inputs.items()))))
        require(encode(first) == encode(second), f"{name}: result is not reproducible")
        require(first["trace"] and all(src["evidence"] for src in first["trace"]),
                f"{name}: missing evidence")
        expected = case["expect"]
        require(isinstance(expected, dict) and set(expected) in ({"status", "value"}, {"status", "sha256"}),
                f"{name}: missing explicit oracle")
        require(first["status"] == expected["status"] and first["status"] != "qualified",
                f"{name}: unexpected qualification state")
        same = (digest(encode(first["value"])) == expected["sha256"] if "sha256" in expected
                else encode(first["value"]) == encode(expected["value"]))
        require(same, f"{name}/{kind}: unexpected result")
        tested[name].add(kind)
    missing = {key: sorted(CASES - kinds) for key, kinds in tested.items() if CASES - kinds}
    require(not missing, f"incomplete conformance coverage: {missing}")
    return len(cases)


def check(document, cases, *, report=None, report_sha256=None, policy_sha256=None):
    contract("schema.json", document)
    engine = Engine(document)
    count = exercise(engine, cases)
    mapped = None
    if report is not None:
        mapped = selection(document, report, report_sha256=report_sha256, policy_sha256=policy_sha256)
    return {"candidate": engine.identity, "interpreter": VERSION, "cases": count,
            "cases_sha256": digest(encode(cases)), "selected_bindings": mapped,
            "report_sha256": report_sha256, "published": False}


def active(root):
    def read(relative):
        path = root
        for part in Path("sces", relative).parts:
            path /= part
            require(not path.is_symlink(), f"symbolic link in SCES selection: {relative}")
        require(path.is_file() and path.resolve().is_relative_to(root.resolve()),
                f"missing SCES record: {relative}")
        return path.read_bytes()

    publication = parse(read("publication.json"))
    adoption = parse(read("adoption.json"))
    release = publication["release"]
    require(isinstance(release, str) and re.fullmatch("[a-z0-9][a-z0-9-]+", release),
            "invalid release path")
    raw = read(f"releases/{release}/qualification.json")
    result = parse(raw)
    advisory = root / "sces/advisories" / (release + ".json")
    require(result["release"] == release and result["repository"] == adoption["repository"]
            and result["policy_sha256"] == adoption["policy_sha256"]
            and {"source_commit", "dataset", "dataset_version", "claims"} <= publication.keys()
            and all(k in result and encode(result[k]) == encode(v)
                    for k, v in publication.items())
            and not (advisory.parent.is_symlink() or advisory.exists() or advisory.is_symlink()),
            "inactive or mismatched release")
    return raw, adoption["policy_sha256"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    inputs = (args.index, args.report_sha256)
    if (args.fixture and any(inputs)) or (not args.fixture and not all(inputs)):
        parser.error("provide the index and report digest, or select fixture mode")
    try:
        raw, policy = active(args.index) if args.index else (None, None)
        result = check(read_package(args.document), parse(args.cases.read_bytes()),
                       report=raw, report_sha256=args.report_sha256, policy_sha256=policy)
        print(json.dumps(result, sort_keys=True, indent=2))
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
