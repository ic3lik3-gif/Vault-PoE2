import unittest
import numpy as np
from session import Session
from vision import tracked, BagReads

light='Omen of Light'
echo='Omen of Abyssal Echoes'
items={light:[9.73,'','Ritual'],echo:[2.8,'','Ritual'],'Essence':[1,'','Essences']}
rows=[(light,1,154,88,.951,70),(echo,4,154,158,.948,70)]

class Deposits(unittest.TestCase):
    def setUp(self):
        self.bag=BagReads()
        self.s=Session()
        self.grid=np.zeros((352,844,3),np.uint8)

    def send(self,batch):
        for result in self.bag.feed(1,batch,self.grid,True,True):
            self.s.observe(result,items,True)

    def test_filter(self):
        full=rows+[('Essence',1)]
        self.assertEqual(tracked(full,items,True),rows)
        self.assertEqual(tracked(full,items),full)

    def test_quick_batch(self):
        self.s.observe([],items,False)
        for batch in [rows,rows[1:],[],[],rows,rows,[],[]]:self.send(batch)
        self.assertEqual(self.s.gained,{light:1,echo:4})
        self.assertEqual(self.s.withdrawn,{light:1,echo:4})
        self.assertEqual(self.s.deposited,{light:2,echo:8})
        self.assertAlmostEqual(self.s.total(),20.93)

    def test_starting_bag(self):
        self.send(rows)
        self.send([])
        self.assertEqual(self.s.deposited,{light:1,echo:4})
        self.assertFalse(self.s.gained)

    def test_covered(self):
        self.send(rows)
        self.grid[:]=65
        self.send([])
        self.send([])
        self.assertFalse(self.s.deposited)

    def test_partial(self):
        self.s.observe(rows,items,False)
        self.s.observe([('Unknown',1)],items,True,empty={(2,1)})
        self.assertEqual(self.s.deposited,{light:1})
        self.s.observe([],items,True)
        self.assertEqual(self.s.deposited,{light:1,echo:4})

    def test_mid_map_start(self):
        self.s.area(('MapWharf',79,123))
        self.s.area(('HideoutCanal',60,1))
        self.send(rows)
        self.send(rows)
        self.assertEqual(self.s.total(),0)
        self.send(rows[1:])
        self.send([])
        self.send(rows)
        self.send(rows)
        self.send([])
        self.assertEqual(self.s.estimated,{light:1,echo:4})
        self.assertEqual(self.s.estimated,self.s.gained)
        self.assertEqual(self.s.receipt['items'][echo][:4],[8,0,4,4])
        self.assertAlmostEqual(self.s.maps.runs['MapWharf-123']['total'],20.93)

    def test_no_estimate_for_known_withdrawal(self):
        from collections import Counter
        self.s.area(('MapWharf',79,123))
        self.s.observe(rows,items,True,Counter({echo:4}))
        self.s.observe([],items,True)
        self.assertEqual(self.s.gained,{light:1})

    def test_no_estimate_after_next_map(self):
        self.s.area(('MapWharf',79,123))
        self.s.observe(rows,items,False)
        self.s.area(('MapCenotes',79,456))
        self.s.observe([],items,True)
        self.assertFalse(self.s.gained)

    def test_no_estimate_when_disabled(self):
        self.s.area(('MapWharf',79,123))
        self.s.observe(rows,items,True,recover=False)
        self.s.observe([],items,True,recover=False)
        self.assertFalse(self.s.gained)

    def test_no_estimate_for_existing_baseline(self):
        self.s.observe(rows,items,False)
        self.s.area(('MapWharf',79,123))
        self.s.observe([],items,True)
        self.assertFalse(self.s.gained)
