"""Generate and verify SCES adoption pins from immutable Git objects. Draft PRs only."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CALLER = ".github/workflows/sces-ci.yml"
ADOPTION = "sces/adoption.json"
AGENTS = "AGENTS.md"
PINS = {AGENTS, CALLER, ADOPTION}
DOMAIN = {".github/workflows/domain.yml", "tools/qualification.py"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "duplicate JSON key")
    return obj


def object_environment():
    env = {k: v for k, v in os.environ.items() if k != "GH_TOKEN"}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0")
    return env


def git(repo, *args, grep=False):
    # Only the explicit consumer clone needs transport. Object reads stay local
    # even in partial checkouts and when imported from a separate inspector.
    env = ({k: v for k, v in os.environ.items() if k != "GH_TOKEN"}
           if args[0] == "clone" else object_environment())
    result = subprocess.run(["git", "--no-replace-objects", "-C", repo, *args],
                            env=env,
                            stdout=subprocess.PIPE)
    if result.returncode and not (grep and result.returncode == 1):
        raise ValueError("failed Git object read")
    return result.stdout


def blob(repo, commit, path):
    require(re.fullmatch(r"[A-Za-z0-9_./-]+", path) and ".." not in path and
            not path.startswith(("/", "-")), "invalid path")
    entry = git(repo, "ls-tree", "-z", commit, "--", path)
    require(entry.startswith(b"100644 blob ") and entry.endswith(b"\t" + path.encode() + b"\0")
            and entry.count(b"\0") == 1, "expected regular file " + path)
    return git(repo, "cat-file", "blob", commit + ":" + path)


def release(repo, spec):
    commit, tag = spec["commit"], spec["tag"]
    require(re.fullmatch("[0-9a-f]{40}", commit) and re.fullmatch(r"sces-v\d+\.\d+(?:\.\d+)?", tag),
            "invalid release pin")
    actual = git(repo, "rev-parse", "--verify", "refs/tags/" + tag + "^{commit}").decode().strip()
    require(actual == commit, "tag drift")
    policy = json.loads(blob(repo, commit, "evidence/v1/policy.json"), object_pairs_hook=unique)
    data = (json.dumps(policy["files"], sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    require(policy["policy"] == "SCES-1.0" and tag == policy["revision_tag"] and
            digest(data) == spec["bundle"] == policy["sha256"], "bundle identity mismatch")
    for path, expected in policy["files"].items():
        require(digest(blob(repo, commit, path)) == expected, "bundle member drift " + path)
    require("templates/sces-ci.yml" in policy["files"], "unbound caller template")
    return blob(repo, commit, "templates/sces-ci.yml").replace(b"POLICY_GIT_COMMIT", commit.encode())


def qualification_pins(data, old, new):
    """Change active assignments only. Capability and replay pins require separate review."""
    source = data.decode("utf-8")
    tree = ast.parse(source)
    top_level = {n.lineno for n in tree.body if isinstance(n, ast.Assign) and n.lineno == n.end_lineno}
    fields = {"POLICY_COMMIT": "commit", "POLICY_DIGEST": "bundle"}
    optional = {"POLICY_REVISION_TAG", "PROPOSED_PARTS_POLICY"}
    lines = data.split(b"\n")
    bindings = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.alias)):
            name = (node.asname or node.name.split(".")[0]) if isinstance(node, ast.alias) else node.name
            require(name not in fields and name not in optional, "shadowed qualification pin")
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            if node.id in fields or node.id in optional:
                require(node.lineno in top_level and node.id not in bindings, "ambiguous qualification pin")
                bindings[node.id] = node.lineno
    if "POLICY_REVISION_TAG" in bindings:
        fields["POLICY_REVISION_TAG"] = "tag"
    for name, key in fields.items():
        require(name in bindings, "missing qualification pin")
        i = bindings[name] - 1
        expected = f'{name} = "{old[key]}"'.encode()
        require(lines[i].removesuffix(b"\r") == expected, "unexpected qualification pin")
        lines[i] = lines[i].replace(expected, f'{name} = "{new[key]}"'.encode())
    result = b"\n".join(lines)
    # A capability can still be tied to the previous policy after the active pin moves.
    remaining = result
    if "PROPOSED_PARTS_POLICY" in bindings:
        i = bindings["PROPOSED_PARTS_POLICY"] - 1
        capability = lines[i].removesuffix(b"\r")
        require(re.fullmatch(rb'PROPOSED_PARTS_POLICY = "[0-9a-f]{64}"', capability),
                "unexpected multipart capability")
        remaining = b"\n".join(lines[:i] + lines[i + 1:])
    require(old["commit"].encode() not in remaining and old["bundle"].encode() not in remaining,
            "unhandled qualification pin")
    return result


def render(plan, consumer, policy=ROOT, revision="HEAD"):
    repo, base = plan["repository"], plan["base"]
    require(re.fullmatch(r"software-commons/[a-z0-9][a-z0-9-]*-index", repo)
            and type(plan["repository_id"]) is int and plan["repository_id"] > 0
            and re.fullmatch("[0-9a-f]{40}", base), "invalid consumer identity")
    old, new = plan["from"], plan["to"]
    require(old["commit"] != new["commit"] and old["bundle"] != new["bundle"], "empty transition")
    before, after = release(policy, old), release(policy, new)
    decision = plan["decision"]
    require(re.fullmatch(r"docs/decisions/[\w.-]+\.md", decision["path"]), "invalid decision")
    record = blob(policy, revision, decision["path"])
    require(digest(record) == decision["sha256"] and repo.encode() in record
            and all(x["bundle"].encode() in record for x in (old, new)), "decision binding mismatch")
    commit, bundle = old["commit"], old["bundle"]
    hits = git(consumer, "grep", "-F", "-l", "-z", "-e", commit, "-e", bundle, base,
               "--", ".github/workflows", "tools", "AGENTS.md", ADOPTION, grep=True)
    paths = {item.decode().split(":", 1)[1] for item in hits.split(b"\0") if item}
    require(PINS <= paths <= PINS | DOMAIN, "missing or unhandled active pins")
    current = {path: blob(consumer, base, path) for path in sorted(paths)}
    require(current[CALLER] == before, "unexpected caller or job changes")
    manifest = json.loads(current[ADOPTION], object_pairs_hook=unique)
    require(manifest["repository"] == repo and manifest["policy"] == "SCES-1.0"
            and manifest["policy_sha256"] == bundle, "adoption mismatch")
    output = {}
    for path, data in current.items():
        if path == CALLER:
            output[path] = after
            continue
        if path == AGENTS:
            require(f"at `{commit}` with bundle SHA-256 `{bundle}`".encode() in data
                    and data.count(commit.encode()) == 1, "agent pin mismatch")
        if path == ".github/workflows/domain.yml":
            checkout = (rb"(?m)^      - uses: actions/checkout@[0-9a-f]{40}(?: #[^\r\n]*)?\r?\n"
                        rb"(?:        if: [^\r\n]+\r?\n)?        with:\r?\n"
                        rb"          repository: software-commons/\.github\r?\n"
                        rb"          path: policy\r?\n          ref: " + commit.encode() + rb"\r?$")
            require(data.count(commit.encode()) == len(re.findall(checkout, data)) > 0
                    and bundle.encode() not in data, "unexpected domain pins")
        elif path == "tools/qualification.py":
            output[path] = qualification_pins(data, old, new)
            continue
        else:
            require(data.count(bundle.encode()) == 1 and (path != ADOPTION or commit.encode() not in data),
                    "ambiguous bundle pin")
        output[path] = data.replace(commit.encode(), new["commit"].encode()).replace(
            bundle.encode(), new["bundle"].encode())
    return output


def api(route, body=None):
    command = ["gh", "api", route]
    if body is not None:
        command += ["--method", "POST", "--input", "-"]
    result = subprocess.run(command, input=json.dumps(body).encode() if body is not None else None,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    require(result.returncode == 0, "GitHub API request failed")
    return json.loads(result.stdout, object_pairs_hook=unique)


def propose(plan, files, revision):
    """Only create a new ref and draft. Never update or close an existing branch."""
    repo, base = plan["repository"], plan["base"]
    root = "repos/" + repo
    branch = "adopt-sces-" + digest(json.dumps(plan, sort_keys=True).encode())[:24]
    info = api(root)
    require(info["id"] == plan["repository_id"] and info["full_name"] == repo
            and info["default_branch"] == "main", "repository identity drift")

    def fresh():
        require(api(root + "/git/ref/heads/main")["object"]["sha"] == base, "stale consumer")
        require(api("repos/software-commons/.github/git/ref/heads/main")["object"]["sha"]
                == revision, "stale organization plan")

    fresh()
    ref = "refs/heads/" + branch
    matches = api(root + "/git/matching-refs/heads/" + branch)
    pulls = api(root + "/pulls?state=all&head=software-commons:" + branch)

    def exact_draft(pr, head):
        return (pr["state"] == "open" and pr["draft"] is True
                and pr["head"]["repo"]["id"] == plan["repository_id"]
                and pr["head"]["ref"] == branch and pr["head"]["sha"] == head
                and pr["base"]["ref"] == "main" and pr["base"]["sha"] == base)

    if pulls:
        require(len(pulls) == len(matches) == 1 and matches[0]["ref"] == ref
                and exact_draft(pulls[0], matches[0]["object"]["sha"]),
                "existing pull request differs")
    entries = [dict(path=path, mode="100644", type="blob", content=data.decode("utf-8"))
               for path, data in sorted(files.items())]
    parent_tree = api(root + "/git/commits/" + base)["tree"]["sha"]
    tree = api(root + "/git/trees", dict(base_tree=parent_tree, tree=entries))["sha"]
    title = "Propose SCES adoption at " + plan["to"]["tag"]
    if matches:
        require(len(matches) == 1 and matches[0]["ref"] == ref, "ambiguous adoption branch")
        head = matches[0]["object"]["sha"]
        existing = api(root + "/git/commits/" + head)
        require(existing["tree"]["sha"] == tree and [p["sha"] for p in existing["parents"]] == [base],
                "adoption branch collision")
    else:
        head = api(root + "/git/commits", dict(message=title, tree=tree, parents=[base]))["sha"]
        fresh()
        api(root + "/git/refs", dict(ref=ref, sha=head))
    if pulls:
        return pulls[0]["number"]
    fresh()
    require(api(root + "/git/ref/heads/" + branch)["object"]["sha"] == head, "branch moved")
    link = "https://github.com/software-commons/.github/blob/" + revision + "/" + plan["decision"]["path"]
    body = (f"Apply the [reviewed adoption decision]({link}) to base {base}. "
            "This draft updates pins only. Compare both policies on the same immutable history, "
            "complete domain migrations and qualification, and obtain independent review and protected CI.")
    pull = api(root + "/pulls", dict(title=title, body=body, head=branch, base="main", draft=True))
    require(exact_draft(pull, head),
            "draft created during target drift, inspect before proceeding")
    return pull["number"]


def verify_outputs(plan, files):
    require({path: digest(data) for path, data in files.items()} == plan["outputs"],
            "draft paths or output hashes differ from plan")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="candidate plan JSON for local rehearsal")
    parser.add_argument("--consumer", type=Path, help="local Git repository for rehearsal")
    parser.add_argument("--check", action="store_true", help="verify proposed plans without credentials or writes")
    args = parser.parse_args()
    if args.preview:
        require(args.consumer, "missing consumer repository")
        plan = json.loads(args.preview.read_bytes(), object_pairs_hook=unique)
        files = render(plan, args.consumer)
        print(json.dumps({path: digest(data) for path, data in files.items()}, indent=2))
        if "outputs" in plan:
            verify_outputs(plan, files)
        return
    revision, previous = os.environ["GITHUB_SHA"], os.environ["BEFORE"]
    require(os.environ["GITHUB_REPOSITORY"] == "software-commons/.github"
            and (args.check or (os.environ["GITHUB_REF"] == "refs/heads/main"
                               and os.environ["GITHUB_EVENT_NAME"] == "push"))
            and all(re.fullmatch("[0-9a-f]{40}", x) for x in (revision, previous))
            and git(ROOT, "rev-parse", "HEAD").decode().strip() == revision, "expected protected main")
    paths = git(ROOT, "diff", "--name-only", "--diff-filter=A", "--no-renames", "-z",
                previous, revision, "--", "adoptions/").split(b"\0")
    for path in filter(None, paths):
        require(re.fullmatch(rb"adoptions/[a-z0-9-]+\.json", path), "invalid plan path")
        plan = json.loads(blob(ROOT, revision, path.decode()), object_pairs_hook=unique)
        repo = plan["repository"]
        require(re.fullmatch(r"software-commons/[a-z0-9][a-z0-9-]*-index", repo), "invalid consumer")
        require(args.check or os.environ.get("GH_TOKEN"), "missing adoption credential")
        with tempfile.TemporaryDirectory() as temp:
            git(temp, "clone", "--bare", "--depth=1", "--single-branch", "--branch", "main",
                "https://github.com/" + repo + ".git", ".")
            require(git(temp, "rev-parse", "HEAD").decode().strip() == plan["base"], "base changed")
            files = render(plan, temp, revision=revision)
            verify_outputs(plan, files)
            if args.check:
                print(repo, "verified", len(files), "outputs")
            else:
                print(repo, "draft PR", propose(plan, files, revision))


if __name__ == "__main__":
    main()
