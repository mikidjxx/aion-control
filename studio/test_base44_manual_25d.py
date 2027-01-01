import unittest

import base44_manual_25d as b44
import free_ai_router_25d as router


class TestBase44(unittest.TestCase):
    def test_nodo_manuale_mai_automatico(self):
        nodi = router.NODI["app-satellite"]
        self.assertEqual(router.stato_nodo(nodi[0]), "manuale")
        self.assertFalse(router.nodo_attivo(nodi[0]))
        self.assertTrue(router.nodo_attivo(nodi[1]))  # fallback interno

    def test_pacchetto_votazione(self):
        p = b44.pacchetto("votazione-pianeta",
                          ["Ascensori", "Ghiaccioli", "Tamburi", "Palloncini"])
        self.assertIn("Ascensori", p["prompt"])
        self.assertIn("No login", p["prompt"])
        self.assertEqual(p["campi_csv"], ["pianeta", "voti"])

    def test_guard_blocca_segreti(self):
        with self.assertRaises(ValueError):
            b44.pacchetto("idee-gag", ["metti il token segreti qui"])
        self.assertTrue(b44.guard_richiesta("raccogli email dei fan"))

    def test_tipo_sconosciuto(self):
        with self.assertRaises(ValueError):
            b44.pacchetto("sito-motore")

    def test_csv_valido_e_email_scartata(self):
        ok = b44.valida_csv("votazione-pianeta",
                            "pianeta,voti\nAscensori,12\nTamburi,7\n")
        self.assertTrue(ok["ok"])
        self.assertEqual(len(ok["righe"]), 2)
        sporco = b44.valida_csv(
            "idee-gag", "idea,personaggio,voti\nciao,hamster,3\n"
                        "scrivimi a fan@example.com,robot,1\n")
        self.assertFalse(sporco["ok"])
        self.assertEqual(len(sporco["righe"]), 1)

    def test_csv_colonna_mancante(self):
        r = b44.valida_csv("guida-episodi", "episodio,titolo\n1,Gelatina\n")
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
