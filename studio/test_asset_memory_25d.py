"""Test memoria asset AION: catalogo, generazione, ricerca, QA, crescita."""
import tempfile
import unittest
from pathlib import Path

from studio import asset_memory_25d as mem


class TestAssetMemory(unittest.TestCase):
    def test_catalogo_sostanziale_e_uniforme(self):
        cat = mem.build_catalog()
        s = mem.stats(cat)
        self.assertGreaterEqual(s["total"], 300)
        for kind in ("character", "pose", "expression", "part", "environment",
                     "bg-layer", "prop", "effect", "light-rig", "camera",
                     "gag-beat", "palette", "material"):
            self.assertIn(kind, s["by_kind"], kind)
        self.assertTrue(all(a["style"] == "livello2-cel" for a in cat["assets"]))
        ids = [a["id"] for a in cat["assets"]]
        self.assertEqual(len(ids), len(set(ids)))
        for cid in ("astronauta", "aion", "criceto", "papera", "carota"):
            self.assertIn(f"char/{cid}", ids)
        for eid in ("gelatina", "arena", "vulcano", "spazio"):
            self.assertIn(f"env/{eid}", ids)

    def test_seed_genera_file_e_qa_pass(self):
        with tempfile.TemporaryDirectory() as td:
            cat, made = mem.seed_library(Path(td))
            self.assertGreaterEqual(len(made), 70)
            q = mem.qa(cat, Path(td))
            self.assertTrue(q["pass"], q)
            self.assertEqual(q["duplicate_files"], 0)

    def test_ricerca_e_retrieve_first(self):
        cat = mem.build_catalog()
        hits = mem.search(cat, "pianeta gelatina criceto teleport")
        self.assertTrue(any(a["id"] == "env/gelatina" for a in hits))
        picks = mem.retrieve_for_plan(cat, "astronauta sul pianeta specchio")
        self.assertIn("environment", picks)
        self.assertTrue(any("specchio" in i for i in picks["environment"]))

    def test_crescita_continua_con_dedupe(self):
        with tempfile.TemporaryDirectory() as td:
            cat, _ = mem.seed_library(Path(td))
            before = mem.stats(cat)["total"]
            cat, made, skipped = mem.grow(Path(td), batch=18, catalog=cat)
            self.assertGreater(len(made), 0)
            self.assertEqual(mem.stats(cat)["total"], before + len(made))
            self.assertTrue(mem.qa(cat, Path(td))["pass"])

    def test_sheet(self):
        with tempfile.TemporaryDirectory() as td:
            cat, _ = mem.seed_library(Path(td))
            out, n = mem.make_sheet(cat, Path(td), Path(td) / "sheet.png")
            self.assertTrue(Path(out).exists())
            self.assertGreaterEqual(n, 70)


if __name__ == "__main__":
    unittest.main()
