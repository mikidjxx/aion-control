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

    def test_dept_catalog_23_tools_honest(self):
        dept = tool3d_25d.detect()["dept"]
        self.assertEqual(dept["total"], 23)
        self.assertEqual(len(dept["tools"]), 23)
        self.assertEqual(dept["ready_count"],
                         sum(x["ready"] for x in dept["tools"].values()))
        for name in ("meshio", "pymunk", "ikpy", "opencolorio", "bvh"):
            self.assertIn(name, dept["tools"])

    def test_dept_catalog_files_in_repo(self):
        here = Path(__file__).parent
        self.assertTrue((here / "tools_catalog.json").exists())
        self.assertTrue((here.parent / "docs/tool-catalogo-reparti.md").exists())

    def test_dynamism_gate_first_class(self):
        d = tool3d_25d.detect()["dynamism"]
        for rig in ("whip_pan", "speed_ramp", "tracking", "shake"):
            self.assertIn(rig, d["camera_rigs"])
        for m in ("motion_energy", "cut_rate", "jerk", "frozen_pct"):
            self.assertIn(m, d["qa_metrics"])


if __name__ == "__main__":
    unittest.main()
