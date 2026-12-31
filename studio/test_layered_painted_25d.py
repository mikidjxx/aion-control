import unittest

from PIL import Image

from studio.layered_painted_25d import (
    CharacterRig, Layer, LayerStack, blink_at, color_script_grade,
    draw_eyes, draw_fx, draw_mouth, inbetween, motion_metrics,
    mouth_for_amplitude, procedural_plate_layers, run_cycle_pose,
    split_plate_layers)
from studio.painted_pipeline_25d import procedural_sprite


class LayeredTest(unittest.TestCase):
    def test_stack_composites_dozens_of_layers(self):
        stack = LayerStack(360, 640)
        for layer in procedural_plate_layers("vulcano", 360, 640):
            stack.add(layer)
        rig = CharacterRig("aion", procedural_sprite("aion", "stand"),
                           x=180, ground_y=560, height=380,
                           expression="felice", talking_amp=0.4,
                           fx=["scintille", "cuori"])
        for layer in rig.layers(0.5):
            stack.add(layer)
        self.assertGreaterEqual(len(stack), 10)
        frame = stack.composite(0.5)
        self.assertEqual(frame.size, (360, 640))
        sheet = stack.breakdown_sheet(0.5, cols=4, cell=120)
        self.assertGreater(sheet.width, 400)

    def test_all_plate_themes(self):
        for theme in ("vulcano", "savana", "citta-neon", "spiaggia",
                      "caramelle", "pista", "arena"):
            layers = procedural_plate_layers(theme, 320, 560)
            self.assertEqual([l.name for l in layers],
                             ["sky", "far", "mid", "ground", "foreground"])

    def test_split_plate_layers(self):
        plate = Image.new("RGB", (400, 700), (120, 80, 180))
        layers = split_plate_layers(plate, 360, 640)
        self.assertEqual(len(layers), 5)
        self.assertLess(layers[0].parallax, layers[-1].parallax)

    def test_mouth_and_eyes_overlays(self):
        for shape in ("chiusa", "piccola", "o", "aperta", "larga", "sorriso"):
            self.assertGreater(draw_mouth(shape).split()[3].getbbox()[2], 10)
        for expr in ("neutra", "felice", "sorpresa", "arrabbiata",
                     "innamorata"):
            self.assertIsNotNone(draw_eyes(expr).split()[3].getbbox())
        self.assertEqual(mouth_for_amplitude(0.0), "chiusa")
        self.assertEqual(mouth_for_amplitude(0.9), "larga")
        self.assertGreater(blink_at(0.05), 0)

    def test_fx_layers(self):
        for kind in ("sudore", "scintille", "polvere", "velocita", "cuori",
                     "stelle_ko"):
            self.assertIsNotNone(draw_fx(kind).split()[3].getbbox(), kind)

    def test_inbetween_reduces_jerk(self):
        a = procedural_sprite("hamster", "run")
        b = procedural_sprite("hamster", "jump")
        size = (300, 300)
        a, b = a.resize(size), b.resize(size)
        hard = [a] * 5 + [b] * 5
        soft = [inbetween(a, b, i / 9, flow=(2, -1)) for i in range(10)]
        self.assertLess(motion_metrics(soft)["max_frame_diff"],
                        motion_metrics(hard)["max_frame_diff"])

    def test_run_cycle_and_grade(self):
        self.assertEqual([run_cycle_pose(t / 9) for t in range(4)],
                         [0, 1, 2, 3])
        frame = Image.new("RGB", (200, 300), (200, 120, 160))
        for mood in ("notte", "tramonto", "festa"):
            self.assertEqual(color_script_grade(frame, mood).size, (200, 300))

    def test_static_cache_and_blend(self):
        stack = LayerStack(200, 200)
        stack.add(Layer("sky", Image.new("RGBA", (200, 200), (80, 60, 160, 255)),
                        z=0, x=100, y=0, anchor=(0.5, 0), static=True))
        stack.add(Layer("glow", Image.new("RGBA", (80, 80), (255, 200, 80, 160)),
                        z=95, x=100, y=140, blend="screen"))
        self.assertEqual(stack.composite(0).size, (200, 200))
        self.assertEqual(stack.composite(1).size, (200, 200))


if __name__ == "__main__":
    unittest.main()
