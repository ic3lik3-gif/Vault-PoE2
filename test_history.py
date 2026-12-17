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
    def test_clear_across_leagues(self):
        for league in ['A','B']:
            run=Session()
            run.area(('MapWharf',79,33))
            self.db.save(league,run)
        self.assertEqual(self.db.count(),2)
        self.db.clear_all()
        self.assertEqual(self.db.count(),0)
        self.assertEqual(self.db.db.execute('SELECT COUNT(*) FROM map_runs').fetchone()[0],0)
        self.scan(1)
        self.assertEqual(self.db.count(),1)

    def test_clear_rollback(self):
        import sqlite3
        self.s.area(('MapWharf',79,33))
        self.scan(1)
        self.db.db.execute("CREATE TRIGGER blocked BEFORE DELETE ON runs BEGIN SELECT RAISE(ABORT,'blocked'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.db.clear_all()
        self.assertEqual(len(self.db.maps('L')),1)
        self.assertEqual(self.db.count(),1)

    def test_compare_weighted_rates_and_persist_labels(self):
        for i,seconds in enumerate([600,1200]):
            run=Session()
            run.area(('MapWharf',79,i))
            key=run.maps.active
            run.maps.leave()
            run.maps.runs[key].update(seconds=seconds,total=2)
            self.db.save('L',run)
            self.db.note(run.uid,key,'Ritual')
            self.db.save('L',run)
        group,=self.db.strategies('L')
        self.assertEqual((group['name'],group['maps'],group['rate']),('Ritual',2,8))
        self.assertFalse(self.db.strategies('Other'))
        self.db.clear_all()
        self.assertFalse(self.db.strategies('L'))
        self.assertEqual(self.db.db.execute('SELECT COUNT(*) FROM map_notes').fetchone()[0],0)

    def test_receipt(self):
        self.scan(1)
        self.scan(4)
        self.s.observe([],{'A':[2]},True)
        self.db.save('L',self.s)
        self.assertEqual(self.db.receipt(self.s.uid)['items']['A'],[4,3,0,0,8])
        self.s.observe([('A',1)],{'A':[2]},True)
        self.s.observe([],{'A':[2]},True)
        self.db.save('L',self.s)
        self.assertEqual(self.db.receipt(self.s.uid)['items']['A'],[5,3,0,1,10])
        self.db.remove(self.s.uid)
        self.assertIsNone(self.db.receipt(self.s.uid))

    def test_manual_correction_survives_autosave_and_undo(self):
        self.scan(1)
        self.s.area(('MapExample',79,42))
        key=self.s.maps.active
        self.s.observe([('A',1)],{'A':[2]},True)
        self.s.observe([('A',2)],{'A':[2]},True)
        self.s.observe([('A',1)],{'A':[2]},True)
        self.db.save('L',self.s)
        self.db.correct(self.s.uid,key,'A',1,2,receipt_time=self.s.receipt['time'])
        self.db.save('L',self.s)
        self.assertEqual(self.db.receipt(self.s.uid)['items']['A'],[1,1,0,0,2])
        self.assertEqual(self.db.list('L')[0]['total'],2)
        self.assertEqual(self.db.maps('L')[0]['total'],2)
        self.assertEqual(self.db.strategies('L')[0]['gross'],2)
        details,curve=self.db.detail(self.s.uid)
        self.assertEqual(details['A'],[1,2])
        self.assertEqual(curve[-1][1],2)
        self.db.undo(self.db.adjustments(self.s.uid,key)[0]['entry'])
        self.assertEqual(self.db.maps('L')[0]['total'],0)
        self.assertEqual(self.db.receipt(self.s.uid)['items']['A'][3],1)
        self.assertEqual(self.db.list('L')[0]['total'],0)
        self.db.correct(self.s.uid,key,'A',1,2)
        self.db.clear_all()
        self.assertFalse(self.db.adjustments(self.s.uid))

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
