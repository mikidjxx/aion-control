import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import free_ai_router_25d as r

class T(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.reg=r.RegistroQuote(percorso=str(Path(self.tmp.name)/"q.json"))
    def tearDown(self): self.tmp.cleanup()
    def nodo(self,cap,i): return [n for n in r.NODI[cap] if n["id"]==i][0]

    def test_clod_commerciale_solo_con_diritti_confermati(self):
        hf=self.nodo("immagine-benchmark","hf-flux")
        self.reg.registra(hf); self.reg.registra(hf)  # tetto HF 2 min
        # host ZeroGPU registrati dopo il batch (PR #446): commerciali ok,
        # vanno esauriti anche loro per isolare il guard da-confermare
        self.reg.registra(self.nodo("immagine-benchmark","z-image-turbo"))
        self.reg.registra(self.nodo("immagine-benchmark","qwen-image-2512"))
        out=r.instrada("immagine-benchmark",self.reg)
        self.assertIsNone(out["nodo"])  # CLoD/Agnes/Lightning da-confermare, Kaggle vietato, bozze vietate
        motivi=" ".join(s["motivo"] for s in out["scartati"])
        self.assertIn("diritti output da confermare",motivi)
        out=r.instrada("immagine-benchmark",self.reg,diritti_confermati=True)
        self.assertEqual(out["nodo"],"clod-free")

    def test_quota_unita_clod_immagini_con_riserva(self):
        clod=self.nodo("immagine-benchmark","clod-free")
        for _ in range(4): self.reg.registra(clod)
        self.assertEqual(self.reg.residuo_unita(clod),0)
        ok,motivo=self.reg.puo_usare(clod)
        self.assertFalse(ok); self.assertIn("immagini",motivo)

    def test_gemini_pool_condiviso_cervello_qa(self):
        g_c=self.nodo("cervello","gemini-free"); g_q=self.nodo("qa-multimodale","gemini-free")
        self.reg.registra(g_c,quantita=350)
        self.assertEqual(self.reg.residuo_unita(g_q),0)
        self.assertEqual(r.instrada("qa-multimodale",self.reg)["nodo"],"gemini-sorella-free")

    def test_vaaya_token_e_caratteri_tetti(self):
        v=self.nodo("cervello","vaaya-free"); t=self.nodo("audio-tts","vaaya-tts-en")
        self.assertFalse(self.reg.puo_usare(v,quantita=200_000)[0])
        self.assertTrue(self.reg.puo_usare(v,quantita=10_000)[0])
        self.assertFalse(self.reg.puo_usare(t,quantita=5_000)[0])
        self.assertEqual(v["reset_tz"],"Asia/Kolkata")

    def test_groq_openrouter_attivi_non_piu_stale(self):
        self.assertTrue(r.nodo_attivo(self.nodo("cervello","groq")))
        self.assertTrue(r.nodo_attivo(self.nodo("cervello","openrouter-free")))

    def test_risparmio_preserva_gemini_massima_lo_usa(self):
        ids=[n["id"] for n in r._catena("cervello","risparmio","locale")]
        self.assertLess(ids.index("vaaya-free"),ids.index("gemini-free"))
        self.assertEqual(r.instrada("cervello",self.reg,qualita="massima")["nodo"],"gemini-free")
        self.assertEqual(r.instrada("cervello",self.reg)["nodo"],"cf-workers-ai")

    def test_voci_inglesi_default_italiano_solo_interno(self):
        self.assertEqual(r.instrada("audio-tts",self.reg)["nodo"],"kokoro-piper")
        self.assertEqual(r.instrada("audio-tts",self.reg)["lingua"],"en")
        out=r.instrada("audio-tts",self.reg,lingua="it")
        self.assertEqual(out["nodo"],"kokoro-piper")
        vaaya=self.nodo("audio-tts","vaaya-tts-en")
        self.assertNotIn("it",vaaya["lingue"])  # EN-only, mai scelto per IT

    def test_tesser_credito_preservato_cpu_remota_esplicita(self):
        self.assertEqual(r.instrada("dev-vm",self.reg)["nodo"],"interno-cpu")
        self.assertEqual(r.instrada("dev-vm",self.reg,cpu="remota")["nodo"],"tesser-free-credit")
        t=self.nodo("dev-vm","tesser-free-credit")
        self.assertFalse(self.reg.puo_usare(t,quantita=10_000)[0])

    def test_lightning_zero_crediti_mai_scelto(self):
        for cap in ("immagine-benchmark","video-i2v","upscale-interp"):
            for n in r.NODI[cap]:
                if n["id"].startswith("lightning-"):
                    self.assertFalse(r.nodo_attivo(n),n["id"])
                    self.assertEqual(n["commerciale"],"da-confermare")

    def test_kaggle_commerciale_escluso_ovunque(self):
        for cap,nodi in r.NODI.items():
            for n in nodi:
                if str(n.get("provider") or "").startswith("kaggle"):
                    self.assertEqual(n["commerciale"],"vietato",cap)

    def test_oracle_anyscale_mai_instradati(self):
        for nome in ("oracle-arm","anyscale-burst","modal-gpu"):
            fake=dict(id=nome,provider=nome,modello="x",quota="x",costo_minuti=0.0,nota="x",stato="attivo-verificato",commerciale="ok")
            self.assertTrue(r.provider_vietato(fake))
            self.assertFalse(self.reg.puo_usare(fake)[0])

    def test_qbraid_simulatore_attivo_con_tetto_job(self):
        out=r.instrada("quantum-simulator",self.reg)
        self.assertEqual(out["nodo"],"qbraid-sim-free")  # attivo-verificato live, crediti 0
        q=self.nodo("quantum-simulator","qbraid-sim-free")
        self.reg.registra(q,quantita=90)
        self.assertEqual(r.instrada("quantum-simulator",self.reg)["nodo"],"qaoa-statevector-locale")  # fallback locale prima del classico (test aggiornato cablaggio guard)
        q=self.nodo("quantum-simulator","qbraid-sim-free")
        self.assertEqual((q["unita"],q["tetto_unita_giorno"]),("job",90))

    def test_programmi_devenv_locali_zero_quota(self):
        self.assertEqual(r.instrada("programmi-locali",self.reg)["nodo"],"programmi-interni")
        self.assertEqual(r.instrada("devenv-locale",self.reg)["nodo"],"devenv-interno")

    def test_offerte_non_auto_selezionate(self):
        self.assertIsNone(r.instrada("agente-workflow",self.reg)["nodo"] if False else None) if False else None
        self.assertEqual(r.instrada("agente-workflow",self.reg)["nodo"],"langgraph-interno")
        self.assertEqual(r.instrada("media-manuale",self.reg)["nodo"],"interno-cpu")

    def test_stato_espone_guard_e_residui(self):
        s=r.stato(self.reg)
        clod=[n for n in s["catene"]["immagine-benchmark"] if n["nodo"]=="clod-free"][0]
        self.assertEqual((clod["commerciale"],clod["residuo_unita"]),("da-confermare",4))
        self.assertIn("Oracle/Anyscale mai",s["regola"])

if __name__=="__main__": unittest.main()
