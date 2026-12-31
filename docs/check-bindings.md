# Check an output's dependencies offline

Use [the planner](../tools/qualification/bindings.py) before independent review.
It reads the [dependency register](DEPENDENCY_ARCHITECTURE.md) in this checkout.
It checks one named combined output at a time. Independent domain work needs no plan.
This optional tool adds no standard, publication path or source authority.

## Read the gate

In the [register](DEPENDENCY_ARCHITECTURE.md#register), use **Claim requiring the input**
to decide when a C gate applies. **Origin** tells you where the relationship
came from. For an Integration Index endpoint link, Capability and Software
are required. If the link also specifies a deployment target, activate
Platform. For a link that leaves the deployment target unspecified, record
that condition as false and leave deployment compatibility unknown. Check
the other conditions separately.

The [31 December baseline](https://github.com/software-commons/.github/blob/fbb29b56fef12096d7030ff0f613f30acd3fed81/docs/DEPENDENCY_ARCHITECTURE.md)
calls the trigger the last column. Read that as the fifth column, which
the planner reports as `reason`. The corrected introduction changes the
register fingerprint. Retain the old register and decisions together for
replay. Review the corrected register and the scope of each decision
before making a new plan. Copying a new digest into an old decision
does not renew it.

## Prepare two inputs

Choose the consumer repository slug and the exact output name from the register.
Compute the register identity with `fingerprint_of(REGISTER.read_bytes())` in the
planner module. It hashes the whole file after mapping CRLF to LF. An edit requires
a fresh review. The example below shows the shape for the Software Index.

```json
{
  "register": "REPLACE_WITH_REGISTER_SHA256",
  "consumer": "software-index",
  "output": "product support declaration",
  "conditions": {"language-index":false,"license-index":false,"software-design-index":false},
  "inputs": {}
}
```

State every C condition explicitly. Independent reviewers must check these choices
against the actual question. Never omit a required feature to silence its condition.
Supply each active owner as an input key. A missing owner produces a blocked report.
An unexpected one is an error. Capability is required for this example.

Each owner value is one exact binding. Supply nonempty strings for dataset,
edition, record and revision. Use a three-part edition, optionally with a prerelease
suffix. Pin document and digest to the SHA-256 of the canonical knowledge document
and canonical target record respectively. Pin rights, evidence and applicability
to the SHA-256 of the exact reviewed artifacts for this use. Use lowercase hexadecimal.
For multiple targets per owner repeat the check for each combination and retain
the complete inventory. This command cannot detect an omitted target.

Prepare a separate host inventory from current authenticated decisions. Repeat
register, consumer and output. Replace conditions and inputs with reviews keyed by
owner. Each review contains pin (the reviewed binding), from and until (a nonempty
half-open UTC interval), and withdrawn (UTC withdrawal instant or null). Derive
the earliest controlling end from evidence, trust and rights. Use whole-second
UTC values such as `2026-12-30T10:00:00Z`. Recheck actual bytes, current authority,
permitted use, freshness and the exact operation outside the planner. A user-supplied
inventory cannot serve as its own authority.

## Inspect the result

```sh
python -I -B tools/qualification/bindings.py request.json decisions.json
python -B -m unittest discover -s tests/qualification -v
```

Exit 0 means the declared active inputs matched the supplied decisions, 1 means
blocked, and 2 indicates invalid input. Use `--at` for historical replay only.
A failure on one edge leaves other checks visible. Preserve the request, both
inventory and register identities, timestamp, results and separately verified
release receipts. The planner always returns false for qualified and published.
The tests exercise synthetic records only.
