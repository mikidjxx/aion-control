"""Test milestone sprite dipinti + acting + bible/QA + fuel + bridge."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion_acting_25d as acting
import painted_sprites_25d as painted
import series_bible_25d as bible
import software_bridge_25d as software
from PIL import Image


class PaintedSpritesTest(unittest.TestCase):
    def test_styles_validated(self):
        self.assertEqual(painted.validate_sprite_style("DIPINTO"), "dipinto")
        with self.assertRaises(ValueError):
            painted.validate_sprite_style("fotorealistico")

    def test_model_sheets_all_characters(self):
        self.assertEqual(len(painted.MODEL_SHEETS), 10)
        for fid in painted.MODEL_SHEETS:
            sheet = painted.model_sheet(fid)
            self.assertEqual(sheet["expressions"], list(painted.EXPRESSIONS))
            self.assertTrue(sheet["palette"])

    def test_paint_preserves_silhouette_and_changes_pixels(self):
        base = painted.render_painted_sprite("cavaliere", style="geometrico")
        # paint_sprite da solo: silhouette intatta (il dettaglio puo'
        # aggiungere ciocche/ciuffi fuori dal bordo, per design).
        done = painted.paint_sprite(base, "cavaliere", "dipinto_premium")
        self.assertEqual(base.split()[3].tobytes(),
                         done.split()[3].tobytes())
        self.assertNotEqual(base.convert("RGB").tobytes(),
                            done.convert("RGB").tobytes())

    def test_expressions_render_and_differ(self):
        imgs = {e: painted.render_painted_sprite("gorilla", style="dipinto",
                                                 expression=e)
                for e in painted.EXPRESSIONS}
        self.assertEqual(len({i.convert("RGB").tobytes()
                              for i in imgs.values()}), len(imgs))

    def test_consistency_palette_across_poses(self):
        sigs = [painted.palette_signature(
            painted.render_painted_sprite("drago", mood=m, style="dipinto"))
            for m in ("pronto", "attacco", "vittoria")]
        common = set(sigs[0]) & set(sigs[1]) & set(sigs[2])
        self.assertTrue(common, sigs)

    def test_sprite_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            man = painted.make_sprite_pack(tmp, style="dipinto",
                                           characters=["cavaliere"])
            files = {a["file"] for a in man["assets"]}
            self.assertIn("sprites/cavaliere-attacco.png", files)
            self.assertIn("expressions/cavaliere-sorpresa.png", files)
            self.assertIn("model-sheets/cavaliere.png", files)
            self.assertTrue((Path(tmp) / "model-sheets/cavaliere.json").exists())
            self.assertEqual(man["external_services"], [])

    def test_composite_on_plate_contact_shadow(self):
        plate = Image.new("RGB", (720, 900), (240, 210, 160))
        sprite = painted.render_painted_sprite("mago", style="dipinto")
        comp = painted.composite_on_plate(sprite, plate, pos=(150, 300))
        self.assertEqual(comp.size, plate.size)

    def test_fuel_fallback_and_ingest(self):
        img, rec = painted.fuel_sprite("/nonexistent/sheet.png", "mago")
        self.assertIsNone(img)
        self.assertFalse(rec["ok"])
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "sheet.png"
            painted.render_painted_sprite("mago", style="geometrico").save(src)
            rec = painted.ingest_fuel(src, "character_sheet", "manuale",
                                      cache_dir=tmp)
            self.assertTrue(rec["ok"])
            self.assertTrue(Path(rec["cached"]).exists())
            sprite, rec2 = painted.fuel_sprite(src, "mago", "dipinto")
            self.assertIsNotNone(sprite)
            self.assertTrue(rec2["ok"])
        report = painted.fuel_report({"fuel_plate": "/x.png",
                                      "fuel_source": "api-gratuita"})
        self.assertTrue(report["zero_spend"])


class ActingTest(unittest.TestCase):
    def test_acting_state_weight_and_settle(self):
        fast = acting.acting_state(1.0, "attacco", velocity=1.2)
        idle = acting.acting_state(1.0, "pronto", velocity=0.0)
        self.assertGreater(fast["lean_deg"], idle["lean_deg"] + 4)
        hit = acting.acting_state(1.0, "colpito", impact_age=0.08)
        self.assertNotAlmostEqual(hit["squash"][1], 1.0, places=2)
        self.assertEqual(len(fast["secondary"]), 5)

    def test_blink_gaze_viseme(self):
        self.assertTrue(any(acting.blink_amount(t / 20, 7) > 0.5
                            for t in range(200)))
        self.assertGreater(acting.gaze_at(0, 1, "attacco")[0], 0.9)
        self.assertEqual(acting.viseme(0.0)[0], 0.0)
        self.assertGreater(acting.viseme(0.9)[0], 0.9)

    def test_rotoscope_reference(self):
        frames = []
        for i in range(6):
            img = Image.new("RGB", (220, 180), (240, 235, 220))
            from PIL import ImageDraw
            d = ImageDraw.Draw(img)
            d.ellipse([30 + i * 22, 60, 80 + i * 22, 130], fill=(200, 60, 60))
            d.rectangle([150, 20, 190, 60], fill=(60, 60, 200))
            frames.append(img)
        curve = acting.motion_curve_from_reference(frames)
        self.assertIn(curve["backend"],
                      ("opencv-lucas-kanade", "numpy-centroid-fallback"))
        self.assertEqual(len(curve["drive"]), 5)
        self.assertGreater(curve["mean_velocity_px"], 0)

    def test_parallax_depth(self):
        near = acting.parallax_offset(1.0, 40, 0, zoom=1.2)
        far = acting.parallax_offset(0.1, 40, 0, zoom=1.2)
        self.assertGreater(abs(near[0]), abs(far[0]))


class BibleQaTest(unittest.TestCase):
    def test_bible_check(self):
        self.assertEqual(bible.check_bible(
            {"human": "cavaliere", "monster": "drago",
             "sprite_style": "dipinto"}), [])
        self.assertTrue(bible.check_bible({"human": "sconosciuto"}))
        ref = bible.director_reference("impatto")
        self.assertTrue(ref["gags"] and ref["camera_moves"])

    def test_qa_scoring_and_regeneration(self):
        sprite = painted.render_painted_sprite("cavaliere", style="dipinto")
        good = Image.new("RGB", sprite.size, (246, 225, 190))
        good.paste(sprite, (0, 0), sprite)
        blank = Image.new("RGB", (420, 560), (128, 128, 128))
        self.assertGreater(bible.score_frame(good)["score"],
                           bible.score_frame(blank)["score"])
        self.assertIn("vuoto", bible.score_frame(blank)["defects"])
        calls = []

        def render(attempt):
            calls.append(attempt)
            return [blank] if attempt == 1 else [good]

        result = bible.regenerate_until_ok(render, threshold=55)
        self.assertTrue(result["ok"])
        self.assertEqual(result["attempts"], 2)


class SoftwareBridgeTest(unittest.TestCase):
    def test_status_honest(self):
        st = software.status()
        self.assertIn("opencv", st["tools"])
        self.assertIn(st["tools"]["blender"]["mode"],
                      ("running", "contract-only"))
        self.assertTrue(st["zero_spend"])

    def test_engine_params_and_panel_style(self):
        import autonomous_25d as engine
        p = engine.validate({"mode": "arena", "sprite_style": "dipinto",
                             "fuel_source": "manuale"})
        self.assertEqual(p["sprite_style"], "dipinto")
        with self.assertRaises(ValueError):
            engine.validate({"sprite_style": "ultra"})
        info = engine.info()
        self.assertIn("painted_sprites", info)
        self.assertIn("software_bridge", info)


if __name__ == "__main__":
    unittest.main()
