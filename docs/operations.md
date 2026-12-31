# Operations in candidate 1.0.1

This projection uses domain schema 2.0.0, rules 1.1.0, the unchanged software-commons/1.0 contract and Commons Engine 1.1.1. The [frozen expectations](../research/follow-expectations.md) describe the initial behavior and adversarial cases. The [amendment](../research/follow-frame.md) extends resolution to all bindings. The [50 examples](../knowledge/cases.json) include four categories per operation and two additional checks for the shared concurrency identity.

| Operation | Decision | Limits |
|---|---|---|
| search | Literal substring on IDs, labels and aliases | Includes competing meanings. |
| inspect | Exact ID or unique case-folded term | Unknown or ambiguous names raise. Use client lookup for alternatives. |
| resolve | Exact case-folded term or ID plus a claim key | Matches any selected binding. The client returns only the requested context for each match. |
| compare | Literal equality on presentation key, definition, examples and parent set | No semantic equivalence verdict. A null comparison is unknown. Check scope and witness before comparing. |
| area | Match an editorial code K1 through K6 | No inference about language conformance. |
| filter | Test whether a parent ID belongs to the recorded direct parent set | Membership uses the complete ID. A missing set stays unresolved. A miss in a known set excludes only from this query. |

## Direct traversal

Each canonical assertion describes a left and right endpoint. Reverse links are derived from the same claim. Counts are directed, including inverse traversal. A traversal never follows an additional hop.

| Operation | Left to right | Right to left | Admitted links |
|---|---|---|---:|
| contrast | contrast | contrast | 56 |
| specializes | specializes | narrower | 1 |
| narrower | Derived inverse only | From parent to child | 1 |
| related | related | related | 2 |
| prerequisite | Dependent to requirement | None | 1 |
| synonym | synonym | synonym | 0 |

The positive relatedness example connects mutation and aliasing for a shared mutable list. The prerequisite is the prior binding needed for rebinding in the same resolved namespace. It implies no teaching sequence. Synonym has an open acceptance item. No pair passed the bidirectional substitution test. Empty production lookups for this relation are absence checks. Only controlled source fixtures exercise nonempty synonymy.

## Reading evidence without losing scope

Under schema 2.0.0, broader changes from a nullable scalar to a sorted list of IDs or null. Each specializes link carries its own exact supporting keys. The broader fact carries only parent evidence when parents exist. Interpretation is a presentation key, preferring a contrast. Interpretations lists the complete set of binding keys. Use the latter for resolution. In the common contract, bindings is a list of canonical JSON strings. Decode each string to recover the claim revision, side, scope, assumptions, exclusions, witness, relation, other identity and source and dependency revisions. The relation in that context describes the original assertion. A right endpoint does not automatically acquire the same outgoing relation.

Only common conditions and limits appear in the summary fields. An empty intersection grants no permissions. Examples and editions are summaries, so consult the binding for attribution.

The [admission reason for Concurrent pipeline](../registry/candidates/c-dc3d6c9f9bcd47649b961262c9db2257.json) repeats the generic phrase “independently reviewed contrast”. To identify the relation, follow the [pipeline record](../registry/entities/dc/c-dc3d6c9f9bcd47649b961262c9db2257.json) to its only binding, the left side of [q29](../sces/records/claim/q29--1.json). The decoded `value` gives `specializes` from the pipeline to Concurrency. [Concurrency](../registry/entities/aa/c-aad0137c9ba14749b8686ceaa3c8cbf6.json) has the right side of q29 and the left side of [q19](../sces/records/claim/q19--1.json). Only q19 supplies the contrast with Parallelism. The [review](../research/follow-science.json#L466-L469) keeps these scopes separate. Neither claim licenses synonymy.

Every [operation](../tools/index.py#L37) cites `protocol`, which the [builder](../tools/index.py#L161) marks as editorial `policy`. Commons Engine 1.1.1 [traces that evidence](https://github.com/software-commons/commons-engine/blob/a86b40ced8a6c064b47033a14bcfcbd16f16a35f/commons_engine/runtime.py#L121-L127) and [returns `unqualified`](https://github.com/software-commons/commons-engine/blob/a86b40ced8a6c064b47033a14bcfcbd16f16a35f/commons_engine/runtime.py#L269-L287) unless `conflicting` or `unresolved` takes precedence. Under the [interpretation contract](https://github.com/software-commons/.github/blob/2db0a594e7dbc50c62659c9e306e9c2e3c48a0da/docs/standards/INTERPRETATION_1.md#evidence-and-replay), this policy prevents qualification even with an approval.

Always inspect status and trace before relying on values. There is no external integration, ranking, synthesis or program execution. Exceptions and synthetic challenges are covered separately in [source tests](../tests/test_relations.py). No synthetic fact enters the selection.
