"""Test pipeline painted 2.5D: chroma, manifest, easing, render demo, QA."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import painted_pipeline_25d as pp
from PIL import Image, ImageDraw


def synthetic_sheet(path):
    """Foglio chroma verde con 4 pose finte in griglia 2x2."""
    img = Image.new("RGB", (900, 640), (0, 255, 0))
    d = ImageDraw.Draw(img)
    colors = [(255, 79, 163), (255, 209, 26), (38, 183, 255), (109, 40, 217)]
    for i, c in enumerate(colors):
        x, y = 90 + (i % 2) * 430, 70 + (i // 2) * 300
        d.ellipse([x, y, x + 220, y + 220], fill=c)          # corpo
        d.ellipse([x + 60, y - 40, x + 160, y + 60], fill=c)  # testa
    img.save(path)
    return path


class EasingTest(unittest.TestCase):
    def test_endpoints_exact(self):
        for name, fn in pp.EASINGS.items():
            self.assertAlmostEqual(fn(0), 0.0, places=9, msg=name)
            self.assertAlmostEqual(fn(1), 1.0, places=9, msg=name)

    def test_anticipation_and_overshoot(self):
        self.assertLess(min(pp.ease_in_back(t / 20) for t in range(21)), -0.05)
        self.assertGreater(max(pp.ease_out_back(t / 20) for t in range(21)),
                           1.05)
        curve = [pp.ease_in_out_back(t / 40) for t in range(41)]
        self.assertLess(min(curve), 0)
        self.assertGreater(max(curve), 1)

    def test_squash_preserves_volume(self):
        for squash in (-0.3, 0.0, 0.25, 0.5):
            sx, sy = pp.squash_factors(squash)
            self.assertAlmostEqual(sx * sy, 1.0, places=6)

    def test_settle_impulse_decays(self):
        self.assertEqual(pp.settle_impulse(0), 0.0)
        self.assertGreater(abs(pp.settle_impulse(0.1)), 0.01)
        self.assertLess(abs(pp.settle_impulse(1.5)), 0.001)


class ChromaTest(unittest.TestCase):
    def test_cutout_count_and_alpha(self):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = synthetic_sheet(Path(tmp) / "sheet.png")
            keyed = pp.chroma_key(Image.open(sheet))
            sprites = pp.split_sprites(keyed)
            self.assertEqual(len(sprites), 4)
            for img, _bbox in sprites:
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.getpixel((0, 0))[3], 0)       # bordo via
                cx, cy = img.width // 2, img.height // 2
                self.assertGreater(img.getpixel((cx, cy))[3], 200)  # pieno

    def test_despill_removes_green_fringe(self):
        img = Image.new("RGB", (200, 200), (0, 255, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([40, 40, 160, 160], fill=(255, 209, 26))
        keyed = pp.chroma_key(img)
        # Nessun pixel semitrasparente deve restare verde saturo.
        import numpy as np
        a = np.asarray(keyed).astype(int)
        edge = (a[:, :, 3] > 10) & (a[:, :, 3] < 250)
        if edge.any():
            excess = a[:, :, 1] - np.maximum(a[:, :, 0], a[:, :, 2])
            self.assertLess(int(excess[edge].max()), 60)

    def test_make_assets_manifest_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = synthetic_sheet(Path(tmp) / "sheet.png")
            out = Path(tmp) / "assets"
            result = pp.make_assets(sheet, out, "hamster",
                                    pose_names=["idle", "run1", "run2",
                                                "victory"])
            self.assertEqual(sorted(result["poses"]),
                             ["idle", "run1", "run2", "victory"])
            lib = pp.AssetLibrary(out)
            self.assertTrue(lib.has_character("hamster"))
            self.assertEqual(lib.poses("hamster"),
                             ["idle", "run1", "run2", "victory"])
            sprite = lib.sprite("hamster", "run2")
            self.assertIsNotNone(sprite)
            self.assertEqual(sprite.mode, "RGBA")
            # Alias: run -> run1
            self.assertIsNotNone(lib.sprite("hamster", "run"))
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertIn("hamster", manifest["characters"])

    def test_manifest_dict_file_schema_and_plates(self):
        """Schema asset esistenti: pose {file,w,h}, plate sotto "plates"."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sprites" / "duck").mkdir(parents=True)
            (root / "plates").mkdir()
            Image.new("RGBA", (60, 80), (255, 209, 26, 255)).save(
                root / "sprites" / "duck" / "run.png")
            Image.new("RGBA", (320, 240), (109, 40, 217, 255)).save(
                root / "plates" / "arena.png")
            (root / "manifest.json").write_text(json.dumps({
                "version": 1,
                "characters": {"duck": {"poses": {
                    "run": {"file": "sprites/duck/run.png", "w": 60,
                            "h": 80}}}},
                "plates": {"arena-x": {"file": "plates/arena.png"}}}))
            lib = pp.AssetLibrary(root)
            self.assertIsNotNone(lib.sprite("duck", "run1"))  # alias
            self.assertIsNotNone(lib.plate("arena", "mid"))   # unico plate
            self.assertIsNotNone(lib.plate("arena", "far"))   # derivato
            self.assertIsNone(lib.plate("arena", "near"))

    def test_env_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {pp.ENV_ASSETS: tmp}):
                self.assertEqual(pp.default_assets_path(), Path(tmp))


