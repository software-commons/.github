# Common interpretation contract 1.0

The [machine schema](../../knowledge/v1/schema.json) and this interpretation profile define a small common interface. Domain fields, identifiers and relationship vocabulary belong to the index. An index may ship governed schemas and rich records in their original form beside its common projection. A projection must disclose any information it cannot express.

## Document and version negotiation

Select an exact `dataset` and `edition`. Open a UTF-8 JSON file, a directory containing `knowledge.json` or a ZIP with that root member. Use unique object keys, scalar Unicode, portable integers within ±9,007,199,254,740,991, no floats, and case-sensitive identity. To compute a document or record digest, encode with Python JSON equivalents of sorted keys, compact separators, literal non-ASCII and a single final LF. Hash the resulting bytes with SHA-256. Attachment hashes cover original bytes. Every ZIP member other than the document must appear in `attachments`. Use portable paths without links, traversal, collisions, encryption or executable content. Use up to 128 MiB of JSON and 1 GiB of attachments. Never execute a data file.

Set `contract` to `software-commons/1.0`. Pin `source` to a Git commit or content digest. Give the dataset, schema and rules independent major.minor.patch editions with an optional prerelease suffix. Declare scope, limitations, operation exclusions and reasons. The set of required capabilities is exactly the set of operation kinds. A reader must support every required kind and this contract before evaluating anything. Reject unknown kinds, operators and input fields. Readers may discover additional named rules without implementing new kinds.

Each record has an immutable id, label, aliases, typed facts, links and evidence. Supply every declared field. Values are strings, booleans, integers, lists of strings or explicit null for unresolved knowledge. A record, field, link, operation, criterion and composition part each carry nonempty evidence keys. Each key resolves to a precise revision, locator and evidence state. References to another release additionally require its owning dataset, edition and canonical document digest. An unavailable external target stays unresolved. Never replace a missing reference with a current edition.

## Operation profiles

Names are local. Each operation declares its kind, explanation, evidence and profile parameters. The union of the intrinsic and declared input fields is exact. The interpreter exposes these types and result profile through discovery. Results retain their bound inputs by digest, operation digest, rule, schema, source, engine and dataset versions, receipt when present, evidence, scope limitations through the document identity, and unresolved fields.

| Kind | Intrinsic inputs | Additional declaration and output |
| --- | --- | --- |
| get | id string | Exact id first, then unique case-folded label or alias. Return the record with original observations. |
| search | query string | Literal case-folded substring across labels, aliases and ids. Return ids ordered by folded label then id. |
| compare | left and right strings | Ordered fields. Each entry reports both values and true, false or unknown equality. |
| traverse | id string | Relation name. Return directly linked targets, resolution status and evidence. |
| dependencies | id string | Local relation name. Visit prerequisites in sorted depth-first order, dependencies first, omit the root and reject cycles. |
| rule | id string | Typed inputs and expression with declared output type. Use for classification, inference, applicability, validation, compatibility or transformation. |
| filter | none | Typed inputs and boolean expression. Return matched, excluded and unresolved identities separately in identifier order. |
| rank | none | Typed inputs and ordered boolean criteria with positive integer weights and required flags. Reject a failed requirement. Keep incomplete alternatives apart. Sum weights of satisfied criteria. Sort descending then by id. Preserve tied leaders. |
| compose | id string | Typed inputs, separator and named parts with boolean conditions, text expressions, prerequisites and exclusions. Return selected parts in dependency order and reasons for gaps. Withhold text on missing required parts, conflicts, unknown decisions or empty selection. |

Expressions contain exactly one operator. Leaves are `{"field":"name"}`, `{"input":"name"}` or `{"const":value}`. Other operators take a nonempty array of at most 256 expressions, nested at most 32 levels. Use `eq` for equally typed values, `lt` and `lte` for integer order, `contains` for literal substrings or string list membership. Use `all`, `any` and unary `not` for three-valued logic. A known false conjunct or true disjunct is decisive. Unknown propagates otherwise. A ternary `if` requires a boolean and two equal-typed alternatives. Only the chosen alternative is read. A missing condition yields unknown. Use `upper`, `lower`, `concat` and `join` (separator then string list) for text. No scripting, untrusted import, network, clock or randomness is part of the expression language.

## Evidence and replay

A source can describe a conflict without resolving it. Hold unknown, disputed, withdrawn, refuted, insufficient or inapplicable facts out of affirmative decisions. Preserve material gaps even when a boolean outcome is decisive. An absent approval or any policy or provisional basis prevents qualified status. An output can be a correctly reproduced observation while its release remains unapproved.

For current certification the host MUST pin the raw SHA-256 of a [reviewed receipt](../../knowledge/v1/receipt.schema.json) from an independent, authenticated and current release list. Check its document and evidence inventory digests, dataset, edition, interpreter, exact report, policy and independent review digests. Use a half-open UTC validity interval. The distributor must retire withdrawn decisions and consumers must refresh authorization before claiming current status. A supplied historical evaluation time produces historical status only. Record request bytes and all external inputs alongside the result for replay. A locally supplied digest or self-signed manifest does not prove source inspection.

Extensions use reviewed, separately installed code with a versioned interface. A domain may impose stronger constraints, preserve additional states and block effects such as file publication. It must not reinterpret this profile silently. Unsupported operations produce explicit errors and no decision.
