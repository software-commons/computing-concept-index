import json
import unittest
from pathlib import Path


class Governance(unittest.TestCase):
    def test_pins(self):
        baseline = 'ab26f278422772f2d9e5d4dd016407d14372a710'
        digest = '14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce'
        adoption = json.loads(Path('sces/adoption.json').read_bytes())
        self.assertEqual(adoption['repository'], 'software-commons/computing-concept-index')
        self.assertEqual(adoption['policy_sha256'], digest)
        self.assertEqual(Path('.github/workflows/sces-ci.yml').read_text().count(baseline), 2)
        for pin in (baseline, digest):
            self.assertIn(pin, Path('AGENTS.md').read_text(encoding='utf8'))
        for predicate in adoption['predicates'].values():
            self.assertTrue(predicate['targeted_review'])
            self.assertEqual(predicate['scope_dimensions'], ['edition', 'interpretation'])

    def test_no_unreviewed_selection(self):
        # Replace with pinned production qualification when a report exists.
        self.assertFalse(Path('sces/publication.json').exists())
        self.assertFalse(Path('knowledge/knowledge.json').exists())
