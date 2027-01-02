import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import audit_agent_25d as a

class TestAuditAgent(unittest.TestCase):
    def _repo(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "studio")); os.makedirs(os.path.join(d, "docs"))
        os.makedirs(os.path.join(d, "public"))
        open(os.path.join(d, "studio", "x_25d.py"), "w").write("x=1\n")
        open(os.path.join(d, "studio", "test_x_25d.py"), "w").write("import unittest\n")
        open(os.path.join(d, "studio", "free_ai_router_25d.py"), "w").write(
            "quandela oracle anyscale kaggle commerciale voci inglesi zero spese\n")
        open(os.path.join(d, "public", "index.html"), "w").write("<html>ok</html>")
        return d
    def test_audit_bilanciato(self):
        r = a.audit(self._repo())
        self.assertEqual(r["moduli"], 2); self.assertTrue(all(r["guard"].values()))
        self.assertGreaterEqual(r["bilanciamento"], 80)
    def test_segnala_squilibri(self):
        d = self._repo()
        open(os.path.join(d, "studio", "y_25d.py"), "w").write("y=1\n")
        open(os.path.join(d, "public", "index.html"), "w").write("Buffer \U0001F600")
        r = a.audit(d)
        self.assertIn("y_25d", r["senza_test"]); self.assertTrue(r["azioni"])
    def test_stato(self):
        s = a.stato(self._repo()); self.assertEqual(s["agente"], "audit-aion")

if __name__ == "__main__":
    unittest.main()
