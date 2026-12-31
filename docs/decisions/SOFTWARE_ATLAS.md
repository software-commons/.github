# Software Atlas as a downstream application

## Decision

Maintain [Software Atlas](https://github.com/software-commons/software-atlas) as a supporting application for comparing alternatives and evaluating proposed improvements. The [division of responsibilities](../GOVERNANCE.md#decision-authority) applies to both modes. The [mission](../MISSION.md#scope-boundaries) stays unchanged. Software Commons does not choose products for users or endorse a ranking.

## Why this role fits

The [original proposal](https://github.com/software-commons/software-atlas/blob/d092fc25636849cd92de3e531c5a8cd328ad9292/README.md) raised a governance question. The [development client](https://github.com/software-commons/software-atlas/blob/309baea6975be26bfb6b68e8d6eb3a56294cda0f/GUIDE.md) illustrates the boundary. Two users can choose different preference weights and reach different conclusions from the same evidence. A hypothetical improvement can change a forecast without changing anything observed about today's software.

Atlas maintains scenario formats, application calculations, explanations and exports. Users set objectives, constraints, assumptions and preferences and decide how to act. Keep private scenarios and reports local. A score, recommendation or hypothetical gain belongs to its scenario. Never feed it back as canonical evidence.

Indexes retain their records, domain rules and publication decisions. Commons Engine implements general interpretation. No index needs Atlas to function. Changes to shared semantics or domain claims go to their respective owners through the existing review process.

## What this leaves open

Follow the [dependency map](../DEPENDENCY_ARCHITECTURE.md) for the full baseline and activate other inputs when a question requires them. Apply constraints before preferences. Show the assumptions, versions, uncertainty, ties and unresolved alternatives that matter to the result. Withhold a recommendation when necessary evidence is missing.

The [correction exercise](https://github.com/software-commons/software-atlas/blob/309baea6975be26bfb6b68e8d6eb3a56294cda0f/examples/correction/README.md) shows why a positive answer to one question cannot establish that a product fits a workflow. Production mappings and applicable input releases still need independent qualification. This decision grants no rights to source material, approves no edition and changes no signing or release requirement.

[Discussion of the application boundary](https://github.com/software-commons/.github/issues/23)
