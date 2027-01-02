"""Cablaggio guard/ledger audit nei router esistenti (audit PR #464)."""
import unittest

from audit_fix_guard_25d import LedgerQuote, autorizza_chiamata, canonico
import brain_router_25d as brain
import free_cpu_router_25d as cpu
import gpu_orchestrator_25d as gpu
import image_node_router_25d as img


class TestCanonico(unittest.TestCase):
    def test_alias_router(self):
        self.assertEqual(canonico("hf-zerogpu-wan"), "hf-zerogpu")
        self.assertEqual(canonico("kaggle-cpu"), "kaggle")
        self.assertEqual(canonico("modal-starter"), "modal")
        self.assertEqual(canonico("oracle-arm"), "oracle")
        self.assertEqual(canonico("interno-vm"), "locale")
        self.assertEqual(canonico("gemini-free"), "gemini")

    def test_autorizza_blocca_e_riserva(self):
        led = LedgerQuote()
        self.assertFalse(autorizza_chiamata("kaggle", quantita=1,
                                            ledger=led)["ok"])
        self.assertFalse(autorizza_chiamata("nodo-mai-visto",
                                            quantita=1, ledger=led)["ok"])
        ok = autorizza_chiamata("hf-zerogpu-ltx", quantita=156, ledger=led)
        self.assertTrue(ok["ok"])
        self.assertEqual(led.residuo("zerogpu"), 144)
        # pool condiviso: Wan 75 ok, secondo LTX no (144-75=69 < 156)
        self.assertTrue(autorizza_chiamata("wan", quantita=75,
                                           ledger=led)["ok"])
        self.assertFalse(autorizza_chiamata("ltx", quantita=156,
                                            ledger=led)["ok"])


class TestGpuOrchestrator(unittest.TestCase):
    def test_route_commerciale_senza_kaggle_modal(self):
        orch = gpu.Orchestrator(ledger=gpu.QuotaLedger("/tmp/gw.json"),
                                configured={"internal-cpu", "hf-zerogpu-wan",
                                            "kaggle", "modal-starter"})
        chain = orch.route(orch.submit("keyshot-i2v"))
        self.assertNotIn("kaggle", chain)
        self.assertNotIn("modal-starter", chain)
        self.assertIn("internal-cpu", chain)

    def test_run_next_riserva_prima_e_blocca_quota(self):
        led = LedgerQuote()
        led.riserva("zerogpu", 300)  # pool pieno
        orch = gpu.Orchestrator(ledger=gpu.QuotaLedger("/tmp/gw2.json"),
                                configured={"internal-cpu", "hf-zerogpu-wan"},
                                audit_ledger=led)
        orch.submit("keyshot-i2v")
        chiamato = []
        out = orch.run_next({"hf-zerogpu-wan": lambda j: chiamato.append(1),
                             "internal-cpu": lambda j: "locale"})
        self.assertEqual(chiamato, [])  # mai chiamato: guard prima
        self.assertEqual(out["job"].provider, "internal-cpu")
        self.assertTrue(any("guard" in a["result"]
                            for a in out["job"].attempts))


class TestCpuBrainImage(unittest.TestCase):
    def test_cpu_oracle_kaggle_bloccati_commerciale(self):
        r = cpu.route("encode")
        self.assertEqual(r["provider"], "interno-vm")
        motivi = {s["provider"]: s["status"] for s in r["skipped"]}
        self.assertEqual(motivi.get("kaggle-cpu"), "guard-audit")
        self.assertEqual(motivi.get("oracle-arm"), "guard-audit")
        # test-interno: Kaggle ammesso dal guard (resta non attivo)
        r2 = cpu.route("encode", uso="test-interno")
        self.assertNotIn("guard-audit",
                         [s["status"] for s in r2["skipped"]
                          if s["provider"] == "kaggle-cpu"])

    def test_brain_riserva_pool(self):
        led = LedgerQuote()
        env = {"GROQ_API_KEY": "x", "AION_GROQ_FREE_VERIFIED": "true"}
        r = brain.route("storyboard", env, audit_ledger=led)
        self.assertEqual(r["provider"], "groq")
        self.assertEqual(led.residuo("groq"), 89)

    def test_image_kaggle_scartato_commerciale(self):
        piano = img.pianifica("criceto astronauta", refs=["ref.png"],
                              quota_seconds_left=0)
        scartati = {s["nodo"] for s in piano["scartati"]}
        self.assertIn("kaggle-klein4b-lora", scartati)


if __name__ == "__main__":
    unittest.main()
