"""Inspect frozen index adoption inputs. This command never dispatches a change."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from . import adopt, enforcement, policy_inventory
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import adopt
        import enforcement
        import policy_inventory
    finally:
        del sys.path[0]

ATTRIBUTES = ".gitattributes"
FILES = (adopt.AGENTS, adopt.ADOPTION, adopt.CALLER, ATTRIBUTES)
LIMIT = 1024 * 1024
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
CATEGORIES = {"normative", "documented", "implemented", "historical", "descriptive",
              "reported", "observed", "derived"}


def fields(item, keys):
    return type(item) is dict and item.keys() == set(keys.split())


def commit(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{40}", value) and value != "0" * 40


def reject_number(_value):
    raise ValueError("expected integer JSON numbers")


def decode(raw):
    return json.loads(raw.decode("utf8"), object_pairs_hook=adopt.unique,
                      parse_float=reject_number, parse_constant=reject_number)


def valid_terms(values):
    return (type(values) is list and values and all(type(v) is str and NAME.fullmatch(v) for v in values)
            and len(values) == len(set(values)))


def predicates_valid(predicates):
    if type(predicates) is not dict or not predicates:
        return False
    for key, rule in predicates.items():
        if (not NAME.fullmatch(key) or not fields(rule, "scope_dimensions categories targeted_review")
                or type(rule["targeted_review"]) is not bool
                or not valid_terms(rule["scope_dimensions"]) or not valid_terms(rule["categories"])
                or not set(rule["categories"]) <= CATEGORIES):
            return False
    return True


def inspect_manifest(raw, repository, baseline):
    try:
        item = decode(raw)
    except (ValueError, RecursionError):
        return ["manifest_json"], None
    if not fields(item, "policy policy_sha256 repository mode predicates"):
        return ["manifest_fields"], None
    issues = []
    expected = {"repository": repository, "mode": "index", "policy": "SCES-1.0",
                "policy_sha256": baseline["bundle"]}
    for key, value in expected.items():
        if item[key] != value:
            issues.append("manifest_" + key)
    rules = item["predicates"]
    if not predicates_valid(rules):
        return issues + ["manifest_predicates"], None
    return issues, dict(count=len(rules), targeted=sum(v["targeted_review"] for v in rules.values()))


def root_marker(raw):
    # Narrow bootstrap profile. Flag possible overrides for manual inspection.
    marked = False
    if b"\r" in raw.replace(b"\r\n", b"") or any(ch in raw for ch in (b"\0", b"\v", b"\f")):
        return False
    for line in raw.split(b"\n"):
        line = line.removesuffix(b"\r").strip(b" \t")
        if not line or line.startswith(b"#"):
            continue
        parts = line.split()
        if parts == [b"sces/**", b"-text"]:
            marked = True
        elif re.match(rb"^/?[a-zA-Z0-9_.-]+/", parts[0]) and parts[0].lstrip(b"/").split(b"/")[0] != b"sces":
            # A pattern with an explicit, unrelated root cannot affect sces/.
            continue
        else:
            for token in parts[1:]:
                if token in (b"-text", b"-whitespace", b"binary") or token.startswith(b"whitespace="):
                    continue
                if not marked and token in (b"text=auto", b"text", b"eol=lf", b"eol=crlf"):
                    continue
                # In particular, -text leaves earlier filters and encodings in force.
                return False
    return marked


def inspect_files(files, repository, baseline):
    """The raw bytes must come from the named commit. Keep absence distinct from drift."""
    issues = []
    predicates = None
    for path in FILES:
        if path not in files:
            issues.append("absent:" + path)
        elif files[path] is None:
            issues.append("unsupported:" + path)
        elif path == adopt.ADOPTION:
            errors, predicates = inspect_manifest(files[path], repository, baseline)
            issues.extend(errors)
        elif path == adopt.CALLER and files[path] != baseline["caller"].encode():
            issues.append("caller_differs")
        elif path == adopt.AGENTS:
            if (not files[path].startswith(baseline["agents"])
                    or files[path].count(b"This index adopts **SCES-") > 1
                    or files[path].count(baseline["commit"].encode()) != 1
                    or files[path].count(baseline["bundle"].encode()) != 1):
                issues.append("agent_pins_or_template")
        elif path == ATTRIBUTES and not root_marker(files[path]):
            issues.append("attributes_review")
    return dict(issues=sorted(issues), predicates=predicates,
                sha256={k: adopt.digest(raw) for k, raw in files.items() if raw is not None})


def git(repo, *args):
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                            env=adopt.object_environment(),
                            capture_output=True, timeout=90)
    adopt.require(result.returncode == 0, "cannot verify Git objects or ancestry")
    return result.stdout


def snapshot(repo, head, repository, baseline):
    adopt.require(commit(head), "invalid index revision")
    adopt.require(git(repo, "cat-file", "-t", head) == b"commit\n", "expected a commit")
    entries = git(repo, "ls-tree", "-lz", head, "--", *FILES)
    files = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        info, name = entry.split(b"\t", 1)
        path = name.decode("ascii")
        mode, kind, oid, size = info.split()
        adopt.require(path in FILES and path not in files, "unexpected tree entry")
        files[path] = None
        if mode == b"100644" and kind == b"blob" and int(size) <= LIMIT:
            files[path] = git(repo, "cat-file", "blob", oid.decode("ascii"))
    review = inspect_files(files, repository, baseline)
    nested = git(repo, "ls-tree", "-rz", "--name-only", head, "--", "sces")
    if any(p.endswith(b"/.gitattributes") for p in nested.split(b"\0")):
        review["issues"].append("nested_attributes_review")
    return dict(head=head, source_matches=not review["issues"], **review)


def policy(repo, pin):
    adopt.require(fields(pin, "tag commit bundle"), "incomplete policy pin")
    checked = policy_inventory.load_policy(repo, pin["commit"], pin["tag"])
    adopt.require(checked["bundle"] == pin["bundle"], "unexpected policy bundle")
    template = adopt.blob(repo, pin["commit"], "templates/SCES_AGENTS.md")
    checked["agents"] = template.replace(b"<policy-git-commit>", pin["commit"].encode()).replace(
        b"<policy-bundle-sha256>", pin["bundle"].encode())
    return checked


def observation(row):
    """Only check runs from a push of this caller to main count for this report."""
    adopt.require(type(row["checks"]) is list, "invalid check observations")
    selected, other, identifiers = [], [], set()
    runs, suites = {}, {}
    for check in row["checks"]:
        adopt.require(fields(check, "name app_id head conclusion branch event path run_id suite_id attempt check_id"),
                      "incomplete run identity")
        adopt.require(all(type(check[k]) is int and check[k] > 0
                          for k in ("run_id", "suite_id", "attempt", "check_id"))
                      and check["check_id"] not in identifiers, "invalid or repeated check identity")
        identifiers.add(check["check_id"])
        adopt.require(check["name"] == enforcement.SCES_CONTEXT and commit(check["head"]),
                      "expected only named SCES observations")
        identity = tuple(check[k] for k in ("head", "branch", "event", "path"))
        adopt.require(all(type(v) is str and v.strip() for v in identity)
                      and runs.setdefault(check["run_id"], identity) == identity
                      and suites.setdefault(check["suite_id"], check["run_id"]) == check["run_id"],
                      "inconsistent workflow run or suite")
        if check["event"] == "push" and check["branch"] == "main" and check["path"] == adopt.CALLER:
            selected.append(check)
        else:
            other.append(check["check_id"])
    result = enforcement.inspect_rules(row["repository"], row["rules"], selected, row["main"])
    return dict(**result, considered=sorted(c["check_id"] for c in selected), other_events=sorted(other))


def check_identity(row):
    adopt.require(fields(row, "repository repository_id main observed_at rules checks policy candidate"),
                  "unexpected index fields")
    name = row["repository"]
    adopt.require(type(name) is str and re.fullmatch(
        r"software-commons/[a-z][a-z0-9]*(?:-[a-z0-9]+)*-index", name)
        and type(row["repository_id"]) is int and row["repository_id"] > 0 and commit(row["main"]),
        "invalid consumer identity")
    stamp = row["observed_at"]
    adopt.require(type(stamp) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", stamp), "expected UTC capture time")
    datetime.fromisoformat(stamp)
    candidate = row["candidate"]
    if candidate is not None:
        adopt.require(fields(candidate, "base head") and candidate["base"] == row["main"]
                      and commit(candidate["head"]) and candidate["head"] != row["main"],
                      "expected a distinct candidate against the recorded main")


def inspect_index(root, row, baseline):
    repository, head = row["repository"], row["main"]
    slug = repository.split("/")[1]
    repo = root / slug
    adopt.require(repo.resolve() == repo and
                  Path(git(repo, "rev-parse", "--show-toplevel").decode().strip()).resolve() == repo,
                  "unexpected checkout root")
    origin = git(repo, "config", "--get", "remote.origin.url").decode().strip().removesuffix(".git")
    adopt.require(origin in ("https://github.com/" + repository, "git@github.com:" + repository),
                  "consumer origin mismatch")
    adopt.require(git(repo, "rev-parse", "--verify", "refs/heads/main").decode().strip() == head,
                  "local main differs from the snapshot")
    current = snapshot(repo, head, repository, baseline)
    controls = observation(row)
    proposal = row["candidate"]
    candidate = None
    if proposal is not None:
        git(repo, "merge-base", "--is-ancestor", head, proposal["head"])
        candidate = snapshot(repo, proposal["head"], repository, baseline)
        candidate["base"] = head
        candidate["checks_assessed"] = False
    return dict(repository=repository, repository_id=row["repository_id"], policy=row["policy"],
                observed_at=row["observed_at"], main=current, enforcement=controls, candidate=candidate,
                gaps=bool(current["issues"] or controls["missing"]), approved=False)


def inventory(root, policy_repo, request):
    adopt.require(fields(request, "format policies indexes") and request["format"] == "index-adoption/1",
                  "invalid inventory format")
    policies, indexes = request["policies"], request["indexes"]
    adopt.require(type(policies) is dict and policies and type(indexes) is list and indexes,
                  "provide policies and indexes")
    by_name, ids = {}, set()
    for row in indexes:
        check_identity(row)
        tag = row["policy"]
        adopt.require(type(tag) is str and tag in policies and type(policies[tag]) is dict
                      and policies[tag].get("tag") == tag, "policy binding mismatch")
        adopt.require(row["repository"] not in by_name and row["repository_id"] not in ids,
                      "duplicate name or repository ID")
        by_name[row["repository"]] = row
        ids.add(row["repository_id"])
    adopt.require({r["policy"] for r in indexes} == policies.keys(), "unused policy")
    verified = {key: policy(policy_repo, spec) for key, spec in policies.items()}
    results = [inspect_index(Path(root).resolve(), row, verified[row["policy"]])
               for name, row in sorted(by_name.items())]
    totals = dict(indexes=len(results), main_files=sum(r["main"]["source_matches"] for r in results),
                  configured=sum(r["enforcement"]["configured"] for r in results),
                  observed=sum(r["enforcement"]["observed"] for r in results),
                  gaps=sum(r["gaps"] for r in results),
                  candidates=sum(r["candidate"] is not None for r in results),
                  candidate_files=sum(r["candidate"]["source_matches"] for r in results if r["candidate"]))
    return dict(format="index-adoption-report/1", indexes=results, totals=totals, qualified=False,
                policies={tag: dict(**policies[tag], members=v["members"]) for tag, v in verified.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--root", required=True, type=Path, help="Parent of index checkouts")
    parser.add_argument("--policy", type=Path, default=adopt.ROOT, help="Local policy repository with tags")
    args = parser.parse_args()
    try:
        with args.inventory.open("rb") as stream:
            raw = stream.read(8 * LIMIT + 1)
        adopt.require(len(raw) <= 8 * LIMIT, "inventory exceeds 8 MiB")
        report = inventory(args.root, args.policy, decode(raw))
        report["input_sha256"] = adopt.digest(raw)
        print(json.dumps(report, indent=2, sort_keys=True))
        t = report["totals"]
        return int(t["gaps"] > 0 or t["candidate_files"] != t["candidates"])
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
