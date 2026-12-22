# License Index compatibility with SCES multipart claims

## Scope and authority

Under [Software Commons governance](../GOVERNANCE.md), this decision takes effect only on protected merge. It applies solely to [License Index](https://github.com/software-commons/license-index). It permits the exact bundle below as a compatible successor to the SCIRS-1.0 evidence baseline once the adoption conditions are met. All other indexes retain the original baseline. Keep historical releases pinned to their original contracts.

This decision does not approve [policy PR #7](https://github.com/software-commons/.github/pull/7), authorize a tag or release, adopt the bundle in License Index, or qualify any claims. A new digest requires a new compatibility review.

| Role | Frozen identity |
| --- | --- |
| [SCIRS-1.0 baseline definition](https://github.com/software-commons/.github/blob/f23ffb93c5ad8d6b96d8652186ba20befee3bca8/docs/standards/INDEX_REPOSITORY_STANDARD.md) | f23ffb93c5ad8d6b96d8652186ba20befee3bca8 |
| [Original SCES policy](https://github.com/software-commons/.github/blob/ab26f278422772f2d9e5d4dd016407d14372a710/evidence/v1/policy.json) | 14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce |
| [Candidate in PR #7](https://github.com/software-commons/.github/blob/9544195de2241144e3221caa183414aba0dde7dc/evidence/v1/policy.json) | 94833c2d5ffff7f2d9b3ba99dd74f2573e115f54491b04530429e21a433b200d |

## Basis and limits

The SCIRS text remains unchanged. Its release controls require exact inputs, reproducible outputs, evidence verification, protected review and preservation of prior releases. The [proposed adoption guide](https://github.com/software-commons/.github/blob/9544195de2241144e3221caa183414aba0dde7dc/docs/standards/SCES_ADOPTION.md) requires a recorded baseline decision before claiming conformity.

Four of fifteen policy entries change. The validator adds ordered multipart claim arrays, changes Git object retrieval and uniqueness checking, and tightens historical input checks. Its tests and the adoption guide change accordingly. The reusable workflow raises the License Index timeout from 15 to 360 minutes and retains the 15-minute limit elsewhere. The evidence standard, research protocol and contracts remain byte-identical. The [hosted policy check](https://github.com/software-commons/.github/actions/runs/50911197859/job/157156049533) covers the candidate merge preview.

The [implementation record](https://github.com/software-commons/.github/blob/9544195de2241144e3221caa183414aba0dde7dc/docs/decisions/SCES_CLAIM_PARTS_PROPOSAL.md) explains the Git file-size constraint. Every reader must verify the complete ordered artifact set and exact selected references before exposing any claims. Readers that expect only `claims.json` cannot consume numbered parts. Update them before selecting a multipart release. Keep each claim row and its dependency list intact. Resolve references across the complete set. Reject incomplete sets, changed boundaries and any individual row too large to fit.

## Reproduction evidence

Use the reviewed policy archive at `9544195de2241144e3221caa183414aba0dde7dc` with Python 3.12.3, attrs 26.1.0, jsonschema 4.10.3 and pyrsistent 0.20.0. From that policy checkout, replace `REPO` with the path to a complete local License Index checkout at the indicated HEAD. Run with assertions enabled.

| Rehearsal | Public License Index HEAD | Build | Verify | Matched results |
| --- | --- | ---: | ---: | --- |
| `python -I -B tests/rehearse_license_index.py REPO` | `a82e4082688871893fce804d1183fbd2589c660a` | 44.70 s | 44.27 s | 2,082 claims and 4,164 verifications, unchanged single-file payload |
| `python -I -B tests/rehearse_multipart.py REPO` | `d0026e9ac1176a86b11926f748d5d99de9709c24` | 335.73 s | 369.15 s | 37,860 claims, 75,744 verification summaries and both expected part digests |

These local Linux runs used temporary repositories on December 21, 2026. They cover historical fixture compatibility. Neither fixture tests a protected consumer merge group or proves eligibility of a newer selection.

Compare the single-file claim bytes and every report field except the source commit and the selection, policy and input hashes. Verify those four values against the actual run. For multipart reproduction, check the exact predecessor reference, ordered selected references, verification summaries and both part digests against the pinned script. Its coverage must be 39,336 registered, 41,075 dependencies and 37,860 selected. Temporary commit identities may differ across runs. Each report must bind its own source commit and selection.

The [historical capacity finding](https://github.com/software-commons/.github/blob/9544195de2241144e3221caa183414aba0dde7dc/docs/decisions/SCES_CLAIM_PARTS_PROPOSAL.md#L117-L121) records a 20,547,187-byte qualification report for 0.2.106. That report alone exceeded the 16 MiB aggregate review capture limit in that study. Splitting claim files addresses Git storage only. Demonstrate complete protected capture and review of the successor's aggregate evidence within the limits actually enforced, without truncation.

## Conditions before adoption

1. Record the protected merge commit of this decision. Require a separately authorized SCES publication on the protected `sces-v1.0.1` tag matching the manifest. Resolve the published tag to the checked commit, verify its manifest and all bundle entries, and preserve the prior release. If the bundle changes, reassess compatibility.
2. Reproduce the public single-file and multipart rehearsals against the published policy and compare the outputs with the reviewed candidate. Check actual deadlines. A historical rehearsal cannot establish current evidence eligibility.
3. Verify all affected readers, including protected review capture, withdrawal, offline export and installation. Confirm capacity for the aggregate evidence and require authentic independent review of the selected claims.
4. In a reviewed consumer change, pin the full published policy commit in the agent instructions, reusable workflow caller, domain jobs and tools. Bind the exact digest in the adoption manifest and readers. Link a distinct successor selection to the previous report by path and digest. Verify the full historical chain, reproduce the release and require protected checks on the exact integration candidate.
5. Compare both policies against the same immutable consumer evidence history. Supply the same explicit, independently trusted predecessor to both checks. Investigate differences and record reassessments with both policy revisions and release identities. Exclude claims that need new evidence or review until qualified. Verify the successor in a fresh process against that predecessor.
6. Withhold publication on failure. Keep the prior policy and release available. After adoption, use the correction or withdrawal procedure and a linked successor instead of rewriting history.
