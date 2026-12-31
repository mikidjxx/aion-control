"""Test look 3D cartoon: preset, shading volumetrico, post, integrazione,
contratto Blender (senza renderizzare: quello e' misurato a parte)."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autonomous_25d as engine
import blender3d_25d as blender3d
import cartoon3d_25d as c3d
import film_25d as film


class PresetTest(unittest.TestCase):
    def test_presets_and_default(self):
        self.assertEqual(c3d.DEFAULT_STYLE, "aion-rubber-hose")
        self.assertEqual(set(c3d.STYLE_PRESETS),
                         {"2.5d-classico", "3d-cartoon", "3d-cartoon-blender", "classico-animato-aion", "aion-rubber-hose"})
        self.assertTrue(c3d.is_3d("3d-cartoon"))
        self.assertTrue(c3d.is_3d("3d-cartoon-blender"))
        self.assertFalse(c3d.is_3d("2.5d-classico"))
        with self.assertRaises(ValueError):
            c3d.validate_style("pixar-vero")

    def test_engine_and_film_defaults(self):
        self.assertEqual(engine.validate({"mode": "arena"})["visual_style"],
                         "aion-rubber-hose")
        self.assertEqual(
            engine.validate({"visual_style": "2.5d-classico"})["visual_style"],
            "2.5d-classico")
        with self.assertRaises(ValueError):
            engine.validate({"visual_style": "spazio"})
        self.assertEqual(film.validate_film({})["visual_style"], "aion-rubber-hose")
        self.assertEqual(
            film.validate_film({"visual_style": "2.5d-classico"})["visual_style"],
            "2.5d-classico")


class VolumetricTest(unittest.TestCase):
    def test_ball_has_volume_not_flat(self):
        img = Image.new("RGBA", (200, 200), (0, 0, 0, 255))
        c3d.ball(img, 100, 100, 80, 80, (220, 90, 40))
        arr = np.asarray(img.convert("RGB")).astype(int)
        # Luce in alto a sinistra: quel quadrante e' piu' chiaro dell'opposto.
        self.assertGreater(arr[55, 55].mean(), arr[145, 145].mean() + 25)
        # Non piatto: molte tonalita' distinte dentro la sfera.
        inside = arr[40:160, 40:160].reshape(-1, 3)
        self.assertGreater(len(np.unique(inside[:, 0])), 30)

    def test_postprocess_changes_and_classic_identity(self):
        base = Image.new("RGB", (180, 320), (120, 140, 200))
        from PIL import ImageDraw
        d = ImageDraw.Draw(base)
        d.ellipse([40, 90, 140, 220], fill=(235, 120, 50))
        styled = c3d.postprocess(base, 1.0, "3d-cartoon")
        classic = c3d.postprocess(base, 1.0, "2.5d-classico")
        self.assertEqual(styled.size, base.size)
        self.assertNotEqual(styled.tobytes(), base.tobytes())
        self.assertEqual(classic.tobytes(), base.tobytes())

    def test_sample_frame_deterministic_and_rich(self):
        p = {"width": 270, "height": 480, "title": "AION ARENA 3D"}
        a = c3d.frame_cartoon3d(p, 0.8)
        b = c3d.frame_cartoon3d(p, 0.8)
        c = c3d.frame_cartoon3d(p, 2.0)
        self.assertEqual(a.size, (270, 480))
        self.assertEqual(a.tobytes(), b.tobytes())
        self.assertNotEqual(a.tobytes(), c.tobytes())
        arr = np.asarray(a)
        self.assertGreater(arr.std(), 35)  # scena ricca, non tinta unita

    def test_film_frame_styled_differs_from_classic(self):
        font = engine.font
        p3 = film.validate_film({"duration": 30, "width": 270, "height": 480,
                                 "visual_style": "3d-cartoon"})
        p2 = film.validate_film({"duration": 30, "width": 270, "height": 480,
                                 "visual_style": "2.5d-classico"})
        a = film.frame_film(p3, 12.0, font)
        b = film.frame_film(p2, 12.0, font)
        self.assertEqual(a.size, (270, 480))
        self.assertNotEqual(a.tobytes(), b.tobytes())


class BlenderContractTest(unittest.TestCase):
    def test_status_honest(self):
        st = blender3d.blender_status()
        self.assertEqual(st["versione_pinnata"], "4.2.9")
        self.assertEqual(st["download_byte"], 355259956)
        self.assertIn("GPL", st["licenza"])
        self.assertIn("libEGL", st["eevee"])       # Eevee bloccato, detto
        self.assertIn("Cycles", st["cycles_cpu"])  # percorso vero
        self.assertIn("pseudo-3D", st["fallback"])

    def test_composite_sprite_hybrid(self):
        with tempfile.TemporaryDirectory() as tmp:
            spr = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
            from PIL import ImageDraw
            ImageDraw.Draw(spr).ellipse([15, 10, 85, 90], fill=(240, 120, 40, 255))
            spr_path = Path(tmp) / "sprite.png"
            spr.save(spr_path)
            bg = Image.new("RGB", (270, 480), (90, 160, 235))
            out = Path(tmp) / "ibrido.png"
            blender3d.composite_sprite(spr_path, bg, out)
            img = Image.open(out)
            self.assertEqual(img.size, (270, 480))
            self.assertNotEqual(img.tobytes(), bg.tobytes())


if __name__ == "__main__":
    unittest.main()
