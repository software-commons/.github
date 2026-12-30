# Software Commons licensing convention

Use these defaults for original work that contributors own and are authorized to license. Each repository states which material it covers. For a particular copy, check the terms and notices at its revision.

| Original material | Default license | Suggested location |
| --- | --- | --- |
| Software, scripts and tests | [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) (`Apache-2.0`) | `LICENSE` |
| Data, including original index records, and documentation | [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (`CC-BY-4.0`) | `DATA-LICENSE` |

The two licenses cover different material. Identify the parts of mixed files and generated outputs separately. For example, an Apache-licensed exporter can produce CC BY records containing references to a publisher's separately licensed text. Keep the publisher's terms with any permitted excerpts, including those copied into a test.

## Credit and exceptions

Use **Software Commons [project name] contributors** as the project credit. Keep individual credits, copyright statements, source attributions and existing notices. For data and documentation, give the work's title, edition or revision, source link, license link and a description of changes. Preserve earlier modification notices.

Record exceptions by path, component or record and revision. Give the applicable terms, attribution and source. Preserve earlier grants and historical releases. Leave material with unresolved permission outside the grant and distribution. Where a source cannot be redistributed, cite or link to it and explain the limit. Review source access, use as evidence and permission to redistribute separately.

**Organization repository exception.** The original documentation and templates in `software-commons/.github`, including this guide and its [template](../templates/REPOSITORY_LICENSING.md), retain [Apache-2.0](../LICENSE). The same license covers this repository's original software, tests, workflows, schemas and synthetic test fixtures. See [NOTICE](../NOTICE). Preserve these terms when reusing shared materials. The convention grants no rights in third-party content, names or emblems.

## Adopt the convention in a project

1. Identify the original work, its owners and any permissions needed for the proposed terms. Check existing license files, notices, copied components and upstream source records. Describe the scope of any exception and why it applies.
2. Use the [repository template](../templates/REPOSITORY_LICENSING.md) to draft the local README section. Include the applicable license texts and project credit. Keep the root `LICENSE` in indexes and document distinct data and evidence terms as required by the [index policy](INDEX_POLICY.md) and the [repository standard](standards/SCIRS_2_0.md) with its [inherited layout](standards/INDEX_REPOSITORY_STANDARD.md#repository-layout).
3. Follow [governance](GOVERNANCE.md) to record adoption in the receiving repository. Identify the affected revision and any exceptions in the pull request. Check the terms and notices in each distributed artifact, including any bundled documentation and data. Keep existing policy pins, qualification checks and release decisions separate from license adoption.
