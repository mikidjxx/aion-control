import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageDraw  # noqa: E402

import image_node_router_25d as router  # noqa: E402
import lora_identity_pack_25d as lora  # noqa: E402
import single_sheet_25d as single  # noqa: E402


def pannello(colore, dettaglio=None):
    img = Image.new("RGB", (200, 260), (246, 240, 230))
    d = ImageDraw.Draw(img)
    d.ellipse([40, 30, 160, 150], fill=colore)
    d.rectangle([55, 150, 145, 240], fill=dettaglio or colore)
    # texture: gradienti morbidi cosi' il gate finitura non boccia tutto
    for i in range(0, 200, 4):
        d.line([(i, 0), (i, 260)], fill=(246 - i // 8, 240 - i // 10, 230))
    d.ellipse([40, 30, 160, 150], fill=colore)
    d.rectangle([55, 150, 145, 240], fill=dettaglio or colore)
    return img


ASTRO = pannello((245, 190, 150), (240, 120, 40))     # pelle + arancio
CRICETO = pannello((235, 160, 60), (180, 40, 35))     # pelliccia + rosso
ALIENO = pannello((60, 200, 185), (40, 170, 160))     # teal
ROBOT = pannello((25, 30, 40), (230, 230, 225))       # visore scuro


class TestLicenzeRouter(unittest.TestCase):
    def test_apache_consentiti(self):
        for nome in ("black-forest-labs/FLUX.2-klein-4B",
                     "FLUX.2-klein-base-4B", "Tongyi-MAI/Z-Image-Turbo"):
            ok, _ = router.modello_consentito(nome)
            self.assertTrue(ok, nome)

    def test_bloccati_licenza(self):
        for nome in ("FLUX.2-klein-9B", "FLUX.2-dev", "FLUX.1-dev",
                     "HunyuanVideo", "MiniMax-H3", "modello-ignoto"):
            ok, motivo = router.modello_consentito(nome)
            self.assertFalse(ok, nome)
            self.assertTrue(motivo)

    def test_quota_22s_blocca_zerogpu_dry_run(self):
        piano = router.pianifica("aion_hamster teleport",
                                 refs=["ref.png"],
                                 quota_seconds_left=22,
                                 quota_reset_in_s=22 * 3600)
        self.assertEqual(piano["nodo"], "local-cpu-klein4b")
        self.assertTrue(piano["dry_run"])
        self.assertFalse(piano["esecuzione"])
        scartati = {s["nodo"]: s["motivo"] for s in piano["scartati"]}
        self.assertIn("quota ZeroGPU insufficiente",
                      scartati["hf-zerogpu-klein4b"])

    def test_quota_ok_sceglie_klein_con_reference(self):
        piano = router.pianifica("aion_astronaut planet",
                                 refs=["ref.png"], quota_seconds_left=300)
        self.assertEqual(piano["nodo"], "hf-zerogpu-klein4b")
        self.assertEqual(piano["licenza"], "Apache-2.0")
        self.assertEqual(piano["payload"]["data"][2],
                         "Distilled (4 steps)")

    def test_quota_ignota_niente_esecuzione_gpu(self):
        piano = router.pianifica("x", refs=["r.png"],
                                 quota_seconds_left=None)
        self.assertNotEqual(piano["nodo"], "hf-zerogpu-klein4b")

    def test_inference_api_mai_scelta_zero_spese(self):
        piano = router.pianifica("testo solo", refs=[],
                                 identity_critical=False,
                                 quota_seconds_left=0)
        self.assertNotEqual(piano["nodo"], "hf-inference-providers")
        self.assertTrue(any(s["nodo"] == "hf-inference-providers"
                            for s in piano["scartati"]))

    def test_parse_quota_error(self):
        q = router.parse_quota_error(
            "You have exceeded your ZeroGPU quota. Try again in 21:59:03")
        self.assertTrue(q["quota_esaurita"])
        self.assertEqual(q["reset_in_s"], 21 * 3600 + 59 * 60 + 3)
        self.assertIsNone(router.parse_quota_error("errore generico"))

    def test_guard_max_per_run(self):
        g = router.QuotaGuard(seconds_left=300, max_per_run=1)
        g.registra(45, "hf-zerogpu-klein4b")
        ok, _ = g.puo_spendere(45)
        self.assertFalse(ok)


class TestQaIdentita(unittest.TestCase):
    def test_faccia_ripetuta_beccata(self):
        # Pannello astronauta assegnato al criceto: deve bocciare.
        qa = lora.qa_identita(ASTRO, CRICETO,
                              {"astronauta": ASTRO, "alieno": ALIENO},
                              con_gate=False)
        self.assertEqual(qa["verdetto"], "SBAGLIATA-RIPETUTA")
        self.assertEqual(qa["altra_migliore"], "astronauta")

    def test_personaggio_giusto_ok(self):
        qa = lora.qa_identita(CRICETO, CRICETO,
                              {"astronauta": ASTRO, "alieno": ALIENO},
                              con_gate=False)
        self.assertEqual(qa["verdetto"], "IDENTITA-OK")
        self.assertGreater(qa["margine"], 0.08)


class TestPacchettoLora(unittest.TestCase):
    def test_pacchetto_quarantena_e_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            pannelli = [
                dict(immagine=CRICETO, vista="front view",
                     espressione="neutral", sorgente="sheet"),
                dict(immagine=ASTRO, vista="head close-up",
                     espressione="surprised", sorgente="sheet contaminata"),
                dict(immagine=CRICETO, vista="head close-up",
                     espressione="joy", sorgente="sheet",
                     quarantena_visiva="quarantena: QA visiva"),
            ]
            m = lora.costruisci_pacchetto(
                "criceto", pannelli, tmp, CRICETO,
                {"astronauta": ASTRO, "alieno": ALIENO})
            self.assertEqual(m["trigger"], "aion_hamster")
            self.assertEqual(m["immagini_dataset"], 1)
            self.assertEqual(m["quarantena"], 2)
            self.assertIn("NON lanciato", m["training"]["stato"])
            klein = Path(tmp, "config-klein4b.yaml").read_text()
            self.assertIn("FLUX.2-klein-base-4B", klein)
            self.assertIn("arch: flux2_klein_4b", klein)
            self.assertNotIn("klein-9B", klein)
            zimage = Path(tmp, "config-zimage-turbo.yaml").read_text()
            self.assertIn("assistant_lora_path", zimage)
            self.assertTrue(Path(tmp, "train_kaggle.py").exists())
            caption = Path(tmp, "dataset", "aion_hamster",
                           "aion_hamster_001.txt").read_text()
            self.assertTrue(caption.startswith("aion_hamster"))
            self.assertTrue(any("target 15-25" in a
                                for a in m["avvisi"]))


class TestSingleSheet(unittest.TestCase):
    def _pannelli(self):
        return [
            dict(personaggio="criceto", slot="fronte", immagine=CRICETO),
            dict(personaggio="criceto", slot="expr-gioia",
                 immagine=CRICETO),
            dict(personaggio="criceto", slot="expr-sorpresa",
                 immagine=ASTRO),  # faccia ripetuta
            dict(personaggio="astronauta", slot="fronte", immagine=ASTRO),
            dict(personaggio="astronauta", slot="expr-gioia",
                 immagine=ASTRO),
        ]

    def test_gate_boccia_faccia_ripetuta(self):
        ref = {"criceto": CRICETO, "astronauta": ASTRO}
        esito = single.valuta_pannelli(self._pannelli(), ref)
        self.assertFalse(esito["promossa"])
        self.assertEqual(esito["sbagliate"], 1)

    def test_workflow_coda_e_mancanti_dichiarati(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = {"criceto": CRICETO, "astronauta": ASTRO}
            r = single.workflow("criceto", self._pannelli(), ref, tmp,
                                quota_seconds_left=22)
            self.assertIn("expr-sorpresa",
                          r["single_sheet"]["slot_mancanti"])
            self.assertNotIn("expr-sorpresa",
                             r["single_sheet"]["slot_presenti"])
            self.assertTrue(r["coda_rigenerazione"])
            coda = {c["slot"]: c for c in r["coda_rigenerazione"]}
            self.assertIn("hamster face",
                          coda["expr-sorpresa"]["prompt"])
            self.assertIn("human face",
                          coda["expr-sorpresa"]["negative"])
            self.assertTrue(Path(r["single_sheet"]["file"]).exists())
            salvato = json.loads(Path(
                tmp, "workflow-criceto.json").read_text())
            self.assertEqual(salvato["personaggio"], "criceto")

    def test_prompt_specie_bloccato(self):
        p = single.prompt_slot("alieno", single.SLOT[3])
        self.assertIn("aion_alien", p["prompt"])
        self.assertIn("ONE single character", p["prompt"])
        self.assertIn("human face", p["negative"])


if __name__ == "__main__":
    unittest.main()
