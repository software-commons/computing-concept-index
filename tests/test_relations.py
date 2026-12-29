import shutil
import tempfile
import unittest
from contextlib import contextmanager
from graphlib import CycleError
from pathlib import Path

from commons_engine import encode, parse
from jsonschema import Draft202012Validator
from tools.index import ROOT, project, read
from tools.read import demo, open_edition, resolve


A, B, C = ['c-' + (letter * 32) for letter in 'abc']


@contextmanager
def fixture(edges):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        def put(path,obj):
            p=root/path
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(encode(obj))
        shutil.copytree(ROOT/'schemas',root/'schemas')
        records={}
        selection=dict(dataset='computing-concept-index',dataset_version='1.0.1',schema_version='2.0.0',
                       source_commit='1'*40,scope='synthetic',limitations=['test'],claims=[])
        for key,left,relation,right in edges:
            ref=dict(kind='claim',id=key,revision=1)
            selection['claims'].append(ref)
            pair=dict(area='K5',relation=relation,example='witness '+key)
            for side,uid in [('left',left),('right',right)]:
                pair[side]=dict(id=uid,label=uid[-1].upper(),aliases=[],definition='sense '+uid)
                records.setdefault(uid,[]).append(dict(claim=key,revision=1,side=side))
            put(f'sces/records/claim/{key}--1.json',dict(ref,value=encode(pair).decode(),predicate='relation',
                scope=dict(edition='fixture',interpretation=key),conditions=['only '+key],limitations=['except '+key]))
            src=dict(kind='source',id='s-'+key,revision=1)
            put(f'sces/records/source/s-{key}--1.json',dict(src,release='edition '+key,locator='urn:fixture:'+key))
            put(f'sces/records/dependency/d-{key}--1.json',dict(kind='dependency',id='d-'+key,revision=1,
                claim=ref,basis=src,citation=dict(locator='section '+key)))
        for uid,bindings in records.items():
            put(f'registry/entities/{uid[2:4]}/{uid}.json',dict(id=uid,kind='sense',state='active',bindings=sorted(bindings,key=lambda b:b['claim'])))
        yield root,selection


def compile_reader(root, selection):
    document = project(root, selection)
    Draft202012Validator(read(ROOT / 'schemas/interpretation.json')).validate(document)
    (root / 'knowledge.json').write_bytes(encode(document))
    return open_edition(root, selection['dataset_version'])


def links(engine, kind, uid):
    return [(x['link']['id'], x['link']['evidence'])
            for x in engine.run(kind, id=uid)['value']]


