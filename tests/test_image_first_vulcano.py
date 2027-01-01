import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import image_first_25d as I  # noqa: E402
import vulcano_dino_race as V  # noqa: E402


class TestImageFirst(unittest.TestCase):
    def test_registry_statuses(self):
        q = I.qa()
        self.assertTrue(q["ok"])
        self.assertIn("musicgen", q["avoid"])
        self.assertIn("kokoro-tts", q["usable"])
        self.assertIn("hf-wan-r3gm", q["automatable"])

    def test_route_and_quota_fallback(self):
        self.assertEqual(I.route("image-gen"), "hf-zimage-turbo")
        self.assertEqual(I.route("keyshot-i2v", quota_exhausted=True),
                         "kaggle")
        self.assertEqual(I.route("montage"), "internal-edit")

    def test_quality_gate_rejects_flat(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (720, 1280), (120, 180, 220))
        d = ImageDraw.Draw(im)
        d.ellipse([200, 300, 520, 620], fill=(255, 200, 120))
        im.save("/tmp/aion-flat-test.png")
        q = I.image_quality("/tmp/aion-flat-test.png")
        self.assertFalse(q["film_grade"])

    def test_pollinations_pacing_url(self):
        c = I.PollinationsClient(state_path="/tmp/aion-poll-test.json")
        self.assertIn("image.pollinations.ai", c.url("cute dino race"))
        self.assertGreaterEqual(c.min_interval, 45)

    def test_reference_pack(self):
        p = I.reference_pack(["a.png"], "env.png", ["k1.png"], "style")
        roles = [r["role"] for r in p["refs"]]
        self.assertEqual(roles, ["identity", "environment", "keyframe"])


class TestVulcano(unittest.TestCase):
    def test_beats_and_packages(self):
        self.assertEqual(V.qa()["beats"], 9)
        pkgs = V.keyshot_packages([f"p{i}.png" for i in range(9)])
        self.assertEqual(len(pkgs), 8)
        self.assertEqual(pkgs[-1]["beat"], "vittoria")
        self.assertIn("no text", pkgs[0]["prompt"])

    def test_timeline_duration(self):
        tl = V.timeline()
        self.assertAlmostEqual(tl[-1]["t1"], 17.4, places=1)


if __name__ == "__main__":
    unittest.main()
