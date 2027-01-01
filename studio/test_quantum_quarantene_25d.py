import unittest
import quantum_quarantene_25d as q

class T(unittest.TestCase):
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
        self.assertEqual(commerciale, ["classico-annealing",
                                       "open-quantum-public",
                                       "eurohpc-quantum"])
        self.assertNotIn("iqm-resonance-starter", commerciale)
        self.assertNotIn("alice-bob-felis", commerciale)
        self.assertIn("iqm-resonance-starter", q.ordine_quantum("ricerca"))
    def test_nessun_quandela(self):
        self.assertNotIn("quandela", str(q.stato()).lower())

if __name__ == "__main__":
    unittest.main()
