import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image, ImageDraw
import consistency_pack_25d as pack

def sheet(righe=2, colonne=3):
    img = Image.new("RGB", (900, 600), (250, 238, 220))
    d = ImageDraw.Draw(img)
    for r in range(righe):
        for c in range(colonne):
            x, y = c * 300 + 80, r * 300 + 60
            d.ellipse([x, y, x + 140, y + 180], fill=(90 + c * 60, 160, 220 - r * 80))
    return img

class TestConsistencyPack(unittest.TestCase):
    def test_rileva_pannelli(self):
        pannelli = pack.rileva_pannelli(sheet())
        self.assertEqual(len(pannelli), 6)

    def test_caption_trigger(self):
        testo = pack.caption("astronauta", vista="front view")
        self.assertTrue(testo.startswith("aion_astronaut"))
        self.assertIn("front view", testo)
        self.assertIn("3d animated film", testo)

    def test_costruisci_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            sorgente = Path(tmp) / "sheet.png"
            sheet().save(sorgente)
            out = Path(tmp) / "pack"
            manifest = pack.costruisci([str(sorgente)], str(out),
                                       "criceto", lato=256)
            self.assertEqual(manifest["immagini"], 6)
            self.assertEqual(manifest["trigger"], "aion_hamster")
            immagini = sorted((out / "immagini").glob("*.png"))
            caption = sorted((out / "immagini").glob("*.txt"))
            self.assertEqual(len(immagini), 6)
            self.assertEqual(len(caption), 6)
            self.assertIn("aion_hamster", caption[0].read_text())
            with Image.open(immagini[0]) as im:
                self.assertEqual(im.size, (256, 256))
            self.assertTrue((out / "controlli" / "aion_hamster_001_canny.png").exists())
            self.assertTrue((out / "controlli" / "aion_hamster_001_depth-proxy.png").exists())
            posa = json.loads((out / "controlli" / "aion_hamster_001_posa.json").read_text())
            self.assertFalse(posa["compilato"])
            salvato = json.loads((out / "manifest.json").read_text())
            self.assertEqual(salvato["immagini"], 6)
            # sheet sintetica piatta: il gate deve avvisare, non tacere
            self.assertTrue(manifest["avvisi"])

    def test_griglia_esplicita_e_personaggio_sconosciuto(self):
        self.assertEqual(len(pack.pannelli_griglia(sheet(), 2, 3)), 6)
        with self.assertRaises(ValueError):
            pack.costruisci([], "/tmp/x", "paperino")

    def test_config_training_zero_spese(self):
        cfg = pack.config_training("astronauta", 24)
        self.assertEqual(cfg["spesa"], 0)
        self.assertEqual(cfg["trigger"], "aion_astronaut")
        self.assertIn("flux_lora", cfg)
        self.assertIn("wan_lora", cfg)
        self.assertGreaterEqual(cfg["flux_lora"]["steps_consigliati"], 800)

    def test_mappe_controllo(self):
        img = sheet().crop((0, 0, 300, 300))
        self.assertEqual(pack.mappa_canny(img).size, (300, 300))
        self.assertEqual(pack.mappa_depth_proxy(img).mode, "L")

if __name__ == "__main__":
    unittest.main()
