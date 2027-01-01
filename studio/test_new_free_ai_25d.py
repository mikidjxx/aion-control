import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import new_free_ai_25d as n
import free_ai_router_25d as r
from dialogue_tts_25d import normalize_script
from kokoro_tts import KokoroTTS
import inspect

class T(unittest.TestCase):
    def test_batch3_no_card(self):
        self.assertEqual(set(n.NODI_NUOVI), {"clod","vaaya","perplexity-computer"})
        for v in n.NODI_NUOVI.values(): self.assertFalse(v["carta"])
        self.assertFalse(n.guard("clod", topup=True)[0])
    def test_router_nodes_not_auto(self):
        ids=[x["id"] for c in r.NODI.values() for x in c]
        for i in ("clod-free","clod-video-free","clod-cervello","vaaya-free","vaaya-tts-en","perplexity-computer"):
            self.assertIn(i, ids)
        nodi={x["id"]:x for c in r.NODI.values() for x in c}
        self.assertEqual(nodi["clod-free"]["stato"], "attivo-verificato")
        self.assertEqual(nodi["clod-cervello"]["stato"], "attivo-verificato")
        self.assertEqual(nodi["clod-video-free"]["stato"], "da-attivare")
        self.assertEqual(n.NODI_NUOVI["clod"]["stato"], "attivo-verificato")
        self.assertEqual(nodi["vaaya-free"]["stato"], "attivo-verificato")
        self.assertEqual(nodi["vaaya-tts-en"]["stato"], "attivo-verificato")
        self.assertEqual(n.NODI_NUOVI["vaaya"]["stato"], "attivo-verificato")
        self.assertNotIn("sambanova-free", ids)
        # da-attivare/manuale mai scelti: video sceglie wan/kaggle o nessuno, mai clod
        self.assertNotEqual(r.instrada("video-i2v")["nodo"], "clod-video-free")
    def test_offerte_batch3_guards(self):
        self.assertEqual(set(n.OFFERTE_2027_01_02), {"xpectrum","tesser","next-u"})
        for v in n.OFFERTE_2027_01_02.values(): self.assertFalse(v["carta"])
        self.assertFalse(n.guard_offerta("xpectrum", topup=True)[0])
        self.assertFalse(n.guard_offerta("tesser", credito_residuo_usd=0)[0])
        self.assertFalse(n.guard_offerta("next-u", pubblicazione_commerciale=True)[0])
        ids=[x["id"] for c in r.NODI.values() for x in c]
        for i in ("xpectrum-free-credit","tesser-free-credit","next-u-trial","videoo-quarantena"):
            self.assertIn(i, ids)
        self.assertEqual(r.instrada("agente-workflow")["nodo"], "interno-cpu")
        self.assertEqual(r.instrada("dev-vm")["nodo"], "tesser-free-credit")
        self.assertEqual(n.OFFERTE_2027_01_02["tesser"]["stato"], "attivo-verificato")
        self.assertEqual(r.instrada("media-manuale")["nodo"], "interno-cpu")
    def test_english_voices_default(self):
        s=normalize_script({"characters":{"AION":{"preset":"aion"}},
                            "lines":[{"chi":"AION","testo_en":"Hello world"}]})
        self.assertEqual(s["language"], "en")
        self.assertIn('voice: str = "af_heart"', inspect.getsource(KokoroTTS.synthesize))
        self.assertEqual(n.VOCE_DEFAULT["lingua"], "en")
    def test_graphics_push_rejects_weak(self):
        self.assertTrue(any("bocciato" in x for x in n.GRAPHICS_PUSH))
if __name__=="__main__": unittest.main()
