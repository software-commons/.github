import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.qualification import adopt


class Adoption(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path(__file__).with_name("license-transition.json").read_bytes())
        self.rev = "5" * 40
        self.files = {"AGENTS.md": b"pins"}

    def test_invalid_target_before_git(self):
        self.plan["repository"] = "another-owner/license-index"
        with patch.object(adopt, "git") as git, self.assertRaisesRegex(ValueError, "identity"):
            adopt.render(self.plan, ".")
        git.assert_not_called()

    def test_tag_drift(self):
        with patch.object(adopt, "git", return_value=b"0" * 40), self.assertRaisesRegex(ValueError, "tag drift"):
            adopt.release(".", self.plan["from"])

    def test_output_closure(self):
        self.plan["outputs"] = {"AGENTS.md": adopt.digest(b"pins")}
        adopt.verify_outputs(self.plan, self.files)
        for files in ({}, {"AGENTS.md": b"drift"}, dict(self.files, unreviewed=b"extra")):
            with self.assertRaises(ValueError):
                adopt.verify_outputs(self.plan, files)

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"outputs":{}, "outputs":{}}', object_pairs_hook=adopt.unique)

    def test_draft_only_and_retry(self):
        refs, pulls, writes = {}, [], []
        base = self.plan["base"]
        root = "repos/" + self.plan["repository"]

        def fake(route, body=None):
            if body is not None:
                writes.append(route)
            if route == root:
                return dict(id=self.plan["repository_id"], full_name=self.plan["repository"], default_branch="main")
            if route.endswith("/git/ref/heads/main"):
                return {"object": {"sha": base if route.startswith(root) else self.rev}}
            if route == root + "/git/commits/" + base:
                return {"tree": {"sha": "old"}}
            if route == root + "/git/trees":
                self.assertEqual(body["base_tree"], "old")
                return {"sha": "new"}
            if "/git/matching-refs/" in route:
                return list(refs.values())
            if route == root + "/git/commits":
                self.assertEqual(body["parents"], [base])
                return {"sha": "candidate"}
            if route == root + "/git/commits/candidate":
                return {"tree": {"sha": "new"}, "parents": [{"sha": base}]}
            if route == root + "/git/refs":
                self.assertTrue(body["ref"].startswith("refs/heads/adopt-sces-"))
                refs[body["ref"]] = {"ref": body["ref"], "object": {"sha": body["sha"]}}
                return refs[body["ref"]]
            if route.startswith(root + "/git/ref/heads/"):
                return refs["refs/heads/" + route.rsplit("/", 1)[1]]
            if route.startswith(root + "/pulls?"):
                return pulls
            if route == root + "/pulls":
                self.assertIs(body["draft"], True)
                self.assertEqual(body["base"], "main")
                pulls.append(dict(state="open", draft=True, number=17,
                                  head={"sha": "candidate", "ref": body["head"],
                                        "repo": {"id": self.plan["repository_id"]}},
                                  base={"sha": base, "ref": "main"}))
                return pulls[0]
            self.fail(route)

        with patch.object(adopt, "api", fake):
            for _ in range(2):
                self.assertEqual(adopt.propose(self.plan, self.files, self.rev), 17)
            self.assertEqual(writes.count(root + "/pulls"), 1)
            self.assertEqual(writes.count(root + "/git/refs"), 1)
            writes.clear()
            pulls[0]["state"] = "closed"
            refs.clear()
            with self.assertRaisesRegex(ValueError, "existing pull request"):
                adopt.propose(self.plan, self.files, self.rev)
            self.assertFalse(writes)
            self.plan["base"] = "0" * 40
            writes.clear()
            with self.assertRaisesRegex(ValueError, "stale consumer"):
                adopt.propose(self.plan, self.files, self.rev)
            self.assertFalse(writes)
