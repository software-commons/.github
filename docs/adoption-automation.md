# Propagating a shared qualification revision

Software Commons maintains the SCES policy bundle, validator, reusable workflow, shared tooling and bootstrap templates in [the organization repository](https://github.com/software-commons/.github). Each consumer keeps its exact version pins, domain declarations, qualified history and protected checks. [The adoption standard](standards/SCES_ADOPTION.md) governs every transition.

## Bootstrap an index

Use the [offline adoption inventory](inspect-index-adoption.md) to compare the current main commit and an optional proposal against a pinned policy. Inspect source files, effective rules and observed push checks separately.

Use the [adoption instructions](standards/SCES_ADOPTION.md), [agent template](../templates/SCES_AGENTS.md), [predicate declarations](../templates/sces-adoption.json), [research brief](../templates/SCES_RESEARCH_TASK.md) and [workflow caller](../templates/sces-ci.yml) from a single authorized revision. Maintain the shared validator and workflow implementation here. Declare local predicates, scope and targeted review in the index manifest. Run planning tools from a clean checkout of the independently reviewed tooling commit. Record that pin separately from the policy release.

| Domain | Local scope and method checks |
| --- | --- |
| Measurement | Units, calibration, uncertainty and conversion |
| Computing Concept | Definition, edition and disputed equivalence |
| Human Factors | Population, protocol, bias and limits on generalization |
| Interaction Pattern | Modality, context and accessibility |
| Task | Preconditions, sequence and outcome criteria |
| Observation | Sampling, timestamps, instrument and missing data |

## Schedule evidence changes

Run `python -I -B tools/qualification/impact.py <folder>` on controlled successor drafts. Supply `sources.jsonl`, `claims.jsonl` and `dependencies.jsonl`. Each line wraps a proposed SCES record in a `draft` field. Include one successor per affected identity and its dependency edges. Keep restricted data local.

The planner groups work by prerequisite order and reports input hashes. It inspects explicit dependencies and structured references in embedded JSON values. A stale reference blocks the claim and downstream consumers. Cycles or blocked claims produce a nonzero exit. Inspect external inputs and embedded-only links in the domain before review. The planner cannot detect omitted consumers outside the supplied set, prose conditions or missing scientific support. Check the full registry for other consumers, reassess changed inputs and retain earlier reports with their original validators. Require fresh research and independent review for new claim revisions. A batch order confers no qualification.

## Prepare a proposal

1. Identify a published, authorized revision and its protected release tag. Verify the prior revision in the same way. Record the protected compatibility or baseline decision under `docs/decisions/` with the consumer repository name and both bundle digests. Resolve any publication and compatibility prerequisites before authorizing a draft. The script checks identities and bytes. The independent governance reviewer determines whether the decision actually permits the proposed migration.
2. Use [the historical License Index fixture](../tests/qualification/license-transition.json) as a plan example. Provide the exact repository name and numeric ID, current main commit, both full policy commit IDs, tags, manifest bundle hashes and decision path and file SHA-256. Omit `outputs` on the first local preview. A full clone of this repository with both tags and the decision on HEAD is required.
3. Run the preview below from this checkout with a local consumer repository containing the exact base. Review the proposed hashes against an independent reconstruction and include the complete map as `outputs`. Repeat the preview to verify it. The historical example below never opens a PR.

```sh
python -I -B tools/qualification/adopt.py --preview tests/qualification/license-transition.json --consumer ../license-index
```

4. Submit a new `adoptions/<unique-name>.json` file through a protected organization PR for each authorized consumer. Use simple lower-case names with digits and hyphens. The independent reviewer verifies the proposed files, migration scope, publication authority, decision conditions, untouched historical inputs and current consumer consent. Plan addition on protected main authorizes a draft only. Edits and deletions do not dispatch work.

## Run once per authorized revision

The [workflow](../.github/workflows/qualification-adopt.yml) tests the tooling on PRs, merge groups and main. Only a main push adding plans can enter the `qualification-adoption` environment. Restrict that environment to protected main. Set its `ADOPTION_TOKEN` to a narrowly scoped credential for the authorized repositories with the ability to read the public policy repository and create consumer commits, workflow updates, draft branches and pull requests. Grant no bypass, merge delegation, issuer or publication authority. Keep the protected review App separate. No credential or active plan is supplied by this change.

The runner reads consumer Git objects from a shallow bare clone without checking out or executing consumer files. It verifies both tagged manifests and each bundle member, checks the old caller against its tagged template, and renders the successor caller from the new one. The plan must bind every output byte. The scanner covers `AGENTS.md`, `sces/adoption.json`, `.github/workflows/` and `tools/`. It supports the standard three pins plus recognized domain checkout refs and qualification constants. Additional occurrences in unsupported tools or workflows stop the draft. Reviewers must identify other domain bindings, aliases or migrations outside this scan. Never bulk-replace references in historical records.

A successful run creates a deterministic branch and draft against the pinned consumer base. The runner never updates an existing ref. A retry checks its parent and complete tree, reuses the existing PR when present and stops on a conflicting branch. Inspect any previously closed draft before proposing another transition. A moved organization main or consumer base requires reassessment. Rerun a failed workflow only while its exact bindings remain current. If the batch was interrupted, check the completed drafts first.

Use the recognized domain checkout layout with a six-space step indent, a commit-pinned `actions/checkout`, an optional single-line condition and a `with` block. Name `software-commons/.github`, `path: policy` and the current commit in consecutive lines. Give historical checkouts distinct paths and keep their pins fixed. In `tools/qualification.py` the updater changes the top-level `POLICY_COMMIT`, `POLICY_DIGEST` and, when declared, `POLICY_REVISION_TAG`. Review the actual workflow and loader semantics independently, including older inline tag comparisons. The scanner recognizes specific layouts and cannot establish runtime behavior.

The updater preserves `PROPOSED_PARTS_POLICY` even when its digest matches the outgoing policy. Extending multipart support requires a separate compatibility assessment. In License Index the same comparison also controls canonical encoding checks and a 96 MiB single-file limit. A draft with unequal pins rejects multipart inputs and can skip those two local checks for single files. Before integration, require the domain migration to preserve all three checks and test malformed, oversized and historical inputs against the applicable reader.

## Finish in the consumer

For each draft independently compare both policies on the same immutable evidence and trusted predecessor. Require current research and independent review where inputs changed. Verify reader compatibility, the complete release chain, data coverage, historical replay and the new selection. Preserve all prior release bytes. Include any domain changes and a linked successor report before requesting protected integration. Require independent technical review, native CI, applicable queue checks and exact landed-tree verification. A generated PR does not qualify a release, sign an owner grant or publish anything.

The historical License Index preview at `654fbf12327d39c0380b8696a60a60b5d41539a5` generated five pin changes. The full License Index migration also needs reader, domain workflow, evidence and qualification changes under its [specific decision](decisions/LICENSE_INDEX_SCES_COMPATIBILITY.md). Its fixture stays outside the live plan directory.
