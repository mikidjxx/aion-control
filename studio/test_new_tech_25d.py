import unittest
import new_tech_25d as nt
import free_ai_router_25d as router


class TestNewTech(unittest.TestCase):
    def test_glitch_morto_e_alternative(self):
        g = [n for n in nt.NODI_NUOVI if n["id"] == "glitch"][0]
        self.assertEqual(g["stato"], "morto")
        self.assertIn("Cloudflare", g["nota"])

    def test_nodi_no_carta_e_quarantena(self):
        self.assertTrue(all(not n["carta"] for n in nt.NODI_NUOVI))
        kilo = [n for n in nt.NODI_NUOVI if n["id"] == "kilo-quarantena"][0]
        self.assertEqual(kilo["stato"], "quarantena")

    def test_agenti_meccanismi_e_vietati(self):
        self.assertIn("checkpoint", nt.AGENTI["grafo_episodio"])
        self.assertTrue(any("LiteLLM" in v for v in nt.AGENTI["vietati"]))

    def test_router_satellite_cloudflare_prima_di_base44(self):
        ids = [n["id"] for n in router.NODI["app-satellite"]]
        self.assertLess(ids.index("cloudflare-satellite"),
                        ids.index("base44-satellite"))

    def test_router_ovh_e_horde_non_automatici(self):
        cervello = {n["id"]: n for n in router.NODI["cervello"]}
        self.assertFalse(router.nodo_attivo(cervello["ovh-anonimo-ue"]))
        img = {n["id"]: n for n in router.NODI["immagine-benchmark"]}
        self.assertFalse(router.nodo_attivo(img["ai-horde"]))


if __name__ == "__main__":
    unittest.main()
