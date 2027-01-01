import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'studio'))
from free_gpu_ledger_25d import PROVIDERS, totals

class TestLedger(unittest.TestCase):
    def test_totals_honest(self):
        t = totals()
        self.assertGreater(t['guaranteed_hours_day'], 12)
        self.assertLess(t['guaranteed_hours_day'], 13.5)
        self.assertEqual(t['target_hours_day'], 20)
        self.assertGreater(t['gap_hours_day'], 6)
    def test_no_circumvention(self):
        for p in PROVIDERS.values():
            self.assertNotIn('multi', p['automation'])
    def test_more_free_gpu_options(self):
        for k in ['lightning-ai-starter','saturn-cloud','inferless','groq-free','modal-starter','ovhcloud-trial']:
            self.assertIn(k, PROVIDERS)
        t=totals(); self.assertEqual(t['one_time_bonus_hours_estimate'],19)
        self.assertAlmostEqual(t['guaranteed_hours_day'],12.94,places=2)
    def test_hf_active_kaggle_pending(self):
        self.assertEqual(PROVIDERS['hf-zerogpu']['status'], 'attivo-verificato')
        self.assertEqual(PROVIDERS['kaggle']['status'], 'token-verificato')
        self.assertEqual(PROVIDERS['kaggle-sorella']['status'], 'token-verificato')
        self.assertEqual(PROVIDERS['kaggle-fratello']['status'], 'token-verificato')

if __name__ == '__main__':
    unittest.main()
