"""Build the offline projection from selected claim revisions."""
import argparse
from collections import defaultdict
from graphlib import TopologicalSorter
from hashlib import sha256
from pathlib import Path

from commons_engine import Engine, VERSION, encode, parse
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return parse(path.read_bytes())


def validate_links(rows):
    ids = {row['id'] for row in rows}
    for relation in ('specializes', 'prerequisite', 'replacement'):
        graph = TopologicalSorter()
        for row in rows:
            for link in row['links']:
                require(link['id'] in ids, 'dangling relation')
                if link['relation'] == relation:
                    graph.add(row['id'], link['id'])
        graph.prepare()


def operations():
    def op(kind, explanation, **attrs):
        return dict(kind=kind, explanation=explanation, evidence=['protocol'], **attrs)

    result = {
        'search': op('search', 'Return every substring match, including competing senses.'),
        'inspect': op('get', 'Read one identity or unique name with its assumptions and witnesses.'),
        'compare': op('compare', 'Compare fields literally. Only a direct contrast or specialization and its witness justify a semantic distinction.',
                      fields=['interpretation', 'definition', 'examples', 'broader']),
        'resolve': op('filter', 'Match an exact case-folded term or ID in any selected claim context.',
                      inputs={'term': 'string', 'sense': 'string'},
                      expression={'all': [
                          {'contains': [{'field': 'keys'}, {'input': 'term'}]},
                          {'contains': [{'field': 'interpretations'}, {'input': 'sense'}]}]}),
        'filter': op('filter', 'Find a documented broader identity. Missing specialization stays unresolved.',
                     inputs={'parent': 'string'},
                     expression={'contains': [{'field': 'broader'}, {'input': 'parent'}]}),
        'area': op('filter', 'Select a research area without inferring language support.',
                   inputs={'code': 'string'},
                   expression={'eq': [{'field': 'area'}, {'input': 'code'}]}),
    }
    for name in ('contrast', 'specializes', 'narrower', 'related', 'prerequisite', 'synonym'):
        result[name] = op('traverse', f'Follow only direct {name} links within the edition.', relation=name)
    return result


def selections(root, selection):
    claims = {}
    for ref in selection['claims']:
        key = ref['id']
        require(ref['kind'] == 'claim' and key not in claims, 'duplicate or invalid selection')
        file = root / f"sces/records/claim/{key}--{ref['revision']}.json"
        claim = read(file)
        require(all(claim[k] == v for k, v in ref.items()), 'stale revision')
        claims[key] = claim
    return claims


def identities(claims):
    records = {}
    for key, claim in sorted(claims.items()):
        pair = parse(claim['value'].encode())
        for side in ('left', 'right'):
            uid = pair[side]['id']
            row = records.setdefault(uid, dict(id=uid, kind='sense', state='active', bindings=[]))
            row['bindings'].append(dict(claim=key, revision=claim['revision'], side=side))
    return records


def verify_registry(root, expected):
    schema = Draft202012Validator(read(root / 'schemas/domain/entity.json'))
    found = set()
    for file in (root / 'registry/entities').rglob('*.json'):
        entity = read(file)
        schema.validate(entity)
        uid = entity['id']
        require(uid not in found and file.relative_to(root).as_posix() ==
                f'registry/entities/{uid[2:4]}/{uid}.json', 'duplicate or misplaced identity')
        require(expected.get(uid) == entity, 'stale or unselected binding')
        found.add(uid)
    require(found == expected.keys(), 'incomplete registry')


# Only the left-hand names below can occur in canonical relation claims.
# None means the right-hand sense retains context without gaining an edge.
INVERSE = {'contrast': 'contrast', 'related': 'related', 'synonym': 'synonym',
           'specializes': 'narrower', 'prerequisite': None}


