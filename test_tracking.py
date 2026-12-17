from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from history import History
from maps import Tail
from session import Session
from shortcuts import bindings

class Tracking(unittest.TestCase):
    def test_log(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'Client.txt'
            p.write_bytes(b'ignored\n')
            tail=Tail(p)
            self.assertEqual(tail.poll(),[])
            with p.open('ab') as f:
                f.write(b'[DEBUG Client 123] Generating level 79 area "MapRustbowl" with seed 345')
            self.assertFalse(tail.poll())
            with p.open('ab') as f:f.write(b'\n')
            self.assertEqual(tail.poll(),[('MapRustbowl',79,345)])
            self.assertFalse(tail.poll())

    def test_transfers(self):
        s=Session()
        items={'Orb':[1]}
        s.observe([],items,False)
        s.observe([('Orb',8)],items,True,Counter(Orb=6))
        s.observe([('Orb',10)],items,True)
        s.observe([],items,True)
        s.observe([],items,False)
        s.observe([('Orb',1)],items,True,strict=True)
        self.assertEqual(s.total(),2)
        self.assertEqual(s.deposited['Orb'],10)
        self.assertEqual(s.withdrawn['Orb'],9)

    def test_history(self):
        s=Session()
        h=History(':memory:')
        self.addCleanup(h.db.close)
        items={'Orb':[1]}
        s.observe([],items,False)
        zone=('MapAridPlains',79,555)
        with patch('maps.time.monotonic',return_value=1):s.area(zone)
        with patch('maps.time.monotonic',return_value=20):
            s.area(('Abyss_Depths3',79,66))
            s.area(zone)
            s.area(('HideoutCanal',60,1))
        with patch('maps.time.monotonic',return_value=40):
            s.observe([('Orb',5)],items,False)
            s.observe([('Orb',7)],items,False)
            s.area(zone)
            h.save('L',s)
            h.save('L',s)
        row,=h.maps('L')
        self.assertEqual((row['visits'],row['seconds'],row['total']),(2,19,5))
        self.assertFalse(h.maps('other'))
        h.remove(s.uid)
        self.assertFalse(h.maps('L'))

    def test_keys(self):
        self.assertFalse(bindings({}))
        self.assertEqual(bindings({'pause':'Ctrl+Shift+A'}),{'pause':(6,65)})
        with self.assertRaises(ValueError):bindings({'pause':'a'})
        with self.assertRaises(ValueError):bindings({'pause':'F2','overlay':'f2'})
