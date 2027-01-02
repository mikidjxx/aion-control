import json, pathlib, unittest
import manuale15_25d as m
class T(unittest.TestCase):
 def test_spec(self):
  self.assertEqual(m.SPEC["frame_totali"], 900*24); self.assertTrue(m.timeline_ok())
 def test_render(self):
  self.assertEqual(m.render_ore(1), 6.0); self.assertEqual(m.render_ore(0.1), 0.6)
 def test_sostituti(self):
  self.assertGreaterEqual(len(m.SOSTITUTI), 30)
  self.assertTrue(all(s and g for _, s, _, g in m.SOSTITUTI))
  self.assertFalse(any("Quandela" in str(x) or "Oracle" in str(x) for x in m.SOSTITUTI))
 def test_guard(self):
  self.assertFalse(m.guard_cavernicoli("continua-serie")[0])
  self.assertTrue(m.guard_cavernicoli("libreria")[0])
 def test_bible(self):
  b = json.loads((pathlib.Path(__file__).parent/"cavernicoli_bible.json").read_text())
  self.assertEqual(len(b["duo"]), 2); self.assertIn("bloccata", b["stato"])
 def test_gate(self):
  self.assertEqual(list(m.GATE), ["M0","M1","M2","M3","M4"])
if __name__ == "__main__": unittest.main()