def project_sense(entity, claims, sources):
    uid = entity['id']
    contexts, editions = [], set()
    links = defaultdict(list)
    primary = None
    for binding in entity['bindings']:
        key, side = binding['claim'], binding['side']
        claim = claims[key]
        pair = parse(claim['value'].encode())
        sense = pair[side]
        area = pair.get(side + '_area', pair['area'])
        identity = (sense, area, claim['scope']['edition'])
        if primary is None:
            primary = identity
        require(primary == identity, 'conflicting identity, area or edition')
        target = pair['right' if side == 'left' else 'left']['id']
        kind = pair['relation']
        require(kind in INVERSE, 'unsupported canonical relation')
        direction = kind if side == 'left' else INVERSE[kind]
        if direction:
            links[direction, target].append(key)
        require(uid != target or kind in ('specializes', 'prerequisite'), 'reflexive relationship')
        editions.update(s['edition'] + ' / ' + s['locator'] for s in sources[key])
        contexts.append(dict(binding, scope=claim['scope'], assumptions=claim['conditions'],
                             exclusions=claim['limitations'], witness=pair['example'],
                             relation=kind, other=target, sources=sources[key]))

    # Prefer the original contrast over incidental links for presentation.
    # Never use that preference to determine which claims apply.
    contexts.sort(key=lambda c: (c['relation'] != 'contrast', c['relation'],
                                 c['other'], c['claim']))
    refs = sorted(c['claim'] for c in contexts)
    primary_key = contexts[0]['claim']
    sense, area, _ = primary
    parents = sorted(target for relation, target in links if relation == 'specializes')
    parent_refs = sorted(k for target in parents for k in links['specializes', target])

    def common(field):
        return sorted(set.intersection(*(set(c[field]) for c in contexts)))

    values = dict(area=area, definition=sense['definition'], examples=[c['witness'] for c in contexts],
                  interpretation=primary_key, interpretations=refs, editions=sorted(editions),
                  broader=parents or None, bindings=[encode(c).decode().strip() for c in contexts],
                  keys=sorted({x.casefold() for x in [uid, sense['label'], *sense['aliases']]}),
                  assumptions=common('assumptions'), exclusions=common('exclusions'))
    evidence = {'interpretation': [primary_key], 'broader': parent_refs or refs}
    return dict(id=uid, label=sense['label'], aliases=sense['aliases'], evidence=refs,
                links=[dict(relation=rel, id=target, evidence=keys)
                       for (rel, target), keys in sorted(links.items())],
                facts={k: dict(value=v, evidence=evidence.get(k, refs)) for k, v in values.items()})


def project(root, selection):
    require(VERSION == '1.1.1', 'incompatible reader')
    claims = selections(root, selection)
    entities = identities(claims)
    verify_registry(root, entities)
    evidence = {'protocol': dict(locator='research/brief.md', revision='1', status='policy')}
    sources = defaultdict(list)
    for path in sorted((root / 'sces/records/dependency').glob('*.json')):
        edge = read(path)
        ref, src = edge['claim'], edge['basis']
        if ref['id'] in claims and ref['revision'] == claims[ref['id']]['revision']:
            source = read(root / f"sces/records/source/{src['id']}--{src['revision']}.json")
            require(all(source[k] == v for k, v in src.items()), 'stale source reference')
            sources[ref['id']].append(dict(source=src, edition=source['release'],
                                           url=source['locator'], locator=edge['citation']['locator'],
                                           dependency=edge['id'], revision=edge['revision']))
    rows = []
    for key, claim in claims.items():
        require(sources[key], 'missing sources')
        evidence[key] = dict(locator='sces:claim/' + key, revision=str(claim['revision']), status='supported')
    for uid, entity in sorted(entities.items()):
        rows.append(project_sense(entity, claims, sources))
    validate_links(rows)
    ops = operations()
    fields = {k: 'strings' if k == 'broader' or isinstance(v['value'], list) else 'string'
              for k, v in rows[0]['facts'].items()}
    document = dict(contract='software-commons/1.0', dataset=selection['dataset'],
                    edition=selection['dataset_version'], source=selection['source_commit'],
                    requires=sorted({op['kind'] for op in ops.values()}),
                    schema=dict(id='cci/sense', edition=selection['schema_version'], fields=fields),
                    rules=dict(edition='1.1.0', operations=ops), evidence=evidence, records=rows,
                    coverage=dict(scope=selection['scope'], limitations=selection['limitations'],
                                  exclusions={'rank': 'No preference ordering', 'compose': 'No program synthesis'}))
    Engine(document)
    return document


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    payload = project(ROOT, read(ROOT / 'sces/publication.json'))
    (args.output / 'knowledge.json').write_bytes(encode(payload))
    print(sha256(encode(payload)).hexdigest())
