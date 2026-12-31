"""Test dialoghi TTS: copione, backend, lip-sync, scratch, mix, sidecar. Nessuna rete."""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dialogue_tts_25d as d


class ScriptTest(unittest.TestCase):
    def test_sample_bilingual(self):
        s = d.normalize_script(d.SAMPLE_SCRIPT)
        self.assertEqual(s["language"], "en")
        self.assertEqual(s["subtitle_language"], "it")
        self.assertTrue(all(ln["testo_it"] and ln["testo_en"] for ln in s["lines"]))
        self.assertIn("theme", s["characters"]["Criceto"])

    def test_italian_keys_and_validation(self):
        s = d.normalize_script({"lingua": "it", "personaggi": {"Criceto": {}},
                                "battute": [{"chi": "Criceto", "testo": "Ciao arena!"}]})
        self.assertEqual(s["lines"][0]["testo"], "Ciao arena!")
        with self.assertRaises(ValueError):
            d.normalize_script({"characters": {"A": {}}, "lines": [{"chi": "B", "testo": "x"}]})
        with self.assertRaises(ValueError):
            d.normalize_script({"language": "fr", "characters": {"A": {}},
                                "lines": [{"chi": "A", "testo": "x"}]})

    def test_pitch_speed_clamped(self):
        s = d.normalize_script({"characters": {"A": {"pitch": 99, "speed": 0}},
                                "lines": [{"chi": "A", "testo": "Ciao"}]})
        self.assertEqual(s["characters"]["A"]["pitch"], 2.0)
        self.assertEqual(s["characters"]["A"]["speed"], 0.5)


class BackendTest(unittest.TestCase):
    def test_detection_structure(self):
        found = d.detect_backends()
        for name in ("piper", "kokoro", "espeak", "flite", "blip"):
            self.assertIn(name, found)
            self.assertIn("license", found[name])
        self.assertTrue(found["blip"]["available"])
        self.assertEqual(found["flite"]["languages"], ["en"])

    def test_italian_never_flite(self):
        fake = {k: {"available": k in ("flite", "blip"), "note": "x"}
                for k in ("piper", "kokoro", "espeak", "flite", "blip")}
        self.assertEqual(d.choose_backend("it", "auto", fake), "blip")
        self.assertEqual(d.choose_backend("en", "auto", fake), "flite")
        with self.assertRaises(ValueError):
            d.choose_backend("it", "flite", {**fake, "flite": {"available": True, "note": "x"}})
        with self.assertRaises(ValueError):
            d.choose_backend("it", "piper", fake)


class LipSyncTest(unittest.TestCase):
    def test_visemes_cover_duration(self):
        vis = d.visemes_for_text("Ciao mamma, andiamo!", 2.0)
        self.assertAlmostEqual(sum(v["dur"] for v in vis), 2.0, places=2)
        self.assertIn("M", [v["viseme"] for v in vis])  # m/b/p bocca chiusa
        self.assertIn("A", [v["viseme"] for v in vis])

    def test_envelope_and_mouth(self):
        x = d.blip_line("Pronti? Via!", 400)
        env = d.envelope(x)
        self.assertTrue(env and max(env) > 0.5 and min(env) >= 0)
        line = {"start": 1.0, "duration": len(x) / d.SR, "envelope": env,
                "visemes": d.visemes_for_text("Pronti? Via!", len(x) / d.SR),
                "emozione": "sorpresa"}
        act = d.acting_at(line, 1.0 + line["duration"] / 2)
        self.assertGreater(act["eye_open"], 1.0)
        self.assertLess(act["brow"], 0)
        self.assertEqual(d.mouth_at(line, 99)[0], 0.0)


class ScratchMixTest(unittest.TestCase):
    def test_scratch_first_timeline_blip(self):
        script = {"language": "it", "characters": {"Criceto": {}, "Papera": {}},
                  "lines": [{"chi": "Criceto", "testo": "Ciao Papera!", "pausa": 0.2},
                            {"chi": "Papera", "testo": "Ciao Criceto, corriamo!", "pausa": 0.2}]}
        timeline, voice = d.build_scratch(script, backend="blip")
        self.assertEqual(timeline["backend"], "blip")
        self.assertLess(timeline["lines"][0]["end"], timeline["lines"][1]["start"])
        self.assertAlmostEqual(len(voice) / d.SR, timeline["duration"], delta=0.05)
        stereo, levels = d.mix_audio(timeline, voice)
        self.assertEqual(stereo.shape[1], 2)
        self.assertLessEqual(levels["peak_dbfs"], -0.5)

    def test_sidecars_and_cast(self):
        timeline, _ = d.build_scratch(d.SAMPLE_SCRIPT, backend="blip")
        with tempfile.TemporaryDirectory() as tmp:
            files = d.subtitle_sidecars(timeline, tmp, "prova")
            self.assertIn("Benvenuti", Path(files["srt_it"]).read_text(encoding="utf-8"))
            self.assertIn("Welcome", Path(files["srt_en"]).read_text(encoding="utf-8"))
            vtt = Path(files["captions_vtt"]).read_text(encoding="utf-8")
            self.assertIn("<v Criceto>", vtt)
            self.assertIn("[suono: ding]", vtt)
        cast = d.voice_cast(timeline)
        self.assertEqual(cast["Criceto"]["lines"], 2)
        self.assertTrue(cast["Papera"]["theme_notes_hz"])

    def test_sting_and_draw_frame(self):
        self.assertGreater(abs(d.branding_sting()).max(), 0.05)
        timeline, _ = d.build_scratch(d.SAMPLE_SCRIPT, backend="blip")
        img = d.draw_frame(timeline, timeline["lines"][1]["start"] + 0.3)
        self.assertEqual(img.size, (720, 1280))

    def test_flite_english_if_present(self):
        if not d.detect_backends()["flite"]["available"]:
            self.skipTest("flite assente")
        s = d.normalize_script(d.SAMPLE_SCRIPT)
        x, voice = d.synthesize_line("flite", "Hello arena!", s["characters"]["Criceto"], "en")
        self.assertGreater(len(x) / d.SR, 0.4)
        self.assertTrue(voice.startswith("flite:"))


if __name__ == "__main__":
    unittest.main()
