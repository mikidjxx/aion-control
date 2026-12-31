"""Test OpenArt manuale: pacchetto, prompt 7 regole, composite con fallback."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import director_system_25d as director
import openart_manual_25d as openart


def _plan():
    # Piano piccolo: 2 clip da 5s, bassa risoluzione, niente render pesanti.
    return director.plan_episode("La Sfida delle Tre Stelle", duration=10,
                                 width=180, height=320, fps=12)


class ExportPackageTest(unittest.TestCase):
    def test_package_structure_and_manual_honesty(self):
        plan = _plan()
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "pacchetto-openart"
            out = openart.export_openart_package(plan, pkg, make_zip=True)
            self.assertTrue(out["manual_only"])
            self.assertFalse(out["automatic"])
            self.assertTrue(Path(out["zip"]).exists())
            for sub in openart.DIRS.values():
                self.assertTrue((pkg / sub).is_dir(), sub)
            manifest = json.loads(
                (pkg / "openart-package.json").read_text(encoding="utf-8"))
            self.assertFalse(manifest["provider"]["public_rest_api"])
            self.assertEqual(manifest["provider"]["spend_by_engine"], 0)
            self.assertIn("token Muse NON possono pagare",
                          manifest["provider"]["cost_note"])
            # Schede per Characters, plate vuota, keyframe inizio/fine.
            used = {c for clip in plan["clips"] for c in clip["protagonists"]}
            for cid in used:
                self.assertTrue(
                    (pkg / "01-personaggi" / f"scheda-{cid}.png").exists())
                self.assertTrue(
                    (pkg / "01-personaggi" / f"personaggio-{cid}.md").exists())
            self.assertTrue(list((pkg / "02-ambiente").glob("plate-*.png")))
            self.assertEqual(
                len(list((pkg / "03-keyframe").glob("clip-*.png"))),
                2 * len(plan["clips"]))
            readme = (pkg / "README-OPENART.md").read_text(encoding="utf-8")
            for word in ("MANUALE", "Characters", "Director", "shot-00.mp4",
                         "14 $/mese", "crediti gratuiti", "API REST",
                         "--composite-openart"):
                self.assertIn(word, readme)

    def test_prompts_follow_seven_rules(self):
        plan = _plan()
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "pkg"
            openart.export_openart_package(plan, pkg)
            for clip in plan["clips"]:
                prompt = (pkg / "04-prompt" /
                          f"shot-{clip['index']:02d}.txt").read_text(
                              encoding="utf-8")
                spec = json.loads((pkg / "04-prompt" /
                                   f"shot-{clip['index']:02d}.json").read_text(
                                       encoding="utf-8"))
                self.assertEqual(director.find_banned(prompt), [])
                self.assertIn("UNA SOLA AZIONE", prompt)
                self.assertIn("0-3s / 3-6s / 6-10s", prompt)  # schema beat
                for beat in clip["beats"]:  # beat reali scalati sulla clip
                    self.assertIn(beat["role"], prompt)
                self.assertIn(clip["camera_label"], prompt)
                self.assertIn("UN SOLO movimento", prompt)
                self.assertIn(clip["physics"]["surface"], prompt)
                self.assertIn(clip["physics"]["particles"], prompt)
                for constraint in director.REQUIRED_CONSTRAINTS.values():
                    self.assertIn(constraint, prompt)
                self.assertIn("NO TEXT", prompt)
                self.assertIn("nessuna lettera", prompt)
                self.assertEqual(spec["file"],
                                 f"shot-{clip['index']:02d}.mp4")
                self.assertEqual(spec["aspect"], "9:16")
                self.assertEqual(spec["duration_s"], clip["duration"])
                self.assertLessEqual(len(spec["protagonists"]), 2)
                self.assertEqual(len(spec["camera_moves"]), 1)


class ImportCompositeTest(unittest.TestCase):
    def test_missing_and_defective_naming(self):
        plan = _plan()
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "pkg"
            openart.export_openart_package(plan, pkg)
            status = openart.inspect_returned_clips(plan, pkg)
            self.assertEqual([s["status"] for s in status],
                             ["missing"] * len(plan["clips"]))
            self.assertEqual([s["file"] for s in status],
                             ["shot-00.mp4", "shot-01.mp4"])
            bad = pkg / "05-clip-restituite" / "shot-00.mp4"
            bad.write_bytes(b"non e' un video")
            status = openart.inspect_returned_clips(plan, pkg)
            self.assertEqual(status[0]["status"], "defective")
            self.assertIn("rigenera solo questo shot", status[0]["detail"])

    def test_composite_uses_returned_and_fallback_with_qa(self):
        plan = _plan()
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "pkg"
            openart.export_openart_package(plan, pkg)
            # Una clip "restituita da OpenArt" (colore pieno), l'altra manca.
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                 "-i", "color=c=teal:s=180x320:r=12:d=5", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p",
                 str(pkg / "05-clip-restituite" / "shot-00.mp4")],
                check=True)
            out = Path(tmp) / "episodio.mp4"
            result = openart.composite_openart_package(plan, pkg, out)
            self.assertTrue(out.exists() and out.stat().st_size > 10000)
            self.assertEqual(result["openart_shots"], [0])
            self.assertEqual(result["fallback_shots"], [1])
            self.assertEqual(result["defective_segments"], [1])
            self.assertIn("shot-01.mp4", result["regen_hint"])
            self.assertAlmostEqual(result["duration_s"], plan["duration"],
                                   delta=0.6)
            sheet = pkg / "06-qa" / "contact-sheet-2s.png"
            self.assertTrue(sheet.exists())
            self.assertEqual(result["contact_sheet"]["every_s"], 2.0)
            qa = json.loads((pkg / "06-qa" / "qa-openart.json").read_text(
                encoding="utf-8"))
            self.assertEqual(qa["defective_segments"], [1])
            self.assertTrue(qa["manual_only"])


if __name__ == "__main__":
    unittest.main()
