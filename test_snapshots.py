import copy
import unittest
from unittest.mock import Mock, patch
import numpy as np
from vision import record, recover_idols

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.badge = np.random.default_rng(4).integers(0,256,(30,100,3),dtype=np.uint8)
        self.tabs = {}
        self.rows = [('Cat Idol',1,373,308,.828,70),('Unknown',2,463,416,.673,70)]

    def test_skip_empty_and_unknown(self):
        for rows in ([], self.rows[1:]):
            self.assertIsNone(record(self.tabs,self.badge,rows,page='Rune/3'))
        self.assertEqual(self.tabs,{})

    def test_keep_last_valid_scan(self):
        record(self.tabs,self.badge,self.rows,page='Rune/3')
        saved=copy.deepcopy(self.tabs)
        for rows in ([],self.rows[1:]):
            self.assertIsNone(record(self.tabs,self.badge,rows,page='Rune/3'))
            self.assertEqual(self.tabs,saved)

    def test_recover_only_unedited_unknowns(self):
        self.rows[0]=('Manual',7,373,308,-1,70)
        key=record(self.tabs,self.badge,self.rows,page='Rune/3')
        sc=Mock(items={'Panther Idol':[.03,'icon','Idols']})
        sc.scan.return_value=[('Cat Idol',1,373,308,.828,70),('Panther Idol',2,463,416,.901,70)]
        with patch('pathlib.Path.is_file',return_value=True), patch('vision.cv.imread',return_value=np.zeros((846,846,3),np.uint8)), patch('vision.page_id',return_value='Rune/3'):
            self.assertTrue(recover_idols(self.tabs,sc))
            self.assertFalse(recover_idols(self.tabs,sc))
        self.assertEqual(self.tabs[key]['rows'][0][:2],('Manual',7))
        self.assertEqual(self.tabs[key]['rows'][1][:2],['Panther Idol',2])
