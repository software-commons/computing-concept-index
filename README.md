# Computing Concept Index

Computing Concept Index is intended to give recurring technical concepts precise, reusable meanings. It will make this knowledge independently usable by software researchers and practitioners, with the distinctions needed to interpret and compare it.

## Development status

This repository is in preparation for development. The descriptions and examples below describe intended scope; they do not assert that a dataset, implementation, research result, qualification process, or release exists.

## Purpose

Give recurring technical concepts precise, reusable meanings. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown. Software Commons can reuse that reference across domains; engineers can use it to make decisions without conflating different meanings or contexts.

## Information coverage

The intended inventory includes: Language-relevant paradigms, typing, abstraction, evaluation, execution, memory, control flow, concurrency, errors, modules, metaprogramming and interfaces. Include variants, counterexamples and non-equivalence. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes definitions from exact specifications, foundational papers and reconciled technical references. Ordinary citations do not require a Specification release.

## Examples

These are illustrative modeling examples, not qualified research findings:

- A shared definition of lexical scope can be referenced by two language profiles while each language retains its own semantic rules.
- A narrower concurrency definition is recorded as a related concept, not treated as an exact synonym.

## Scope and ownership boundaries

No product facts, feature survey answers, universal ontology or every mathematical prerequisite. Keep a local term local unless it recurs across consumers or needs independent definition. References to entities governed elsewhere should identify the owner and immutable release or revision; they do not transfer authority. Distinguish an external source citation from a cross-index data dependency.

## Dependencies

Required inputs apply to the named cross-index output at the proposed scope, not to all independent research. Conditional inputs become necessary for the specific assertion or question that activates them. An external source can be consulted without requiring a Commons release.

### Required upstream data

None.

### Conditional upstream data

None.

### Independent external evidence

Definitions from exact specifications, foundational papers and reconciled technical references. Ordinary citations do not require a Specification release.

### Direct downstream consumers

- [language-index](https://github.com/software-commons/language-index) — shared design concepts for normalized feature profiles.
- [capability-index](https://github.com/software-commons/capability-index) — technical semantics when material.
- [failure-index](https://github.com/software-commons/failure-index) — underlying mechanisms.
- [runtime-index](https://github.com/software-commons/runtime-index) — execution concepts.
- [software-atlas](https://github.com/software-commons/software-atlas) — technical meaning.

## Evidence and methodology

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. This charter does not claim those controls have already been implemented or passed.

## Relationship to Software Atlas

[Software Atlas](https://github.com/software-commons/software-atlas) is intended to use independently versioned knowledge to compare existing alternatives and evaluate opportunities for improvement. For example, a shared definition of lexical scope can be referenced by two language profiles while each language retains its own semantic rules. Atlas would combine the applicable evidence with a user's requirements and scenario, retaining uncertainty rather than treating this example as a finding.

## Related repositories

- [language-index](https://github.com/software-commons/language-index) — Describe languages, dialects and editions and the conditions under which features hold.
- [capability-index](https://github.com/software-commons/capability-index) — Define what a solution must be able to do in terms that demand and supply can share.
- [failure-index](https://github.com/software-commons/failure-index) — Classify how software can fail and what consequences are possible.
- [runtime-index](https://github.com/software-commons/runtime-index) — Identify versioned execution targets for comparing implementation behavior.
- [Software Commons governance](https://github.com/software-commons/.github) — shared mission, policies and standards.
