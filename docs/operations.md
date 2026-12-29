# Operation review and limits

The target is the 1.0.0 candidate, domain schema 1.0.0, rule set 1.0.0, software-commons/1.0 and Commons Engine 1.1.1. The questions, population and reader pins are in research/brief.md. Use knowledge/cases.json as the independent expectation table. Each operation has one case in each of four categories. The pinned verifier compares the exact result or canonical digest and status, repeats with reversed input order and checks evidence traces. tests/test_index.py also reverses record order, challenges missing names, typed inputs, cycles, withdrawals, incompatible editions and tampered attachments.

| Operation | Inputs and decision | Limits |
|---|---|---|
| search | query substring over ID, label and aliases | All matches, including competing interpretations. No fuzzy matching. |
| inspect | id or unique term, exact ID first | Ambiguous or missing inputs raise. The client lookup command returns candidate records with their own traces on ambiguity. |
| resolve | case-folded term and primary sense key | Exact membership within that interpretation. Use the interpretation fact, not every evidence key. The helper folds the term. |
| compare | left and right IDs or unique terms | Literal equality of the two definitions, interpretation keys, examples and recorded broader identities. A null comparison cannot establish equality. Inspect the direct relationship before drawing a conclusion. |
| area | code K1 through K6 | Tests an editorial classification only. |
| filter | parent ID | Tests an explicitly recorded specialization. Missing parents stay unknown. |
| contrast | id | Direct discriminating witness in examples. No inference across a chain. |
| specializes / narrower | id | From narrower to broader and its derived inverse. The q29 counterexample rejects exact synonymy. |
| synonym / related / prerequisite | id | Direct-only, reserved for qualified edges. This edition has zero such edges. Positive nonempty paths are tested solely in memory. A label alias does not add a relation. |

All operation definitions and output formatting are local policy. Every projected fact resolves through its evidence list to the exact selected claim in the ledger. Each subject's registry binding identifies the left or right object within the claim value. The paired example, edition list and explicit inverse links come from the same claims and dependencies. A null broader field records an information gap. A raw get may expose historical values even if unresolved. Always honor status and trace. No external references, attachments, ranking, recommendation, synthesis or code adapters are required.

Of 48 case rows, some test absence or competing terms rather than a disputed claim. Exceptions cannot be represented in the pinned case envelope. No synthetic claims enter the 29 selected records. A valid result without an external approval remains unqualified or unresolved. The interpretation workflow checks production evidence separately from the shared example fixture.
