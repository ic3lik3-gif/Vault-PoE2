import json
import unittest
import confidence
from session import Session


def row(qty, name='Divine Orb', score=.95, x=42):
    return [name, qty, x, 90, score, 70]


class ConfidenceTests(unittest.TestCase):
    def test_split_reorder_and_small_changes(self):
        tab = {'rows': [row(100)]}
        confidence.update(tab, [row(50, x=72), row(51)])
        self.assertFalse(confidence.issues(tab))
        self.assertFalse(confidence.suspicious(1, 9))
        self.assertTrue(confidence.suspicious(210, 105))

    def test_missing_and_reappearing(self):
        tab = {'rows': [row(1), row(11, 'Chaos Orb')]}
        confidence.update(tab, [row(11, 'Chaos Orb')])
        self.assertEqual(confidence.issues(tab)['qty:Divine Orb'][:4], (None, 'Divine Orb', 1, 0))
        confidence.update(tab, [row(1), row(11, 'Chaos Orb')])
        self.assertFalse(confidence.issues(tab))

    def test_repeat_reload_accept_then_new_change(self):
        tab = {'rows': [row(1184)]}
        for _ in range(2):
            confidence.update(tab, [row(184)])
            tab = json.loads(json.dumps(tab))
            self.assertEqual(confidence.issues(tab)['qty:Divine Orb'][2:4], (1184,184))
        confidence.accept(tab, 'qty:Divine Orb')
        confidence.update(tab, [row(184)])
        self.assertFalse(confidence.issues(tab))
        confidence.update(tab, [row(1184)])
        self.assertTrue(confidence.issues(tab))

    def test_reviewed_icon_expires(self):
        tab = {'rows': [row(2, score=.85)]}
        confidence.accept(tab, next(iter(confidence.issues(tab))))
        confidence.update(tab, [row(2, score=.85)])
        self.assertFalse(confidence.issues(tab))
        confidence.update(tab, [row(3, score=.85)])
        self.assertTrue(confidence.issues(tab))
        confidence.update(tab, [row(2, score=.85)])
        self.assertTrue(confidence.issues(tab))

    def test_unknown_edited_and_threshold(self):
        tab = {'rows': [row(2, score=-1), row(4, score=.87), row(1, 'Unknown')]}
        self.assertEqual([x[-1] for x in confidence.issues(tab).values()], ['Unknown icon'])

    def test_inventory_weakest_match_and_clear(self):
        s = Session()
        items = {'Divine Orb': [1, '', 'Currency']}
        s.observe([row(1, score=.84), row(2, x=112)], items, False)
        self.assertEqual(s.uncertain, {'Divine Orb': .84})
        self.assertEqual(s.current['Divine Orb'], 3)
        s.observe([row(3)], items, False)
        self.assertFalse(s.uncertain)
