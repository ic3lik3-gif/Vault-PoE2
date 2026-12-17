import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from history import History,rate
from session import Session

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'runs.db'
        self.db=History(self.path)
        self.s=Session()
    def tearDown(self):
        self.db.db.close()
        self.temp.cleanup()
    def scan(self,q,price=2):
        self.s.observe([('A',q)],{'A':[price]},False)
        self.db.save('L',self.s)
    def test_idle(self):
        self.db.save('L',self.s)
        self.assertEqual(self.db.list('L'),[])
    def test_reload_and_frozen_value(self):
        self.scan(1)
        self.scan(4)
        self.db.rename(self.s.uid,'Maps')
        self.scan(5,1)
        self.db.db.close()
        self.db=History(self.path)
        self.assertEqual(len(self.db.list('L')),1)
        row=self.db.list('L')[0]
        self.assertEqual(row['label'],'Maps')
        self.assertEqual(row['total'],7)
        details,curve=self.db.detail(row['id'])
        self.assertEqual(details,{'A':[4,7]})
        self.assertEqual([p[1] for p in curve],[0,6,7])
    def test_duration(self):
        with patch('session.time.monotonic',return_value=100):
            self.scan(0)
        with patch('session.time.monotonic',return_value=1900):
            self.scan(2)
            self.s.suspend()
        with patch('session.time.monotonic',return_value=2900):
            self.db.save('L',self.s)
        row=self.db.list('L')[0]
        self.assertEqual(rate(row['total'],row['seconds']),8)
    def test_separate_leagues_and_export(self):
        self.scan(5)
        self.scan(6)
        first=self.s.uid
        self.s.__init__()
        self.s.observe([],{},False)
        self.db.save('HC',self.s)
        self.assertNotEqual(first,self.s.uid)
        self.assertEqual(len(self.db.list('HC')),1)
        self.assertEqual(len(self.db.list('L')),1)
        p=self.path.with_suffix('.csv')
        self.db.export('L',p)
        self.assertIn(';2,000000;',p.read_text(encoding='utf-8-sig'))
        self.db.remove(first)
        self.assertFalse(self.db.list('L'))
        self.assertEqual(len(self.db.list('HC')),1)
