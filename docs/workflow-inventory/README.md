# Replay the 31 December 2026 workflow inventory

The [frozen inventory](2026-12-31.json) records the workflow files and pins
at 29 index commits and [one organization commit](https://github.com/software-commons/.github/tree/99164e534d04076b533d1e26c65b6f6a805acec3).
It answers which files a maintainer can inspect to reproduce the configuration
at each revision. Each `main` is the local branch tip recorded at capture.
Later commits can change the answer. The date is UTC.

## What the files show

All 29 index callers match their rendered SCES templates. Twenty-eight select
[sces-v1.0](https://github.com/software-commons/.github/blob/ab26f278422772f2d9e5d4dd016407d14372a710/evidence/v1/policy.json).
License Index selects [sces-v1.0.1](https://github.com/software-commons/.github/blob/71bd4a3e651253ede1e4506e4db6781043ff4837/evidence/v1/policy.json).
The [Language Index compatibility decision](../decisions/LANGUAGE_INDEX_SCES_V101_COMPATIBILITY.md)
permits a transition under conditions. Its [recorded caller](https://github.com/software-commons/language-index/blob/fb4873aff55927076e4a651467c1e438cf88a926/.github/workflows/sces-ci.yml)
still pins the original revision.

| Organization workflow | What is recorded |
| --- | --- |
| [sces-policy.yml](../../.github/workflows/sces-policy.yml) | Checks the bundle and its test suite. The inventory binds the file at each tag and the organization commit. |
| [sces-validate.yml](../../.github/workflows/sces-validate.yml) | The reusable evidence job comes from each caller's own SCES commit. The two revisions differ. |
| [knowledge.yml](../../.github/workflows/knowledge.yml) | The shared job uses the standard commit and report digest supplied by its caller. Its reader is Commons Engine 1.1.1 at the recorded SHA. |
| [qualification-adopt.yml](../../.github/workflows/qualification-adopt.yml) | Checks proposed transitions and can open drafts for added plans. This inventory runs no transition. |

| Knowledge check visible in the recorded index files | Count |
| --- | ---: |
| Shared caller with a report digest | 7 |
| Direct domain invocation with a report digest in [License Index](https://github.com/software-commons/license-index/blob/3033daa6e6edb54ed4ca6e61ed7bb1dc688dd997/.github/workflows/domain.yml) using its own 1.2.0 reader | 1 |
| Literal fixture invocation only | 19 |
| Neither pattern in Algorithm Index or Language Index | 2 |

Three shared callers also have domain fixtures. Ten indexes have a selected
SCES report, including Measurement Index and Language Index without a
report-pinned knowledge call. The agent instructions explicitly declare
SCIRS-2.0 in 27 indexes and SCIRS-1.0 in Language Index. Format Index has
a [workflow pin](https://github.com/software-commons/format-index/blob/c6558cb476336269965094e3a5085064b5c4d40b/.github/workflows/knowledge-ci.yml)
and an [interpretation pin in its scope](https://github.com/software-commons/format-index/blob/c6558cb476336269965094e3a5085064b5c4d40b/research/scope.md).
Its [agent instructions](https://github.com/software-commons/format-index/blob/c6558cb476336269965094e3a5085064b5c4d40b/AGENTS.md)
omit the declaration, so `scirs` is null.

## Reproduce one example

Use Python 3.11 or later, Git and a trusted copy of this tooling with local
policy history and both annotated SCES tags. Keep each index checkout under
one parent, named after its repository, with the recorded commit reachable
from its local main. Verify repository identities and the origin of the
inventory independently. Run from the tooling checkout. The first command
needs only Task Index and the policy repository. Supply `--policy PATH` to
use another local policy checkout.

```sh
python -I -B tools/qualification/workflow_inventory.py docs/workflow-inventory/2026-12-31.json --root .. --index task-index
python -I -B tools/qualification/workflow_inventory.py docs/workflow-inventory/2026-12-31.json --root ..
python -B -m unittest discover -s tests/qualification -v
```

At [Task Index](https://github.com/software-commons/task-index/tree/3fb8dc33598342045c9a138ddda56363c7616d0a),
follow the [evidence caller](https://github.com/software-commons/task-index/blob/3fb8dc33598342045c9a138ddda56363c7616d0a/.github/workflows/sces-ci.yml)
to sces-v1.0. The separate [knowledge caller](https://github.com/software-commons/task-index/blob/3fb8dc33598342045c9a138ddda56363c7616d0a/.github/workflows/knowledge-ci.yml)
uses the [shared workflow](https://github.com/software-commons/.github/blob/2db0a594e7dbc50c62659c9e306e9c2e3c48a0da/.github/workflows/knowledge.yml)
at the same revision as its `standard` input. Its `report-sha256` matches the
raw bytes of the [ti-03 report](https://github.com/software-commons/task-index/blob/3fb8dc33598342045c9a138ddda56363c7616d0a/sces/releases/ti-03/qualification.json).
The [domain job](https://github.com/software-commons/task-index/blob/3fb8dc33598342045c9a138ddda56363c7616d0a/.github/workflows/domain.yml)
also exercises a fixture.

## Interpret the comparison

The [offline reader](../../tools/qualification/workflow_inventory.py) compares
Git objects without importing consumer code. Exit 0 lists the checked indexes.
Exit 2 means a mismatch or unreadable input. Keep prior snapshots intact
when comparing later revisions. The version in `format` describes the JSON
layout only.

* `organization.releases` binds tag objects, peeled commits, manifest and
  bundle digests, rendered callers and workflow hashes. The
  [adoption reader](../inspect-index-adoption.md) checks all 15 members per
  tag and the index files. `profiles` gives hashes of selected standard and
  tooling files at each observed standard commit.
* `selection` records the release named in `sces/publication.json` and its
  raw report digest after comparing repository, release and policy identity.
  `knowledge` records a report-bound caller or direct invocation. The
  shared caller must match the template, including the two pins, with
  either observed quoting style. Null means the corresponding pattern or
  file was absent.
* `domain` records the other workflow, its SHA-256, literal organization
  checkouts, the reader checkout or install pin, and whether a line invokes
  the knowledge script with `--fixture`. These observations apply to the
  exact reviewed files. The reader does no general YAML or shell analysis.
  Inspect conditions, indirect calls, engine sources and results separately.

The comparison establishes no remote branch or tag protection, run result,
active qualification, rights determination or publication authority. For
those questions use [governance](../GOVERNANCE.md), the
[adoption checks](../inspect-index-adoption.md) and the
[interpretation procedure](../adopt-knowledge.md).

Credit the Software Commons .github and linked index contributors. Keep
their individual credits and source notices. See the [organization notice](../../NOTICE).
