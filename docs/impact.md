# Inspect a proposed contrast revision offline

Use the [verification environment](verification.md#frozen-inputs) from a trusted CCI 1.0.1 checkout. The comparator needs Python 3.12, Commons Engine 1.1.1 and the same schema validator. It works without Git or a network connection.

Keep requests, research records and results outside the checkout. The kit builder includes committed files even if their claims are absent from the selection. Treat the report as private too. Its record identifiers and digests can reveal the focus of a study.

## Try a synthetic change

Run this Python example from the repository root. It changes one witness in memory and uses the existing case inputs. The digest here checks the example's transport only.

```python
from hashlib import sha256
import subprocess
import sys
from commons_engine import encode, parse
from tools.impact import REPORT, baseline, statement

rows, _, _, _ = baseline()
row = rows['q19']
claim = row['claim']
pair = parse(claim['value'].encode())
pair['example'] = 'Synthetic witness for a local test.'
claim.update(revision=2, value=encode(pair).decode().strip(), statement=statement(pair))
for edge in row['dependencies']:
    edge['revision'] = edge['claim']['revision'] = 2
raw = encode(dict(report_sha256=REPORT, changes=[row]))
subprocess.run([sys.executable, '-B', '-m', 'tools.impact',
                '--sha256', sha256(raw).hexdigest()], input=raw, check=True)
```

The two affected senses are Concurrency and Parallelism. Concurrency keeps its separate right-hand context for the specialization. The returned values change at case indices 5 and 10. Run the adversarial checks with `python -B -m unittest discover -s tests -p test_impact.py -v`.

## Compare a private subset

Use a separately recorded SHA-256 for the complete input bytes. In a shell with binary input redirection, run

```sh
python -B -m tools.impact --sha256 "$REQUEST_SHA256" < ../proposal.json
```

On PowerShell use the Python call above with `raw = Path('../proposal.json').read_bytes()` from `pathlib` and pass the recorded digest as the last argument. Avoid re-encoding the input through a text pipeline.

The request is one UTF-8 JSON object of at most one MiB with two keys.

* `report_sha256` is the [1.0.1 report](../sces/releases/cci-v1-0-1/qualification.json) digest `06884fd543a4b3809d836ed83bc6254be88cc2abc37019f26cb7c00d916eab0e`.
* `changes` is a nonempty list of distinct replacements. Each has the exact `claim` and `dependencies` shape of one [frozen row](../sces/releases/cci-v1-0-1/claims.json). Include only the proposed revisions. Exclude research, verifications, receipts, dispositions and source files.

Advance each selected contrast by one revision. Only definitions, example, corresponding statement, conditions and limitations may change. Preserve identity, sides, labels, aliases, scope dimensions, relation and all other metadata. Keep the embedded pair in canonical JSON. A definition must agree across every context sharing that identity.

Supply every prior support dependency at its next revision, pointing to the revised claim. A new dependency can use an additional source revision already selected elsewhere in this edition. Give it revision 1 and the claim ID followed by a hyphen and the source ID. Include a precise citation locator. The comparator cannot detect an omitted *new* dependency from an incomplete study. Check the request against the research inventory before use.

## Read the result

The command writes one `provisional-impact` object to standard output. Invalid input or an inconsistent baseline exits with an error and no result. It never writes an index, a selection or a decision.

* `revisions` gives exact before and after claim and dependency references with SHA-256 over canonical JSON including a final LF. A dependency with a null predecessor is new. `dependencies` counts the full hypothetical set.
* `senses` lists changed fields, revised claim IDs and retained contexts by side and revision. A changed condition can leave a shared summary unchanged because only common conditions appear there.
* `cases.changed` identifies differences in value, status, explanation or unresolved fields by zero-based index in [the frozen cases](../knowledge/cases.json). `cases.changed_evidence` separately lists changes to the evidence used, including for cases whose values stayed the same. Every trial trace has a different document identity. Regenerate all traces for any real successor.

The trial uses its own in-memory dataset identity. Proposed evidence stays provisional. An unchanged case result says nothing about source support, research quality, rights, completeness or eligibility. Review the underlying claims and follow the [correction and verification procedure](verification.md#integration-and-validity) for any selection change, withdrawal or publication.
