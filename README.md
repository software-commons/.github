# Software Commons standards and tools

This repository is the canonical home for Software Commons standards, shared qualification tools, reusable workflows and repository templates. Indexes adopt explicit revisions through [reviewed adoption changes](docs/adoption-automation.md).

## Downloads and examples

Browse the [project directory](https://software-commons.github.io/directory/) for project guides, release histories and version tags. The [domain catalogue](docs/DOMAIN_CATALOG.md) preserves the stages recorded at review. Each project decides which editions it publishes.

| I want to | Where to start |
| --- | --- |
| Check the workflows for one index | Use the [31 December 2026 governance release](https://github.com/software-commons/.github/releases/tag/governance-2026.12.31) and [Task Index example](https://github.com/software-commons/.github/blob/fbb29b56fef12096d7030ff0f613f30acd3fed81/docs/workflow-inventory/README.md#reproduce-one-example) with Git and Python 3.11 or later. The replay checks recorded workflow files and pins. Each index retains its own adoption and release decisions. |
| Run a rule offline | Download [Commons Engine 1.2.2](https://github.com/software-commons/commons-engine/releases/tag/v1.2.2). [Verify and install the wheel](https://github.com/software-commons/commons-engine/blob/a46d472716d81fcac2eb318aaf10384d8b60cb9f/README.md#install-from-a-wheel) with Python 3.11 or later. The two included examples use synthetic data. |
| Understand an unresolved result | In the [Engine 1.2.0 station walkthrough](https://software-commons.github.io/try/), change the minimum altitude and compare a station below the threshold with one missing its altitude. |
| Check whether a conversion loses information | Compare `00123` with `123` in the [Format Index rehearsal with adapter candidate 1.1.3](https://github.com/software-commons/format-index/blob/c6558cb476336269965094e3a5085064b5c4d40b/README.md#try-the-offline-client). Use [Engine 1.1.1](https://github.com/software-commons/format-index/blob/c6558cb476336269965094e3a5085064b5c4d40b/client/README.md) in a fresh environment. |
| Compare costs and preferences | In the [Software Atlas development example](https://github.com/software-commons/software-atlas/blob/50f60f9ca83eaebc9f9d3e2b3123e2cb8029059a/README.md#why-a-different-option-can-lead), see why a more expensive option can lead when familiarity matters. The simulation uses Engine 1.2.0. |

For the earlier [Format adapter 1.1.2 rehearsal](https://github.com/software-commons/format-index/blob/9aedea57f5db204525d48827043c316f2c6c55d3/README.md#try-the-offline-client), keep its [original reader instructions](https://github.com/software-commons/format-index/blob/9aedea57f5db204525d48827043c316f2c6c55d3/client/README.md).

A reader release does not approve an index. Before using a result, check the project's release decision, exact reader version and evidence limits. Before redistributing files, check the project's licenses and notices at the revision you use.

## Policies

- [Knowledge architecture](docs/KNOWLEDGE_ARCHITECTURE.md) and [organization profile](profile/README.md)
- [Mission and scope](docs/MISSION.md)
- [Governance and authority](docs/GOVERNANCE.md)
- [Index repository and interoperability policy](docs/INDEX_POLICY.md)
- [Knowledge quality principles](docs/KNOWLEDGE_PRINCIPLES.md)
- [Index Repository Standard 2.0](docs/standards/SCIRS_2_0.md) and [historical 1.0](docs/standards/INDEX_REPOSITORY_STANDARD.md)
- [Common interpretation contract](docs/standards/INTERPRETATION_1.md), [evidence supplement](docs/standards/ACTION_EVIDENCE_1.md) and [adoption with qualification examples](docs/adopt-knowledge.md)
- [Software Commons Evidence Standard (SCES-1.0)](docs/standards/EVIDENCE_STANDARD.md)
- [Codex Research Protocol](docs/protocols/CODEX_RESEARCH_PROTOCOL.md) and [index adoption](docs/standards/SCES_ADOPTION.md)
- [SCES-1.0 qualification record](docs/standards/SCES_1_0_QUALIFICATION.md)

## Consumer checks

[Inspect an index's adoption](docs/inspect-index-adoption.md) against its own evidence policy. The [sces-v1.0](https://github.com/software-commons/.github/blob/ab26f278422772f2d9e5d4dd016407d14372a710/evidence/v1/policy.json) and [sces-v1.0.1](https://github.com/software-commons/.github/blob/71bd4a3e651253ede1e4506e4db6781043ff4837/evidence/v1/policy.json) manifests identify the files and digests for each revision.

[Check a combined output offline](docs/check-bindings.md) against explicit upstream decisions and the dependency register.

## Participation

See the [contribution guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), and [support guide](SUPPORT.md). GitHub uses this public `.github` repository to provide default community files and templates. Individual repositories may supply their own files where the evidence, methods, or technical scope require different guidance.

## License

The original documentation and templates in `software-commons/.github` are licensed under [Apache License 2.0](LICENSE) (SPDX identifier `Apache-2.0`). This license supports reuse and adaptation of the shared materials. Each future index must state its own licensing terms and address the rights associated with its sources and published data.

Our documentation and templates are an exception to the [organization licensing convention](docs/LICENSING.md). Apache-2.0 also covers our original code, tests, workflows, schemas and synthetic test fixtures. See the [project notice](NOTICE) for credit and scope. Use the [repository template](templates/REPOSITORY_LICENSING.md) to document terms in another project.
