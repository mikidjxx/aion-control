"""Test ciclo 1 arena: shot list/gate, scala GLB, transizioni, acting."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arena_cycle1_25d as c1


class TestArenaCycle1(unittest.TestCase):
    def test_shotlist_gate_superato(self):
        self.assertEqual(c1.validate_shotlist(), [])

    def test_scala_arena(self):
        self.assertAlmostEqual(c1.ARENA_SCALA_SCENA, 42.0 / 180.0, places=6)
        self.assertAlmostEqual(c1.ARENA_SCALA_SCENA, 0.2333, places=3)

    def test_rapporto_altezze(self):
        self.assertAlmostEqual(c1.RIVALE_ALTEZZA_M / c1.AION_ALTEZZA_M, 1.615, places=3)

    def test_apparent_px_shot2(self):
        # Shot 2: 24mm, Z=14m -> Aion 238px, rivale 384px (shot list Agente 2)
        self.assertAlmostEqual(c1.apparent_px(2.6, 14.0, 24), 238, delta=2)
        self.assertAlmostEqual(c1.apparent_px(4.2, 14.0, 24), 384, delta=2)

    def test_eyeline(self):
        self.assertAlmostEqual(c1.eyeline_deg(6.0), 15.0, delta=2.5)
        self.assertGreater(c1.eyeline_deg(2.2), c1.eyeline_deg(6.0))

    def test_transizioni(self):
        self.assertEqual(len(c1.TRANSIZIONI_VFX), 6)
        self.assertAlmostEqual(sum(t["durata_s"] for t in c1.TRANSIZIONI_VFX), 6.0)
        self.assertEqual(c1.VFX_QA["frame_congelati_pct"], 0.0)

    def test_facial_beats(self):
        beats = [b["beat"] for b in c1.FACIAL_ACTING_BEATS]
        self.assertEqual(beats[0], "neutro")
        self.assertIn("ruggito-dorato", beats)
        self.assertEqual(beats[-1], "vittoria")

    def test_glb_audit(self):
        self.assertEqual(c1.GLB_V002["aion"]["tris"], 24552)
        self.assertEqual(c1.GLB_V002["texture"], 0)
        self.assertTrue(c1.PROOF_ROTTI_NOTI)


if __name__ == "__main__":
    unittest.main()
