import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import benchmark_gate_25d as gate

def piatta():
    """Disegno procedurale sintetico: campiture piatte + contorno uniforme."""
    img = Image.new("RGB", (480, 480), (90, 60, 160))
    d = ImageDraw.Draw(img)
    d.ellipse([140, 90, 340, 290], fill=(245, 170, 60), outline=(40, 30, 70), width=5)
    d.ellipse([190, 160, 220, 190], fill=(40, 30, 70))
    d.ellipse([260, 160, 290, 190], fill=(40, 30, 70))
    d.rectangle([180, 330, 300, 440], fill=(240, 240, 245), outline=(40, 30, 70), width=5)
    d.polygon([(60, 440), (120, 350), (180, 440)], fill=(60, 200, 180), outline=(40, 30, 70))
    return img

def professionale():
    """Shading continuo sintetico: sfere con gradiente + texture + luce."""
    rng = np.random.default_rng(7)
    h = w = 480
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.ones((h, w, 3), np.float32) * np.array([250, 238, 220])
    for cx, cy, r, base in [(240, 200, 120, (90, 170, 230)),
                            (150, 360, 70, (120, 200, 80)),
                            (340, 370, 60, (240, 130, 50))]:
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
        dentro = d < 1
        luce = np.clip(1.15 - 0.75 * d - 0.35 * (x - cx) / r
                       - 0.3 * (y - cy) / r, 0.25, 1.3)
        for c in range(3):
            canale = base[c] * luce + 18 * np.sin(x / 9 + c) * np.cos(y / 7)
            img[:, :, c] = np.where(dentro, canale, img[:, :, c])
    img += rng.normal(0, 3.5, img.shape)  # micro-texture materiale
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6))

class TestBenchmarkGate(unittest.TestCase):
    def test_piatta_bocciata(self):
        r = gate.valuta(piatta())
        self.assertEqual(r["verdetto"], "BOCCIATO")
        self.assertLess(r["punteggio"], gate.SOGLIA_MIGLIORABILE)
        self.assertTrue(any("campiture piatte" in m for m in r["motivi"]))

    def test_professionale_promossa(self):
        r = gate.valuta(professionale())
        self.assertEqual(r["verdetto"], "PROMOSSO")
        self.assertGreaterEqual(r["punteggio"], gate.SOGLIA_PROMOSSO)

    def test_divario_netto(self):
        self.assertGreater(gate.valuta(professionale())["punteggio"]
                           - gate.valuta(piatta())["punteggio"], 35)

    def test_metriche_e_punti_coerenti(self):
        r = gate.valuta(professionale())
        self.assertAlmostEqual(sum(r["punti"].values()), r["punteggio"],
                               delta=0.2)
        for chiave in ("gradiente_morbido", "campiture_piatte", "bordi_duri",
                       "colori_per_10k_pixel", "nitidezza_laplaciano_medio"):
            self.assertIn(chiave, r["metriche"])
        self.assertIn("disponibile", r["controllo_volti_mani"])

    def test_immagine_troppo_piccola(self):
        with self.assertRaises(ValueError):
            gate.valuta(Image.new("RGB", (8, 8)))

if __name__ == "__main__":
    unittest.main()
