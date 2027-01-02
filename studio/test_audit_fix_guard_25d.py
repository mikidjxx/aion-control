import os
import tempfile
import unittest
from datetime import datetime, timezone

from audit_fix_guard_25d import (
    LedgerQuote, RegistroManuale, VoceCoda, ci_manifest, copertura_h24,
    filtra_candidati, guard_commerciale, lingua_voce, normalizza_statistiche,
    prossima_voce,
)


class TestGuard(unittest.TestCase):
    def test_sconosciuto_fail_closed(self):
        self.assertFalse(guard_commerciale("nodo-nuovo-mai-visto")["ok"])

    def test_kaggle_modal_oracle_quandela_anyscale(self):
        for n in ("kaggle", "modal", "oracle", "quandela", "anyscale"):
            self.assertFalse(guard_commerciale(n)["ok"], n)
        self.assertTrue(guard_commerciale("kaggle", uso="test-interno")["ok"])

    def test_diritti_non_confermati_e_manuali(self):
        self.assertFalse(guard_commerciale("clod")["ok"])
        self.assertFalse(guard_commerciale("flow")["ok"])
        self.assertTrue(guard_commerciale("flow", automatico=False)["ok"])

    def test_router_filtrati(self):
        r = filtra_candidati(["kaggle", "modal", "wan", "sconosciuto"])
        self.assertEqual(r["ammessi"], ["wan"])
        self.assertEqual(len(r["scartati"]), 3)


class TestLedger(unittest.TestCase):
    def test_pool_zerogpu_condiviso_300(self):
        led = LedgerQuote()
        self.assertTrue(led.riserva("ltx", 156)["ok"])
        self.assertTrue(led.riserva("wan", 75)["ok"])
        self.assertTrue(led.riserva("z-image", 60)["ok"])
        self.assertFalse(led.riserva("qwen-image", 120)["ok"])  # residuo 9
        self.assertEqual(led.residuo("zerogpu"), 9)

    def test_negativi_e_sconosciuti_rifiutati(self):
        led = LedgerQuote()
        self.assertFalse(led.riserva("groq", -50)["ok"])
        self.assertFalse(led.riserva("groq", 0)["ok"])
        self.assertFalse(led.riserva("pool-ignoto", 1)["ok"])
        self.assertEqual(led.residuo("groq"), 90)

    def test_file_corrotto_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ledger.json")
            open(p, "w").write("{corrotto")
            led = LedgerQuote(p)
            self.assertEqual(led.residuo("groq"), 0)
            self.assertFalse(led.riserva("groq", 1)["ok"])

    def test_tesser_finito_non_rigenera(self):
        led = LedgerQuote()
        ora = datetime(2027, 1, 2, tzinfo=timezone.utc)
        domani = datetime(2027, 1, 3, tzinfo=timezone.utc)
        self.assertTrue(led.riserva("tesser-credito", 500, ora)["ok"])
        self.assertEqual(led.residuo("tesser-credito", domani), 0)

    def test_gemini_reset_pacifico_non_utc(self):
        led = LedgerQuote()
        # 2027-01-02 04:00 UTC = 2027-01-01 sera a Los Angeles
        ora = datetime(2027, 1, 2, 4, 0, tzinfo=timezone.utc)
        self.assertTrue(led.riserva("gemini", 400, ora)["ok"])
        dopo = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)  # mezzanotte Pacifico passata
        self.assertEqual(led.residuo("gemini", dopo), 400)

    def test_cloudflare_neurons_cap(self):
        led = LedgerQuote()
        self.assertTrue(led.riserva("cloudflare-workers-ai", 9000)["ok"])
        self.assertFalse(led.riserva("cloudflare-workers-ai", 1)["ok"])


class TestCodaStatsH24Voci(unittest.TestCase):
    def test_instagram_non_blocca(self):
        coda = [VoceCoda("1", "instagram"), VoceCoda("2", "youtube")]
        self.assertEqual(prossima_voce(coda).id, "2")

    def test_manuale_idempotente(self):
        r = RegistroManuale()
        self.assertTrue(r.segna_caricato_a_mano("v1", "youtube")["ok"])
        self.assertFalse(r.segna_caricato_a_mano("v1", "youtube")["ok"])

    def test_statistiche_oneste(self):
        s = normalizza_statistiche({"likes": 17, "videos": 11})
        self.assertIsNone(s["visualizzazioni"])
        self.assertIsNone(s["iscritti"])
        self.assertEqual(s["mi_piace"], 17)

    def test_h24_onesto(self):
        self.assertEqual(copertura_h24(False, 0.08)["ore_scoperte"], 23.92)
        self.assertEqual(copertura_h24(True, 0.08)["ore_coperte"], 24)
        self.assertFalse(copertura_h24(True, 1)["manuale_contato"])

    def test_voci_inglesi_default(self):
        self.assertEqual(lingua_voce(), "en")
        self.assertEqual(lingua_voce("italiano"), "it")
        self.assertEqual(lingua_voce("qualcosa"), "en")

    def test_ci_tutti_i_test(self):
        m = ci_manifest(["a", "b"])
        self.assertIn("discover", m["comando_python"])
        self.assertEqual(m["test_python_noti"], 2)


if __name__ == "__main__":
    unittest.main()
