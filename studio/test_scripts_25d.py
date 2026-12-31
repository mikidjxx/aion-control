"""Test leggeri degli script di automazione (studio/scripts/).

Coprono: aiuto in italiano e import di ogni script, dry-run senza
scritture, metriche QA su fotogrammi sintetici, testi del pack social,
piano episodio, coda render, backup, pulizia sicura.
Esecuzione: python3 -m unittest studio.test_scripts_25d -v
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

RADICE = Path(__file__).resolve().parent.parent
DIR_SCRIPT = RADICE / "studio" / "scripts"
sys.path.insert(0, str(DIR_SCRIPT))

NOMI_SCRIPT = ["episodio_da_descrizione", "stagione_batch", "schede_asset",
               "pack_social", "qa_contact_sheet", "render_farm", "backup_asset",
               "prepara_upload", "pulizia", "health_check", "benchmark", "libreria_asset"]


def carica(nome: str):
    spec = importlib.util.spec_from_file_location(nome, DIR_SCRIPT / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo
    spec.loader.exec_module(modulo)
    return modulo


class TestAiutoEImport(unittest.TestCase):
    def test_ogni_script_si_importa_e_ha_aiuto_in_italiano(self):
        for nome in NOMI_SCRIPT:
            with self.subTest(script=nome):
                carica(nome)
                esito = subprocess.run([sys.executable, str(DIR_SCRIPT / f"{nome}.py"), "--help"],
                                       capture_output=True, text=True, timeout=30)
                self.assertEqual(esito.returncode, 0, esito.stderr)
                self.assertIn("usage", esito.stdout.lower())
                # Almeno una parola italiana tipica nei testi di aiuto.
                self.assertTrue(any(p in esito.stdout.lower() for p in
                                    ("cartella", "file", "video", "episodio", "prova")),
                                esito.stdout)

    def test_sottocomandi_aiuto(self):
        for nome, sotto in (("schede_asset", "foglio"), ("render_farm", "esegui")):
            esito = subprocess.run([sys.executable, str(DIR_SCRIPT / f"{nome}.py"),
                                    sotto, "--help"], capture_output=True, text=True, timeout=30)
            self.assertEqual(esito.returncode, 0, esito.stderr)


class TestMetricheQA(unittest.TestCase):
    def setUp(self):
        self.qa = carica("qa_contact_sheet")

    def test_fotogrammi_fermi_bocciati(self):
        fermo = np.full((40, 40), 120, dtype=np.uint8)
        metriche = self.qa.metriche_dinamismo([fermo] * 6)
        self.assertEqual(metriche["moto_medio"], 0.0)
        self.assertEqual(metriche["frazione_ferma"], 1.0)
        self.assertEqual(metriche["verdetto"], "troppo statico")

    def test_fotogrammi_in_movimento_ok(self):
        frames = []
        for i in range(8):
            frame = np.zeros((40, 80), dtype=np.uint8)
            frame[:, i * 8:(i + 1) * 8] = 255  # barra luminosa che si sposta
            frames.append(frame)
        metriche = self.qa.metriche_dinamismo(frames)
        self.assertGreater(metriche["moto_medio"], 2.0)
        self.assertEqual(metriche["frazione_ferma"], 0.0)
        self.assertEqual(metriche["verdetto"], "ok")

    def test_dati_insufficienti(self):
        self.assertEqual(self.qa.metriche_dinamismo([])["verdetto"], "dati insufficienti")


class TestPackSocial(unittest.TestCase):
    def setUp(self):
        self.pack = carica("pack_social")

    def test_caption_inglese_con_hashtag(self):
        testo = self.pack.genera_caption("Sock Planet Chaos", "Leo chases a giant sock", "en")
        self.assertIn("Sock Planet Chaos", testo)
        self.assertIn("#aionorbit", testo)
        self.assertIn("no voices", testo)

    def test_caption_italiana(self):
        testo = self.pack.genera_caption("Pianeta Calzini", "", "it")
        self.assertIn("Guarda fino alla fine", testo)
        self.assertIn("#cartonianimati", testo)

    def test_hashtag_senza_doppioni_e_limitati(self):
        tag = self.pack.hashtag("Pianeta Calzini Giganti", "en", massimo=8)
        self.assertEqual(len(tag), len(set(tag)))
        self.assertLessEqual(len(tag), 8)
        self.assertTrue(all(t.startswith("#") for t in tag))

    def test_formati_attesi(self):
        self.assertEqual(set(self.pack.FORMATI), {"9:16", "1:1", "16:9"})


class TestPianoEpisodio(unittest.TestCase):
    def test_piano_beat_vincoli_niente_voci(self):
        ep = carica("episodio_da_descrizione")
        piano = ep.crea_piano("Pianeta Calzini", "Leo insegue un calzino gigante con Mia", 26)
        self.assertFalse(piano["voci"])
        self.assertLessEqual(len(piano["protagonisti"]), 2)
        self.assertEqual(piano["clip"][0]["beat"][0]["da_s"], 0)
        self.assertTrue(any("niente voci" in v for v in piano["vincoli"]))
        self.assertIn("schede_personaggio", piano["immagini_prima"])


class TestDryRunESicurezza(unittest.TestCase):
    def test_pulizia_dry_run_non_cancella(self):
        pulizia = carica("pulizia")
        with tempfile.TemporaryDirectory() as tmp:
            radice = Path(tmp)
            intermedio = radice / "frame-0001.png"
            intermedio.write_bytes(b"x" * 10)
            finale = radice / "episodio.mp4"
            finale.write_bytes(b"y" * 10)
            esito = pulizia.pulisci(radice)  # predefinito: prova a vuoto
            self.assertFalse(esito["eseguito"])
            self.assertTrue(intermedio.exists())
            esito = pulizia.pulisci(radice, esegui=True)
            self.assertTrue(esito["eseguito"])
            self.assertFalse(intermedio.exists())
            self.assertTrue(finale.exists())  # i finali non si toccano mai

    def test_backup_dry_run_non_scrive(self):
        backup = carica("backup_asset")
        with tempfile.TemporaryDirectory() as tmp:
            sorgente = Path(tmp) / "asset"
            sorgente.mkdir()
            (sorgente / "a.png").write_bytes(b"123")
            destinazione = Path(tmp) / "backup"
            manifesto = backup.crea_backup(sorgente, destinazione, dry_run=True)
            self.assertEqual(len(manifesto["file"]), 1)
            self.assertFalse(destinazione.exists())

    def test_coda_render_ripresa(self):
        farm = carica("render_farm")
        with tempfile.TemporaryDirectory() as tmp:
            coda = Path(tmp) / "coda.jsonl"
            farm.aggiungi(coda, "segmento 1", [sys.executable, "-c", "pass"])
            farm.aggiungi(coda, "segmento 2", [sys.executable, "-c", "raise SystemExit(3)"])
            esito = farm.esegui_coda(coda)
            self.assertEqual((esito["fatti"], esito["errori"]), (1, 1))
            esito2 = farm.esegui_coda(coda)  # ripresa: salta il fatto, riprova l'errore
            self.assertEqual(esito2["saltati_gia_fatti"], 1)

    def test_health_check_struttura(self):
        health = carica("health_check")
        rapporto = health.controlla()
        for chiave in ("python", "pillow", "numpy", "ffmpeg", "problemi", "script"):
            self.assertIn(chiave, rapporto)

    def test_benchmark_dry_run(self):
        bench = carica("benchmark")
        self.assertTrue(bench.esegui_benchmark(dry_run=True)["dry_run"])


if __name__ == "__main__":
    unittest.main()
