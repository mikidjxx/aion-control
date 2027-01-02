import unittest

from design7_integrazioni_25d import (
    ESCLUSI, INTEGRAZIONI, SCHERMATE, SEZIONE_CERVELLI_GPU,
    per_schermata, riepilogo_stati,
)

STATI_VALIDI = {"attivo-verificato", "da-attivare", "manuale",
                "quarantena", "bloccato-zero-crediti"}


class TestDesign7Integrazioni(unittest.TestCase):
    def test_quandela_non_ricompare(self):
        ids = [i["id"] for i in INTEGRAZIONI]
        self.assertNotIn("quandela", ids)
        for i in INTEGRAZIONI:
            self.assertNotIn("quandela", i["nome"].lower())
        self.assertIn("quandela", [e["id"] for e in ESCLUSI])

    def test_stati_onesti_e_guard(self):
        for i in INTEGRAZIONI:
            self.assertIn(i["stato"], STATI_VALIDI, i["id"])
            self.assertTrue(i["guard"].strip(), i["id"])
            self.assertTrue(i["quota"].strip(), i["id"])
            self.assertTrue(i["schermate"], i["id"])

    def test_copertura_schermate(self):
        # Cervelli e GPU e' la casa principale; Crea/Motore/Pubblica
        # ricevono solo le integrazioni che servono li'.
        self.assertGreaterEqual(len(per_schermata(SEZIONE_CERVELLI_GPU)), 12)
        for s in ("02-crea-video", "03-motore-live", "05-pubblica"):
            self.assertTrue(per_schermata(s), s)
        for s in SCHERMATE:
            for i in per_schermata(s):
                self.assertIn(s, i["schermate"])

    def test_niente_spesa_nascosta(self):
        testo = " ".join(i["guard"] + i["quota"] for i in INTEGRAZIONI).lower()
        for vietato in ("auto-reload on", "top-up automatico", "carta richiesta"):
            self.assertNotIn(vietato, testo)
        self.assertGreater(riepilogo_stati()["attivo-verificato"], 5)


if __name__ == "__main__":
    unittest.main()
