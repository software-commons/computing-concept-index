"""Reconcile the two CCI-1 assessments with their own frozen inputs offline."""
from collections import Counter, defaultdict
import unittest

from commons_engine import Engine, parse
from jsonschema import Draft202012Validator, ValidationError
from tools.history import checked, snapshot
from tools.index import ROOT, read, verify_registry

REGISTRY = ROOT / 'registry'
SNAPSHOTS = REGISTRY / 'coverage/snapshots'
ARCHIVE = ROOT / 'history/1.0.0'
INITIAL = SNAPSHOTS / '2026-12-29.json'
FOLLOW_UP = SNAPSHOTS / '2026-12-29-follow-up.json'
INVERSE = {'contrast': 'contrast', 'specializes': 'narrower', 'related': 'related',
           'prerequisite': None, 'synonym': 'synonym'}


def frozen(root, release, digest):
    path = root / 'sces/releases' / release / 'qualification.json'
    report = checked(path, digest)
    selection = checked(root / 'sces/publication.json', report['selection_sha256'])
    _, claims = snapshot(path, digest)
    return selection, claims


class CoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = read(ROOT / 'schemas/domain/coverage.json')
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema)
        cls.original = frozen(ARCHIVE, 'cci-v1-0',
                              '989b91bffca9de261c4ba2aea28e58f11cf64ed2ada9ab042904d8b9093a5581')
        cls.revised = frozen(ROOT, 'cci-v1-0-1',
                             '06884fd543a4b3809d836ed83bc6254be88cc2abc37019f26cb7c00d916eab0e')

    def check_assessment(self, data, frozen_inputs, records):
        self.validator.validate(data)
        selection, claims = frozen_inputs
        self.assertEqual(data['date'], selection['research_cutoff'][:10])
        self.assertEqual(data['exclusions'], selection['exclusions'])
        self.assertEqual(data['limits'], selection['limitations'])
        self.assertEqual(data['claims'], [ref['id'] for ref in selection['claims']])
        bindings, edges, questions = defaultdict(list), [], []
        for claim in claims:
            key = claim['id']
            pair = parse(claim['value'].encode())
            left, right, kind = pair['left']['id'], pair['right']['id'], pair['relation']
            questions.append([key, left, right])
            for side in ('left', 'right'):
                bindings[pair[side]['id']].append(dict(claim=key, revision=claim['revision'], side=side))
            edges.append((left, kind, right, [key]))
            if INVERSE[kind]:
                edges.append((right, INVERSE[kind], left, [key]))

        initial = selection['dataset_version'] == '1.0.0'
        register = read(ROOT / 'research/questions.json')
        self.assertEqual(questions, register[:len(claims)] if initial else register)
        self.assertEqual(data['identities'], len(bindings))
        self.assertCountEqual([row['id'] for row in records], list(bindings))
        projected = [(row['id'], link['relation'], link['id'], link['evidence'])
                     for row in records for link in row['links']]
        self.assertEqual(sorted(projected), sorted(edges), 'directed links or evidence')
        counts = Counter(kind for _, kind, _, _ in edges)
        self.assertEqual(data['questions'], counts['contrast'] // 2)
        self.assertEqual(data['additional_specializations'], counts['specializes'])

        if initial:
            # Admission decisions predate q30 and q31. Their reasons do not type edges.
            candidates = REGISTRY / 'candidates'
            self.assertEqual(set(candidates.rglob('*.json')), {candidates / f'{uid}.json' for uid in bindings})
            for uid, refs in bindings.items():
                row = read(candidates / f'{uid}.json')
                self.assertEqual((row['id'], row['campaign'], row['decision']), (uid, data['campaign'], 'admit'))
                self.assertEqual(row['bindings'], refs)
        else:
            verify_registry(ROOT, {uid: dict(id=uid, kind='sense', state='active', bindings=refs)
                                   for uid, refs in bindings.items()})
            self.assertEqual(claims[:len(self.original[1])], self.original[1])
            added = len(claims) - len(self.original[1])
            self.assertEqual(data['admitted_new_relations'], added)
            self.assertEqual(data['unresolved'], [
                'Synonym between distinct senses lacks bidirectional substitution evidence.'])
            self.assertEqual(data['relation_questions'], added + len(data['unresolved']))
            self.assertEqual(data['directed_edges'], {kind: counts[kind] for kind in (*INVERSE, 'narrower')})

    def test_snapshots_and_current_copy(self):
        original = checked(INITIAL, '9bd1f514401ea80a07efbdb9ce9f70d7d66c8a94e1e470cc201793e978996146')
        revised = checked(FOLLOW_UP, '35a397846db798b8c6657d39d618959979baabb925be21619f846d8d9f939222')
        self.assertEqual((REGISTRY / 'coverage/current.json').read_bytes(), FOLLOW_UP.read_bytes())
        self.check_assessment(original, self.original, read(ARCHIVE / 'knowledge/knowledge.json')['records'])
        self.check_assessment(revised, self.revised, read(ROOT / 'knowledge/knowledge.json')['records'])

    def test_invalid_shapes(self):
        first, later = read(INITIAL), read(FOLLOW_UP)
        edges = later['directed_edges']
        for invalid in (dict(first, unresolved=later['unresolved']), dict(first, extra=True),
                        dict(first, claims=[*first['claims'][:-1], 'q30']),
                        dict(first, claims=['q02', *first['claims'][1:]]), dict(later, limits=[' ']),
                        dict(later, claims=[*later['claims'][:-1], 'q32']),
                        dict(later, identities=True), dict(later, directed_edges=dict(edges, synonym=-1)),
                        dict(later, directed_edges=dict(edges, inverse=1)),
                        dict(later, directed_edges={k: v for k, v in edges.items() if k != 'synonym'}),
                        {k: v for k, v in later.items() if k != 'unresolved'}):
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                self.validator.validate(invalid)

    def test_stale_counts_and_reversed_link(self):
        later = read(FOLLOW_UP)
        records = read(ROOT / 'knowledge/knowledge.json')['records']
        for change in (dict(questions=29), dict(relation_questions=2), dict(identities=58),
                       dict(unresolved=['No synonyms exist.']), dict(admitted_new_relations=3),
                       dict(claims=later['claims'][::-1]), dict(exclusions=later['exclusions'][1:]),
                       dict(directed_edges=dict(later['directed_edges'], related=1, prerequisite=2))):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                self.check_assessment(dict(later, **change), self.revised, records)
        # The aggregate counts survive an erroneous reversal of q31.
        source, link = next((row, edge) for row in records for edge in row['links']
                            if edge['relation'] == 'prerequisite')
        target = next(row for row in records if row['id'] == link['id'])
        source['links'].remove(link)
        target['links'].append(dict(link, id=source['id']))
        with self.assertRaisesRegex(AssertionError, 'directed links'):
            self.check_assessment(later, self.revised, records)

    def test_operation_policy(self):
        doc = read(ROOT / 'knowledge/knowledge.json')
        cases = read(ROOT / 'knowledge/cases.json')
        self.assertEqual({case['operation'] for case in cases}, set(doc['rules']['operations']))
        engine = Engine(doc)
        for case in cases:
            result = engine.run(case['operation'], **case['inputs'])
            self.assertEqual(result['trace'][0]['evidence']['protocol']['status'], 'policy')
            self.assertEqual(result['status'], case['expect']['status'])
            self.assertIn(result['status'], ('unqualified', 'unresolved', 'conflicting'))
