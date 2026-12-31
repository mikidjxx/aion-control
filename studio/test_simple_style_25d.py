import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simple_style_25d as ss
from describe_25d import parse_description, plan_to_params
from PIL import Image

class TestRubberHose(unittest.TestCase):
    def test_cast_and_racers(self):
        self.assertEqual(ss.CAST[:5], ["aion", "criceto", "papera", "cavernicolo", "gorilla"])
        self.assertIn("astronauta", ss.CAST)
        self.assertEqual(len(ss.RACERS), 4)
        self.assertEqual(len(ss.EXPRESSIONS), 6)

    def test_deterministic_frame(self):
        q = ss.qa()
        self.assertTrue(q["deterministic"])
        self.assertTrue(all(q["cast_render_ok"].values()))
        self.assertGreater(q["palette_rosa"], 0.01)

    def test_all_expressions_render(self):
        for expr in ss.EXPRESSIONS:
            im = Image.new("RGB", (300, 400), ss.PALETTE["crema"])
            ss.draw_character(im, "aion", 150, 370, 320, "idle", expr, 0.4)
            self.assertGreater(len(set(im.getdata())), 8)

    def test_describe_default_rubber_hose(self):
        p = parse_description("Gara nel vulcano, criceto vince al fotofinish")
        self.assertEqual(p["visual_style"], "aion-rubber-hose")
        self.assertEqual(plan_to_params(p)["pipeline"], "rubber-hose-layered")

    def test_planets_season(self):
        self.assertEqual(len(ss.PLANETS), 10)
        self.assertEqual(len({p["id"] for p in ss.PLANETS}), 10)
        self.assertTrue(all(p["regola"] for p in ss.PLANETS))

    def test_describe_astronaut_series(self):
        p = parse_description("Episodio 2: astronauta si teleporta sul pianeta calzini")
        self.assertEqual(p["series"], "AION ORBIT")
        self.assertEqual(p["episode"], 2)

    def test_describe_classic_option(self):
        p = parse_description("Arena stile Disney, cavernicolo contro gorilla")
        self.assertEqual(p["visual_style"], "classico-animato-aion")
        self.assertEqual(plan_to_params(p)["pipeline"], "painted-layered")

if __name__ == "__main__":
    unittest.main()
