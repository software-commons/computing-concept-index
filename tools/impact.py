"""Compare private contrast revisions with frozen CCI 1.0.1, entirely in memory."""
import argparse
from copy import deepcopy
from hashlib import sha256
import sys

from commons_engine import Engine, VERSION, encode, parse
from jsonschema import ValidationError

from tools.history import checked
from tools.index import ROOT, identities, project_sense, verify_registry

REPORT = '06884fd543a4b3809d836ed83bc6254be88cc2abc37019f26cb7c00d916eab0e'
KNOWLEDGE = 'c1e214c2d936af3eb9df8db718be25898a8b321396ed4b90995b12196b2dd7f7'
CASES = 'e38c7a1e47f52d1ae746254b06e1044f177586dd7340bd5df661c128cc0635d9'
SOURCES = 'e84b4bfc7ff6b8ebf955979590dae27214f7d568efdc94477a4c652484646289'
MAX_BYTES = 1024 * 1024


class Rejected(ValueError):
    """Static messages only. Proposal text and paths must stay out of errors."""


def check(ok, message):
    if not ok:
        raise Rejected(message)


def digest(record):
    return sha256(encode(record)).hexdigest()


def baseline():
    check(VERSION == '1.1.1', 'incompatible interpreter')
    home = ROOT / 'sces/releases/cci-v1-0-1'
    report = checked(home / 'qualification.json', REPORT)
    checked(ROOT / 'sces/publication.json', report['selection_sha256'])
    check(not (ROOT / 'sces/advisories/cci-v1-0-1.json').exists(), 'check advisory')
    rows = checked(home / 'claims.json', report['artifacts'][0]['sha256'])
    sources = {}
    # Only frozen references ever determine a path, including for added dependencies.
    for row in rows:
        for record in [row['claim'], *row['dependencies']]:
            path = ROOT / f"sces/records/{record['kind']}/{record['id']}--{record['revision']}.json"
            check(path.read_bytes() == encode(record), 'selected record differs')
        for edge in row['dependencies']:
            ref = edge['basis']
            key = ref['id']
            if key not in sources:
                raw = (ROOT / f"sces/records/source/{key}--{ref['revision']}.json").read_bytes()
                sources[key] = parse(raw)
                check(encode(sources[key]) == raw, 'noncanonical source')
    check(digest(sources) == SOURCES, 'selected sources differ')
    selected = {row['claim']['id']: row for row in rows}
    verify_registry(ROOT, identities({k: v['claim'] for k, v in selected.items()}))
    active = checked(ROOT / 'knowledge/knowledge.json', KNOWLEDGE)
    cases = checked(ROOT / 'knowledge/cases.json', CASES)
    return selected, sources, active, cases


def statement(pair):
    return ' '.join(pair[s]['label'] + ' — ' + pair[s]['definition']
                    for s in ('left', 'right')) + ' ' + pair['example']


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_change(row, prior, sources):
    check(set(row) == {'claim', 'dependencies'}, 'unexpected change fields')
    old, claim = prior['claim'], row['claim']
    check(old['predicate'] == 'contrast', 'only existing contrasts are supported')
    # Reconstruct the permitted shape. Encoded equality also separates true from 1.
    pair = parse(claim['value'].encode())
    allowed = parse(old['value'].encode())
    allowed['example'] = pair['example']
    for side in ('left', 'right'):
        definition = pair[side]['definition']
        check(text(definition), 'empty definition')
        allowed[side]['definition'] = definition
    check(text(pair['example']) and claim['value'] == encode(allowed).decode().strip(),
          'unexpected identity, relation, area or pair encoding')
    for key in ('conditions', 'limitations'):
        items = claim[key]
        check(isinstance(items, list) and items and all(map(text, items))
              and len(set(items)) == len(items), 'invalid scope notes')
    expected = dict(old, revision=old['revision'] + 1, statement=statement(pair),
                    value=claim['value'], conditions=claim['conditions'], limitations=claim['limitations'])
    check(encode(claim) == encode(expected), 'invalid claim revision, scope or statement')

    previous = {edge['id']: edge for edge in prior['dependencies']}
    seen = set()
    check(isinstance(row['dependencies'], list), 'expected a dependency list')
    for edge in row['dependencies']:
        source = sources.get(edge['basis']['id'])
        check(source and all(old['scope'].get(k) == v for k, v in source['scope'].items()),
              'unknown or incompatible source')
        key = old['id'] + '-' + source['id']
        revision = previous[key]['revision'] + 1 if key in previous else 1
        locator = edge['citation']['locator']
        expected = dict(kind='dependency', id=key, revision=revision, relation='support',
                        basis=dict(kind='source', id=source['id'], revision=source['revision']),
                        claim=dict(kind='claim', id=old['id'], revision=claim['revision']),
                        citation=dict(locator=locator, modality=old['modality']))
        check(text(locator) and encode(edge) == encode(expected), 'invalid dependency or source binding')
        check(key not in seen, 'duplicate dependency')
        seen.add(key)
    check(previous.keys() <= seen, 'missing prior dependency')


