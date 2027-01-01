import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import pattern_layout_25d as pl
import orbit_ep9_formaggio as ep9
from PIL import Image


class TestPatternLayout(unittest.TestCase):
    def test_catalog_massive_unique(self):
        cat = pl.get_catalog()
        self.assertGreater(len(cat), 10000)
        self.assertEqual(len({c["id"] for c in cat}), len(cat))
        kinds = {c["kind"] for c in cat}
        self.assertTrue({"character-drawing", "character-part",
                         "landscape-pattern", "prop-effect", "layout",
                         "transition"} <= kinds)

    def test_all_motifs_and_parts_draw(self):
        for motif in pl.MOTIFS:
            spr = pl.draw_motif(motif, 128, "formaggio", seed=1)
            self.assertEqual(spr.mode, "RGBA", motif)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)
        for part in pl.PARTS:
            spr = pl.draw_part(part, 128, seed=1)
            self.assertIsNotNone(spr.split()[3].getbbox(), part)

    def test_seamless_tile_wraps(self):
        tile = pl.seamless_tile("holes", "formaggio", 360, seed=3)
        self.assertLess(pl.seamless_score(tile), 1.0)

    def test_retrieve_first_search(self):
        hits = pl.search("formaggio wedge ground")
        self.assertTrue(hits)
        self.assertIn("formaggio", hits[0]["id"])
        self.assertTrue(pl.search("criceto mano-aperta"))
        self.assertTrue(pl.search("layout formaggio coronation ecu"))

    def test_cycles_and_timing(self):
        for cycle in pl.CYCLES:
            dx, dy, rot, sq, phase = pl.cycle_transform(cycle, 0.37)
            self.assertTrue(0 <= phase < 12, cycle)
        self.assertLess(pl.quantize_time(0.051, "twos"), 0.051)
        self.assertEqual(pl.quantize_time(0.051, "ones"), 0.05)

    def test_layout_compose_changes_by_swap(self):
        base = Image.new("RGBA", (360, 640), (40, 30, 90, 255))
        spr = pl.draw_motif("wedge", 180, "formaggio", seed=1)
        a = pl.compose(base, [pl.Layer(spr, 100, 300, cycle="bounce")], 0.2)
        b = pl.compose(base, [pl.Layer(spr, 260, 300, cycle="bounce")], 0.2)
        self.assertNotEqual(a.tobytes(), b.tobytes())
        variants = pl.layout_variants("formaggio", "coronation")
        self.assertEqual(len(variants), 6)
        self.assertTrue(all(len(v) == 14 for v in variants))

    def test_qa_ok(self):
        self.assertTrue(pl.qa()["ok"])


class TestEp9(unittest.TestCase):
    def test_native_720_60fps(self):
        self.assertEqual((ep9.W, ep9.H, ep9.FPS), (720, 1280, 60))

    def test_two_protagonists_in_frame(self):
        for t in (0.9, 2.9, 4.2, 6.4, 9.6, 11.7, 13.2, 15.6, 18.2):
            ax, ay, *_ = ep9.hero_pose(t)
            hx, hy, *_ = ep9.ham_pose(t)
            for x, y in [(ax, ay), (hx, hy)]:
                self.assertTrue(-90 < x < ep9.W + 90 and -90 < y < ep9.H + 90)

    def test_hamster_prominent_and_crowned_story(self):
        # criceto piu' grande dell'astronauta nei beat principali
        for t in (4.2, 6.4, 9.6, 13.2, 15.6):
            self.assertGreater(ep9.ham_pose(t)[4], ep9.hero_pose(t)[4])
        self.assertGreaterEqual(len(ep9.mice_layout(13.0)), 6)
        self.assertEqual(ep9.mice_layout(1.0), [])

    def test_scroll_layout_speed_beats(self):
        self.assertGreater(ep9.scroll_speed(6.5), ep9.scroll_speed(12.5))
        self.assertGreater(ep9.scroll_at(10), ep9.scroll_at(5))

    def test_bible_ep9_done_and_library_grew(self):
        root = os.path.join(os.path.dirname(__file__), "..", "studio")
        bible = json.load(open(os.path.join(root, "orbit_bible.json"),
                               encoding="utf-8"))
        planet = next(p for p in bible["planets"] if p["ep"] == 9)
        self.assertEqual(planet["status"], "done")
        self.assertIn("king", planet["hook_en"])
        manifest = json.load(open(os.path.join(
            root, "asset_library", "manifest.json"), encoding="utf-8"))
        ids = {a["id"] for a in manifest["assets"]}
        for aid in ("system/pattern-layout-animation",
                    "pattern/formaggio/wedge-ground",
                    "pattern/formaggio/holes-seamless",
                    "char/topo-astronauta-pattern",
                    "layout/formaggio/coronation-ecu",
                    "gag-beat/criceto-re-formaggio"):
            self.assertIn(aid, ids)
        self.assertGreaterEqual(len(ids), 512)


if __name__ == "__main__":
    unittest.main()
