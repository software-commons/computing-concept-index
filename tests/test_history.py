"""Historical replay on actual evidence and isolated synthetic transitions."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from commons_engine import encode
from tools.history import replay, snapshot, transition
from tools.index import ROOT, read


def claim(key, predicate, **value):
    return dict(id=key, revision=1, predicate=predicate, value=encode(value).decode())


def active(uid, label):
    return claim('pair-' + uid, 'contrast', left=dict(id=uid, label=label),
                 right=dict(id='other', label='Other'))


def change(kind, before, after):
    return claim('event-' + kind, 'lineage', change=kind, before=before, after=after)


def pinned(root):
    release = read(root / 'sces/publication.json')['release']
    path = root / 'sces/releases' / release / 'qualification.json'
    return path, sha256(path.read_bytes()).hexdigest()


class HistoryTest(unittest.TestCase):
    def test_actual_snapshot(self):
        path, digest = pinned(ROOT)
        original = {p: p.read_bytes() for p in (ROOT / 'registry').rglob('*.json')}
        edition, claims = snapshot(path, digest)
        self.assertEqual(edition, read(path)['dataset_version'])
        self.assertEqual(claims, [row['claim'] for row in read(path.with_name('claims.json'))])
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

    def test_archived_and_current_order(self):
        archived = pinned(ROOT / 'history/1.0.0')
        current = pinned(ROOT)
        self.assertEqual(replay([archived, current]), replay([current]))
        with self.assertRaisesRegex(ValueError, 'chronological'):
            replay([current, archived])

    def variant(self, **fields):
        # Exercise replay with a freshly hashed local copy, outside the registry.
        path, _ = pinned(ROOT)
        report = read(path)
        report.pop('previous_report', None)
        report.update(dataset_version='0', **fields)
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        copy = Path(temp.name) / 'qualification.json'
        copy.with_name('claims.json').write_bytes(path.with_name('claims.json').read_bytes())
        copy.write_bytes(encode(report))
        return copy, sha256(copy.read_bytes()).hexdigest()

    def test_evaluation_time(self):
        for stamp in [None, 0, '2026-2-01T12:00:00Z', '2026-02-29T12:00:00Z',
                      '2026-12-29T12:00:00.1Z', '2026-12-29T12:00:00+00:00']:
            with self.subTest(stamp=stamp), self.assertRaisesRegex(ValueError, 'evaluated_at'):
                replay([self.variant(evaluated_at=stamp)])

    def test_predecessor_and_same_second(self):
        archived = pinned(ROOT / 'history/1.0.0')
        first = read(archived[0])
        link = dict(path=f"sces/releases/{first['release']}/qualification.json", sha256=archived[1])
        tied = self.variant(evaluated_at=first['evaluated_at'], previous_report=link)
        self.assertEqual(replay([archived, tied]), replay([tied]))
        earlier = self.variant(evaluated_at='2026-12-29T06:31:47Z', previous_report=link)
        unlinked = self.variant(evaluated_at=first['evaluated_at'])
        for other in [earlier, unlinked]:
            with self.subTest(other=other), self.assertRaisesRegex(ValueError, 'chronological'):
                replay([archived, other])
        with self.subTest(order='forward link'), self.assertRaisesRegex(ValueError, 'previous_report'):
            replay([earlier, archived])
        for bad in [None, dict(link, path='sces/releases/other/qualification.json'),
                    dict(link, sha256='0' * 64)]:
            with self.subTest(link=bad), self.assertRaisesRegex(ValueError, 'previous_report'):
                replay([archived, self.variant(previous_report=bad)])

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
