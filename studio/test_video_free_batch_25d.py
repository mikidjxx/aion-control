import unittest
from studio.video_free_batch_25d import (
    ltx_guard, ltx_quota_costo, pacchetto_flow, pacchetto_vids,
    agente_guard, ESCLUSI, OVI)


class TestVideoFreeBatch(unittest.TestCase):
    def test_ltx_default_una_clip_giorno(self):
        self.assertEqual(ltx_quota_costo(78), 156)
        g = ltx_guard(host_registrato=True, keyframe_promossa=True)
        self.assertTrue(g["ok"]); self.assertEqual(g["clip_giorno_stimate"], 1)

    def test_ltx_guard_blocca(self):
        self.assertFalse(ltx_guard(auto_len=True)["ok"])
        self.assertFalse(ltx_guard(quota_residua=100)["ok"])
        self.assertFalse(ltx_guard(ricavi_annui_usd=10_000_000)["ok"])
        self.assertFalse(ltx_guard()["ok"])  # host non registrato

    def test_flow_manuale(self):
        p = pacchetto_flow("hamster waves", "The Hamster Waves")
        self.assertEqual(p["clip_giorno_max"], 5)
        self.assertIn("scraping/automazione UI", p["mai"])

    def test_vids_pool_scadenza(self):
        p = pacchetto_vids("portal fall", "Portal Fall")
        self.assertEqual(p["scadenza"], "2027-01-31")
        self.assertEqual(p["pool_clip"], 25)

    def test_agenti_licenze(self):
        self.assertFalse(agente_guard("n8n-community", "hosted-terzi")["ok"])
        self.assertFalse(agente_guard("dify-community", "hosted-terzi")["ok"])
        self.assertTrue(agente_guard("langgraph", "hosted-terzi")["ok"])
        self.assertTrue(agente_guard("google-adk")["ok"])

    def test_esclusi_e_ovi(self):
        self.assertIn("hunyuanvideo", ESCLUSI)
        self.assertEqual(OVI["vram_fp8_gb"], 24)


if __name__ == "__main__":
    unittest.main()
