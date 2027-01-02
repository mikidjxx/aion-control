import unittest
from continuity_layers_25d import *
class T(unittest.TestCase):
    def test_layers_dense(self):
        self.assertEqual(layers_per_frame("baseline"),23)
        self.assertGreaterEqual(layers_per_frame(),60)
    def test_public_api_guard(self):
        ov=[a for a in PUBLIC_APIS if a["name"]=="openverse"][0]
        self.assertTrue(public_api_guard(ov,"cc0")[0])
        self.assertFalse(public_api_guard(ov,"by-nc")[0])
        self.assertFalse(public_api_guard(dict(name="quandela"))[0])
    def test_continuity(self):
        self.assertEqual(best_continuity("gpu-video")["node"],"hf-zerogpu-ltx")
        self.assertEqual(best_continuity("qpu-ottimizzazione")["node"],"classico-esatto-locale")
        self.assertNotIn("kaggle-test-interno",[best_continuity(c)["node"] for c in
            ("cpu-render","gpu-video","gpu-immagini","qpu-ottimizzazione","cervello")])
    def test_tools(self):
        kinds={t["kind"] for t in TOOLS}
        self.assertTrue({"disegno","registrazione","montaggio","render-3d"} <= kinds |
                        {"disegno-animazione","registrazione-audio"})
        st={t["name"]:t["installed"] for t in tool_status()}
        self.assertTrue(st["ffmpeg"] and st["mlt-melt"])
    def test_licenses(self):
        for lib in LIBRARIES:
            self.assertNotIn("NC",lib["license"]); self.assertNotIn("AGPL",lib["license"])
if __name__=="__main__": unittest.main()
