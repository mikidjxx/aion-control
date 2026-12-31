"""Test suite Photoshop-equivalente + rack virtuale (immagini piccole)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw

import photoshop_25d as ps
import studio_rack_25d as rack_mod


def char_on_green():
    img = Image.new("RGBA", (120, 160), (0, 255, 0, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([35, 10, 85, 60], fill=(240, 180, 120, 255))
    d.rectangle([40, 60, 80, 140], fill=(200, 40, 40, 255))
    return img


def plate():
    img = Image.new("RGBA", (480, 270), (90, 140, 200, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 180, 480, 270], fill=(210, 170, 90, 255))
    return img


class TestLayersMasks(unittest.TestCase):
    def test_blend_modes_and_opacity(self):
        base = Image.new("RGBA", (20, 20), (128, 128, 128, 255))
        top = Image.new("RGBA", (20, 20), (255, 0, 0, 255))
        for mode in ps.BLEND_MODES:
            out = ps.Document((20, 20), [ps.Layer(base),
                                         ps.Layer(top, blend=mode)]).flatten()
            self.assertEqual(out.size, (20, 20))
        half = ps.Document((20, 20), [ps.Layer(base),
                                      ps.Layer(top, opacity=0.5)]).flatten()
        self.assertTrue(150 < half.getpixel((10, 10))[0] < 230)
        with self.assertRaises(ValueError):
            ps.Layer(top, blend="inventato")

    def test_masks(self):
        img = char_on_green()
        m = ps.brush_mask(img.size, [([(60, 80)], 20, 255)])
        masked = ps.apply_mask(img, ps.feather_mask(m, 2))
        self.assertEqual(masked.getpixel((0, 0))[3], 0)
        self.assertGreater(masked.getpixel((60, 80))[3], 200)
        self.assertEqual(ps.luminance_mask(img).size, img.size)
        erased = ps.erase_stroke(img, [(60, 80)], radius=15)
        self.assertLess(erased.getpixel((60, 80))[3], 60)
        painted = ps.paint_stroke(img, [(10, 10), (30, 30)], 5, (0, 0, 255, 255))
        self.assertGreater(painted.getpixel((20, 20))[2], 100)


class TestCutoutRetouch(unittest.TestCase):
    def test_chroma_and_flood(self):
        cut = ps.cutout(char_on_green(), "chroma", key_color=(0, 255, 0))
        self.assertEqual(cut.getpixel((2, 2))[3], 0)
        self.assertGreater(cut.getpixel((60, 100))[3], 200)
        white = Image.new("RGBA", (100, 100), (250, 250, 250, 255))
        ImageDraw.Draw(white).ellipse([30, 30, 70, 70], fill=(30, 30, 200, 255))
        flood = ps.cutout(white, "flood")
        self.assertEqual(flood.getpixel((2, 2))[3], 0)
        self.assertGreater(flood.getpixel((50, 50))[3], 200)
        auto = ps.cutout(char_on_green(), "auto")
        self.assertEqual(auto.getpixel((2, 2))[3], 0)

    def test_clone_heal_dust_inpaint(self):
        img = plate()
        cloned = ps.clone_stamp(img, (10, 10), [(200, 50)], radius=12)
        self.assertEqual(cloned.size, img.size)
        healed = ps.heal_brush(img, [(240, 200)], radius=12)
        self.assertEqual(healed.size, img.size)
        dirty = plate()
        d = ImageDraw.Draw(dirty)
        for x in range(10, 400, 37):
            d.point((x, 100), fill=(0, 0, 0, 255))
        cleaned, n = ps.remove_dust(dirty)
        self.assertGreater(n, 0)
        mask = ps.brush_mask(img.size, [([(240, 225)], 14, 255)])
        holed = img.copy()
        ImageDraw.Draw(holed).ellipse([226, 211, 254, 239], fill=(0, 0, 0, 255))
        fixed = ps.inpaint_simple(holed, mask)
        r, g, b, _ = fixed.getpixel((240, 225))
        self.assertGreater(r, 120)  # riempito col colore sabbia vicino


class TestColorFiltersText(unittest.TestCase):
    def test_grading(self):
        img = plate()
        for preset in ps.LUT_PRESETS:
            self.assertEqual(ps.lut_preset(img, preset).size, img.size)
        with self.assertRaises(ValueError):
            ps.lut_preset(img, "inventata")
        warm = ps.temperature(img, 1500)
        self.assertGreater(warm.getpixel((10, 10))[0], img.getpixel((10, 10))[0])
        self.assertEqual(ps.levels(img, 0.1, 0.9, 1.2).size, img.size)
        self.assertEqual(ps.curves(img, [(0, 0), (0.5, 0.65), (1, 1)]).size, img.size)
        self.assertEqual(ps.hsl_adjust(img, 30, 1.3).size, img.size)

    def test_filters_upscale(self):
        img = plate()
        for fn in (lambda: ps.blur(img, 2), lambda: ps.sharpen(img),
                   lambda: ps.denoise(img), lambda: ps.glow(img),
                   lambda: ps.vignette(img), lambda: ps.grain(img, seed=1)):
            self.assertEqual(fn().size, img.size)
        self.assertEqual(ps.upscale(img, 2).size, (960, 540))
        self.assertTrue(np.array_equal(np.asarray(ps.grain(img, seed=3)),
                                       np.asarray(ps.grain(img, seed=3))))

    def test_text_only_title_thumbnail_cover(self):
        img = plate()
        self.assertEqual(ps.draw_title(img, "AION", "thumbnail").size, img.size)
        with self.assertRaises(ValueError):
            ps.draw_title(img, "cartello", "in_scene")


class TestCompositeDirectorBatch(unittest.TestCase):
    def test_composite_shadow_reflection(self):
        cut = ps.cutout(char_on_green(), "chroma", key_color=(0, 255, 0))
        out = ps.composite_over_plate(cut, plate(), pos=(180, 80), reflect=True)
        self.assertEqual(out.size, (480, 270))
        self.assertGreater(out.getpixel((240, 150))[0], 100)  # torso rosso
        shadow = ps.contact_shadow(cut, (480, 270), (180, 80))
        self.assertGreater(np.asarray(shadow)[..., 3].max(), 50)

    def test_director_wiring(self):
        sheet, info = ps.director_clean_sheet(char_on_green())
        self.assertEqual(sheet.getpixel((2, 2))[3], 0)
        self.assertIn("dust_px", info)
        kf = ps.director_composite_keyframe(sheet, plate(), pos=(180, 80))
        self.assertEqual(kf.size, (480, 270))
        self.assertEqual(ps.director_grade_plate(plate()).size, (480, 270))
        thumb = ps.director_thumbnail(plate(), "MOSTRO\nVS UMANO")
        self.assertEqual(thumb.size, (1280, 720))
        _, small = ps.director_qa_retouch(plate())
        self.assertFalse(small["needs_regen"])
        big_mask = Image.new("L", (480, 270), 255)
        _, big = ps.director_qa_retouch(plate(), defect_mask=big_mask)
        self.assertTrue(big["needs_regen"])

    def test_batch(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "a.png"
            char_on_green().save(src)
            report = ps.batch_process([src], ["cleanup", "sharpen"], Path(td) / "out")
            self.assertTrue(Path(report[0]["output"]).exists())
            with self.assertRaises(ValueError):
                ps.batch_process([src], ["inventata"], Path(td) / "out")


class TestRack(unittest.TestCase):
    def test_status_contract_and_cache(self):
        rack = rack_mod.StudioRack(workers=2, cache_mb=1)
        try:
            self.assertTrue(rack.cache.put("k", b"x" * 100))
            self.assertEqual(rack.cache.get("k"), b"x" * 100)
            self.assertIsNone(rack.cache.get("manca"))
            status = rack.status()
            json.dumps(status)  # serializzabile
            for key in ("job", "mode", "phase", "percent", "workers",
                        "queue", "log", "status", "rack"):
                self.assertIn(key, status)
            self.assertFalse(status["rack"]["virtual_gpu"]["backend"]
                             .startswith("cuda"))
            self.assertEqual(status["rack"]["asset_cache"]["hits"], 1)
            bench = rack.benchmark_small((320, 180))
            self.assertIn("composite_plate", bench)
            self.assertGreaterEqual(rack.nodes.status()["completed"], 4)
        finally:
            rack.shutdown()

    def test_rigs_and_inventory(self):
        out = rack_mod.apply_lighting_rig(plate(), "tramonto_volcano")
        self.assertEqual(out.size, (480, 270))
        with self.assertRaises(ValueError):
            rack_mod.apply_lighting_rig(plate(), "inventato")
        inv = rack_mod.needs_inventory()
        needs = [i["need"] for i in inv["items"]]
        for need in ("font titoli", "musica/SFX", "TTS voci", "coda render",
                     "monitoraggio live", "GPU"):
            self.assertIn(need, needs)
        self.assertIn("GPU", inv["gaps"])  # onesto: e' virtuale


if __name__ == "__main__":
    unittest.main(verbosity=2)
