"""Replay a reviewed workflow inventory against local Git objects. Never run a consumer."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from . import index_adoption as audit
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import index_adoption as audit
    finally:
        del sys.path[0]

adopt = audit.adopt
require = adopt.require
FLOW = ".github/workflows/"
CALL = FLOW + "knowledge-ci.yml"
SHARED = FLOW + "knowledge.yml"
TEMPLATE = "templates/knowledge-ci.yml"
MANIFEST = audit.policy_inventory.MANIFEST
TAGS = ("sces-v1.0", "sces-v1.0.1")
V1 = "docs/standards/INDEX_REPOSITORY_STANDARD.md"
V2 = "docs/standards/SCIRS_2_0.md"
PROFILE = (V2, "templates/KNOWLEDGE_AGENTS.md", TEMPLATE, SHARED, "tools/qualification/knowledge.py")


def listing(repo, head, path):
    return audit.git(repo, "ls-tree", "-z", "--name-only", head, "--", path).decode().split("\0")[:-1]


def history(repo, head):
    require(audit.commit(head), "expected full historical commit")
    require(repo.resolve() == repo and not audit.git(repo, "rev-parse", "--show-prefix").strip(),
            "expected a repository root")
    require(audit.git(repo, "cat-file", "-t", head) == b"commit\n", "expected a commit object")
    audit.git(repo, "merge-base", "--is-ancestor", head, "refs/heads/main")


def governance(repo, head):
    """Bind the annotated tag objects as well as the releases checked by index_adoption."""
    history(repo, head)
    policies, releases = {}, {}
    for tag in TAGS:
        ref = "refs/tags/" + tag
        tag_object = audit.git(repo, "rev-parse", "--verify", ref).decode().strip()
        require(audit.git(repo, "cat-file", "-t", tag_object) == b"tag\n", "expected annotated tag")
        commit = audit.git(repo, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
        audit.git(repo, "merge-base", "--is-ancestor", commit, head)
        raw = adopt.blob(repo, commit, MANIFEST)
        manifest = audit.decode(raw)
        pin = dict(tag=tag, commit=commit, bundle=manifest["sha256"])
        policy = audit.policy(repo, pin)
        policies[pin["bundle"]] = policy
        releases[tag] = dict(commit=commit, tag_object=tag_object, bundle=pin["bundle"],
                             manifest_sha256=adopt.digest(raw), members=policy["members"],
                             caller_sha256=adopt.digest(policy["caller"].encode()),
                             workflows={p: h for p, h in manifest["files"].items() if p.startswith(FLOW)})
    workflows = {p: adopt.digest(adopt.blob(repo, head, p)) for p in listing(repo, head, FLOW)}
    knowledge = adopt.blob(repo, head, SHARED).decode()
    reader, = re.findall(r"repository: software-commons/commons-engine\n +ref: ([a-f0-9]{40})$", knowledge, re.M)
    version, = re.findall(r"assert VERSION == '([0-9]+\.[0-9]+\.[0-9]+)'", knowledge)
    catalog = adopt.blob(repo, head, "docs/DOMAIN_CATALOG.md").decode()
    indexes = re.findall(r"^\| \[([a-z0-9-]+-index)\]\(https://github.com/software-commons/\1\)", catalog, re.M)
    require(len(set(indexes)) == len(indexes) == 29, "unexpected frozen catalogue")
    org = dict(main=head, workflows=workflows, knowledge_engine=dict(commit=reader, version=version),
               releases=releases)
    return org, policies, sorted(indexes)


def declaration(agents):
    # Only adoption statements. Earlier historical references are not active declarations.
    pins = re.findall(r"^(?:This index|The registry also) adopts (SCIRS-[12]\.0)[^\n]*?"
                      r"at organization commit `?([a-f0-9]{40})\b", agents, re.M)
    require(len(pins) == agents.count("adopts SCIRS-") <= 1, "ambiguous SCIRS declaration")
    return dict(edition=pins[0][0], commit=pins[0][1]) if pins else None


def domain_pins(raw):
    """Literal references in the inspected domain files. No YAML or shell execution."""
    matches = re.findall(r"^ +repository: software-commons/(commons-engine|\.github)\n"
                         r"(?: +path: [^\n]+\n)? +ref: ([a-f0-9]{40})$", raw, re.M)
    require(len(matches) == raw.count("repository: software-commons/"), "unrecognized checkout")
    readers = {sha for name, sha in matches if name == "commons-engine"}
    readers.update(re.findall(r"git\+https://github.com/software-commons/commons-engine\.git@([a-f0-9]{40})$",
                              raw, re.M))
    require(len(readers) <= 1, "multiple domain readers")
    return dict(engine=next(iter(readers), None),
                organization=sorted({sha for name, sha in matches if name == ".github"}),
                fixture=any("tools/qualification/knowledge.py" in line and "--fixture" in line
                            for line in raw.splitlines()))


def shared_caller(raw, template, report):
    refs = re.findall(rb"knowledge\.yml@([a-f0-9]{40})\n", raw)
    require(len(refs) == 1, "expected one shared caller pin")
    sha = refs[0]
    rendered = template.replace(b"REPLACE_STANDARD_SHA", sha).replace(b"REPLACE_SCES_REPORT_SHA256", report.encode())
    quoted = rendered.replace(b"standard: " + sha, b'standard: "' + sha + b'"').replace(
        b"report-sha256: " + report.encode(), b'report-sha256: "' + report.encode() + b'"')
    require(raw in (rendered, quoted), "caller template, standard or report differs")
    return sha.decode()


def selection(repo, head, name, bundle):
    path = "sces/publication.json"
    if not listing(repo, head, path):
        return None
    release = audit.decode(adopt.blob(repo, head, path))["release"]
    require(type(release) is str and re.fullmatch("[a-z0-9][a-z0-9-]+", release), "bad release")
    raw = adopt.blob(repo, head, f"sces/releases/{release}/qualification.json")
    report = audit.decode(raw)
    require(report["repository"] == name and report["release"] == release and report["policy_sha256"] == bundle,
            "SCES report identity differs")
    return dict(release=release, sha256=adopt.digest(raw))


def consumer(repo, head, policies, template):
    history(repo, head)
    name = "software-commons/" + repo.name
    bundle = audit.decode(adopt.blob(repo, head, adopt.ADOPTION))["policy_sha256"]
    require(bundle in policies, "unknown SCES bundle")
    policy = policies[bundle]
    audit_result = audit.snapshot(repo, head, name, policy)
    require(audit_result["source_matches"], f"{name}: {audit_result['issues']}")
    scirs = declaration(adopt.blob(repo, head, adopt.AGENTS).decode())
    paths = listing(repo, head, FLOW)
    others = set(paths) - {adopt.CALLER, CALL}
    require(len(others) == 1, "expected one domain workflow")
    domain = others.pop()
    raw = adopt.blob(repo, head, domain)
    text = raw.decode()
    pins = domain_pins(text)
    report = selection(repo, head, name, bundle)
    knowledge = None
    if CALL in paths:
        require(report and "--report-sha256" not in text, "missing selection or multiple callers")
        caller = adopt.blob(repo, head, CALL)
        standard = shared_caller(caller, template, report["sha256"])
        require(not scirs or scirs["commit"] == standard, "SCIRS and workflow pins differ")
        knowledge = dict(path=CALL, standard=standard, sha256=adopt.digest(caller))
    elif "--report-sha256" in text:
        require(report and scirs and scirs["commit"] in pins["organization"] and
                "tools/qualification/knowledge.py" in text and
                re.findall(r"--report-sha256 (\S+)", text) == [report["sha256"]], "direct report pin differs")
        knowledge = dict(path=domain, standard=scirs["commit"], sha256=adopt.digest(raw))
    return dict(main=head, sces=policy["tag"], scirs=scirs, selection=report, knowledge=knowledge,
                domain=dict(path=domain, sha256=adopt.digest(raw), **pins))


def replay(root, policy_repo, expected, only=None):
    org, policies, names = governance(policy_repo, expected["organization"]["main"])
    require(expected["format"] == "workflow-inventory/1" and type(expected["indexes"]) is dict
            and sorted(expected["indexes"]) == names,
            "unexpected inventory format or membership")
    require(only is None or only in names, "unknown index")
    template = adopt.blob(policy_repo, org["main"], TEMPLATE)
    indexes = {}
    for name in [only] if only else names:
        row = expected["indexes"][name]
        indexes[name] = consumer(root / name, row["main"], policies, template)
    profiles = {}
    for row in indexes.values():
        for pin in (row["scirs"], row["knowledge"]):
            if not pin:
                continue
            commit = pin.get("standard") or pin["commit"]
            if commit in profiles:
                continue
            audit.git(policy_repo, "merge-base", "--is-ancestor", commit, org["main"])
            paths = (V1,) if pin.get("edition") == "SCIRS-1.0" else PROFILE
            files = {p: adopt.blob(policy_repo, commit, p) for p in paths}
            if TEMPLATE in files:
                require(files[TEMPLATE] == template, "knowledge template differs")
                require(adopt.digest(files[SHARED]) == org["workflows"][SHARED], "knowledge workflow differs")
            profiles[commit] = {p: adopt.digest(raw) for p, raw in files.items()}
    return dict(format="workflow-inventory/1", organization=org, profiles=profiles, indexes=indexes)


def verify(expected, actual, only=None):
    if only:
        expected = dict(expected, indexes={only: expected["indexes"][only]},
                        profiles={k: expected["profiles"][k] for k in actual["profiles"]})
    require(json.dumps(expected, sort_keys=True) == json.dumps(actual, sort_keys=True),
            "workflow inventory differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--policy", type=Path, default=adopt.ROOT)
    parser.add_argument("--index", help="Check only one index slug and the applicable profiles")
    args = parser.parse_args()
    try:
        with args.inventory.open("rb") as stream:
            raw = stream.read(audit.LIMIT + 1)
        require(len(raw) <= audit.LIMIT, "inventory exceeds 1 MiB")
        expected = audit.decode(raw)
        actual = replay(args.root.resolve(), args.policy.resolve(), expected, args.index)
        verify(expected, actual, args.index)
        print(json.dumps(dict(checked=sorted(actual["indexes"]), qualified=False, published=False)))
    except (KeyError, ValueError, TypeError, OSError, RecursionError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
