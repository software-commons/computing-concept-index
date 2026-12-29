# Reproduce and review CCI 1.0.0

This first edition covers K1–K6 with 57 senses, 29 claims, 58 direct dependencies, 24 selected sources and no cross-index dependencies. The edition is a release candidate. No tag, approval receipt or GitHub Release is implied. The [technical run](../research/reproduction.json) maps its product/ paths to this repository root. Only the externally installed reader executes interpretation.

## Frozen inputs

| Component | Immutable identity |
|---|---|
| SCES-1.0 policy and evidence validator | software-commons/.github ab26f278422772f2d9e5d4dd016407d14372a710 |
| Protected sces-v1.0 bundle SHA-256 | 14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce |
| SCIRS 2.0, action evidence, interpretation tooling | software-commons/.github 2db0a594e7dbc50c62659c9e306e9c2e3c48a0da |
| Commons Engine 1.1.1 | software-commons/commons-engine a86b40ced8a6c064b47033a14bcfcbd16f16a35f |
| Source commit before selection | 369cffdc3da86d27a8fbeefb907f4a280d7d5160 |
| Report SHA-256 | 989b91bffca9de261c4ba2aea28e58f11cf64ed2ada9ab042904d8b9093a5581 |
| Knowledge SHA-256 | 0f1f3a3d62b5f5516c5dc996a11aa801f0a62f0eed81de47182368b629ff74ee |

Use separate clean checkouts named baseline, standard and commons-engine matching the three shared pins above. In a clean Python 3.12 environment with a prepared wheel directory, from the full Git checkout run

```sh
python -m pip install --no-index --find-links ../wheels -r ../baseline/tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-build-isolation --no-deps ../commons-engine
python -I -B ../baseline/tools/sces/validate.py --policy-only
python -I -B ../baseline/tools/sces/validate.py --repo . --base d38cba821a215d349ef58cf429ce4a76686f90cb
python -B tools/index.py ../build-one
python -B tools/index.py ../build-two
python -B -m unittest discover -s tests -v
python -I -B ../standard/tools/qualification/knowledge.py knowledge knowledge/cases.json --index . --report-sha256 989b91bffca9de261c4ba2aea28e58f11cf64ed2ada9ab042904d8b9093a5581
python -B tools/kit.py ../candidate.zip
```

Both build hashes must equal the knowledge digest above. Regenerate the SCES artifacts only in a disposable checkout using the same evidence validator with --write-build. The offline kit contains the source, records, reader client, schemas, cases, controls and a SHA256SUMS inventory. Check the kit digest against a separate trusted channel before reading the inventory. Use BUILD.json to locate the exact Git history for the evidence validator. The kit deliberately excludes Git history, external tool installations and CI configuration.

## Integration and validity

Main requires PRs, resolved threads and strict GitHub Actions checks without bypass, force push or deletion. An owner must review gate changes separately. The repository has a single writer and does not enforce a second GitHub reviewer. Require both pinned workflows and domain checks on the same revision. Local review and repository CI cannot authorize publication.

To correct an error, locate affected claims via source dependency edges. Follow each matching evidence key into fields, links and queries, including inverse links and consumers. Suspend reliance on those outputs. Remove an invalid active selection in the same reviewed change that appends its SCES advisory, with exact affected revisions, report hash, date and reason. Retain old claims, artifacts and decisions. Notify downstream users through the authorized publication channel. Add new revisions and fresh verification, requalify and link the prior report. Review the gate transition for withdrawal so an invalid active report cannot be reinstated by a passing historical build.

Replay a preserved kit using its own pins, original assessment time and historical decision. Never import a current approval from an archive. A host must independently authenticate the decision digest, evidence inventory, policy, report, reader, validity and scope before granting authority. Earliest scheduled recheck is 2027-12-28T00:00:00Z. Errata, new contrary evidence or changed bytes trigger earlier review. Retain unknowns in any consumer.
