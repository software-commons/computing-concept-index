import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from commons_engine import DataError, Engine, encode
from tools.index import ROOT, identities, project, read, selections, validate_links, verify_registry
from tools.read import demo, open_edition, resolve

PACKAGE = ROOT / 'knowledge/knowledge.json'
SELECTION = ROOT / 'sces/publication.json'


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.document = read(PACKAGE)
        self.engine = Engine(self.document)

    def test_exact_build(self):
        selection = read(SELECTION)
        first = project(ROOT, selection)
        selection['claims'].reverse()
        self.assertEqual(encode(first), encode(project(ROOT, selection)))
        self.assertEqual(encode(first), PACKAGE.read_bytes())
        self.assertEqual(len(first['records']), 57)
        self.assertEqual(len(first['rules']['operations']), 12)

    def test_bindings(self):
        selected = read(SELECTION)
        expected = identities(selections(ROOT, selected))
        selected['claims'].pop()
        with self.assertRaises(ValueError):
            project(ROOT, selected)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'schemas/domain').mkdir(parents=True)
            schema = Path('schemas/domain/entity.json')
            (root / schema).write_bytes((ROOT / schema).read_bytes())
            entity = next(iter(expected.values()))
            misplaced = root / 'registry/entities/xx' / (entity['id'] + '.json')
            misplaced.parent.mkdir(parents=True)
            misplaced.write_bytes(encode(entity))
            with self.assertRaisesRegex(ValueError, 'misplaced'):
                verify_registry(root, expected)
        selected['claims'][0]['revision'] += 1
        with self.assertRaises((ValueError, FileNotFoundError)):
            project(ROOT, selected)

    def test_integrity(self):
        rows = self.document['records']
        rows.append(rows[0])
        with self.assertRaises(DataError):
            Engine(self.document)
        rows.pop()
        for target in ['missing', rows[0]['id']]:
            rows[0]['links'] = [dict(relation='specializes', id=target, evidence=['protocol'])]
            with self.assertRaises(ValueError):
                validate_links(rows)
        with self.assertRaises(DataError):
            open_edition(PACKAGE, '2.0.0')
        with self.assertRaises(DataError):
            open_edition(PACKAGE, '1.0.1', '0' * 64)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            doc = read(PACKAGE)
            doc['attachments'] = {'note.txt': hashlib.sha256(b'original').hexdigest()}
            (folder / 'knowledge.json').write_bytes(encode(doc))
            (folder / 'note.txt').write_bytes(b'altered')
            with self.assertRaisesRegex(DataError, 'digest mismatch'):
                Engine.open(folder)

    def test_lookup_inputs(self):
        for invalid in (None, False, 1, [], {}, '', '  '):
            for sense in (None, 'q29'):
                with self.subTest(name=invalid, sense=sense), self.assertRaisesRegex(DataError, 'lookup name'):
                    resolve(self.engine, invalid, sense)
            if invalid is not None:
                with self.subTest(sense=invalid), self.assertRaisesRegex(DataError, 'lookup sense'):
                    resolve(self.engine, 'Concurrency', invalid)
        self.assertEqual(resolve(self.engine, 'Concurrency', 'unknown-sense')['value']['matched'], [])

    def test_cli_rejects_ignored_inputs(self):
        for operation, inputs, message in [
            ('lookup', {'name': 'Concurrency', 'sense': None}, 'lookup sense'),
            ('describe', {'term': 'Scope'}, 'takes no inputs'),
            ('demo', {'name': 'Scope'}, 'takes no inputs'),
            ('demo', None, 'JSON object'),
            ('describe', [], 'JSON object'),
        ]:
            with self.subTest(operation=operation, inputs=inputs):
                result = subprocess.run(
                    [sys.executable, '-B', '-X', 'utf8', 'tools/read.py', 'knowledge', operation, json.dumps(inputs)],
                    cwd=ROOT, text=True, encoding='utf-8', capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertIn(message, result.stderr)

    def test_cli_lookup_scope(self):
        for inputs, expected in [
            ({'name': 'Concurrency'}, resolve(self.engine, 'Concurrency')),
            ({'name': 'Concurrency', 'sense': 'q29'}, resolve(self.engine, 'Concurrency', 'q29')),
        ]:
            with self.subTest(inputs=inputs):
                result = subprocess.run(
                    [sys.executable, '-B', '-X', 'utf8', 'tools/read.py', 'knowledge', 'lookup', json.dumps(inputs)],
                    cwd=ROOT, text=True, encoding='utf-8', capture_output=True, timeout=30, check=True)
                self.assertEqual(json.loads(result.stdout), expected)

    def test_reader(self):
        before = PACKAGE.read_bytes()
        self.assertEqual(len(resolve(self.engine, 'Scope')['alternatives']), 3)
        lexical = resolve(self.engine, 'Static scope')['value']
        self.assertEqual(resolve(self.engine, 'SCOPE', 'q05')['value']['matched'], [lexical['id']])
        self.assertEqual(resolve(self.engine, lexical['id'])['value'], lexical)
        profiles = demo(self.engine)['profiles']
        self.assertEqual(profiles[0]['scope'], profiles[1]['scope'])
        self.assertNotEqual(profiles[0]['binding'], profiles[1]['binding'])
        for op, inputs in [('inspect', {'id': 'Scope'}), ('inspect', {'id': 'missing'}),
                           ('area', {'code': 5}), ('search', {}), ('unrecognized', {})]:
            with self.assertRaises(DataError):
                self.engine.run(op, **inputs)
        self.assertEqual(before, PACKAGE.read_bytes())
        self.document['records'].reverse()
        reordered = Engine(self.document)
        for case in read(ROOT / 'knowledge/cases.json'):
            op, args = case['operation'], case['inputs']
            result = self.engine.run(op, **args)
            self.assertEqual(result['value'], reordered.run(op, **args)['value'])
            self.assertTrue(result['trace'])
            self.assertTrue(self.engine.describe()['operations'][op]['explanation'])

    def test_withdrawal(self):
        self.document['evidence']['q05']['status'] = 'withdrawn'
        revised = Engine(self.document)
        result = revised.run('compare', left='Lexical scope', right='Lifetime')
        self.assertEqual(result['status'], 'unresolved')
        self.assertIsNone(result['value']['definition']['equal'])
        self.assertIsNone(self.engine.identity['approval'])

    def test_synthetic_extension(self):
        # This in-memory successor never enters SCES or the shipping payload.
        old = self.document
        updated = copy.deepcopy(old)
        updated['edition'] = '1.1.0'
        updated['rules']['edition'] = '1.1.0'
        ops = updated['rules']['operations']
        ops['next'] = dict(ops['specializes'], relation='replacement')
        row = next(r for r in updated['records'] if r['label'] == 'Concurrent pipeline')
        new = copy.deepcopy(row)
        new.update(id='synthetic', label='Bounded test pipeline', aliases=['Test pipe'])
        new['facts']['keys']['value'] = ['synthetic', 'bounded test pipeline', 'test pipe']
        new['facts']['broader']['value'] = [row['id']]
        new['links'] = [dict(id=row['id'], evidence=['protocol'], relation=kind)
                        for kind in ['specializes', 'related', 'prerequisite']]
        updated['records'].append(new)
        row['aliases'].append('Revised pipe')
        row['facts']['keys']['value'].append('revised pipe')
        later = Engine(updated)
        self.assertIn('next', later.describe()['operations'])
        self.assertEqual(resolve(later, 'Revised pipe')['value']['id'], row['id'])
        for op in ['specializes', 'related', 'prerequisite']:
            self.assertEqual(later.run(op, id='synthetic')['value'][0]['link']['id'], row['id'])
        # Model an editorial rename with an explicit historical alias, then retirement.
        successor = copy.deepcopy(row)
        successor.update(id='replacement', label='Renamed test pipeline', aliases=[])
        successor['facts']['keys']['value'] = ['replacement', 'renamed test pipeline']
        updated['records'].append(successor)
        row['links'].append(dict(id='replacement', relation='synonym', evidence=['protocol']))
        self.assertTrue(Engine(updated).run('synonym', id=row['id'])['value'])
        row['links'] = [dict(id='replacement', relation='replacement', evidence=['protocol'])]
        row['label'] = 'Retired test identity'
        row['aliases'] = ['Concurrent pipeline']
        row['facts']['keys']['value'] = [row['id'], 'retired test identity', 'concurrent pipeline']
        validate_links(updated['records'])
        self.assertEqual(Engine(updated).run('next', id=row['id'])['value'][0]['label'], successor['label'])
        self.assertEqual(resolve(self.engine, row['id'])['value']['label'], 'Concurrent pipeline')
        self.assertEqual(self.engine.run('search', query='Revised pipe')['value'], [])
        self.assertEqual(encode(old), PACKAGE.read_bytes())

    def test_synthetic_trust_and_conflict(self):
        from commons_engine import Approval, digest
        doc = self.document
        doc['dataset'] = 'synthetic-replay'
        doc['evidence']['q05']['status'] = 'conflicting'
        self.assertEqual(Engine(doc).run('inspect', id='Lifetime')['status'], 'conflicting')
        doc['evidence']['q05']['status'] = 'supported'
        receipt = encode({'status': 'approved', 'dataset': doc['dataset'], 'edition': doc['edition'],
                          'document': digest(encode(doc)), 'policy': '1' * 64, 'report': '2' * 64,
                          'review': '3' * 64, 'engine': '1.1.1', 'from': '2020-01-01T00:00:00Z',
                          'until': '2020-02-01T00:00:00Z', 'evidence': digest(encode(doc['evidence']))})
        with self.assertRaises(DataError):
            Approval(receipt, expected_sha256='0' * 64)
        with self.assertRaises(DataError):
            Approval(receipt, expected_sha256=digest(receipt))
        historical = Approval(receipt, expected_sha256=digest(receipt), replay_at='2020-01-02T00:00:00Z')
        self.assertIsNotNone(Engine(doc, approval=historical).identity['approval']['replay_at'])
        doc['edition'] = '1.0.2'
        with self.assertRaises(DataError):
            Engine(doc, approval=historical)
