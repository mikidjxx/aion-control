import unittest
from free_programs_25d import PROGRAMS, status, inkscape_export

class TestPrograms(unittest.TestCase):
    def test_catalog_licenses(self):
        self.assertGreaterEqual(len(PROGRAMS), 20)
        for n, i in PROGRAMS.items():
            self.assertTrue(i["license"], n)
            self.assertTrue(i["use"], n)
    def test_armorpaint_excluded_paid(self):
        self.assertIn("PAGAMENTO", PROGRAMS["armorpaint"]["license"])
    def test_batch1_headless(self):
        for n in ("shotcut", "darktable", "tiled"):
            self.assertEqual(PROGRAMS[n]["batch"], 1)
            self.assertTrue(PROGRAMS[n]["headless"])
    def test_status_honest(self):
        s = status()
        for n, i in s.items():
            self.assertEqual(i["installed"], bool(i["path"]), n)
    def test_missing_fallback_honest(self):
        r = inkscape_export("/nonexistent.svg", "/tmp/x.png")
        if not status()["inkscape"]["installed"]:
            self.assertFalse(r["ok"]); self.assertIn("fallback", r)

if __name__ == "__main__":
    unittest.main()
