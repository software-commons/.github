"""Real local tag checks and disposable Git-object negative controls."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.qualification import policy_inventory as inventory


ROOT = Path(inventory.adopt.__file__).resolve().parents[2]
RELEASES = [
    ("sces-v1.0", "ab26f278422772f2d9e5d4dd016407d14372a710",
     "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"),
    ("sces-v1.0.1", "71bd4a3e651253ede1e4506e4db6781043ff4837",
     "94833c2d5ffff7f2d9b3ba99dd74f2573e115f54491b04530429e21a433b200d"),
]
TEMPLATE = "5b283eda430472a4f4271b25b14830903ea96e4bdf68741367aa3f8832a92257"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Inventory(unittest.TestCase):
    def test_imported_git_object_reader_stays_offline(self):
        with patch.object(inventory.adopt.subprocess, "run") as call:
            call.return_value.returncode = 0
            inventory.adopt.git(ROOT, "rev-parse", "--show-prefix")
            env = call.call_args.kwargs["env"]
            self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "")
            self.assertEqual(env["GIT_NO_LAZY_FETCH"], "1")
            self.assertEqual(env["GIT_OPTIONAL_LOCKS"], "0")

    def test_both_local_revisions(self):
        for tag, commit, bundle in RELEASES:
            with self.subTest(tag=tag):
                result = inventory.load_policy(ROOT, commit, tag)
                rendered = result.pop("caller")
                self.assertEqual(result, dict(commit=commit, tag=tag, bundle=bundle, members=15))
                self.assertEqual(rendered.count(commit), 2)
                self.assertEqual(sha(rendered.replace(commit, "POLICY_GIT_COMMIT").encode()), TEMPLATE)

    def test_bad_input_before_object_reads(self):
        with patch.object(inventory.adopt, "git") as git:
            for bad in ("main", "--version", "a" * 39, None):
                with self.assertRaisesRegex(ValueError, "invalid release pin"):
                    inventory.load_policy(ROOT, bad, RELEASES[0][0])
            with patch.object(inventory, "os") as process:
                process.environ = {"GIT_DIR": "elsewhere"}
                with self.assertRaisesRegex(ValueError, "override"):
                    inventory.load_policy(ROOT, RELEASES[0][1], RELEASES[0][0])
            git.assert_not_called()

    def test_wrong_local_tag(self):
        with self.assertRaisesRegex(ValueError, "tag drift"):
            inventory.load_policy(ROOT, RELEASES[0][1], RELEASES[1][0])


def synthetic(root, case):
    # The supplied repository is bare. No candidate source code is imported or run.
    subprocess.run(["git", "init", "--quiet", "--bare", "--object-format=sha1", str(root)], check=True)
    tag = "sces-v9.1"
    caller = (b"    uses: software-commons/.github/.github/workflows/sces-validate.yml@POLICY_GIT_COMMIT\r\n"
              b"    with:\r\n      policy-ref: POLICY_GIT_COMMIT\r\n")
    if case == "one pin":
        caller = caller.replace(b"policy-ref: POLICY_GIT_COMMIT", b"policy-ref: main")
    blobs = dict.fromkeys(sorted(inventory.REQUIRED), b"fixture\n")
    blobs["templates/sces-ci.yml"] = caller
    blobs["tools/sces/validate.py"] = b"raise AssertionError('untrusted fixture executed')\n"
    if case == "omission":
        del blobs["tools/sces/validate.py"]
    if case == "extra drift":
        blobs[".added"] = b"also covered"
    members = {name: sha(raw) for name, raw in blobs.items()}
    canonical = (json.dumps(members, sort_keys=True, separators=(",", ":")) + "\n").encode()
    manifest = dict(policy="SCES-1.0", revision_tag=tag, proposal_sha256=sha(b"synthetic proposal"),
                    sha256=sha(canonical), files=members)
    if case == "bundle":
        manifest["sha256"] = sha(canonical.rstrip())
    elif case == "proposal":
        manifest["proposal_sha256"] = 1
    elif case == "revision":
        manifest["revision_tag"] = "sces-v9.2"
    elif case == "drift":
        blobs[".gitattributes"] += b"changed"
    elif case == "extra drift":
        blobs[".added"] += b"changed"
    raw = json.dumps(manifest).encode()
    if case == "duplicate":
        raw = raw.replace(b'"files": {', b'"files": {".gitattributes": "duplicate", ')
    blobs[inventory.MANIFEST] = raw

    # One local Git invocation creates only a disposable test tag, with no checkout.
    commands = bytearray(f"commit refs/tags/{tag}\n".encode())
    commands.extend(b"committer Fixture <fixture@example.invalid> 1700000000 +0000\ndata 4\ntest\n")
    for name, data in blobs.items():
        mode = "120000" if case == "symlink" and name == ".gitattributes" else "100644"
        commands.extend(f"M {mode} inline {name}\ndata {len(data)}\n".encode() + data + b"\n")
    commands.extend(b"\ndone\n")
    subprocess.run(["git", "-C", str(root), "fast-import", "--quiet"], input=commands, check=True)
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "refs/tags/" + tag]).decode().strip()
    return commit, tag, caller.replace(b"POLICY_GIT_COMMIT", commit.encode()).decode()


class Synthetic(unittest.TestCase):
    def test_isolated_cli_and_exact_line_endings(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            commit, tag, expected = synthetic(root, "valid")
            check = subprocess.run([sys.executable, "-I", "-B", str(inventory.__file__),
                                    str(root), commit, tag], check=True, capture_output=True)
            result = json.loads(check.stdout)
            self.assertEqual(result["caller"], expected)
            self.assertEqual(result["members"], 15)

    def test_invalid_objects(self):
        for case, reason in [
            ("proposal", "invalid manifest digest"), ("duplicate", "duplicate JSON key"),
            ("omission", "incomplete SCES policy surface"), ("bundle", "bundle identity mismatch"),
            ("revision", "bundle identity mismatch"), ("drift", "bundle member drift"),
            ("extra drift", "bundle member drift"), ("symlink", "expected regular file"),
            ("one pin", "caller must pin both"),
        ]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                commit, tag, _ = synthetic(root, case)
                with self.assertRaisesRegex(ValueError, reason):
                    inventory.load_policy(root, commit, tag)


if __name__ == "__main__":
    unittest.main()
