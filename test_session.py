import unittest
from unittest.mock import patch
from session import Session, de, compact

class Tracker(unittest.TestCase):
    def setUp(self):
        self.s=Session()
    def scan(self,q,stash=False,price=.5):
        self.s.observe([('A',q)] if q else [],{'A':[price]},stash)
    def test_income(self):
        with patch('session.time.monotonic',return_value=100):
            self.scan(10)
            self.scan(10)
            self.scan(12)
            self.scan(12,price=10)
        with patch('session.time.monotonic',return_value=1900):
            self.assertEqual(self.s.rate(),2)
            self.s.suspend()
        with patch('session.time.monotonic',return_value=3000):
            self.scan(25)
            self.assertEqual(self.s.total(),1)
            self.assertEqual(self.s.seconds(),1800)
    def test_stash(self):
        self.scan(1)
        self.scan(3)
        self.scan(3,True)
        self.scan(0,True)
        self.scan(4,True)
        self.scan(4)
        self.assertEqual(self.s.total(),1)
        self.scan(5)
        self.assertEqual(self.s.total(),1.5)
    def test_missing_and_repeat(self):
        self.scan(10)
        self.scan(0)
        self.scan(10)
        self.assertEqual(self.s.total(),0)
    def test_numbers(self):
        self.assertEqual(de(51.658),'51,658')
        self.assertEqual(de(11600.7,2),'11.600,70')
        self.assertEqual(compact(.00002),'0,00002')
        self.assertEqual(de(12345,0),'12.345')