def projected(rows, sources):
    claims = {key: row['claim'] for key, row in rows.items()}
    bindings = {}
    for key, row in rows.items():
        bindings[key] = []
        for edge in sorted(row['dependencies'], key=lambda e: e['id']):
            src = sources[edge['basis']['id']]
            bindings[key].append(dict(source=edge['basis'], edition=src['release'], url=src['locator'],
                                      locator=edge['citation']['locator'], dependency=edge['id'],
                                      revision=edge['revision']))
    return [project_sense(entity, claims, bindings) for _, entity in sorted(identities(claims).items())]


def sense_changes(before, after, changed):
    result = []
    for a, b in zip(before, after, strict=True):
        check(all(a[k] == b[k] for k in ('id', 'links', 'aliases', 'label', 'evidence')),
              'identity or links changed')
        if a == b:
            continue
        fields = sorted(k for k in a['facts'] if a['facts'][k] != b['facts'][k])
        retained = []
        for raw in b['facts']['bindings']['value']:
            ctx = parse(raw.encode())
            if ctx['claim'] not in changed:
                check(raw in a['facts']['bindings']['value'], 'other context changed')
                retained.append(dict(claim=ctx['claim'], revision=ctx['revision'], side=ctx['side']))
        result.append(dict(id=a['id'], label=a['label'], fields=fields,
                           revised=sorted(changed.intersection(a['evidence'])), retained=retained))
    return result


def case_changes(before, after, cases):
    results, traced = [], []
    for i, case in enumerate(cases):
        op, expected = case['operation'], case['expect']
        a, b = [engine.run(op, **case['inputs']) for engine in (before, after)]
        correct = (digest(a['value']) == expected['sha256'] if 'sha256' in expected
                   else encode(a['value']) == encode(expected['value']))
        check(correct and a['status'] == expected['status'], 'baseline case differs')
        check(all(x['status'] in ('unqualified', 'unresolved', 'conflicting') and
                  len(x['trace']) == 1 and x['identity']['approval'] is None for x in (a, b)),
              'unexpected result authority or trace')
        left, right = [x['trace'][0]['evidence'] for x in (a, b)]
        refs = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
        if refs:
            traced.append(dict(index=i, claims=refs))
        differences = [k for k in ('value', 'status', 'explanation', 'unknown')
                       if encode(a[k]) != encode(b[k])]
        if differences:
            item = dict(index=i, operation=op, case=case['case'], changed=differences)
            if 'value' in differences and op in ('compare', 'inspect'):
                first, last = [x['value'] if op == 'compare' else x['value']['facts'] for x in (a, b)]
                item['fields'] = sorted(k for k in first if encode(first[k]) != encode(last[k]))
            results.append(item)
    return dict(total=len(cases), changed=results, changed_evidence=traced)


def reference(record):
    return dict(id=record['id'], revision=record['revision'], sha256=digest(record))


def revision_change(before, after):
    old = {e['id']: reference(e) for e in before['dependencies']}
    edges = [dict(before=old.get(e['id']), after=reference(e), source=e['basis'])
             for e in sorted(after['dependencies'], key=lambda e: e['id'])]
    return dict(before=reference(before['claim']), after=reference(after['claim']), dependencies=edges)


def compare(request):
    check(set(request) == {'report_sha256', 'changes'} and request['report_sha256'] == REPORT,
          'expected the frozen report and changes')
    changes = request['changes']
    check(isinstance(changes, list) and changes, 'expected a nonempty subset')
    selected, sources, active, cases = baseline()
    proposed = selected.copy()
    changed = set()
    for row in changes:
        key = row['claim']['id']
        check(key in selected and key not in changed, 'unknown or duplicate claim')
        validate_change(row, selected[key], sources)
        proposed[key] = row
        changed.add(key)

    # Never pass unselected records to the publication builder.
    evidence = deepcopy(active['evidence'])
    revisions = []
    for key in sorted(changed):
        row = proposed[key]
        evidence[key].update(status='provisional', revision=str(row['claim']['revision']))
        revisions.append(revision_change(selected[key], row))
    trial = dict(active, dataset='cci-local-impact', edition='0.0.0-provisional',
                 source=digest(revisions), evidence=evidence, records=projected(proposed, sources))
    return dict(mode='provisional-impact', report_sha256=REPORT, revisions=revisions,
                dependencies=sum(len(row['dependencies']) for row in proposed.values()),
                senses=sense_changes(active['records'], trial['records'], changed),
                cases=case_changes(Engine(active), Engine(trial), cases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sha256', required=True, help='expected digest of the raw UTF-8 request on stdin')
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        check(len(raw) <= MAX_BYTES, 'request exceeds one MiB')
        check(sha256(raw).hexdigest() == args.sha256, 'request digest mismatch')
        result = compare(parse(raw))
    except Rejected as exc:
        parser.error(str(exc))
    except (ValueError, KeyError, AttributeError, TypeError, RecursionError, OSError, ValidationError):
        parser.error('invalid proposal, inconsistent shared identity or changed baseline')
    result['request_sha256'] = args.sha256
    sys.stdout.buffer.write(encode(result))


if __name__ == '__main__':
    main()
