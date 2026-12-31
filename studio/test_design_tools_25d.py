"""Test design tools (Design Studio / Photo Lab / Drafting).

Nessun asset binario: tutte le immagini sono sintetiche, generate in temp.
Gira con le sole dipendenze gia' in CI (Pillow, numpy, opencv opzionale):
    python -m unittest discover -s studio -p 'test_design_tools_25d.py' -v
"""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from design_tools import design_studio as studio
from design_tools import drafting
from design_tools import photo_lab as lab


def hero_sintetico(path):
    img = Image.new("RGB", (360, 640), (42, 10, 74))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 500, 360, 640], fill=(123, 31, 224))
    d.ellipse([110, 220, 250, 420], fill=(255, 95, 162), outline=(20, 16, 31), width=5)
    d.ellipse([40, 90, 110, 160], fill=(140, 220, 255))
    img.save(path)
    return str(path)


class DesignStudio(unittest.TestCase):
    def test_render_tutti_i_formati(self):
        with tempfile.TemporaryDirectory() as td:
            design = studio.Design(immagine=hero_sintetico(Path(td) / "hero.png"))
            for fmt, (w, h, _uso) in studio.FORMATS.items():
                self.assertEqual(studio.render(design, fmt).size, (w, h), fmt)

    def test_render_senza_immagine_usa_hero_sintetico(self):
        self.assertEqual(studio.render(studio.Design(), "1:1").size, (1080, 1080))

    def test_progetto_round_trip_json(self):
        proj = studio.episode_project(studio.Design(immagine="hero.png"))
        back = studio.Project.from_json(proj.to_json())
        self.assertEqual(len(back.pagine), 3)
        self.assertEqual(back.pagine[0].formato, "9:16")
        self.assertTrue(any(e.tipo == "badge" for e in back.pagine[0].elementi))

    def test_magic_resize_scrive_file(self):
        with tempfile.TemporaryDirectory() as td:
            res = studio.magic_resize(studio.Design(), formats=("9:16", "1:1"),
                                      outdir=Path(td))
            self.assertEqual(set(res), {"9:16", "1:1"})
            for info in res.values():
                self.assertGreater(info["bytes"], 1000)
                self.assertTrue(Path(info["file"]).exists())

    def test_rimozione_sfondo_chroma(self):
        img = Image.new("RGB", (100, 100), (0, 255, 0))
        img.paste(Image.new("RGB", (40, 40), (255, 0, 0)), (30, 30))
        cut, cov = studio.remove_background(img, "chroma", chroma=(0, 255, 0))
        self.assertEqual(cut.mode, "RGBA")
        self.assertTrue(10 < cov < 25, cov)

    @unittest.skipUnless(lab.cv2 is not None, "OpenCV non installato: fallback chroma")
    def test_rimozione_sfondo_grabcut(self):
        with tempfile.TemporaryDirectory() as td:
            img = Image.open(hero_sintetico(Path(td) / "hero.png"))
            cut, cov = studio.remove_background(img, "grabcut")
            self.assertEqual(cut.mode, "RGBA")
            self.assertTrue(5 < cov < 95, cov)

    def test_stickers_e_griglia(self):
        self.assertEqual(studio.STICKERS["calzino_rosa"](200).mode, "RGBA")
        self.assertEqual(studio.STICKERS["stella"](120).size, (120, 120))
        self.assertGreater(studio.Grid(1080, 1920).safe[0], 0)

    def test_palette_shades_bande_cartoon(self):
        for bands in (4, 5, 6):
            shades = studio.palette_shades("#FF5FA2", bands)
            self.assertEqual(len(shades), bands)
            self.assertTrue(all(s.startswith("#") and len(s) == 7 for s in shades))
            lum = [sum(studio.hexrgb(s)) for s in shades]
            self.assertEqual(lum, sorted(lum))  # ombra -> luce crescente
        with self.assertRaises(ValueError):
            studio.palette_shades("#FF5FA2", 3)
        # ogni campione materiale punta a un preset Photo Lab esistente
        for nome, sw in studio.MATERIAL_SWATCHES.items():
            self.assertIn(sw["preset"], lab.MATERIAL_PRESETS, nome)


