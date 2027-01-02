import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
import gpu_batch3_25d as b3
import free_gpu_ledger_25d as ledger
import free_ai_router_25d as router

class TestBatch3(unittest.TestCase):
    def test_tre_nodi_nuovi_in_ledger(self):
        for k in ["agnes-free", "amd-developer-cloud", "bytez-free"]:
            self.assertIn(k, ledger.PROVIDERS)
            self.assertEqual(ledger.PROVIDERS[k]["hours_day_guaranteed"], 0.0)
    def test_garantito_non_gonfiato(self):
        t = ledger.totals()
        self.assertAlmostEqual(t["guaranteed_hours_day"], 12.94, places=2)
        self.assertAlmostEqual(t["gap_hours_day"], 7.06, places=2)
        self.assertEqual(t["batch3_one_time_hours_estimate"], 50)
    def test_router_da_attivare_mai_scelti(self):
        for cap in ["immagine-benchmark", "video-i2v", "cervello",
                    "qa-multimodale", "upscale-interp"]:
            ids = [n["id"] for n in router.NODI[cap]]
            scelta = router.instrada(cap, router.RegistroQuote(
                percorso="/tmp/aion-batch3-quota-test.json"))
            self.assertNotIn(scelta["nodo"],
                             ["agnes-image-free", "agnes-video-free",
                              "agnes-text-free", "bytez-free",
                              "bytez-vision-free", "amd-mi300x"])
            self.assertTrue(ids)
    def test_guard_agnes(self):
        self.assertTrue(b3.agnes_puo_video(61, 0)[0])
        self.assertFalse(b3.agnes_puo_video(10, 0)[0])
        self.assertFalse(b3.agnes_puo_video(61, 24)[0])
    def test_bytez_e_amd(self):
        self.assertAlmostEqual(b3.bytez_ore_inferenza(), 3.86, places=2)
        self.assertFalse(b3.amd_scaduto(30))
        self.assertTrue(b3.amd_scaduto(31))
    def test_scartati_legali(self):
        for k in ["scigantic", "databricks-free", "nvidia-nim",
                  "github-models", "mistral-api"]:
            self.assertIn(k, b3.SCARTATI_BATCH3)

if __name__ == "__main__":
    unittest.main()
