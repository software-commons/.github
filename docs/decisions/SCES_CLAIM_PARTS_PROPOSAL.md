# Proposed decision on large SCES claim sets

The [implementation proposal](https://github.com/software-commons/.github/pull/6)
merged at `6180f6bd7c62f230df7fb224363606ca1dde4426`. The next step is
review of the release candidate below. Existing policy pins and historical
reports remain in force. This document does not authorize publication.

## Problem and proposed change

The prospective License Index selection of 37,860 claims needs 113,368,413
bytes as one canonical array. That exceeds the Git host's 100 MiB file limit
by 8,510,813 bytes. A pointer in place of the array would change the bytes
read by the validator.

Keep one selection, one report and one ordered set of claims. For new builds,
split only when the array exceeds 96 MiB. Each part contains the longest
remaining prefix of complete rows that fits, including the array delimiters,
commas and final line feed. A row includes all its dependencies. Reject a row
that cannot fit alone. Keep the existing single-file name for an unsplit build.
See the [proposed adoption instructions](../standards/SCES_ADOPTION.md).

For every layout, the artifact-integrity gate checks the ordered list of paths,
exact directory membership and digests. It retains the existing digest check
for archived single files. For numbered parts it also checks canonical arrays,
row structure, boundaries and reconstructed claim references. Those references
do not establish dependency contents. A replacement payload and a matching
replacement digest could agree while changing a dependency. Preserve the
trusted historical Git objects and check them for changes. For the active
selection, rebuild from the pinned evidence and compare every output byte.
Consumers must verify the complete set before exposing any rows. A reader that
only supports one file must reject a multipart report. A concatenated download
needs a separately approved binding if it differs from the reported artifacts.

The proposal also indexes exact tuples for uniqueness checks on homogeneous
reference and verification arrays. This changes the cost of checking those
arrays. Each key includes every field. For mixed arrays of at least
64 entries, a second pass compares every decoded value using unordered
object members, ordered lists and a distinct boolean type. This keeps one
malformed entry from forcing pairwise comparisons across the whole release.
Smaller mixed arrays retain the schema validator's equality checks.

The validator clears inherited Git variables and disables replacement
objects, grafts and global and system configuration for each Git process.
Use a trusted local checkout and an authenticated predecessor. These controls
cannot authenticate the repository or its local configuration. Without an
explicit base, Git must resolve HEAD or confirm an unborn local branch in
a repository without refs. Access errors and warnings during empty-history discovery stop validation.

## Release candidate

The implementation proposal used bundle
`f15e6b4fc73b7436647fc7f224a9dfd816c316acb48ec9ef9fd0e38f7510725b`.
The proposed `sces-v1.0.1` release uses bundle
`94833c2d5ffff7f2d9b3ba99dd74f2573e115f54491b04530429e21a433b200d`.
The only changed entry in the bundle is the adoption guide. It now directs
maintainers to the authorized release matching the manifest instead of
always naming the original tag. The validator and workflow are unchanged
from the implementation proposal. The two rehearsal scripts pin the new
digest so they test the candidate they run against.

Before publishing, verify the exact protected revision, its qualification
check and release authority. Preserve `sces-v1.0` and verify the new release
ref resolves to the reviewed commit. A consumer still needs the coordinated
adoption and linked successor described below. This proposal does not
change the SCIRS baseline or migrate consumers automatically.

Earlier rehearsal results below apply to their recorded revisions only.

## Same-evidence comparison

The reference is the License Index selection at
`b40bf0013c802d49380c9fb2dd66bc58091d7363`. The original policy commit is
`ab26f278422772f2d9e5d4dd016407d14372a710`. The candidate validator and
manifest are at `aea9db78ba3e407d0e0d435810fb4c1daab18eca`.

The local comparison used a disposable Git repository. Its source tree
differed from the reference tree only in the policy digest in the adoption
manifest. A Git object reader supplied regular file bytes, checked against
their object IDs. The trial used a separate release name, retained the
original assessment time and references, and pointed to the original report
as its predecessor. It checked the registry, 85 archived reports and 49
withdrawals, then compared the proposed build with the committed result.

| Compared item | Result |
| --- | --- |
| Selected claims | All 27,562 in the same order |
| Canonical claim bytes | Identical SHA-256 `3e9687edce0fa571001150333d2bcbfbffedbd0f5e6196969cb393cefb97d69a` |
| Verification summaries | All 55,148 identical |
| Coverage | Identical, including 29,016 registered claims and 30,761 dependencies |
| Recorded gate outcomes | Identical |

Only the release, predecessor, artifact path, source commit and digests of
the policy, inputs and selection changed. This comparison used the original
committed result as its baseline. It did not replay the original validator,
exercise working-tree path protections or run the protected integration gate.

## Multipart rehearsal

A separate disposable repository used License Index input commit
`c78302ee3b74ab78252c9f20da3ab0b7c9d03b3f` and the same candidate policy.
The trial replaced 18 selected claims with 10,316 new references. It used a
temporary source pin, a trial selection and the original 0.2.106 report as
predecessor. A Git object adapter read the baseline and both source scans
independently. It checked the complete regular-file listings and recomputed
each object ID before supplying the bytes to the validator.

The validator checked history against the 0.2.106 commit above, checked the
registry and archived releases, and produced two identical builds. A separate
consumer read back 37,860 claim references in order. The trial recorded 41,075
dependencies and 75,744 verification summaries.

| Part | Bytes | Git blob ID |
| --- | ---: | --- |
| 0001 | 100,661,586 | `40e8500ad0528577ff8aa5dd0b61e207dfc4ec5a` |
| 0002 | 12,706,829 | `ffe5082e68f0f422d7db50c86649354957f56f68` |

These are compatibility results only. The temporary repository and its
artifacts were discarded. The working index continues to use its adopted pin.
The existing 0.2.106 report alone is 20,547,187 bytes. It exceeds the index
reviewer's 16 MiB aggregate capture limit before the claim data is added.
Partitioning Git payloads does not resolve that separate review constraint.

## Hosted validation budget

The [License Index evidence job](https://github.com/software-commons/license-index/actions/runs/50425662837/job/155586486670)
reached the adopted workflow's 15-minute limit during validation of the
single-file 0.2.106 selection. The job was cancelled without a verdict.
This proposal gives that repository the same 360-minute job limit as its
full-history domain check. Other callers retain 15 minutes. The caller
cannot supply the budget. The validator, history checks, base selection
and read-only permissions are unchanged by this adjustment.

The workflow participates in the policy digest. The earlier comparison
above used the earlier manifest. Before adoption, verify the new digest
and obtain a successful hosted evidence check against the proposed pin.
The longer limit alone gives no evidence of a successful validation.

## Adoption and rollback

Changing a policy pin changes the qualification report even when all claim
bytes stay identical. Keep the old report intact. Create a new selection
under a distinct release name and link its `previous_report` to the exact
path and SHA-256 of the active predecessor. Check adoption and the successor
together before integration. A commit that updates only the adoption pin
cannot reproduce its active report.

At License Index input commit `c78302ee3b74ab78252c9f20da3ab0b7c9d03b3f`,
all 85 historical single-file arrays fit the proposed limit. The largest
is the 81,619,175-byte 0.2.106 array. Check this separately for each adopter.
An existing larger active array would change layout on rebuild. Preserve it
in history and use a linked successor. A single row over the limit requires
a separate resolution before migration.

1. Independently review both the file contract and uniqueness logic. Confirm
   that malformed, missing, mixed, duplicated, reordered and substituted parts
   fail. Keep the existing policy manifest and release refs discoverable.
2. Check each consumer, including historical and withdrawal readers, offline
   exports, review capture, staging and release verification. The aggregate
   evidence size can exceed protected review limits even when every part fits
   in Git. Resolve that separately through reviewed changes that preserve
   complete evidence and bounded resource use.
3. Publish a policy revision only through the authorized process. Each adopting
   index needs a reviewed update to its agent instructions, adoption manifest
   and workflow pins together. Rebuild against the same evidence, investigate
   any difference in findings and retain the comparison with both identities.
4. Before adoption, keep using the prior pin if any required check fails. After
   a multipart release exists, a single-file reader cannot verify that history.
   Preserve the complete history and use a reviewed compatible fix. Apply the
   existing withdrawal process if the release is invalid.

## Git input checks for large selections

The proposal reads the recursive tree at the exact base or source commit.
Each history check and each independent build starts a new Git batch process.
Only regular blob entries are accepted. The reader checks the returned object
ID, type, length, delimiter, Git object digest and process exit. The validator
still compares every required byte with the file in the evidence repository.
The policy continues to use SHA-256 for evidence digests.

On the License Index study tree at `d0026e9ac1176a86b11926f748d5d99de9709c24`,
one local read of the adoption, records and artifacts trees verified 214,740
paths and 433,829,030 bytes in 27.3 seconds. The names matched the original
recursive listing. A sample of 128 evenly spaced paths matched the original
`git show` bytes by ordered SHA-256 digest. This measurement covers Git input
only. It excludes record validation, selection and protected review.

Run `python -m unittest discover -s tests/sces -v` from the policy checkout
to exercise the transport and qualification fixtures. The earlier migration
measurements apply to their original pins. Before adopting the new bundle,
repeat the full migration comparison and exercise hosted validation under
the proposed pin.

## Hosted comparison for the License Index timeout

The [original validation job](https://github.com/software-commons/license-index/actions/runs/50574456315/job/156053583074)
reached its 15-minute job limit during publication verification. The separate
rehearsal on this proposal reads the public License Index tree at
`a82e4082688871893fce804d1183fbd2589c660a` and checks history against
`24c7af67661c0af2260ccbd8303cb9232a0a0644`. It runs the proposed validator
in a disposable clone and leaves both repositories' active pins in place.

To reproduce on Linux, install `tools/sces/requirements.txt` in a virtual
environment and check out the full License Index history at the first commit
above. From this policy checkout run
`python -I -B tests/rehearse_license_index.py /path/to/license-index`.
The script checks the original report digest, changes the adoption digest
in a temporary source commit and rebuilds the same selection from that commit.
It then runs publication verification again without writing a build.
The claim array must be identical byte for byte. Only the policy, source,
selection and input identities may change in the report.

The [hosted rehearsal](https://github.com/software-commons/.github/actions/runs/50577456762/job/156062929568)
at `3333f4bd73be3b5f52b3f396022ea53b03c18011` used Ubuntu 24.04 and Python
3.12. The job took 86 seconds including setup. Building took 28.75 seconds
and the separate verification took 29.00 seconds. All 2,082 claims and
4,164 verification records matched. The policy bundle digest was
`2a4572c033c4179e5e68b8bdac5c5a4639b024c2598a69b556f88d00937debcc`.
The temporary workflow is retained in that commit only.

This exercises the single-file case. It cannot qualify the larger multipart
selection, issue a protected review or satisfy the required check on the
License Index pull request. The original job timed out, so its completion
time and the speedup under identical runner conditions are unknown.

## History assumptions for reproduction

The standalone validator defaults to checking against the current checkout
when no base is supplied. That cannot establish preservation across a change
already committed there. Pass the trusted predecessor explicitly. Use a clean
checkout without Git replacement objects, grafts or inherited Git overrides.
The rehearsal supplies the frozen predecessor and now clears inherited Git
settings and disables replacements and grafts for both subprocess layers.
The recorded hosted run preceded that environment change.

The proposed reader requires regular blobs throughout the scanned source
prefixes, even for unselected artifacts. A source containing a symlink or
submodule there can fail before selection. Verify historical input trees
before migration and preserve their original identities.

## Prior publication identity

The earlier rehearsal read the prior publication by path without checking
the Git entry mode. A synthetic base with valid selection bytes stored as
a symbolic link passed that check. The revised proposal requires a regular
blob at the publication path when present and verifies its object identity
through the same reader as the retained history. A successor can still
change the selection. The comparison uses the frozen predecessor even when
the worktree contains a different publication.

The bundle for this change is
`c51501970c8543aa098c9200f9754abbdea91b26bb5eb9da236481c717b24ada`.
The prior hosted result above applies only to its original bundle.
On a local Linux replay of the pinned history, all 2,082 claims and
4,164 verification records remained unchanged. Building took 41.59 seconds
and separate verification took 41.30 seconds. All 39 policy tests passed.
These results do not establish multipart or protected production acceptance.

## Supplemental migration checks

Run `python -m unittest discover -s tests/sces -p test_multipart_migration.py`
from this proposal checkout. These supplemental CI tests use synthetic
records and a reduced size limit. They exercise two linked multipart
publications and the transition from a single file to a linked multipart
successor. The latter keeps the historical file even when the new limit
would split it. Rebuilding that release in place must fail.

Changing a dependency without changing its claim reference must fail
at the artifact digest check. Replacing the digest too must fail when
the active publication is rebuilt or the committed history is checked.
Other cases exercise equal-length parts, malformed rows, numbering,
source and history modes, a changed second read, Git process failures
and the uniqueness fields. These supplemental tests are bound to the
proposal commit. They do not change the validator or the bundle digest.

## Hosted multipart reproduction

The [Ubuntu 24.04 rehearsal](https://github.com/software-commons/.github/actions/runs/50692085741/job/156421443616)
at proposal commit `f14e86e422e6d9491ee2c07592045ed5835277ec` used Python
3.12 and public License Index input `d0026e9ac1176a86b11926f748d5d99de9709c24`.
The validator built the linked successor in 140.64 seconds. A separate
process verified it against the explicit predecessor in 145.18 seconds.
Both numbered files matched their expected SHA-256 digests. All 37,860
selected references and 75,744 verification summaries matched the frozen
expectations. The report covered 39,336 registered claims and 41,075
dependencies.

To reproduce, check out the public input with complete history, install
the policy requirements and run
`python -I -B tests/rehearse_multipart.py /path/to/license-index`
from this proposal checkout. The script derives the selection from
committed input paths and the 0.2.106 report, checks its digest, changes
the adoption digest in a temporary repository and discards the build.
It leaves the input checkout untouched. Time-based evidence checks still
apply. The one-off workflow is retained in the linked revision only.

This exercises the proposed validator on a hosted runner. It does not
exercise the consumer's required reusable workflow on a protected merge
group, approve a policy change or publish the trial selection.

## Reader migration and verification limits

Compared with PR #5, the source scan also rejects unused symlinks and
gitlinks. The predecessor publication must likewise be a regular blob.
For a `tree-blob` error, inspect `git ls-tree -r <commit> -- sces` at the
reported commit for modes other than 100644 and 100755. The reader
requires 40-character Git object IDs throughout.

When an event has no predecessor or an all-zero predecessor, the workflow
omits `--base`. Checking against HEAD can detect local edits but misses a
deletion already committed there. Supply an independently trusted predecessor
for migration and protected history checks. Keep the checkout immutable
during validation. Repeated builds on one Registry reread Git blobs but
share cached worktree bytes and parsed records. Verify in a fresh process
against the same explicit predecessor before claiming reproduction.
