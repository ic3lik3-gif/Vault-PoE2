import unittest
from history import History
from wealth import Wealth,DAY,stale_tabs,delta_text

class WealthTests(unittest.TestCase):
    def setUp(self):
        self.h=History(':memory:')
        self.addCleanup(self.h.db.close)
        self.w=Wealth(self.h.db)

    def test_previous_schema(self):
        db=self.h.db
        db.execute('ALTER TABLE wealth ADD COLUMN liquid REAL')
        db.execute("INSERT INTO wealth (league,at,total,liquid) VALUES ('L',1,20,5)")
        self.w.record('L',2,21,2,0,0)
        self.assertEqual([r['total'] for r in self.w.samples('L')],[20,21])

    def test_stale_boundary_and_rescan(self):
        tabs={'a':{'when':10},'b':{'when':11}}
        self.assertEqual(stale_tabs(tabs,10+DAY),{'a'})
        tabs['a']['when']=10+DAY
        self.assertFalse(stale_tabs(tabs,10+DAY))

    def test_quotes(self):
        self.assertEqual(self.w.quotes('L',10,{'A':[2]}),(None,{}))
        self.assertEqual(self.w.quotes('L',20,{'A':[1]}),(10,{'A':-50}))
        self.assertEqual(self.w.quotes('L',20,{'A':[1]}),(10,{'A':-50}))
        self.assertEqual(self.w.quotes('L',DAY+20,{'A':[3],'B':[5]}),(20,{'A':200}))
        self.assertEqual(self.w.quotes('Other',DAY+20,{'A':[3]}),(None,{}))
        self.assertEqual(delta_text(None),'—')
        self.assertEqual(delta_text(-2.2),'↓ 2,20%')

    def test_history(self):
        self.w.record('L',10,0,0,0,0)
        self.assertFalse(self.w.samples('L'))
        for t in (11,12,3611):self.w.record('L',t,3,1,0,0)
        self.w.record('L',3612,4,1,0,0)
        self.w.record('L',3613,4,1,1,0)
        self.h.clear_all()
        self.assertEqual([r['at'] for r in self.w.samples('L')],[11,3611,3612,3613])
        self.assertEqual(len(self.w.samples('L',3612)),2)
        self.assertFalse(self.w.samples('Other'))