class TimelineCameraTest(unittest.TestCase):
    def test_arc_apex_and_pose_blend(self):
        keys = [{"t": 0, "pose": "idle", "x": 0.2, "y": 0.9, "arc": 0.2,
                 "ease": "linear", "blend": 0.2},
                {"t": 1, "pose": "jump", "x": 0.8, "y": 0.9}]
        mid = pp.sample_timeline(keys, 0.5)
        self.assertAlmostEqual(mid["x"], 0.5, places=6)
        self.assertAlmostEqual(mid["y"], 0.7, places=6)  # apice arco
        self.assertAlmostEqual(pp.sample_timeline(keys, 0.95)["blend_u"], 0.75)
        self.assertEqual(pp.sample_timeline(keys, 2)["pose"], "jump")

    def test_spring_camera_converges_without_overshoot_explosion(self):
        cam = pp.SpringCamera(0, 0, 1.0)
        for _ in range(90):
            pos = cam.step(1 / 30, (0.1, 0.0, 1.2))
        self.assertAlmostEqual(pos[0], 0.1, places=3)
        self.assertAlmostEqual(pos[2], 1.2, places=3)


class RenderTest(unittest.TestCase):
    def test_demo_render_short_clip_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty_lib = pp.AssetLibrary(Path(tmp) / "niente")
            scene = pp.demo_scene(width=320, height=180, duration=0.5)
            out = Path(tmp) / "demo.mp4"
            result = pp.render_scene(scene, out, empty_lib)
            self.assertEqual(result["frames"], 15)  # 0.5s a 30fps
            self.assertTrue(out.is_file() and out.stat().st_size > 1000)
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-count_frames", "-select_streams",
                 "v:0", "-show_entries", "stream=nb_read_frames",
                 "-of", "csv=p=0", str(out)],
                capture_output=True, text=True)
            if probe.returncode == 0 and probe.stdout.strip():
                self.assertEqual(int(probe.stdout.strip()), 15)

    def test_qa_scores_on_procedural_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty_lib = pp.AssetLibrary(Path(tmp) / "niente")
            scene = pp.demo_scene(width=320, height=180, duration=1.0)
            scores = pp.qa_scene(scene, Path(tmp) / "sheet.png", samples=4,
                                 library=empty_lib)
            self.assertTrue(scores["non_blank"], scores)
            self.assertTrue(scores["palette_ok"], scores)
            self.assertTrue((Path(tmp) / "sheet.png").is_file())

    def test_motion_blur_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene = pp.demo_scene(width=256, height=144, duration=0.1)
            scene["motion_blur"] = 3
            renderer = pp.PaintedRenderer(
                scene, pp.AssetLibrary(Path(tmp) / "niente"))
            frames = list(renderer.frames())
            self.assertEqual(len(frames), 3)
            self.assertEqual(frames[0].size, (256, 144))


if __name__ == "__main__":
    unittest.main()
