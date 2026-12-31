import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
from PIL import Image
import photography_25d as ph
import aion_text_to_video_25d as t2v

class TestPhoto(unittest.TestCase):
    def setUp(self): self.img = Image.new("RGB", (180, 320), (200, 120, 80))
    def test_lenses(self):
        self.assertGreater(ph.LENSES["fisheye8"].fov_deg, ph.LENSES["tele135"].fov_deg)
        self.assertGreater(ph.LENSES["portrait50"].dof_strength, ph.LENSES["wide14"].dof_strength)
    def test_rigs(self):
        for rig in ph.RIGS:
            p = ph.rig_pose(rig, 0.5, 2.0); self.assertIn("zoom", p)
        self.assertGreater(ph.rig_pose("crash_zoom", 1.9, 2.0)["zoom"], 1.5)
    def test_film_and_cartoon(self):
        for look in ph.FILM_LOOKS:
            self.assertEqual(ph.apply_film(self.img, look, seed=1).size, self.img.size)
        for preset in ph.CARTOON_PRESETS:
            self.assertEqual(ph.cartoonize(self.img, preset).size, self.img.size)
    def test_nvidia_honest(self):
        s = ph.nvidia_status()
        self.assertIn("gpu_present", s); self.assertIn("dlss", s)
        if not s["gpu_present"]:
            self.assertFalse(s["nvenc_usable"]); self.assertIn("equivalente", s["dlss"])
    def test_gate_strict(self):
        bad = dict(motion_mean=8.0, fps=60, frozen_pct=0, low_pct=0, shots_per_min=17.5, camera_path=5)
        self.assertFalse(ph.dynamism_verdict(bad)["pass"])  # Ep.5 vecchio respinto
        good = dict(motion_mean=12.79, fps=60, frozen_pct=0, low_pct=0, shots_per_min=23, camera_path=40)
        self.assertTrue(ph.dynamism_verdict(good)["pass"])
    def test_t2v_mechanisms(self):
        plan = t2v.decompose("astronauta sul pianeta Lumache Turbo, niente voci")
        self.assertEqual(len(plan.shots), 7)
        self.assertFalse(plan.audio["voices"])
        self.assertTrue(any("NVIDIA DLSS" in c[0] for c in t2v.COMPARABLE_TOOLS))
        self.assertFalse(t2v.qa_segments(plan, dict(motion_mean=5, frozen_pct=9, low_pct=9))["pass_"])

if __name__ == "__main__":
    unittest.main()
