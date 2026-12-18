import copy
import unittest
from unittest.mock import Mock, patch
import numpy as np
from vision import numbers, record, recover_unknowns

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
            self.assertTrue(recover_unknowns(self.tabs,sc))
            self.assertFalse(recover_unknowns(self.tabs,sc))
        self.assertEqual(self.tabs[key]['rows'][0][:2],('Manual',7))
        self.assertEqual(self.tabs[key]['rows'][1][:2],['Panther Idol',2])

    def test_quad_labels(self):
        image=np.zeros((180,140,3),np.uint8)
        for y in (14,49,84):
            image[y:y+10,88:90]=255
            image[y+1,86:88]=255
        self.assertEqual(numbers(image,0,quad=True),[[86,y,1] for y in (14,49,84)])
        self.assertEqual(numbers(image,0,bag=True),[])

    def test_saved_expedition_stack(self):
        key=record(self.tabs,self.badge,self.rows)
        original=self.tabs[key]['when']
        sc=Mock(items={'Verisium':[.01,'icon','Verisium']})
        sc.scan.return_value=[('Verisium',2,463,416,.93,70)]
        with patch('pathlib.Path.is_file',return_value=True), patch('vision.cv.imread',return_value=np.zeros((846,846,3),np.uint8)), patch('vision.page_id',return_value=''):
            self.assertTrue(recover_unknowns(self.tabs,sc))
        self.assertEqual(self.tabs[key]['rows'][1][:2],['Verisium',2])
        self.assertEqual(self.tabs[key]['when'],original)
