# Computing Concept Index

Computing Concept Index is intended to give recurring technical concepts precise, reusable meanings. It will make this knowledge independently usable by software researchers and practitioners, with the distinctions needed to interpret and compare it.

## Version 1.0.1 release candidate

The index distinguishes 57 senses across 28 contrast questions, one specialization, one related pair and one prerequisite. Start with [the offline dataset](knowledge/knowledge.json), [operation examples](knowledge/cases.json) or [research findings](research/findings.md). Every example is bounded by the stated interpretation. The candidate has no publication approval.

For example, search for **Scope**. Lexical scope concerns which binding a name can use. Visibility asks whether a declaration is hidden. Declaration scope describes the region before shadowing is applied. Choose interpretation q05 for the lexical sense. A returned closure can keep a variable alive even though the caller cannot use its name directly. See [the comparison](sces/records/claim/q05--1.json) and [independent challenge](sces/records/verification/review-q05--1.json).

### Read offline

The JSON works as plain data. For interpretation, install Commons Engine 1.1.1 from the separate checkout at `a86b40ced8a6c064b47033a14bcfcbd16f16a35f`. Use Python 3.12 with setuptools 80.9.0 and wheel 0.45.1. No network or other index is needed to run the reader.

```sh
python -m pip install --no-index --no-build-isolation --no-deps ../commons-engine
python -B tools/read.py knowledge
python -B tools/read.py knowledge lookup '{"name":"Scope"}'
python -B tools/read.py knowledge lookup '{"name":"Scope","sense":"q05"}'
python -B tools/read.py knowledge compare '{"left":"Evaluation order","right":"Evaluation strategy"}'
python -B tools/read.py knowledge specializes '{"id":"Concurrent pipeline"}'
python -B tools/read.py knowledge lookup '{"name":"Concurrency","sense":"q29"}'
python -B tools/read.py knowledge prerequisite '{"id":"Rebinding"}'
python -B tools/read.py knowledge demo
```

Pass inputs as a JSON object. For a general lookup, omit `sense`. To narrow the result, supply a nonblank string such as `"q29"`. An explicit `null` is an error. Both `describe` and `demo` take no inputs, so omit the object or pass `{}`.

Schema 2.0.0 preserves all parents and claim-specific scopes. [Replay 1.0.0](docs/verification.md#historical-replay) to compare the earlier projection. Exact synonymy is still demonstrated only on synthetic fixtures.

See [operations](docs/operations.md) for result states and [verification](docs/verification.md) for installation, builds, evidence, corrections and release controls.

Before proposing a correction, [inspect its impact offline](docs/impact.md). Compare revised contrasts with the frozen selection and see which senses, cases and evidence references would change.

### Layout and extension

* The discovery frame and question-to-identity register live in research/. Each registry/candidates/ decision retains the opaque ID and provenance. The registry/coverage/current.json assessment has a dated copy under snapshots/.
* Each registry/entities/ file represents one sense. Allocate a random lowercase UUID hex prefixed by `c-`. Use its first two hex digits as the permanent shard. Never relocate a sense on a spelling or category change. Each admitted record needs kind, state and exact claim revision and side bindings under schemas/domain/entity.json. The selected claim holds the label, aliases, definition, scope, example and relation. A new ID needs a fresh distinguishing case, reviewed dependencies and disposition.
* Immutable sces/records/ revisions and sces/artifacts/ receipts support the selection in sces/publication.json. The frozen arrays and report live under sces/releases/cci-v1-0-1/. Trace a field through its evidence keys into the ledger and matching claim revision. Search and inverse links are derived. Add records independently, then refresh coverage and generate a new selection without adding interpreter code.
* A rename retains the ID and preserves old aliases in history. For a split, merge, replacement or retirement, retain the previous edition and record explicit qualified lineage to the new IDs. Never redirect a split to one successor automatically. Reject missing successors and cycles. The initial schema covers active identities. The [history reader](docs/history.md) derives retired IDs and ambiguous successor sets from ordered snapshots. The initial edition contains no actual retirements.
* Software is under [Apache 2.0](LICENSE). Original documentation and data are under [CC BY 4.0](DATA-LICENSE). Credit Software Commons, Computing Concept Index, edition and revision, link the license and identify modifications. Publisher text is excluded. Each source retains its own terms. The shared interpretation schema is reproduced unchanged from software-commons/.github under Apache 2.0. See [attribution and reuse](ATTRIBUTION.md).


## Purpose

Give recurring technical concepts precise, reusable meanings. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown.

## Information coverage

The intended inventory includes: Language-relevant paradigms, typing, abstraction, evaluation, execution, memory, control flow, concurrency, errors, modules, metaprogramming and interfaces. Include variants, counterexamples and non-equivalence. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes definitions from exact specifications, foundational papers and reconciled technical references. Ordinary citations do not require a Specification release.

## Examples

These are illustrative modeling examples, not qualified research findings:

- A shared definition of lexical scope can be referenced by two language profiles while each language retains its own semantic rules.
- A narrower concurrency definition is recorded as a related concept, not treated as an exact synonym.

## Scope limits

Keep local terms local unless they recur or need independent definition. Exclude product facts, feature surveys and a universal ontology.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## Evidence and methodology

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. See the verification guide for the adopted pins and checks.