class SourceRelations(unittest.TestCase):
    def test_directed_chain(self):
        edges = [('q1', A, 'prerequisite', B), ('q2', B, 'prerequisite', C)]
        for count in (1, 2):
            with fixture(edges[:count]) as (root, selection):
                reader = compile_reader(root, selection)
                self.assertEqual(links(reader, 'prerequisite', A), [(B, ['q1'])])
                self.assertEqual(links(reader, 'prerequisite', B), [(C, ['q2'])] if count == 2 else [])
                if count == 2:
                    self.assertEqual(links(reader, 'prerequisite', C), [])

    def test_invalid_graph(self):
        for kind in ('specializes', 'prerequisite'):
            for edges in [[('qx', A, kind, A)], [('qx', A, kind, B), ('qy', B, kind, A)]]:
                with fixture(edges) as (root, selection), self.assertRaises(CycleError):
                    compile_reader(root, selection)
        with fixture([('qx', A, 'prerequisite', B)]) as (root, selection):
            (root / f'registry/entities/{B[2:4]}/{B}.json').unlink()
            with self.assertRaisesRegex(ValueError, 'incomplete registry'):
                compile_reader(root, selection)
        with fixture([('qx', A, 'narrower', B)]) as (root, selection):
            with self.assertRaisesRegex(ValueError, 'unsupported canonical'):
                compile_reader(root, selection)

    def test_symmetric_and_alias(self):
        for kind in ('related', 'synonym', 'contrast'):
            with fixture([('qx', A, kind, B), ('qy', B, kind, C)]) as (root, selection):
                engine = compile_reader(root, selection)
                self.assertEqual(links(engine, kind, A), [(B, ['qx'])])
                self.assertEqual(links(engine, kind, C), [(B, ['qy'])])
                self.assertEqual(links(engine, kind, B), [(A, ['qx']), (C, ['qy'])])
                path = root / 'sces/records/claim/qx--1.json'
                claim = read(path)
                pair = parse(claim['value'].encode())
                pair['left']['aliases'] = ['New alias']
                claim['value'] = encode(pair).decode()
                path.write_bytes(encode(claim))
                selection['dataset_version'] = '1.1.0'
                later = compile_reader(root, selection)
                self.assertEqual(resolve(later, 'New alias')['value']['id'], A)
                self.assertEqual(engine.run('search', query='New alias')['value'], [])
                self.assertEqual(links(later, kind, A), links(engine, kind, A))

    def test_parent_sets_and_contexts(self):
        for x, y in [('qx', 'qy'), ('qy', 'qx')]:
            with fixture([(x, A, 'specializes', B), (y, A, 'specializes', C)]) as (root, selection):
                for key, conditions, limits, example in [(x, 'one worker', 'no simultaneity', 'alternation'),
                                                         (y, 'two workers', 'no disconnection', 'overlap')]:
                    path = root / f'sces/records/claim/{key}--1.json'
                    claim = read(path)
                    pair = parse(claim['value'].encode())
                    pair['example'] = example
                    claim.update(value=encode(pair).decode(), conditions=[conditions], limitations=[limits])
                    path.write_bytes(encode(claim))
                for _ in range(2):
                    selection['claims'].reverse()
                    engine = compile_reader(root, selection)
                    facts = resolve(engine, A)['value']['facts']
                    self.assertEqual(facts['broader']['value'], [B, C])
                    self.assertEqual(facts['assumptions']['value'], [])
                    self.assertEqual(facts['exclusions']['value'], [])
                    self.assertEqual(links(engine, 'specializes', A), [(B, [x]), (C, [y])])
                    for parent, key in [(B, x), (C, y)]:
                        self.assertEqual(links(engine, 'narrower', parent), [(A, [key])])
                        result = engine.run('filter', parent=parent)['value']
                        self.assertEqual(result['matched'], [A])
                        self.assertEqual(result['unresolved'], [B, C])
                        context, = resolve(engine, A, key)['contexts'][A]
                        self.assertEqual(context['other'], parent)
                        self.assertEqual(context['scope']['interpretation'], key)
                        self.assertEqual(context['sources'][0]['source']['id'], 's-' + key)
                        self.assertEqual(context['assumptions'], ['one worker' if key == x else 'two workers'])
                        self.assertEqual(context['exclusions'], ['no simultaneity' if key == x else 'no disconnection'])
                        self.assertEqual(context['witness'], 'alternation' if key == x else 'overlap')
                    self.assertEqual(engine.run('filter', parent=B[:-1])['value']['excluded'], [A])
                    self.assertIsNone(engine.run('compare', left=B, right=C)['value']['broader']['equal'])

    def test_production_replay(self):
        engine = open_edition(ROOT / 'knowledge', '1.0.1')
        uid = resolve(engine, 'Concurrency')['value']['id']
        for key, side, relation in [('q19', 'left', 'contrast'), ('q29', 'right', 'specializes')]:
            result = resolve(engine, 'Concurrency', key)
            self.assertEqual(result['value']['matched'], [uid])
            binding, = result['contexts'][uid]
            self.assertEqual((binding['side'], binding['relation']), (side, relation))
            self.assertEqual(binding['witness'], parse(read(ROOT / f'sces/records/claim/{key}--1.json')['value'].encode())['example'])
        self.assertEqual(links(engine, 'synonym', 'Concurrent pipeline'), [])
        self.assertEqual(links(engine, 'prerequisite', 'Binding'), [])
        self.assertEqual(links(engine, 'prerequisite', 'Rebinding'), [(resolve(engine, 'Binding')['value']['id'], ['q31'])])
        self.assertEqual(links(engine, 'related', 'Mutation'), [(resolve(engine, 'Aliasing')['value']['id'], ['q30'])])
        old = open_edition(ROOT / 'history/1.0.0/knowledge', '1.0.0',
                           '0f1f3a3d62b5f5516c5dc996a11aa801f0a62f0eed81de47182368b629ff74ee')
        self.assertEqual(resolve(old, 'Concurrency', 'q29')['value']['matched'], [])
        self.assertEqual(demo(old)['profiles'], demo(engine)['profiles'])

    def test_coverage_and_provenance(self):
        from collections import Counter
        coverage = read(ROOT / 'registry/coverage/current.json')
        document = read(ROOT / 'knowledge/knowledge.json')
        questions = read(ROOT / 'research/questions.json')
        self.assertEqual(coverage['claims'], [row[0] for row in questions])
        self.assertEqual(coverage['claims'], sorted(set(document['evidence']) - {'protocol'}))
        counts = Counter()
        for row in document['records']:
            for link in row['links']:
                counts[link['relation']] += 1
            for raw in row['facts']['bindings']['value']:
                ctx = parse(raw.encode())
                key = ctx['claim']
                claim = read(ROOT / f'sces/records/claim/{key}--1.json')
                self.assertEqual(ctx['scope'], claim['scope'])
                self.assertEqual(ctx['assumptions'], claim['conditions'])
                self.assertEqual(ctx['exclusions'], claim['limitations'])
                self.assertEqual(ctx['revision'], claim['revision'])
                self.assertEqual(ctx['witness'], parse(claim['value'].encode())['example'])
                for source in ctx['sources']:
                    edge = read(ROOT / 'sces/records/dependency' /
                                f"{source['dependency']}--{source['revision']}.json")
                    self.assertEqual(edge['basis'], source['source'])
                    self.assertEqual(edge['claim']['id'], key)
                    self.assertEqual(edge['citation']['locator'], source['locator'])
        self.assertEqual(counts, Counter(coverage['directed_edges']))

    def test_disjoint_editions(self):
        with fixture([('qx', A, 'specializes', B), ('qy', A, 'specializes', C)]) as (root, selection):
            path = root / 'sces/records/claim/qy--1.json'
            claim = read(path)
            claim['scope']['edition'] = 'incompatible'
            path.write_bytes(encode(claim))
            with self.assertRaisesRegex(ValueError, 'conflicting identity'):
                compile_reader(root, selection)
