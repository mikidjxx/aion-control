#!/usr/bin/env python3
import unittest
from pathlib import Path

import tool3d_25d


class Tool3dTest(unittest.TestCase):
    def test_detect_shape(self):
        st = tool3d_25d.detect()
        self.assertEqual(st["engine"], "aion-tool3d-v1")
        for key in ("threejs", "blender", "godot", "babylonjs", "trimesh", "pyrender", "mitsuba"):
            self.assertIn(key, st)
            self.assertIn("ready", st[key])

    def test_eevee_never_claimed_ready(self):
        self.assertFalse(tool3d_25d.detect()["blender"]["eevee"])

    def test_scene_exists_with_rig_and_teleport(self):
        scene = Path(__file__).parent / "orbit3d/scene.html"
        html = scene.read_text(encoding="utf-8")
        for token in ("renderFrame", "teleportFX", "ripple", "armL",
                      "eyeHill", "DURATION=18"):
            self.assertIn(token, html)

    def test_render_script_deterministic_frames(self):
        js = (Path(__file__).parent / "orbit3d/render_frames.mjs").read_text(
            encoding="utf-8")
        self.assertIn("renderFrame(t)", js)
        self.assertIn("chrome-headless-shell", js)


if __name__ == "__main__":
    unittest.main()
