import unittest
from timeline import Series,amount,precise

class ChartTests(unittest.TestCase):
    def test_hourly(self):
        s=Series([(0,0),(2,.75),(3600,1.25),(3601,3),(7300,4)],7500)
        self.assertEqual(list(s.intervals(3600)),[(0,3600,0,1.25),(3600,7200,1.25,3),(7200,7500,3,4)])
        self.assertEqual(s.at(3599.9),.75)
        self.assertEqual(s.at(3600),1.25)

    def test_every_change(self):
        s=Series([(0,0),(2,.25),(2,.5),(60,1)],3600)
        self.assertEqual(len(list(s.intervals(0))),3)
        self.assertEqual(s.at(2),.5)
        self.assertEqual(list(s.intervals(300))[-1],(3300,3600,1,1))
        self.assertEqual(len(list(s.intervals(3600))),1)

    def test_new(self):
        s=Series([],0)
        self.assertEqual(s.at(0),0)
        self.assertEqual(list(s.intervals(0)),[])
        self.assertEqual(list(s.intervals(3600)),[(0,0,0,0)])

    def test_values(self):
        self.assertEqual(amount(2.2),'2,20')
        self.assertEqual(amount(1000.0007513),'1.000,0007513')
        self.assertEqual(precise(3661.51),'01:01:01,51')
