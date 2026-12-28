"""Unit tests for procedural motion and timed actions."""
import unittest
from motion_library import motion
from action_timeline import actions
from rig2d import compile_rig

class Actions(unittest.TestCase):
    def test_jump(self):
        k=actions([[0,0,100,0],[2,0,100,0]],[{"kind":"jump","start":0,"end":2,"offset":[0,-40,0]}],2)
        self.assertAlmostEqual(k[24][2],60)
        self.assertAlmostEqual(k[-1][2],100)
    def test_combine(self):
        k=motion("run_leg",2)
        a=actions(k,[{"kind":"pulse","start":0,"end":2,"offset":[0,0,10]}],2)
        self.assertAlmostEqual(a[24][3]-k[24][3],10)
    def test_bad_event(self):
        with self.assertRaises(ValueError):
            actions([[0,0,0,0]],[{"kind":"jump","start":1,"end":0,"offset":[0,0,0]}],2)

if __name__=="__main__": unittest.main()
