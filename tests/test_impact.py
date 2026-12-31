"""Exercise the offline comparator with synthetic changes only."""
from copy import deepcopy
from hashlib import sha256
import subprocess
import sys
import unittest
from unittest.mock import patch

from commons_engine import Engine, encode, parse
from tools import impact
from tools.index import ROOT


def change(rows, key):
    row = deepcopy(rows[key])
    claim = row['claim']
    pair = parse(claim['value'].encode())
    pair['example'] = 'Synthetic witness'
    pair['right']['definition'] = 'Synthetic definition'
    claim.update(revision=2, conditions=['Test condition'], limitations=['Test exclusion'],
                 statement=impact.statement(pair), value=encode(pair).decode().strip())
    for edge in row['dependencies']:
        edge['claim']['revision'] = edge['revision'] = 2
    return row


class ImpactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.sources, cls.active, cls.cases = impact.baseline()

    def setUp(self):
        self.row = change(self.rows, 'q19')
        self.request = dict(report_sha256=impact.REPORT, changes=[self.row])

    def test_provisional_replay_and_retained_context(self):
        self.assertEqual(impact.projected(self.rows, self.sources), self.active['records'])
        original = encode(self.request)
        with patch.object(impact, 'Engine', wraps=Engine) as engines:
            report = impact.compare(self.request)
        self.assertEqual(original, encode(self.request))
        self.assertEqual(engines.call_count, 2)
        active, trial = (call.args[0] for call in engines.call_args_list)
        self.assertEqual(encode(active), encode(self.active))
        self.assertEqual((trial['dataset'], trial['edition']), ('cci-local-impact', '0.0.0-provisional'))
        self.assertNotEqual(trial['source'], active['source'])
        self.assertEqual(trial['rules'], active['rules'])
        self.assertEqual(trial['schema'], active['schema'])
        self.assertEqual(trial['evidence']['q19'], dict(active['evidence']['q19'],
                                                       revision='2', status='provisional'))
        self.assertEqual(report['mode'], 'provisional-impact')
        self.assertEqual(report['dependencies'], 62)
        self.assertEqual(report['revisions'][0]['after']['sha256'],
                         sha256(encode(self.row['claim'])).hexdigest())
        shared, single = report['senses']
        self.assertEqual(shared['label'], 'Concurrency')
        self.assertEqual(shared['retained'], [dict(claim='q29', revision=1, side='right')])
        self.assertEqual(shared['fields'], ['assumptions', 'bindings', 'examples', 'exclusions'])
        self.assertEqual(single['fields'], ['assumptions', 'bindings', 'definition', 'examples', 'exclusions'])
        self.assertEqual(report['cases']['total'], 50)
        self.assertEqual(report['cases']['changed'], [
            dict(index=5, operation='inspect', case='negative', changed=['value'], fields=single['fields']),
            dict(index=10, operation='compare', case='boundary', changed=['value'], fields=['examples'])])
        self.assertEqual(len(report['cases']['changed_evidence']), 26)
        self.assertTrue(all(r['claims'] == ['q19'] for r in report['cases']['changed_evidence']))
        for token in (b'Synthetic', b'Test exclusion', b'approval', b'"records"', b'"trace"'):
            self.assertNotIn(token, encode(report))

    def test_added_dependency_and_permutation(self):
        new = deepcopy(self.rows['q01']['dependencies'][0])
        new.update(id='q19-' + new['basis']['id'], claim=self.row['dependencies'][0]['claim'])
        self.row['dependencies'].append(new)
        self.request['changes'].append(change(self.rows, 'q04'))
        first = impact.compare(self.request)
        self.assertEqual(first['dependencies'], 63)
        added = [e for r in first['revisions'] for e in r['dependencies'] if e['before'] is None]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]['source'], new['basis'])
        self.assertEqual(added[0]['after']['revision'], 1)
        self.request['changes'].reverse()
        self.row['dependencies'].reverse()
        self.assertEqual(first, impact.compare(self.request))

    def test_wrong_selection_and_conflicting_shared_definition(self):
        for request in (dict(self.request, changes=[]), dict(self.request, report_sha256='0' * 64),
                        dict(self.request, extra=True), dict(self.request, changes=[self.row, self.row]),
                        dict(self.request, changes=[change(self.rows, 'q29')])):
            with self.assertRaises(impact.Rejected):
                impact.compare(request)
        claim = self.row['claim']
        pair = parse(claim['value'].encode())
        pair['left']['definition'] = 'Contradicts the shared identity'
        claim.update(statement=impact.statement(pair), value=encode(pair).decode().strip())
        with self.assertRaisesRegex(ValueError, 'conflicting identity'):
            impact.compare(self.request)

    def test_stale_or_unexpected_references(self):
        for mutate in (
            lambda c, d: c.update(revision=1), lambda c, d: c.update(revision=3),
            lambda c, d: c.update(statement='unrelated'), lambda c, d: c.update(conditions=[' ']),
            lambda c, d: c.update(corroboration_required=0), lambda c, d: c.update(approval=True),
            lambda c, d: c['scope'].update(edition='other'), lambda c, d: c['scope'].update(interpretation='x'),
            lambda c, d: d.pop(), lambda c, d: d.append(d[0]),
            lambda c, d: d[0].update(revision=1), lambda c, d: d[0].update(relation='opposition'),
            lambda c, d: d[0]['claim'].update(revision=1), lambda c, d: d[0]['claim'].update(id='q01'),
            lambda c, d: d[0]['basis'].update(revision=True), lambda c, d: d[0]['basis'].update(revision=2),
            lambda c, d: d[0]['basis'].update(id='../other'), lambda c, d: d[0]['basis'].update(kind='claim'),
            lambda c, d: d[0]['citation'].update(locator=''), lambda c, d: d[0]['citation'].update(modality='x'),
        ):
            row = deepcopy(self.row)
            mutate(row['claim'], row['dependencies'])
            with self.subTest(line=mutate.__code__.co_firstlineno), self.assertRaises(impact.Rejected):
                impact.validate_change(row, self.rows['q19'], self.sources)

    def test_identity_and_link_changes(self):
        for field, new in [('area', 'K1'), ('relation', 'related'), ('aliases', ['added']),
                           ('id', 'c-' + '0' * 32), ('label', 'different')]:
            claim = self.row['claim']
            pair = parse(change(self.rows, 'q19')['claim']['value'].encode())
            target = pair if field in ('area', 'relation') else pair['right']
            target[field] = new
            claim.update(statement=impact.statement(pair), value=encode(pair).decode().strip())
            with self.subTest(field=field), self.assertRaises(impact.Rejected):
                impact.validate_change(self.row, self.rows['q19'], self.sources)

    def test_baseline_pins_and_frozen_oracles(self):
        for key in ('REPORT', 'SOURCES', 'CASES', 'KNOWLEDGE'):
            with patch.object(impact, key, 'f' * 64), self.assertRaises(ValueError):
                impact.baseline()
        engine = Engine(self.active)
        for i, change_to in [(0, {'value': []}), (5, {'sha256': '0' * 64}), (0, {'status': 'qualified'})]:
            case = deepcopy(self.cases[i])
            case['expect'].update(change_to)
            with self.assertRaisesRegex(impact.Rejected, 'baseline case'):
                impact.case_changes(engine, engine, [case])

    def test_stdin_and_safe_errors(self):
        def run(raw, pin=None):
            return subprocess.run([sys.executable, '-B', '-m', 'tools.impact',
                                   '--sha256', pin or sha256(raw).hexdigest()],
                                  input=raw, cwd=ROOT, capture_output=True)

        raw = encode(self.request)
        result = run(raw)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse(result.stdout)['request_sha256'], sha256(raw).hexdigest())
        for bad, pin in [(raw, '0' * 64), (b'x' * (impact.MAX_BYTES + 1), None),
                         (b'{"secret":1,"secret":2}', None), (b'{"secret":1e4}', None)]:
            failed = run(bad, pin)
            self.assertEqual((failed.returncode, failed.stdout), (2, b''))
            self.assertNotIn(b'secret', failed.stderr)
            self.assertNotIn(b'Traceback', failed.stderr)
