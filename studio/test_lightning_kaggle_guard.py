import sys, unittest
sys.path.insert(0, "studio")
import free_gpu_ledger_25d as L
import free_ai_router_25d as R

class TestLightningKaggleGuard(unittest.TestCase):
    def test_kaggle_non_commerciale(self):
        for k in ("kaggle","kaggle-sorella","kaggle-fratello"):
            self.assertIn("VIETATO", L.PROVIDERS[k]["uso_commerciale"])
    def test_totale_commerciale_esclude_kaggle(self):
        t=L.totals()
        self.assertEqual(t["guaranteed_hours_day"],12.94)
        self.assertEqual(t["guaranteed_commercial_hours_day"],0.08)
    def test_lightning_prima_di_kaggle(self):
        for cap in ("video-i2v","immagine-benchmark","upscale-interp"):
            ids=[n["id"] for n in R.NODI[cap]]
            li=[i for i,x in enumerate(ids) if x.startswith("lightning")][0]
            ki=[i for i,x in enumerate(ids) if x.startswith("kaggle")][0]
            self.assertLess(li,ki,cap)
    def test_router_commerciale_salta_kaggle(self):
        # forza quota HF esaurita: commerciale non deve cadere su Kaggle
        reg=R.RegistroQuote(percorso="/tmp/aion-test-quota.json",
                            tetti_minuti_giorno={"hf-flux":0.0,"wan-zerogpu":0.0,
                                                 "ltx25-zerogpu":0.0})
        r=R.instrada("video-i2v",registro=reg,uso="commerciale")
        self.assertFalse(str(r["nodo"]).startswith("kaggle"))
        self.assertTrue(any("guard commerciale" in x["motivo"] for x in r["scartati"]))
    def test_lightning_zero_crediti_mai_auto(self):
        self.assertEqual(L.PROVIDERS["lightning-ai-starter"]["status"],"collegato-zero-crediti")
        nodo=[n for n in R.NODI["video-i2v"] if n["id"]=="lightning-wan"][0]
        self.assertFalse(R.nodo_attivo(nodo))
if __name__=="__main__":
    unittest.main()
