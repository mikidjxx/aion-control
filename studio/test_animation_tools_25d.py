"""Test tool animazione + remake Ep.1 (leggeri, niente render lungo)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import animation_tools_25d as at
import software_studio_25d as sw


class TestTweenXSheet(unittest.TestCase):
    def test_easing_e_tween(self):
        self.assertEqual(at.tween(0, 10, 0), 0)
        self.assertEqual(at.tween(0, 10, 1), 10)
        self.assertLess(at.tween(0, 10, 0.5, "ease_in"), 5)
        self.assertGreater(at.tween(0, 10, 0.5, "ease_out"), 5)
        with self.assertRaises(ValueError):
            at.tween(0, 1, 0.5, "boh")

    def test_squash_volume(self):
        for vy in (-900, -300, 0, 300, 900):
            sx, sy = at.squash_from_velocity(vy)
            self.assertAlmostEqual(sx * sy, 1.0, places=2)
        self.assertLess(at.squash_from_velocity(900)[1], 1)   # cade: squash
        self.assertGreater(at.squash_from_velocity(-900)[1], 1)  # sale: stretch

    def test_xsheet_hold_e_lottie(self):
        xs = at.XSheet([(0, 2, "a", "idle", "felice", 2),
                        (2, 4, "b", "salto", "trionfo", 1)], fps=30)
        self.assertEqual(xs.beat_at(1)["name"], "a")
        self.assertEqual(xs.held_time(1.05), 1.0)  # on twos
        doc = xs.to_lottie_style()
        self.assertEqual(doc["fr"], 30)
        self.assertEqual(len(doc["aion_xsheet"]), 2)


class TestBones(unittest.TestCase):
    def test_ik_raggiunge_e_clampa(self):
        elbow, end = at.two_bone_ik((0, 0), (100, 0), 80, 80)
        self.assertAlmostEqual(end[0], 100, places=4)
        self.assertNotEqual(elbow[1], 0)
        _, end2 = at.two_bone_ik((0, 0), (1000, 0), 80, 80)
        self.assertLessEqual(end2[0], 160)
        pts, _ = at.bone_chain_points((0, 0), (100, 50), 80, 80)
        self.assertEqual(len(pts), 15)


class TestBridges(unittest.TestCase):
    def test_pencil2d_cmd_xvfb(self):
        cmd = at.pencil2d_export_cmd("ep.pclx", "out.mp4")
        self.assertEqual(cmd[:2], ["xvfb-run", "-a"])
        self.assertIn("-o", cmd)

    def test_synfig_sif_contratto_onesto(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            res = at.synfig_sif_bounce(Path(td) / "b.sif")
            self.assertFalse(res["verified_here"])
            self.assertIn("<canvas", Path(res["path"]).read_text())

    def test_status_onesto(self):
        st = at.animation_tools_status()
        ids = {t["id"] for t in st["tools"]}
        self.assertTrue({"opentoonz", "synfig", "pencil2d", "krita",
                         "blender", "natron", "opencv", "ffmpeg",
                         "manim", "rive_lottie"} <= ids)
        for t in st["tools"]:
            self.assertIn(t["status"],
                          ("pronto", "mancante", "troppo_pesante",
                           "da_verificare"))


class TestSoftwareStudioV2(unittest.TestCase):
    def test_qa_phase_e_routing(self):
        self.assertIn("qa", sw.PHASES)
        tools = sw.detect_tools(lambda b: "/fake/ffmpeg" if b == "ffmpeg" else None,
                                lambda m: m in ("PIL", "cv2"), None,
                                avail_ram_mb=8000, probe=False, portable={})
        self.assertEqual(sw.route_phase("qa", tools)["chosen"], "opencv")

    def test_finishing_cmd(self):
        cmd = sw.FFmpegAdapter().cmd_finishing("a.mp4", "b.mp4")
        joined = " ".join(cmd)
        for frag in ("curves=", "eq=saturation", "unsharp=", "vignette=",
                     "loudnorm="):
            self.assertIn(frag, joined)
        cmd60 = sw.FFmpegAdapter().cmd_finishing("a.mp4", "b.mp4",
                                                 minterpolate_fps=60)
        self.assertIn("minterpolate=fps=60", " ".join(cmd60))
        with self.assertRaises(ValueError):
            sw.FFmpegAdapter().cmd_finishing("a.mp4", "b.mp4", saturation=9)

    def test_portable_discovery_mock(self):
        tools = sw.detect_tools(lambda b: None, lambda m: False, None,
                                avail_ram_mb=8000, probe=False,
                                portable={"blender": "/x/tools/blender-4.2.9/blender",
                                          "opencv": "/x/tools/pydeps"})
        self.assertEqual(tools["blender"]["status"], "pronto")
        self.assertEqual(tools["blender"]["source"], "portable workspace/tools")
        self.assertEqual(tools["opencv"]["status"], "pronto")


class TestRemakeFrame(unittest.TestCase):
    def test_frame_e_xsheet(self):
        import orbit_ep1_remake_25d as rm
        img = rm.render_frame(11.0)
        self.assertEqual(img.size, (720, 1280))
        self.assertEqual(len(rm.XSHEET.beats), 7)
        self.assertTrue(rm.CONTACTS)
        # niente topo nel cast usato
        self.assertNotIn("topo", str(rm.XSHEET.beats).lower())


if __name__ == "__main__":
    unittest.main()
