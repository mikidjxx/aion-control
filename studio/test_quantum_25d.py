import unittest, quantum_25d as q
class T(unittest.TestCase):
 def test_costi(self):
  self.assertAlmostEqual(q.costo_open_quantum("rigetti-cepheus-1-108q",100),.2055)
  self.assertAlmostEqual(q.costo_open_quantum("ionq-forte-1",100),4.98)
 def test_guard(self):
  self.assertFalse(q.guard_pubblico("token cliente","iqm-garnet",100,50,True)[0])
  self.assertFalse(q.guard_pubblico("layout sintetico","iqm-garnet",100,50,False)[0])
  self.assertTrue(q.guard_pubblico("layout sintetico","iqm-garnet",100,50,True)[0])
  self.assertFalse(q.guard_pubblico("layout","ionq-forte-1",100,.1,True)[0])
 def test_classico(self):
  r=q.risolvi_classico({(0,-1):-2,(1,-1):-1,(0,1):3},2)
  self.assertEqual(r["soluzione"],[1,0]); self.assertEqual(r["energia"],-2)
 def test_qbraid_attivo(self):
  nodo=next(n for n in q.NODI if n["id"]=="qbraid-simulator-free")
  self.assertEqual(nodo["stato"],"attivo-verificato")
  self.assertIn("costo 0",nodo["nota"])
 def test_qasm_eurohpc(self):
  self.assertIn("OPENQASM 3.0",q.qaoa_qasm(3))
  p=q.pacchetto_eurohpc(); self.assertEqual(p["durata_mesi"],3)
  self.assertIn("does not accelerate",p["nota"])
if __name__=="__main__": unittest.main()
