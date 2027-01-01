import json, tempfile, unittest
from pathlib import Path
from PIL import Image
import free_programs_25d as prog
import gemini_qa_25d as qa
import pipeline_qa_25d as pipe

class TestProgramsBatch1(unittest.TestCase):
    def test_status_full_honest(self):
        s = prog.status_full()
        for n, i in s.items():
            self.assertEqual(i["installed"], bool(i["path"]), n)
        self.assertTrue(s["darktable"]["installed"])
        self.assertTrue(s["tiled"]["installed"])
    def test_manual_guide_missing(self):
        g = prog.manual_guide("krita")
        self.assertIn("manuale", g["mode"] if not g["installed"] else "headless")
        self.assertEqual(g["license"], "GPL-3.0")
    def test_ldtk_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "livello.ldtk"
            prog.ldtk_write_level(p, entities=[{"__identifier": "Criceto"}])
            r = prog.ldtk_read_level(p)
            self.assertEqual((r["width"], r["solid"], r["entities"]), (24, 24, 1))
    def test_pbr_maps(self):
        with tempfile.TemporaryDirectory() as t:
            r = prog.pbr_maps(t, size=64)
            self.assertTrue(r["ok"])
            for p in r["maps"].values(): self.assertTrue(Path(p).exists())
    def test_adapter_dispatch(self):
        self.assertEqual(prog.adapter_for("darktable")["adapter"], "darktable_grade")
        self.assertIsNone(prog.adapter_for("natron")["adapter"])

class TestGeminiQA(unittest.TestCase):
    def _img(self, t, color=(200, 80, 40)):
        p = Path(t) / "k.png"; Image.new("RGB", (90, 160), color).save(p); return p
    def test_parse_json_with_noise(self):
        r = qa.parse_qa_text('ecco: {"score": 82, "verdict": "accept", "defects": [], "fix_hint": ""} fine')
        self.assertEqual(r["score"], 82); self.assertEqual(r["verdict"], "accept")
    def test_quota_guard_cap_and_rotation(self):
        with tempfile.TemporaryDirectory() as t:
            g = qa.QuotaGuard(Path(t) / "q.json", cap=2, today="2027-01-01")
            g.spend("custom.gemini"); g.spend("custom.gemini")
            self.assertEqual(g.remaining("custom.gemini"), 0)
            self.assertNotEqual(g.pick(), "custom.gemini")
            g2 = qa.QuotaGuard(Path(t) / "q.json", cap=2, today="2027-01-02")
            self.assertEqual(g2.remaining("custom.gemini"), 2)  # reset giornaliero
    def test_internal_gate_blank_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            r = qa.internal_gate(self._img(t, (128, 128, 128)))
            self.assertLess(r["score"], qa.ACCEPT_SCORE)
    def test_loop_regenerates_then_accepts(self):
        with tempfile.TemporaryDirectory() as t:
            img = self._img(t)
            answers = iter([
                {"status": 200, "text": '{"score":40,"verdict":"regenerate","defects":["piatto"],"fix_hint":"piu luce"}'},
                {"status": 200, "text": '{"score":88,"verdict":"accept","defects":[],"fix_hint":""}'}])
            g = qa.QuotaGuard(Path(t) / "q.json", today="2027-01-01")
            r = qa.qa_loop(lambda rnd, hint: img, "brief", guard=g,
                           runner=lambda a, p, i: next(answers))
            self.assertTrue(r["accepted"]); self.assertEqual(r["rounds"], 2)
    def test_429_rotates_then_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            img = self._img(t)
            g = qa.QuotaGuard(Path(t) / "q.json", today="2027-01-01")
            r = qa.qa_keyframe(img, "brief", guard=g,
                                runner=lambda a, p, i: {"status": 429, "text": ""})
            self.assertIn("internal-gate", r["source"])

class TestPipeline(unittest.TestCase):
    def test_metadata_en(self):
        plan = {"characters": [{"name": "Criceto"}, {"name": "Papera"}], "duration": 30}
        m = pipe.publish_metadata(plan, "gara")
        self.assertIn("Criceto vs Papera", m["title_en"])
        self.assertIn("#AION", m["hashtags"])
    def test_keyframe_drawn(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "k.png"
            pipe.draw_keyframe({"setting": {"id": "vulcano"},
                                "characters": [{"name": "Criceto"}]}, p)
            self.assertTrue(p.exists() and p.stat().st_size > 1000)

if __name__ == "__main__":
    unittest.main()
