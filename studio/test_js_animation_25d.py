import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from js_animation_25d import (BACKENDS, cubic_bezier, demo_tracks,
                              export_lottie, export_three, export_waapi,
                              guard_track, sample_timeline, site_snippet)


class JsAnimationTest(unittest.TestCase):
    def test_backends_and_licenses(self):
        self.assertEqual(BACKENDS["lottie"]["license"], "MIT")
        self.assertEqual(BACKENDS["three"]["license"], "MIT")
        self.assertIn("No Charge", BACKENDS["gsap"]["license"])
        self.assertEqual(BACKENDS["gsap"]["levels"], ["site-ui"])

    def test_gsap_guard_engine_vs_site_ui(self):
        track = {"name": "x", "backend": "gsap", "keyframes": [
            {"t": 0, "values": {"opacity": 0}}]}
        self.assertTrue(guard_track(track, purpose="engine"))
        self.assertFalse(guard_track(track, purpose="site-ui"))

    def test_layout_props_rejected(self):
        track = {"name": "x", "keyframes": [
            {"t": 0, "values": {"width": 100, "translateX": 5}}]}
        problems = guard_track(track)
        self.assertTrue(any("width" in p for p in problems))

    def test_bezier_endpoints_and_monotonic(self):
        self.assertAlmostEqual(cubic_bezier(0, .22, 1, .36, 1), 0, places=5)
        self.assertAlmostEqual(cubic_bezier(1, .22, 1, .36, 1), 1, places=5)
        vals = [cubic_bezier(x / 20, .22, 1, .36, 1) for x in range(21)]
        self.assertEqual(vals, sorted(vals))

    def test_deterministic_export(self):
        a = sample_timeline(demo_tracks(), 2.0, fps=60)
        b = sample_timeline(demo_tracks(), 2.0, fps=60)
        self.assertEqual(a["frames"], b["frames"])
        self.assertEqual(len(a["frames"]), 121)
        self.assertFalse(a["problems"])

    def test_character_moves_more_than_environment(self):
        demo = sample_timeline(demo_tracks(), 2.0, fps=60)
        self.assertFalse(demo["env_only"])
        self.assertGreater(demo["char_energy"], 10 * demo["env_energy"])

    def test_waapi_transform_opacity_only(self):
        out = export_waapi(demo_tracks()[0])
        for kf in out["keyframes"]:
            self.assertIn("translate(", kf["transform"])
            self.assertIn("opacity", kf)
        self.assertEqual(out["options"]["duration"], 2000)

    def test_lottie_and_three_exports(self):
        tracks = demo_tracks()
        lottie = export_lottie(tracks, 2.0)
        self.assertEqual(lottie["fr"], 60)
        self.assertEqual(len(lottie["layers"]), len(tracks))
        three = export_three(tracks)
        self.assertEqual(len(three["tracks"]), len(tracks))
        self.assertEqual(three["tracks"][0]["times"][0], 0.0)

    def test_site_snippet_reduced_motion(self):
        snippet = site_snippet()
        self.assertIn("prefers-reduced-motion", snippet)
        self.assertIn("IntersectionObserver", snippet)
        self.assertIn("requestAnimationFrame", snippet)
        self.assertIn(".animate(", snippet)
        self.assertNotIn("width", snippet.split("AION_REDUCED")[1]
                         .split("aionIO")[0])


if __name__ == "__main__":
    unittest.main()
