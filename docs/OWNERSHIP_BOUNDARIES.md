# Ownership boundaries

Identify the smallest assertion that could change on its own. The subject owner defines its identity and meaning. The owner of a relation records its direction, conditions, evidence and target revisions. In a composed claim the consumer in the [register](DEPENDENCY_ARCHITECTURE.md) owns the binding. An inverse lookup points back to it. Contradictory observations retain their populations and dates. Escalate ambiguous identity to the subject maintainers before minting a second record.

## Routing questions

These examples test the proposed boundaries. They do not assert that answers are published.

| Owner | Illustrative question | Identity and relations | Revisit on |
| --- | --- | --- | --- |
| Perception | Can a tone be detected against noise? | signal, channel, threshold protocol | changed calibration |
| Cognition and Affect | What did a prompt mean to participants? | construct, instrument, response | reworded instrument |
| Motor Control | Which movement ends a reach? | effector, target, onset | changed endpoint |
| Context | Which cohort is covered? | classification code, population | classification split |
| Task | What counts as reconciled? | objective, object, completion | changed acceptance |
| Workflow | Who handles a rejected invoice? | branch, actor, handoff | new exception route |
| Workload | What peak must be handled? | profile, burst, duration | new arrival mix |
| Engineering Practice | How is a patch reviewed? | review procedure and artifacts | new required review step |
| Interaction Pattern | How does a user cancel? | action, state, feedback | new modality |
| Software Interface | Which flag permits overwrites? | entry point, signature, effect | changed default |
| Instructional Method | When are hints removed? | practice schedule and prompts | new feedback interval |
| Format | Can this encoding retain offsets? | profile, field, loss | new representation |
| Protocol | Which reply completes exchange? | message, transition | revised negotiation |
| Specification | Which edition was withdrawn? | publication, edition, action | corrigendum |
| Data Model | Is a key unique per tenant? | entity, key, relation | cardinality change |
| Computing Concept | What does lexical scope mean? | term, definition, distinction | semantic split |
| Language | Which edition permits this expression? | dialect, feature, rule | grammar revision |
| Algorithm | What is the worst-case lookup cost? | variant, invariant, cost model | proof correction |
| Capability | Does import require export? | precondition, effect | weaker postcondition |
| Software | Which plan offers export? | release, plan, feature | plan withdrawal |
| Integration | Does this pair preserve keys? | source, target, condition | connector change |
| Software Design | Who coordinates updates? | pattern, role, dependency | new state boundary |
| Platform | Which target is specified? | target, ABI, ISA | ABI break |
| Runtime | Which mode executes the dialect? | engine mode, target, edition | mode change |
| Computer Architecture | What causes cache contention? | cache, set, mapping | revised organization |
| Measurement | Which denominator applies? | unit, method, estimator | instrument revision |
| Observation | How many retries were observed? | subject, sample, value | corrected sample |
| License | Which exception modifies this grant? | text, exception, scope | new grant edition |
| Failure | What loss can a retry cause? | mode, cause, consequence | new recovery condition |

## Splitting claims

- A visible warning, the meaning a participant assigns it and a reach to dismiss it involve Perception, Cognition and Affect, and Motor Control respectively. Interaction Pattern owns dismissal and keyboard alternatives. A visual recommendation belongs to the designer. An accessibility requirement keeps its issuing document and applicability.
- Task owns the business object and outcome. Context scopes the actor. Engineering Practice defines reusable review steps. Workflow assigns the actual handoff and alternatives, including capability requirements. Workload binds counts and bursts. A local budget or staffing decision stays with the operator.
- Data Model owns uniqueness across encodings. Format owns representable distinctions and profile mappings. Language owns expressive syntax. Protocol owns permitted exchanges. Specification identifies an edition or correction. The subject owner interprets its rules. Integration establishes what a direction between actual endpoints preserves.
- Computing Concept defines recurring terms. Algorithm owns the abstract procedure, data structure and formal guarantee. Software Design assigns state and responsibility. Software identifies a concrete library release and offered capabilities. Software Interface specifies its callable contract, errors and side effects. Capability defines the abstract operation independently of the call.
- Platform identifies the OS and ISA. Computer Architecture describes how a cache or execution unit operates. Runtime binds a concrete engine mode to its language and target. A measured timing belongs to Observation under the recorded workload.
- Instructional Method defines a teaching procedure. A study author supplies evidence about its effects. The domain retains its study interpretation, Observation references the result in a comparative series, and the course owner chooses policy. Individual performance remains private unless independently authorized for reuse.
- Measurement owns shared constructs and its finite reference collection. Each domain qualifies its own specialized measures. Observation binds subject, method, population and time. A single study can be cited without copying an upstream claim. Failure owns possible modes and recovery semantics, Task the affected objective and Observation the incidence. A consumer estimates risk.
- License owns terms and exceptions. Software binds an offering to them. The rights holder and user determine permission and action. Price schedules belong to Software, prices paid to Observation and willingness to pay to the scenario.

## Independent use tests

Each row names an independent reader and evidence to seek. The revision triggers above change even if adjacent domains stay fixed.

| Planned domain | Reader and use | Evidence and limit |
| --- | --- | --- |
| Algorithm | Library author comparing queue operations | Original papers, proofs and errata should identify the cost model and preconditions. A bound alone cannot predict elapsed time. |
| Software Interface | Administrator checking retry effects | Publisher references, versioned declarations, change logs and controlled tests should distinguish promises from observed behavior. Undocumented effects remain uncertain. |
| Interaction Pattern | Accessibility tester inspecting keyboard alternatives | Interaction specifications, accessibility pattern guides and documented demonstrations should describe states and alternatives. A described pattern cannot establish usability for a population. |
| Software Design | Maintainer relocating retry state | Original pattern descriptions, architecture records and reference designs should expose assumptions and alternatives. A structural choice alone cannot establish reliability. |
| Data Model | Archivist preserving keys while changing encoding | Formal model definitions, published logical schemas and constraint specifications should identify the governing edition. Sample rows alone cannot establish an invariant. |
| Instructional Method | Trainer scheduling practice with the same software | Teaching protocols, instructor manuals and documented interventions should record timing and prerequisites. A procedure alone cannot establish learning gains. |
| Computer Architecture | Compiler researcher examining cache behavior on the same ISA | Processor manuals, design papers and errata should distinguish specified mechanisms from implementation assumptions. A mechanism alone cannot establish throughput on a particular system. |
| Engineering Practice | Review lead changing required artifacts without changing product structure | Process standards, published review protocols and maintenance guides should identify context and exceptions. A documented practice alone cannot establish adoption or effectiveness. |

The last four pass the separate identity test. Changing cardinality leaves a file syntax intact. Changing prompt timing leaves the construct under study intact. A different cache organization can implement the same ISA. Requiring a second inspection can leave the resulting design unchanged. Their respective schemas, teaching protocols, processor manuals and review procedures can be revised by different authorities. These boundaries settle where to ask while leaving empirical coverage open.


[Knowledge architecture](KNOWLEDGE_ARCHITECTURE.md)
