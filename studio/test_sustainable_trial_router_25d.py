import unittest
from sustainable_trial_router_25d import SustainableTrialRouter, simulate, FORBIDDEN

class TestSustainable(unittest.TestCase):
    def test_guard_commerciale_e_vietati(self):
        r = SustainableTrialRouter()
        for cap in r.arms:
            for ora in range(24):
                nodo, _ = r.choose(cap, ora, uso_commerciale=True, job_index=0)
                self.assertNotIn("clod", nodo or "")
                self.assertFalse(any(f in (nodo or "") for f in FORBIDDEN))
                self.assertNotEqual(nodo, "flow-manuale")

    def test_try_solo_finestre_e_quota(self):
        r = SustainableTrialRouter()
        tipi = [r.choose("cervello", ora, job_index=0)[1] for ora in range(24)]
        self.assertLessEqual(tipi.count("try"), 6)
        self.assertEqual(r.choose("cervello", 16, job_index=0)[1], "produzione")

    def test_promozione_e_rollback(self):
        r = SustainableTrialRouter()
        for _ in range(5):
            r.record("audio", "piper-locale", 99)
            r.record("audio", r.champion["audio"], 40)
        self.assertEqual(r.champion["audio"], "piper-locale")

    def test_simulazione_adattiva_vince(self):
        s = simulate(days=30)
        self.assertGreater(s["qualita_media_adattiva"], s["qualita_media_fissa"])
        self.assertLess(s["try"] / s["job"], 0.2)
        self.assertTrue(s["eventi"])

    def test_fallback_locale_mai_scoperto(self):
        r = SustainableTrialRouter()
        for arms in r.arms.values():
            for a in arms:
                a.usato_oggi = 10**9
        for cap in r.arms:
            nodo, _ = r.choose(cap, 12)
            self.assertIsNotNone(nodo)

if __name__ == "__main__":
    unittest.main()
