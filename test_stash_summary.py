import unittest
from stash_summary import summarize

class SummaryTests(unittest.TestCase):
    def test_merge_and_subtabs(self):
        tabs={'a':dict(when=10,rows=[('Orb',2),('Orb',3),('Unknown',7)]),
              'b':dict(when=14,page='Rune/3',rows=[('Orb',4),('Idol',1),('Removed',0)])}
        s=summarize(tabs)
        self.assertEqual(s['sources']['Orb'],{'a':5,'b':4})
        self.assertEqual([(r[0],r[1],r[4]) for r in s['rows']],[('Orb',9,2),('Idol',1,1)])
        self.assertEqual(s['unknown'],1)
        self.assertEqual(s['when'],14)
        self.assertEqual(tabs['a']['rows'][0],('Orb',2))

    def test_empty(self):
        self.assertEqual(summarize({})['rows'],[])
