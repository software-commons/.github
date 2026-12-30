# Software Commons knowledge architecture

Start with the decision a person needs to make. For example, can an operator retry an interrupted import without losing a record? The command contract describes the retry, the logical model identifies what must survive, and a test can show what happened in one configuration. These answers have different owners and may change independently.

The [mission](MISSION.md) covers the synthesis and normalization of existing software engineering knowledge. Publishers remain authoritative for their own texts and implementations. Applications decide what to recommend or do. [Governance](GOVERNANCE.md), [knowledge principles](KNOWLEDGE_PRINCIPLES.md) and [index policy](INDEX_POLICY.md) retain authority. This map records [proposal 17](https://github.com/software-commons/.github/issues/17) without changing adoption pins, publication gates or reuse rights.

## From need to evidence

Arrows show how to read a question from left to right. They indicate inquiry, not import order.

```mermaid
flowchart LR
  H[Human] --> P[Purpose and activity]
  P --> I[Interaction]
  I --> D[Information]
  D --> C[Computation]
  C --> S[Software]
  S --> E[Execution environment]
  P --> Q[Claims across all seven domains]
  E --> Q
  Q --> M[Measurement and evidence]
  Q --> X[Constraints and consequences]
```

- **Human** covers access to signals, interpretation and movement in bounded tasks. The three research programs leave much of human science outside their scope.
- **Purpose and activity** explains the outcome, actors, method, sequence and amount of work.
- **Interaction** describes how people act, learn or call software and what feedback they receive.
- **Information** identifies meaning, representations, exchanges and governing documents.
- **Computation** explains formal procedures, concepts and language rules.
- **Software** describes required abilities, structural choices, actual offerings and connections. Software Design lives here because its identity follows responsibility and state boundaries even when an algorithm is replaced.
- **Execution environment** distinguishes the target, execution contract and underlying machinery.
- **Measurement and evidence** supplies shared methods and scoped results. Each domain retains evidence for its claims.
- **Constraints and consequences** identifies applicable terms and possible failure modes. Both final domains cut across the others.

## Reading guide

1. Find a repository and its review status in the [catalogue](DOMAIN_CATALOG.md).
2. Split mixed claims using the [ownership register](OWNERSHIP_BOUNDARIES.md).
3. Check the [dependency register](DEPENDENCY_ARCHITECTURE.md) before combining editions.
4. Challenge a missing question against the [coverage review](COVERAGE_MATRIX.md).
5. Use [domain admission](DOMAIN_ADMISSION.md) to propose a change.

Maintain the conceptual map here. Link to this page from project documentation and keep installation, immutable references, local limitations and operational handoffs with the project.
