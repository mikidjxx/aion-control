import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import environment_rich_25d as env
import orbit_ep6_gravita as ep6

class TestEp6(unittest.TestCase):
    def test_gravity_flips(self):
        self.assertEqual(ep6.gravity(1.0), (0, 1))    # pavimento
        self.assertEqual(ep6.gravity(4.0), (0, -1))   # soffitto
        self.assertEqual(ep6.gravity(8.0), (-1, 0))   # parete sinistra
        self.assertEqual(ep6.gravity(11.0), (0, 0))   # zero-g
        self.assertEqual(ep6.gravity(15.0), (1, 0))   # parete destra
        self.assertGreaterEqual(len(ep6.FLIPS), 8)

    def test_choreography_two_protagonists(self):
        for t in (0.5, 3.6, 8.0, 11.2, 14.2, 17.8, 20.0):
            ax, ay, arot, _ = ep6.pose_at(ep6.ASTRO_KEYS, t)
            hx, hy, hrot, _ = ep6.pose_at(ep6.HAM_KEYS, t)
            for x, y in [(ax, ay), (hx, hy)]:
                self.assertTrue(-80 < x < ep6.W + 80 and -80 < y < ep6.H + 80)

    def test_props_physics_bounded(self):
        traj = ep6.PROPS
        self.assertEqual(traj.shape[0], int(ep6.FPS * ep6.DUR))
        self.assertTrue((traj[:, :, 0] >= 30).all() and (traj[:, :, 0] <= ep6.W - 30).all())
        self.assertTrue((traj[:, :, 1] >= 60).all() and (traj[:, :, 1] <= ep6.H - 80).all())

    def test_rich_environment_layers(self):
        sky = env.sky_layer(270, 480); self.assertEqual(sky.size, (270, 480))
        for layer in (env.planet_layer(270, 480), env.far_layer(270, 480),
                      env.mid_layer(270, 480), env.foreground_layer(270, 480)):
            self.assertEqual(layer.mode, "RGBA")

    def test_frame_renders(self):
        img = ep6.render_frame(11.2)
        self.assertEqual(img.size, (ep6.W, ep6.H))

    def test_bible_ep6_done_and_library_grew(self):
        root = os.path.join(os.path.dirname(__file__), "..", "studio")
        bible = json.load(open(os.path.join(root, "orbit_bible.json"), encoding="utf-8"))
        ep6_planet = next(p for p in bible["planets"] if p["ep"] == 6)
        self.assertEqual(ep6_planet["status"], "done")
        self.assertIn("Gravity keeps changing", ep6_planet["hook_en"])
        manifest = json.load(open(os.path.join(root, "asset_library", "manifest.json"),
                                  encoding="utf-8"))
        ids = {a["id"] for a in manifest["assets"]}
        for aid in ("env/gravita-pazza-ricco", "prop/roccia-orbitante",
                    "prop/cristallo-gravita", "char/criceto-bolla"):
            self.assertIn(aid, ids)

if __name__ == "__main__":
    unittest.main()
