# Adopting the interpretation contract

Use the [governance decision](decisions/ACTIONABLE_KNOWLEDGE.md), [index standard](standards/SCIRS_2_0.md), [evidence supplement](standards/ACTION_EVIDENCE_1.md) and [contract](standards/INTERPRETATION_1.md) together. Keep the [active SCES adoption](standards/SCES_ADOPTION.md), required checks and domain gates intact.

## Prepare a clean verifier

Clone this repository and [Commons Engine](https://github.com/software-commons/commons-engine) separately. Check out the approved policy commit and the full interpreter commit named in [the shared workflow](../.github/workflows/knowledge.yml). Run from this checkout with a clean Python 3.12 virtual environment. Supply a local wheel directory with the pinned packages for disconnected use.

```sh
python -m pip install -r tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-build-isolation --no-deps ../commons-engine
python -I -B tools/sces/validate.py --policy-only
python -B -m unittest discover -s tests/sces
python -B -m unittest discover -s tests/qualification
python -B -m unittest discover -s tests/knowledge
python -I -B tools/qualification/knowledge.py knowledge/v1/example knowledge/v1/example/cases.json --fixture
```

The last command runs a [synthetic measurement example](../knowledge/v1/example/knowledge.json) with known positive, negative, equality and disputed results. The schema checks the common envelope. The interpreter checks typed expressions and references. The fixtures check behavior independently of member order. Fixture mode cannot issue or verify publication approval.

## Adopt in a protected change

The current reader is [Commons Engine 1.1.1](https://github.com/software-commons/commons-engine/commit/a86b40ced8a6c064b47033a14bcfcbd16f16a35f).
It bounds each directory read by the observed size, checks attachments and returns their verified bytes to separately installed adapters.
The [1.1.0 reader](https://github.com/software-commons/commons-engine/commit/464d45c9d133c24a843a7835c6234ecba09fc1a8)
and [1.0.0 reader](https://github.com/software-commons/commons-engine/commit/c192be9e24dc3e1982a34101cb3d2f90238eda1f)
remain available for historical decisions. Reissue a decision before changing readers.

1. Verify the protected standard commit and interpreter SHA. Record the selected revisions, successor rationale, reader inventory, replay plan and lineage in the index. Append the [agent supplement](../templates/KNOWLEDGE_AGENTS.md) and complete an [operation review](../templates/OPERATION_REVIEW.md) for each operation. Follow the existing research and independent-review protocols.
2. Define domain schemas and a deterministic exporter. Produce `knowledge/knowledge.json` and `knowledge/cases.json` for a committed projection, or build the package twice from frozen inputs in CI. Verify all attachments, material mappings and decisions. The release evidence ledger uses locators of the form `sces:claim/ID` and the decimal revision string for supported claims. Preserve other states and record non-factual rules as policy. Bind literal conditions, exceptions and explanations to actual evidence.
3. Use the [caller template](../templates/knowledge-ci.yml) for checked-in products. Pin the same full commit in the workflow and the standard argument. For generated products invoke the same validator on both reproducible builds inside the existing protected job, using the exact policy and engine checkouts. Run the original pinned SCES validator independently on the same SHA. A verified report digest cannot replace this check.
4. Freeze the candidate and use the active selection. An index with no active publication cannot qualify. Retain the original evidence and report for a withdrawn release. Require both protected checks, immutable base and final queue evidence where applicable, authenticated review and an explicit decision for the exact output. The validator always returns `published: false`. No workflow here releases an index.

```sh
python -I -B tools/qualification/knowledge.py PATH_TO_PACKAGE PATH_TO_CASES --index PATH_TO_INDEX --report-sha256 EXPECTED_DIGEST
```

If the package includes a copy of the selection report, reserve `selection/qualification.json` for its exact bytes. The validator checks its manifest digest against the active report. A digest mismatch fails even when the selected claim names agree.

Each case supplies the exact operation, unique input object, category, expected pre-approval status, and either an expected value or its canonical SHA-256. Include positive, negative, boundary and conflict cases per operation. The independent reviewer must verify the oracle and case category. The executable confirms the recorded outputs, evidence links and repeatability. It cannot decide whether a source substantiates the mapping or whether the fixtures are representative.

For release, bind the independently reviewed [receipt](../knowledge/v1/receipt.schema.json), its raw digest, exact SCES decision, application coverage and any stricter domain constraints to the authorized release list. Record the actual byte hashes and approval in protected custody. Update trust after a withdrawal. Never upgrade an old report or authorize a projection from the presence of a checksum.
