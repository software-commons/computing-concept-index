"""Historical replay on actual evidence and isolated synthetic transitions."""
from hashlib import sha256
import unittest

from commons_engine import encode
from tools.history import replay, transition
from tools.index import ROOT, read


def claim(key, predicate, **value):
    return dict(id=key, revision=1, predicate=predicate, value=encode(value).decode())


def active(uid, label):
    return claim('pair-' + uid, 'contrast', left=dict(id=uid, label=label),
                 right=dict(id='other', label='Other'))


def change(kind, before, after):
    return claim('event-' + kind, 'lineage', change=kind, before=before, after=after)


class HistoryTest(unittest.TestCase):
    def test_actual_snapshot(self):
        release = read(ROOT / 'sces/publication.json')['release']
        path = ROOT / 'sces/releases' / release / 'qualification.json'
        digest = sha256(path.read_bytes()).hexdigest()
        original = {p: p.read_bytes() for p in (ROOT / 'registry').rglob('*.json')}
        view = replay([(path, digest)])
        records = read(ROOT / 'knowledge/knowledge.json')['records']
        self.assertEqual(set(view), {r['id'] for r in records})
        for row in records:
            item = view[row['id']]
            self.assertEqual(item['sense']['aliases'], row['aliases'])
            self.assertEqual(item['sense']['label'], row['label'])
            self.assertEqual(item['sense']['definition'], row['facts']['definition']['value'])
            self.assertEqual([e['claim'] for e in item['evidence']], row['evidence'])
        with self.assertRaisesRegex(ValueError, 'digest'):
            replay([(path, '0' * 64)])
        with self.assertRaisesRegex(ValueError, 'duplicate edition'):
            replay([(path, digest)] * 2)
        self.assertEqual(original, {p: p.read_bytes() for p in original})

    def test_synthetic_lifecycle(self):
        first = transition({}, '1', [active('a', 'Initial')])
        saved = encode(first)
        renamed = transition(first, '2', [active('a', 'New'), change('rename', ['a'], ['a'])])
        split = transition(renamed, '3', [active('b', 'B'), active('c', 'C'),
                                          change('split', ['a'], ['b', 'c'])])
        self.assertEqual(split['a']['state'], 'retired')
        self.assertEqual(split['a']['history'][-1]['after'], ['b', 'c'])
        merged = transition(split, '4', [active('d', 'D'), change('merge', ['b', 'c'], ['d'])])
        self.assertEqual(merged['d']['history'][0]['before'], ['b', 'c'])
        replaced = transition(merged, '5', [active('e', 'E'), change('replace', ['d'], ['e'])])
        retired = transition(replaced, '6', [change('retire', ['e'], []),
                                             active('f', 'F')])
        for uid in 'abcde':
            self.assertEqual(retired[uid]['state'], 'retired')
        self.assertEqual(encode(first), saved)
        self.assertEqual(retired['other'], dict(first['other'], evidence=retired['other']['evidence']))
        with self.assertRaisesRegex(ValueError, 'reused'):
            transition(retired, '7', [active('a', 'Reused')])

    def test_invalid_synthetic_transitions(self):
        old = transition({}, '1', [active('a', 'A')])
        for events in [[], [active('a', 'Renamed')],
                       [active('b', 'B'), change('split', ['a'], ['b', 'missing'])],
                       [active('b', 'B'), change('replace', ['a'], ['b']), change('retire', ['a'], [])],
                       [active('b', 'B'), change('replace', ['a'], ['other'])],
                       [active('b', 'B'), change('split', ['a'], ['b', 'b'])]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                transition(old, '2', events)
