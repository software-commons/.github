"""Exercise the draft against public Git data in a disposable repository only."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic


BASE = "b40bf0013c802d49380c9fb2dd66bc58091d7363"
INPUT = "d0026e9ac1176a86b11926f748d5d99de9709c24"
PIN = "cbbb36fbe8d591ccfe4d89fa172a0ff77cca31801fcba05d8402ab577d180bd0"
POLICY = Path(__file__).resolve().parents[1]
PUBLICATION = "sces/publication.json"
ADOPTION = "sces/adoption.json"
REPORT = "sces/releases/adaptive-qualification-0-2-106/qualification.json"
PARTS = ["9e6c9bee75d6eb686ba72801d9cf98c9f75efae3912cafb08eb572be453b71b9",
         "b2400035d39360d3249fe4a14c1d6a46b8c9ab0e8b22fa3a659c0542d76a9d7b"]
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
ENV.update(GIT_NO_REPLACE_OBJECTS="1", GIT_GRAFT_FILE=os.devnull,
           GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="advice.graftFileDeprecated", GIT_CONFIG_VALUE_0="false")


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def sha(data):
    return sha256(data).hexdigest()


def git(root, *args, data=None):
    return subprocess.check_output(["git", "-C", str(root), *args], env=ENV, input=data)


def selection(repo):
    git(repo, "merge-base", "--is-ancestor", BASE, INPUT)
    prior = git(repo, "show", INPUT + ":" + REPORT)
    assert sha(prior) == "98ad08632957f0edf6b505ebb662666193e88d6118d0d32d3f4ef12c4fa60e19"
    raw = git(repo, "show", INPUT + ":" + PUBLICATION)
    assert sha(raw) == json.loads(prior)["selection_sha256"]
    original = json.loads(raw)
    # Use the expanded grant and corrected publisher bindings at this revision.
    retired = {"original-minimal-v23-grant-project-risk-acceptance",
               "direct-source-ogc-1-0-active-reference-identity", "direct-source-ogc-1-0-spdx-3290-crosswalk",
               "dl-de-zero-2-0-reference-identity", "dl-de-zero-2-0-spdx-3290-correspondence"}
    refs = [r for r in original["claims"] if r["id"] not in retired
            and not r["id"].startswith("original-minimal-v23-full-grant-")]
    assert len(refs) == 27562 - 18
    added = git(repo, "diff", "--no-renames", "--name-only", "--diff-filter=A",
                BASE, INPUT, "--", "sces/records/claim").decode().splitlines()
    for path in added:
        assert path.endswith("--1.json")
        key = Path(path).name.removesuffix("--1.json")
        if not key.startswith(("publisher-ogc-software-1-0-20261217-", "publisher-dl-de-zero-2-0-20261217-")):
            refs.append(dict(kind="claim", id=key, revision=1))
    refs.sort(key=lambda row: row["id"])
    assert len(refs) == 37860
    assert sha(canonical(refs)) == "0ac743ca57294e030971b23effd0c94c72107dbe7b24285ab6fc44e8eb20096f"
    stamp = "2026-12-19T02:08:08Z"
    return dict(original, release="multipart-rehearsal", dataset_version="0.2.107-study", claims=refs,
                evaluated_at=stamp, research_cutoff=stamp, previous_report=dict(path=REPORT, sha256=sha(prior)),
                scope="Temporary public input compatibility check only.",
                limitations=["No policy adoption, legal clearance, review approval or release."],
                exclusions=["External distribution of the trial output."])


def rehearse(repo):
    if not __debug__:
        raise RuntimeError("Enable assertions for the migration checks")
    assert git(repo, "rev-parse", "HEAD").decode().strip() == INPUT
    trial = selection(repo)
    assert json.loads((POLICY / "evidence/v1/policy.json").read_bytes())["sha256"] == PIN
    with TemporaryDirectory() as folder:
        study = Path(folder)
        git(study, "clone", "--quiet", "--local", "--no-checkout", str(repo.resolve()), ".")
        git(study, "remote", "remove", "origin")
        git(study, "read-tree", INPUT)
        data = git(repo, "show", INPUT + ":" + ADOPTION)
        old = b"14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
        assert data.count(old) == 1
        oid = git(study, "hash-object", "-w", "--stdin", data=data.replace(old, PIN.encode())).decode().strip()
        git(study, "update-index", "--cacheinfo", "100644," + oid + "," + ADOPTION)
        tree = git(study, "write-tree").decode().strip()
        assert git(study, "diff", "--name-only", INPUT, tree).decode().splitlines() == [ADOPTION]
        source = git(study, "-c", "user.name=Disposable rehearsal", "-c", "user.email=study@example.invalid",
                     "commit-tree", tree, "-p", INPUT, "-m", "Local migration test only").decode().strip()
        git(study, "update-ref", "HEAD", source)
        git(study, "checkout-index", "-z", "--stdin", data=git(study, "ls-files", "-z", "--", "sces"))
        trial["source_commit"] = source
        (study / PUBLICATION).write_bytes(canonical(trial))
        command = [sys.executable, "-I", "-B", str(POLICY / "tools/sces/validate.py"),
                   "--repo", str(study), "--repository", "software-commons/license-index", "--base", INPUT]
        for flags in (["--write-build"], []):
            start = monotonic()
            subprocess.run(command + flags, env=ENV, check=True, cwd=study)
            print("build" if flags else "verify", round(monotonic() - start, 2), "seconds", flush=True)
        report = json.loads((study / "sces/releases/multipart-rehearsal/qualification.json").read_bytes())
        assert report["policy_sha256"] == PIN and report["source_commit"] == source
        assert report["previous_report"] == trial["previous_report"] and report["claims"] == trial["claims"]
        assert report["coverage"] == dict(registered=39336, dependencies=41075, selected=37860)
        assert sha(canonical(report["verifications"])) == "26d4dd440316d4b51facd7b92e95ed14bbdacc5f27cbc4426ce9509db77036c3"
        assert [p["sha256"] for p in report["artifacts"]] == PARTS
        for number, expected in enumerate(PARTS, 1):
            assert sha((study / f"sces/releases/multipart-rehearsal/claims-{number:04d}.json").read_bytes()) == expected
        print(len(report["claims"]), "claims and", len(report["verifications"]), "verification summaries matched")


if __name__ == "__main__":
    rehearse(Path(sys.argv[1]))
