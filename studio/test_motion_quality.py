import unittest
import numpy as np
from quality_motion import compare
class QualityMotion(unittest.TestCase):
    def test_pure_camera_pan_vs_independent_subject(self):
        rng=np.random.default_rng(42)
        a=rng.integers(30,170,(120,96),dtype=np.uint8)
        b=np.roll(a,5,axis=1)
        p=compare(a,b)
        self.assertTrue(p["reliable"]);self.assertEqual(p["camera_dx"],5)
        self.assertLess(p["residual"],.02)
        c=b.copy();c[45:80,40:65]=240
        m=compare(a,c,roi=(.35,.3,.75,.75))
        self.assertTrue(m["reliable"]);self.assertGreater(m["residual"],.05)
        self.assertGreater(m["subject_roi_residual"],.3)
    def test_unreliable_large_translation(self):
        a=np.random.default_rng(2).integers(0,255,(100,96),dtype=np.uint8)
        self.assertFalse(compare(a,np.roll(a,30,axis=1))["reliable"])
if __name__=="__main__":unittest.main()
