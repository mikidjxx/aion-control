import unittest
from youtube_research_25d import (VIDEOS, REJECTED_HYPE, hype_guard,
                                  plan_15min, npr_pass_plan, comfyui_plan,
                                  split_solve_schedule)


class TestYouTubeResearch(unittest.TestCase):
    def test_registry_verified(self):
        self.assertGreaterEqual(len(VIDEOS), 7)
        for v in VIDEOS:
            self.assertTrue(v["url"].startswith("https://www.youtube.com/"))
            self.assertTrue(v["official_check"])
            self.assertNotIn("quandela", v["lesson"].lower())

    def test_hype_rejected(self):
        self.assertGreaterEqual(len(REJECTED_HYPE), 7)
        self.assertFalse(hype_guard("unlimited free video, VPN reset limit")["allowed"])
        self.assertFalse(hype_guard("MiniMax H3 workflow")["allowed"])
        self.assertTrue(hype_guard("Ztoryc storyboard export")["allowed"])

    def test_plan_15min(self):
        p = plan_15min()
        self.assertEqual(p["shots"], 180)
        self.assertEqual(p["hero_gpu_shots"] + p["cpu_layout_shots"], 180)
        self.assertIn("animatic timed to scratch audio", p["gates"])

    def test_npr_passes(self):
        n = npr_pass_plan("sh001")
        self.assertIn("line_mask_grease_pencil", n["passes"])
        self.assertEqual(n["format"], "OpenEXR multilayer")

    def test_comfyui_vram(self):
        self.assertIsNone(comfyui_plan(0)["local"])
        self.assertIn("Wan 2.2 TI2V-5B", comfyui_plan(8)["route"])
        self.assertIn("LTX-2.5", comfyui_plan(24)["route"])

    def test_split_solve_vs_exact(self):
        r = split_solve_schedule()
        self.assertLessEqual(r["split_solve_classical"], r["exact_optimum"])
        self.assertGreaterEqual(r["split_solve_classical"], r["random_2000_best"] - 5)
        self.assertLessEqual(r["gap_pct"], 15)


if __name__ == "__main__":
    unittest.main()
