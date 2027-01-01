import unittest

import chinese_models_25d as cm


class TestChineseModels(unittest.TestCase):
    def test_validi_commerciali_no_carta(self):
        for nome, m in cm.MODELLI.items():
            self.assertTrue(m["commerciale_it"], nome)
            self.assertFalse(m["carta"], nome)

    def test_esclusi_bloccati(self):
        for nome in ("kling-free", "hunyuanvideo-1.5",
                     "alibaba-model-studio", "qwen-image-2.0"):
            ok, _ = cm.guard(nome)
            self.assertFalse(ok, nome)

    def test_quota_condivisa(self):
        p = cm.piano_quota()
        self.assertEqual(p["riservato_s"], 231)
        self.assertEqual(p["residuo_immagini_s"], 69)
        self.assertFalse(p["qwen_possibile"])
        p2 = cm.piano_quota(hero_ltx=False, keyshot_wan=False)
        self.assertEqual(p2["residuo_immagini_s"], 300)
        self.assertTrue(p2["qwen_possibile"])

    def test_guard_quota_e_skyreels(self):
        self.assertFalse(cm.guard("qwen-image-2512",
                                  quota_residua_s=69)[0])
        self.assertTrue(cm.guard("z-image-turbo",
                                 quota_residua_s=69)[0])
        self.assertFalse(cm.guard("skyreels-v3")[0])
        self.assertTrue(cm.guard("skyreels-v3",
                                 attribuzione=True)[0])
        self.assertFalse(cm.guard("skyreels-v3", attribuzione=True,
                                  servizio_internet=True)[0])
        self.assertTrue(cm.guard("wan-animate-2")[0])


if __name__ == "__main__":
    unittest.main()
