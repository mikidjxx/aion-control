import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import free_ai_router_25d as router
import free_gpu_ledger_25d as ledger

class TestFreeAiRouter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registro = router.RegistroQuote(
            percorso=str(Path(self.tmp.name) / "quota.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_provider_esistono_nel_ledger(self):
        for nodi in router.NODI.values():
            for nodo in nodi:
                if nodo["provider"] not in (None, "interno"):
                    self.assertIn(nodo["provider"], ledger.PROVIDERS)

    def test_video_sceglie_ltx_hero(self):
        # host LTX registrato/verificato 2027-01-02: hero shot primo
        r = router.instrada("video-i2v", self.registro)
        self.assertEqual(r["nodo"], "ltx25-zerogpu")
        self.assertFalse(r["esecuzione"])

    def test_quota_esaurita_passaggio_fallback(self):
        wan = [n for n in router.NODI["video-i2v"] if n["id"]=="wan-zerogpu"][0]
        ltx = [n for n in router.NODI["video-i2v"] if n["id"]=="ltx25-zerogpu"][0]
        self.registro.registra(ltx)  # 2.6 = tetto hero LTX
        self.registro.registra(wan)
        self.registro.registra(wan)  # 2 x 1.25 = tetto 2.5 min
        # Default commerciale: Kaggle escluso dai termini non commerciali.
        r = router.instrada("video-i2v", self.registro)
        self.assertIsNone(r["nodo"])
        self.assertTrue(any("guard commerciale" in s["motivo"]
                            for s in r["scartati"]))
        # Solo test interno: Kaggle torna fallback pianificabile.
        r = router.instrada("video-i2v", self.registro,
                            uso="test-interno")
        self.assertEqual(r["nodo"], "kaggle-wan")
        self.assertTrue(any(s["nodo"] == "wan-zerogpu"
                            for s in r["scartati"]))

    def test_nodi_da_attivare_mai_scelti(self):
        # batch no-carta: CF Workers AI (binding esistente) e' primo;
        # sambanova da-attivare mai scelto; gemini verificato live
        r = router.instrada("cervello", self.registro)
        self.assertEqual(r["nodo"], "cf-workers-ai")
        ids = [n["id"] for n in router.NODI["cervello"]]
        self.assertIn("gemini-free", ids)
        for nodo in router.NODI["cervello"] + router.NODI["video-i2v"]:
            if nodo["id"] in ("sambanova-free",
                              "anyscale-burst"):
                self.assertFalse(router.nodo_attivo(nodo))

    def test_gemini_multimodale_attivo(self):
        gemini = [n for n in router.NODI["cervello"]
                  if n["id"] == "gemini-free"][0]
        self.assertTrue(router.nodo_attivo(gemini))
        r = router.instrada("qa-multimodale", self.registro)
        self.assertEqual(r["nodo"], "gemini-free")

    def test_guard_neurons_cloudflare(self):
        ok, _ = router.cf_puo_chiamare(0, 500, 400)
        self.assertTrue(ok)
        ok, motivo = router.cf_puo_chiamare(8_990, 500, 400)
        self.assertFalse(ok)
        self.assertIn("guard Neurons", motivo)
        self.assertLess(router.NEURONS_TETTO_AION,
                        router.NEURONS_GRATIS_GIORNO)

    def test_immagine_benchmark_non_bozza(self):
        r = router.instrada("immagine-benchmark", self.registro)
        self.assertEqual(r["nodo"], "hf-flux")

    def test_capacita_sconosciuta(self):
        with self.assertRaises(ValueError):
            router.instrada("musica", self.registro)

    def test_stato_completo(self):
        s = router.stato(self.registro)
        self.assertIn("totali_ledger", s)
        self.assertIn("zero spese", s["regola"])
        for capacita in router.NODI:
            self.assertIn(capacita, s["catene"])

    def test_audit3_stati_veri_lightning_zero_clod_vaaya_qbraid(self):
        # Lightning wallet 0: mai scelto, testo quota non stale.
        for capacita, nodi in router.NODI.items():
            for n in nodi:
                self.assertNotIn("5 crediti signup", n["quota"])
                if str(n.get("provider") or "").startswith("lightning"):
                    self.assertFalse(router.nodo_attivo(n), n["id"])
                    self.assertIn("wallet 0", n["quota"])
        attivi = {n["id"] for nodi in router.NODI.values() for n in nodi
                  if router.nodo_attivo(n)}
        for nid in ("clod-free", "clod-cervello", "vaaya-free", "vaaya-tts-en",
                    "gemini-free", "tesser-free-credit", "qbraid-sim-free"):
            self.assertIn(nid, attivi)
        self.assertNotIn("clod-video-free", attivi)  # video free non provato


if __name__ == "__main__":
    unittest.main()
