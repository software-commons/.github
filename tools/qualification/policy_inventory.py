"""Inspect local SCES release objects without executing the inspected policy.

The commit is a caller-supplied expectation. A local tag match does not establish
publisher identity, remote tag protection, release authority or qualification.
"""

import argparse
import json
import os
from pathlib import Path
import re
import sys

if __package__:
    from . import adopt
else:
    # Isolated CLI use. Load the maintainer's sibling, never the requested repository.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import adopt
    finally:
        del sys.path[0]


MANIFEST = "evidence/v1/policy.json"
MANIFEST_KEYS = {"policy", "revision_tag", "proposal_sha256", "sha256", "files"}
HEX64 = re.compile("[0-9a-f]{64}")
# Both adopted revisions cover these surfaces. Extra declared files are also checked.
REQUIRED = frozenset({
    ".gitattributes",
    ".github/workflows/sces-policy.yml",
    ".github/workflows/sces-validate.yml",
    "docs/decisions/EVIDENCE_ARCHITECTURE.md",
    "docs/protocols/CODEX_RESEARCH_PROTOCOL.md",
    "docs/standards/EVIDENCE_STANDARD.md",
    "docs/standards/SCES_ADOPTION.md",
    "evidence/v1/contracts.schema.json",
    "templates/SCES_AGENTS.md",
    "templates/SCES_RESEARCH_TASK.md",
    "templates/sces-adoption.json",
    "templates/sces-ci.yml",
    "tests/sces/test_validation.py",
    "tools/sces/requirements.txt",
    "tools/sces/validate.py",
})


def _manifest(repo, commit):
    raw = adopt.blob(repo, commit, MANIFEST)
    try:
        manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=adopt.unique)
    except RecursionError as exc:
        raise ValueError("excessive policy manifest nesting") from exc
    adopt.require(type(manifest) is dict and set(manifest) == MANIFEST_KEYS,
                  "unexpected policy manifest fields")
    members = manifest["files"]
    adopt.require(type(members) is dict and REQUIRED <= members.keys(),
                  "incomplete SCES policy surface")
    for value in (manifest["proposal_sha256"], manifest["sha256"], *members.values()):
        adopt.require(type(value) is str and HEX64.fullmatch(value), "invalid manifest digest")
    return manifest


def load_policy(policy_repo: Path, commit: str, tag: str) -> dict:
    """Check the local revision and return its rendered caller with exact line endings."""
    # blob() receives the commit before release() can validate it.
    adopt.require(type(commit) is str and re.fullmatch("[0-9a-f]{40}", commit)
                  and type(tag) is str, "invalid release pin")
    adopt.require(not any(name in os.environ for name in (
        "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    )), "ambient Git repository override")
    repo = Path(policy_repo).resolve()
    adopt.require(not adopt.git(repo, "rev-parse", "--show-prefix").strip(),
                  "expected a policy repository root")
    manifest = _manifest(repo, commit)
    spec = dict(commit=commit, tag=tag, bundle=manifest["sha256"])
    # The maintained verifier checks the local tag target, policy and revision, the
    # canonical digest of files and every declared blob, then substitutes the commit.
    caller = adopt.release(repo, spec).decode("utf-8")
    uses = "    uses: software-commons/.github/.github/workflows/sces-validate.yml@" + commit
    ref = "      policy-ref: " + commit
    lines = caller.splitlines()
    adopt.require(lines.count(uses) == lines.count(ref) == 1 and caller.count(commit) == 2,
                  "caller must pin both policy references")
    return dict(**spec, caller=caller, members=len(manifest["files"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy_repo", type=Path)
    parser.add_argument("commit")
    parser.add_argument("tag")
    args = parser.parse_args()
    try:
        policy = load_policy(args.policy_repo, args.commit, args.tag)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(policy, sort_keys=True))


if __name__ == "__main__":
    main()