class PhotoLab(unittest.TestCase):
    def setUp(self):
        self.src = lab.synthetic_frame((360, 640))

    def test_flatten_livelli_maschera_blend(self):
        doc = lab.Document(*self.src.size)
        doc.add(lab.Layer("base", self.src.convert("RGBA")))
        mask = lab.selection_rect(self.src.size, (0, 0, 100, 100), feather=4)
        doc.add(lab.Layer("alone", Image.new("RGBA", self.src.size, (255, 95, 162, 120)),
                          blend_mode="soft_light", maschera=mask))
        doc.add(lab.Layer("nascosto", Image.new("RGBA", self.src.size, (0, 0, 0, 255)),
                          visibile=False))
        self.assertEqual(doc.flatten().size, self.src.size)

    def test_blend_multiply_scurisce(self):
        out = lab.blend(np.full((4, 4, 3), 200, np.uint8),
                        np.full((4, 4, 3), 100, np.uint8), "multiply")
        self.assertLess(out.mean(), 100)

    def test_bacchetta_e_heal(self):
        wand = lab.selection_wand(self.src, (180, 600), tolerance=38)  # pavimento
        self.assertGreater(np.array(wand).mean(), 5)
        healed = lab.heal(self.src, lab.selection_rect(self.src.size, (200, 150, 240, 200)))
        self.assertGreater(np.abs(np.array(healed).astype(int)
                                  - np.array(self.src).astype(int)).max(), 0)

    def test_azioni_e_regolazioni(self):
        self.assertEqual(lab.run_action(self.src, "pop_cartoon").size, self.src.size)
        self.assertEqual(lab.run_action(self.src, "toon_5_bande").size, self.src.size)
        adj = lab.AdjustmentLayer("c", "curve", {"punti": [[0, 0], [255, 255]]})
        self.assertEqual(adj.apply(self.src).size, self.src.size)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "frame.png"; self.src.save(p)
            done = lab.batch_action([p], "pop_cartoon", Path(td) / "out")
            self.assertEqual(len(done), 1)
            self.assertTrue(Path(done[0]).exists())

    def test_export_layers_manifest(self):
        doc = lab.Document(64, 64, nome="prova")
        doc.add(lab.Layer("base", Image.new("RGBA", (64, 64), (10, 20, 30, 255))))
        doc.add(lab.Layer("alone", Image.new("RGBA", (64, 64), (255, 95, 162, 120)),
                          blend_mode="screen",
                          maschera=lab.selection_rect((64, 64), (0, 0, 32, 32))))
        with tempfile.TemporaryDirectory() as td:
            man = doc.export_layers(Path(td))
            self.assertTrue((Path(td) / "manifest.json").exists())
            self.assertEqual(len(man["livelli"]), 2)
            self.assertEqual(json.loads((Path(td) / "manifest.json")
                                        .read_text())["canvas"], [64, 64])

    def test_toon_banding_bande(self):
        grad = Image.fromarray(np.tile(
            np.linspace(0, 255, 256, dtype=np.uint8), (64, 1))).convert("RGB")
        for bands in (4, 5, 6):
            out = np.array(lab.toon_banding(grad, bands=bands))
            livelli = len(np.unique(out[:, :, 0]))
            self.assertLessEqual(livelli, bands, f"{bands} bande -> {livelli} livelli")
            self.assertGreaterEqual(livelli, bands - 1)
        with self.assertRaises(ValueError):
            lab.toon_banding(grad, bands=12)

    def test_preset_materiali(self):
        for nome in lab.MATERIAL_PRESETS:
            self.assertEqual(lab.apply_material(self.src, nome).size, self.src.size, nome)
        with self.assertRaises(ValueError):
            lab.apply_material(self.src, "inesistente")

    def test_profondita_dof_atmosfera_livelli(self):
        depth = lab.depth_gradient(self.src.size)
        self.assertEqual(depth.shape, (640, 360))
        self.assertGreater(depth[0, 0], depth[-1, 0])  # alto lontano, basso vicino
        fog = lab.atmospheric_perspective(self.src, depth, density=0.8)
        # in alto (lontano) il colore si avvicina alla nebbia piu' che in basso
        a = np.array(self.src).astype(int); b = np.array(fog).astype(int)
        self.assertGreater(np.abs(b[:40] - a[:40]).mean(),
                           np.abs(b[-40:] - a[-40:]).mean())
        dof = lab.depth_of_field(self.src, depth, focus=0.2, blur_radius=6)
        self.assertEqual(dof.size, self.src.size)
        layers = lab.split_depth_layers(self.src, depth, bands=3)
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(l.mode == "RGBA" for l in layers))
        with self.assertRaises(ValueError):
            lab.atmospheric_perspective(self.src, depth[:10])


class Drafting(unittest.TestCase):
    def test_vincoli_set(self):
        checks = drafting.check_constraints()
        self.assertEqual(len(checks), 14)
        self.assertTrue(all(c["ok"] for c in checks),
                        [c for c in checks if not c["ok"]])

    def test_export_dxf(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "set.dxf"
            info = drafting.export_dxf(p)
            self.assertGreaterEqual(info["entita"], 30)
            self.assertGreaterEqual(info["tipi"].get("INSERT", 0), 7)
            self.assertGreaterEqual(info["tipi"].get("ARC", 0), 1)
            self.assertGreaterEqual(info["tipi"].get("CIRCLE", 0), 10)
            for layer in ("PALCO", "LAVATRICE", "MONTAGNE", "CAMERE", "ATTORI", "QUOTE"):
                self.assertIn(layer, info["layer"])
            if info["motore"] == "ezdxf":
                self.assertEqual(info["tipi"].get("DIMENSION", 0), 3)
            else:  # fallback interno: file DXF ASCII completo
                testo = p.read_text()
                self.assertIn("SECTION", testo)
                self.assertTrue(testo.rstrip().endswith("EOF"))

    def test_blueprint_svg_e_png(self):
        with tempfile.TemporaryDirectory() as td:
            svg = drafting.SvgCanvas(2400, 1750)
            drafting.render_sheet(svg)
            p = Path(td) / "blueprint.svg"; svg.save(p)
            self.assertGreater(p.stat().st_size, 10000)
            self.assertIn("<svg", p.read_text()[:200])
            pil = drafting.PilCanvas(2400, 1750)
            drafting.render_sheet(pil)
            self.assertEqual(pil.img.size, (2400, 1750))


if __name__ == "__main__":
    unittest.main()
