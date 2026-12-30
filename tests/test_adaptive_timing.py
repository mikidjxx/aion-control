import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
from audio_timing import fit_pauses

class AdaptiveTiming(unittest.TestCase):
    def test_short_timing(self):
        pauses=fit_pauses(0,[3]*5,[True]*5,minimum=15,maximum=20)
        self.assertAlmostEqual(sum(pauses)+2.8,17.8)
    def test_legacy_rejects_short(self):
        with self.assertRaisesRegex(ValueError,"too_short"):
            fit_pauses(0,[3]*5,[True]*5)
    def test_short_pacing_adjustment(self):
        pauses=fit_pauses(0,[2.3]*5,[True]*5,minimum=15,maximum=20)
        self.assertTrue(15<=sum(pauses)+2.8<=20)
if __name__=="__main__":
    unittest.main()
