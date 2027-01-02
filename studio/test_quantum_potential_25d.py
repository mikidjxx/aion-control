import sys, unittest
sys.path.insert(0, __file__.rsplit("/",1)[0])
import quantum_potential_25d as q

class TestQuantumPotential(unittest.TestCase):
    def test_niente_quandela(self):
        self.assertNotIn("quandela", str(q.NODI_NUOVI).lower().replace("quandela escluso",""))
        self.assertIn("escluso", q.stato()["regola"].lower())
    def test_esatto_batte_greedy_stress(self):
        b=q.benchmark_stress()
        self.assertGreater(b["esatto"], b["greedy"])
        self.assertGreaterEqual(b["esatto"], b["annealing"])
    def test_piano_h24_caps(self):
        p=q.piano_h24(); uso=p["esatto"]["uso"]
        for r,c in uso.items(): self.assertLessEqual(c, q.CAPS[r]+1e-9, r)
        self.assertEqual(p["esatto"]["zerogpu_residuo"], 9)
    def test_qaoa_benchmark(self):
        b=q.qaoa_benchmark()
        self.assertGreater(b["prob_ottimo_qaoa"], b["prob_uniforme"])
        self.assertLess(b["energia_ottima_classica"], b["energia_attesa"])
    def test_guard(self):
        self.assertFalse(q.guard_qaoa(20)[0])
        self.assertFalse(q.guard_quanter(commerciale=True)[0])
        self.assertFalse(q.guard_quanter(automatico=True)[0])
        self.assertTrue(q.guard_quanter()[0])
    def test_cineca(self):
        p=q.pacchetto_cineca()
        self.assertIn("SOL", p["sistema"]); self.assertIn("mai render", p["nota"])

if __name__=="__main__": unittest.main()
