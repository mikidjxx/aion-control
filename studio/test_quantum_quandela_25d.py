import unittest
import quantum_quandela_25d as q

class T(unittest.TestCase):
    def test_quandela_ok(self):
        ok, msg = q.guard_quandela(60, 600, 1000, 200, 0, True)
        self.assertTrue(ok); self.assertIn("commerciale interno", msg)
        self.assertAlmostEqual(q.costo_crediti_quandela(1000), 1.001)
    def test_quandela_blocchi(self):
        self.assertFalse(q.guard_quandela(60, 600, 1000, 200, 0, False)[0])
        self.assertFalse(q.guard_quandela(301, 600, 1000, 200, 0, True)[0])
        self.assertFalse(q.guard_quandela(60, 30, 1000, 200, 0, True)[0])
        self.assertFalse(q.guard_quandela(60, 600, 1000, 200, 1, True)[0])
        self.assertFalse(q.guard_quandela(60, 600, 1000, 200, 0, True, "rivendita")[0])
        self.assertFalse(q.guard_quandela(60, 600, 1000, 200, 0, True, "training-ai")[0])
    def test_quarantene(self):
        self.assertFalse(q.guard_iqm("commerciale-interno")[0])
        self.assertTrue(q.guard_iqm("ricerca")[0])
        self.assertFalse(q.guard_qollab(None)[0])
        self.assertFalse(q.guard_qollab(0, True)[0])
        self.assertFalse(q.guard_qollab(100, False)[0])
        self.assertTrue(q.guard_qollab(100, True)[0])
        self.assertFalse(q.guard_alice_bob()[0])
    def test_ordine(self):
        commerciale = q.ordine_quantum()
        self.assertEqual(commerciale[1], "quandela-explorer")
        self.assertNotIn("iqm-resonance-starter", commerciale)
        self.assertNotIn("alice-bob-felis", commerciale)
        self.assertIn("iqm-resonance-starter", q.ordine_quantum("ricerca"))

if __name__ == "__main__":
    unittest.main()
