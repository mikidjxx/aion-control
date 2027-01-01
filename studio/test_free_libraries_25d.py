import sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import free_libraries_25d as lib

class TestFreeLibraries(unittest.TestCase):
    def test_fonti_complete(self):
        for f in ("poly-haven","ambientcg","kenney","quaternius",
                  "sketchfab-cc","mixamo","opengameart","itch-free",
                  "huggingface-modelli"):
            self.assertIn(f, lib.FONTI)
        for m in ("godot","unity","unreal","defold","bevy","o3de"):
            self.assertIn(m, lib.MOTORI_GIOCO)

    def test_gate_licenze(self):
        self.assertTrue(lib.valida_licenza("CC0")["ok"])
        self.assertTrue(lib.valida_licenza("CC-BY")["obblighi"])
        self.assertFalse(lib.valida_licenza("CC-BY-NC")["ok"])
        self.assertFalse(lib.valida_licenza("Hunyuan")["ok"])
        self.assertFalse(lib.valida_licenza("sconosciuta")["ok"])
        self.assertIn("mai redistribuire file grezzi",
                      lib.valida_licenza("Adobe-royalty-free")["obblighi"])

    def test_retrieve_first_cc0_api_prima(self):
        r = lib.cerca("crate", "modelli")
        self.assertEqual(r[0]["fonte"], "poly-haven")
        self.assertEqual(r[0]["automazione"], "api-ufficiale")

    def test_account_solo_manuale(self):
        for f in ("sketchfab-cc", "mixamo"):
            self.assertEqual(lib.FONTI[f]["automazione"],
                             "manuale-account-mirko")

    def test_qa_zip_pbr_e_path_sicuri(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mat.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("Asphalt_Color.jpg", b"x")
                z.writestr("Asphalt_NormalGL.jpg", b"x")
            qa = lib.qa_asset(str(p))
            self.assertTrue(qa["ok"])
            self.assertEqual(len(qa["mappe_pbr"]), 2)

    def test_piano_import_retarget(self):
        self.assertIn("retarget", lib.piano_import("fbx")["strada"])
        self.assertIn("diretto", lib.piano_import("glb")["strada"])

    def test_registra_solo_licenza_promossa(self):
        cat = lib.registra_asset([], dict(id="crate", fonte="poly-haven",
                                          licenza="CC0"))
        self.assertEqual(len(cat), 1)
        self.assertEqual(lib.registra_asset(cat, cat[0]), cat)
        with self.assertRaises(ValueError):
            lib.registra_asset([], dict(id="x", licenza="CC-BY-NC"))

if __name__ == "__main__":
    unittest.main()
