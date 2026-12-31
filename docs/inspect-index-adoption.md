# Compare an index with its proposed SCES adoption

Use [the offline inventory](../tools/qualification/index_adoption.py) to
answer three separate questions before review.

1. Do the files on the recorded main commit match the expected policy?
2. Do the supplied branch rules require the expected check, and did that
   check succeed on a push of that exact commit to main?
3. Which files would a local bootstrap proposal supply?

A proposal cannot fill a gap on main. The report never approves research,
executes a consumer, dispatches a draft, edits settings or grants publication.
Continue to apply the [adoption standard](standards/SCES_ADOPTION.md) and
[governance](GOVERNANCE.md) to every decision.

For the recorded caller pins and knowledge checks across 29 indexes,
see the [31 December 2026 workflow inventory](workflow-inventory/README.md).

## Offline use

Use a trusted checkout of this tooling with Python 3.11 or later and Git.
Include full policy history and the applicable local tags. Put the index
checkouts under one parent, in folders named after their repositories.
Each checkout needs the recorded local main, the commits to inspect and an
origin of the form `https://github.com/software-commons/example-index.git`
or `git@github.com:software-commons/example-index.git`. Uncommitted changes
and the currently checked out branch do not supply evidence.

From the tooling repository, provide a private input file and the parent
directory. Use `--policy PATH` to specify a separate local policy clone.

```sh
python -I -B tools/qualification/index_adoption.py ../inventory.json --root ..
python -B -m unittest discover -s tests/qualification -v
```

The command writes JSON to standard output. Exit 0 means the supplied
observations and files matched this limited profile. Exit 1 reports gaps on
main or differences in the optional proposal. Exit 2 indicates invalid or
unverifiable inputs, including an unavailable Git object or changed main.
Preserve the original capture, its hash and the report together. Refresh
them after any change to commits, controls, checks or authority.

## Build the input

This example illustrates the data shape. The repository identity, time and
two consumer revisions are placeholders. Empty rules and checks represent
a negative control. Substitute an independently checked policy for each
index. A compatibility decision alone does not change the installed policy.

```json
{
  "format": "index-adoption/1",
  "policies": {
    "sces-v1.0": {
      "tag": "sces-v1.0",
      "commit": "ab26f278422772f2d9e5d4dd016407d14372a710",
      "bundle": "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
    }
  },
  "indexes": [
    {
      "repository": "software-commons/example-index",
      "repository_id": 123,
      "main": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "observed_at": "2026-12-30T09:00:00Z",
      "policy": "sces-v1.0",
      "candidate": {
        "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "head": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      },
      "rules": [],
      "checks": []
    }
  ]
}
```

Use `null` for an absent candidate. The optional candidate must descend
from the recorded main and is inspected under the same policy. It may
have multiple commits. Use the [transition planner](adoption-automation.md)
for policy migrations. Use full lowercase commit IDs, UTF-8 and integer JSON
numbers. Duplicate keys and inputs above 8 MiB are rejected.

## Associate a check with the correct event

Collect repository identity and head from an authenticated source. Record
the time in UTC. Retain every effective rule from
`/repos/{owner}/{repo}/rules/branches/main` in `rules`. For `checks`, list
the latest check runs for the main SHA and the Actions workflow runs for
that SHA. Follow all pages. For each exact SCES check name, join its check
suite ID to the originating workflow run. Verify that the run, check,
repository and head repository refer to the intended project and revision.
Keep different events and duplicate names separate. A run must have a
consistent head, branch, event and path. A suite identifies one run.
Recheck main afterwards.

The following synthetic entry shows the required fields. The check run
supplies the name, app ID, head SHA, conclusion, check ID and suite ID. The
workflow run supplies the head branch, event, workflow path, run ID and
attempt. Preserve an incomplete result as pending.

```json
{
  "name": "Evidence / SCES validation",
  "app_id": 15368,
  "head": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "conclusion": "PENDING",
  "branch": "main",
  "event": "push",
  "path": ".github/workflows/sces-ci.yml",
  "run_id": 314,
  "suite_id": 219,
  "attempt": 1,
  "check_id": 87
}
```

Only a push of that workflow to main counts here. A merge group on the
same SHA appears separately in `other_events`. A missing, ambiguous,
skipped or unsuccessful result, a different provider or a different revision
cannot establish the required observation. Check PR and merge-group runs
independently. Aggregate status alone cannot supply this information.

## Read the report

* `main` and `candidate` compare ordinary Git blobs with the declared policy
  and report file digests and predicate counts. The check covers the exact
  rendered caller, agent template prefix and pins, index identity, mode,
  predicate shape and the root `sces/** -text` marker. Files over 1 MiB or
  outside the regular 100644 mode need separate inspection. Nested attributes
  and possible overrides, including earlier filters, also need review.
  Inspect other agent prose,
  Git configuration, filters and effective file attributes separately.
* `configured` checks the supplied main rules for required PRs, deletion and
  force-push restrictions, and one strict SCES requirement from GitHub Actions
  app 15368. Review counts and merge queue presence are descriptive.
  `observed` covers only the supplied push evidence. The record preserves
  both sets of missing conditions. Neither result transfers to a candidate.
* The policy check reuses the release reader to compare the supplied tag,
  revision, bundle digest and every declared file. Local agreement cannot
  establish remote tag protection or publication authority. The caller must
  independently verify the observation source, complete inputs, repository
  ID, current applicability, review of gate changes, bypass rules and any
  additional required checks. Run the pinned validator and the domain suite.

Keep operational records private. A matching report never substitutes for
an independent decision, scientific review or evidence of reuse rights.
