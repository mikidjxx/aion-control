import json
import unittest
from pathlib import Path

from studio.arena_cycle2_25d import ARENA, COMFY_DIR, QA_DIR, RENDER_MASSIMO, SOCIAL, comfy_workflows, load_qa


class Ciclo2Test(unittest.TestCase):
    def test_invarianti_arena(self):
        self.assertAlmostEqual(ARENA["scala_rivale_su_aion"], 1.615, places=3)
        self.assertEqual(ARENA["megalodonte_quantita"], 1)
        self.assertEqual(ARENA["aion_dente_oro"], 1)
        self.assertFalse(ARENA["testo_in_scena"])

    def test_tutti_json_qa_validi(self):
        files = list(QA_DIR.glob("*.json"))
        self.assertGreaterEqual(len(files), 20)
        for f in files:
            json.loads(f.read_text(encoding="utf-8"))

    def test_gate_vfx_e_strati_passano(self):
        self.assertEqual(load_qa("aion-vfx09-transitions-reali-gate-report.json")["fail"], 0)
        self.assertEqual(load_qa("aion-agente2-spec-strati-gate-report.json")["fail"], 0)

    def test_dataset_guard_9_su_9(self):
        guard = load_qa("aion-identity-dataset-v2-guard.json")
        self.assertEqual((guard["passed"], guard["total"]), (9, 9))

    def test_glb_v003_texture_presenti(self):
        report = load_qa("aion-agente1-c2-glb-v003-report.json")
        for personaggio in ("aion", "rivale", "megalodonte"):
            self.assertGreater(report[personaggio]["textures"], 0)

    def test_cinque_workflow_comfy(self):
        self.assertEqual(len(comfy_workflows()), 5)
        for name in comfy_workflows():
            json.loads((COMFY_DIR / name).read_text(encoding="utf-8"))

    def test_zero_spend_e_vietati(self):
        self.assertEqual(RENDER_MASSIMO["spesa"], 0)
        self.assertIn("MiniMax H3", RENDER_MASSIMO["vietati_italia"])
        self.assertEqual(len(SOCIAL["buffer_canali"]), 3)


if __name__ == "__main__":
    unittest.main()
