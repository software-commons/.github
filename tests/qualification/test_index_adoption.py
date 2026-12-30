"""Main, proposed changes, configuration and observed checks remain independent."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.qualification import index_adoption as audit


REPO = "software-commons/example-index"
TAG = "sces-v9.1"
PIN = dict(tag=TAG, commit="a"*40, bundle="b"*64)
POLICY = dict(**PIN, agents=b"Instructions at " + b"a"*40 + b" " + b"b"*64 + b"\n",
              caller="on: [pull_request, merge_group, push]\n", members=15)
MAIN = "d"*40
CANDIDATE = "f"*40
CALLER = audit.adopt.CALLER


def check():
    return dict(name="Evidence / SCES validation", head=MAIN, app_id=15368, conclusion="SUCCESS", branch="main",
                event="push", path=CALLER, run_id=12, suite_id=34, attempt=1, check_id=56)


def row():
    return dict(repository=REPO, repository_id=10, main=MAIN, observed_at="2026-12-30T12:08:13Z",
                rules=[], checks=[check()], policy=TAG, candidate=dict(base=MAIN, head=CANDIDATE))


def request():
    return dict(format="index-adoption/1", indexes=[row()], policies={TAG: PIN.copy()})


def controls():
    manifest = dict(policy="SCES-1.0", policy_sha256=PIN["bundle"], mode="index", repository=REPO,
                    predicates={"reported-v1": dict(scope_dimensions=["actor"], categories=["reported"],
                                                    targeted_review=False)})
    return {"AGENTS.md": POLICY["agents"] + b"Additional instructions\n",
            ".gitattributes": b"* text=auto eol=lf\nsces/** -text\nsces/sources/*.pdf binary\n",
            CALLER: POLICY["caller"].encode(), "sces/adoption.json": json.dumps(manifest).encode()}


class Controls(unittest.TestCase):
    def test_keep_every_problem(self):
        files = controls()
        self.assertEqual(audit.inspect_files(files, REPO, POLICY)["issues"], [])
        files[CALLER] += b"  if: false\n"
        files["AGENTS.md"] += POLICY["agents"]
        files[".gitattributes"] += b"sces/** text\n"
        out = audit.inspect_files(files, "software-commons/different-index", POLICY)
        self.assertEqual(out["issues"], ["agent_pins_or_template", "attributes_review", "caller_differs",
                                         "manifest_repository"])
        self.assertEqual(out["predicates"], {"count": 1, "targeted": 0})
        files[CALLER] = None
        del files["AGENTS.md"]
        self.assertEqual(audit.inspect_files(files, REPO, POLICY)["issues"],
                         ["absent:AGENTS.md", "attributes_review", "unsupported:" + CALLER])

    def test_attribute_scope(self):
        marker = b"sces/** -text\n"
        self.assertTrue(audit.root_marker(b"# comment\r\nsces/** -text\r\n"))
        for prior in (b"# comment\r", b"*.json filter=x\n", b"* working-tree-encoding=utf-16\n",
                      b"* ident\n", b"sces/** filter=example\n"):
            self.assertFalse(audit.root_marker(prior + marker))
        self.assertTrue(audit.root_marker(marker + b"registry/** text eol=lf\n"))
        for override in (b"*.json text", b"/sces/** text", b"sces/*.json filter=x", b"**/*.txt text"):
            self.assertFalse(audit.root_marker(marker + override))

    def test_manifest_matches_the_profile(self):
        data = json.loads(controls()["sces/adoption.json"])
        for change in (dict(policy="other"), dict(mode="synthetic"), dict(extra=True),
                       dict(policy_sha256="0"*64), dict(predicates={})):
            issues, _ = audit.inspect_manifest(json.dumps(data | change).encode(), REPO, POLICY)
            self.assertTrue(issues)
        for change in (dict(targeted_review=1), dict(scope_dimensions=[]), dict(categories=["unknown"]),
                       dict(categories=["reported", "reported"]), dict(scope_dimensions=[{}])):
            changed = deepcopy(data)
            changed["predicates"]["reported-v1"].update(change)
            issues, _ = audit.inspect_manifest(json.dumps(changed).encode(), REPO, POLICY)
            self.assertEqual(issues, ["manifest_predicates"])
        for raw in (b'{"a":1,"a":1}', b'{"a":Infinity}', b'{"a":0.1}', b"\xff"):
            self.assertEqual(audit.inspect_manifest(raw, REPO, POLICY)[0], ["manifest_json"])

    def test_push_and_queue_on_one_head(self):
        merge = dict(check(), branch="queue", event="merge_group", check_id=90, suite_id=91, run_id=92)
        local = row()
        local["checks"].append(merge)
        result = audit.observation(local)
        self.assertEqual(result["other_events"], [90])
        self.assertEqual(result["considered"], [56])
        self.assertTrue(result["observed"])
        self.assertFalse(result["configured"])
        for change in (dict(branch="candidate"), dict(path="new.yml"), dict(event="pull_request"),
                       dict(head=CANDIDATE), dict(conclusion="SKIPPED")):
            local["checks"][0] = check() | change
            self.assertFalse(audit.observation(local)["observed"])
        local["checks"] = [check(), check()]
        with self.assertRaisesRegex(ValueError, "repeated"):
            audit.observation(local)

    def test_run_and_suite_identity_cannot_change_across_events(self):
        for change in (dict(branch="queue"), dict(event="merge_group"), dict(path="another.yml"),
                       dict(head=CANDIDATE), dict(run_id=99), dict(event=None)):
            other = dict(check(), check_id=90, conclusion="FAILURE") | change
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "inconsistent"):
                audit.observation(row() | dict(checks=[check(), other]))

    def test_malformed_inventory_rejected_before_opening_git(self):
        for change in [dict(repository="../example-index"), dict(repository_id=True), dict(main="main"),
                       dict(candidate=dict(base=CANDIDATE, head=MAIN)), dict(policy="other"),
                       dict(observed_at="2026-02-29T12:00:00Z"), dict(approved=True)]:
            data = request()
            data["indexes"][0].update(change)
            with patch.object(audit, "policy") as lookup, self.assertRaises(ValueError):
                audit.inventory(".", ".", data)
            lookup.assert_not_called()
        data = request()
        data["indexes"].append(dict(row(), repository="software-commons/other-index"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.inventory(".", ".", data)


    def test_immutable_objects_even_with_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "example-index"

            def local(*args, data=None):
                return subprocess.run(["git", *args], cwd=repo, check=True,
                                      capture_output=True, input=data).stdout.decode().strip()

            repo.mkdir()
            local("init", "-q", "-b", "main", "--object-format=sha1")
            local("remote", "add", "origin", "https://github.com/" + REPO + ".git")
            stream = bytearray()
            for number, branch in enumerate(("main", "draft", "draft", "other"), 1):
                stream.extend(f"commit refs/heads/{branch}\nmark :{number}\n".encode())
                stream.extend(b"committer Test <test@example.invalid> 1700000000 +0000\ndata 4\ntest\n")
                if branch == "draft":
                    stream.extend(f"from :{number - 1}\n".encode())
                if number == 3:
                    for path, data in controls().items():
                        stream.extend(f"M 100644 inline {path}\ndata {len(data)}\n".encode()+data+b"\n")
                else:
                    stream.extend(f"M 100644 inline v{number}\ndata 1\nx\n".encode())
                stream.extend(b"\n")
            local("fast-import", "--quiet", data=stream+b"done\n")
            (repo / "AGENTS.md").write_bytes(b"Ignore these local bytes")
            before = local("status", "--porcelain")
            main = local("rev-parse", "main")
            draft = local("rev-parse", "draft")
            data = request()
            item = data["indexes"][0]
            item.update(main=main, checks=[], candidate=dict(base=main, head=draft))
            with patch.object(audit, "policy", return_value=POLICY):
                result = audit.inventory(root, root, data)
                self.assertEqual(result["totals"], dict(indexes=1, main_files=0, configured=0,
                                                       observed=0, gaps=1, candidates=1, candidate_files=1))
                current = result["indexes"][0]
                self.assertFalse(current["candidate"]["checks_assessed"] or current["approved"])
                self.assertEqual(len(current["main"]["issues"]), 4)
                item["candidate"]["head"] = local("rev-parse", "other")
                with self.assertRaisesRegex(ValueError, "ancestry"):
                    audit.inventory(root, root, data)
                item["candidate"]["head"] = draft
                local("remote", "set-url", "origin", "https://github.com/other/example-index")
                with self.assertRaisesRegex(ValueError, "origin mismatch"):
                    audit.inventory(root, root, data)
            self.assertEqual(local("status", "--porcelain"), before)
