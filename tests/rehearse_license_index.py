"""Read only the pinned public Git objects. Never run the index's code or push a ref."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic


BASE = "24c7af67661c0af2260ccbd8303cb9232a0a0644"
HEAD = "a82e4082688871893fce804d1183fbd2589c660a"
SOURCE = "4f96c633deb221bf2bd2683cd1b7658eef040ced"
OLD = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
NEW = "f15e6b4fc73b7436647fc7f224a9dfd816c316acb48ec9ef9fd0e38f7510725b"
RELEASE = "sces/releases/adaptive-direct-corrected-0-2-76/"
POLICY = Path(__file__).resolve().parents[1]


def rehearse(repo):
    if not __debug__:
        raise RuntimeError("verification requires assertions")

    # Apply the same object and ancestry rules to the validator's own Git
    # subprocesses as to our direct reads, including when launched by a hook.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_GRAFT_FILE=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_COUNT="3", GIT_CONFIG_KEY_0="core.hooksPath",
               GIT_CONFIG_VALUE_0=os.devnull, GIT_CONFIG_KEY_1="core.autocrlf",
               GIT_CONFIG_VALUE_1="false", GIT_CONFIG_KEY_2="advice.graftFileDeprecated",
               GIT_CONFIG_VALUE_2="false")

    def git(*args, cwd=repo):
        return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=cwd, env=env)

    def frozen(path):
        return git("cat-file", "blob", HEAD + ":" + path)

    assert git("rev-parse", "HEAD").decode().strip() == HEAD
    for ancestor in (BASE, SOURCE):
        git("merge-base", "--is-ancestor", ancestor, HEAD)
    assert json.loads((POLICY / "evidence/v1/policy.json").read_bytes())["sha256"] == NEW
    publication = "sces/publication.json"
    adoption = "sces/adoption.json"
    claims = RELEASE + "claims.json"
    report = RELEASE + "qualification.json"
    assert set(git("diff", "--name-only", SOURCE, HEAD, "--", "sces").decode().splitlines()) == {
        publication, claims, report}
    prior = frozen(report)
    assert sha256(prior).hexdigest() == "d2525629815b5ee71f51935e52cac16ef5fe4c49677b5c3c29c0d53fd1620ab0"
    before = json.loads(prior)
    assert before["policy_sha256"] == OLD and before["source_commit"] == SOURCE
    selection = frozen(publication)
    assert selection.count(SOURCE.encode()) == 1
    with TemporaryDirectory() as directory:
        study = Path(directory) / "study"
        git("clone", "--quiet", "--local", "--no-checkout", str(repo.resolve()), str(study))
        git("remote", "remove", "origin", cwd=study)
        git("checkout", "--quiet", "--detach", SOURCE, cwd=study)
        raw = frozen(adoption)
        assert raw.count(OLD.encode()) == 1
        (study / adoption).write_bytes(raw.replace(OLD.encode(), NEW.encode()))
        git("add", "--", adoption, cwd=study)
        git("-c", "user.name=Migration rehearsal", "-c", "user.email=study@example.invalid",
            "commit", "--quiet", "-m", "Disposable comparison only. No policy adoption.", cwd=study)
        source = git("rev-parse", "HEAD", cwd=study).decode().strip()
        assert git("diff", "--name-only", SOURCE, source, cwd=study).decode().splitlines() == [adoption]
        (study / publication).write_bytes(selection.replace(SOURCE.encode(), source.encode()))
        command = [sys.executable, "-I", "-B", str(POLICY / "tools/sces/validate.py"),
                   "--repo", str(study), "--repository", "software-commons/license-index", "--base", BASE]
        for flags in (["--write-build"], []):
            start = monotonic()
            subprocess.run(command + flags, cwd=study, check=True, env=env)
            print("build" if flags else "verify", round(monotonic() - start, 2), "seconds", flush=True)
        after = json.loads((study / report).read_bytes())
        assert (study / claims).read_bytes() == frozen(claims)
        changes = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
        assert changes == {"source_commit", "selection_sha256", "policy_sha256", "inputs_sha256"}
        assert after["source_commit"] == source and after["policy_sha256"] == NEW
        assert after["selection_sha256"] == sha256((study / publication).read_bytes()).hexdigest()
        print(len(after["claims"]), "claims and", len(after["verifications"]), "verifications unchanged")


if __name__ == "__main__":
    rehearse(Path(sys.argv[1]))
