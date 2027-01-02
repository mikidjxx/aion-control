import json
import pathlib
import unittest

from studio.arena_cycle3_25d import (
    LOGIN_QUEUE, MEGALODON_COUNT, SCALE_RATIO, invariants_ok,
)

ROOT = pathlib.Path(__file__).resolve().parent


class Ciclo3Test(unittest.TestCase):
    def test_invariants(self):
        self.assertTrue(invariants_ok())
        self.assertEqual(MEGALODON_COUNT, 1)
        self.assertAlmostEqual(SCALE_RATIO, 1.615, places=3)

    def test_login_queue_queued_not_done(self):
        self.assertGreaterEqual(len(LOGIN_QUEUE), 8)
        self.assertTrue(any("Comfy" in x for x in LOGIN_QUEUE))
        self.assertTrue(any("EverXCloud" in x for x in LOGIN_QUEUE))

    def test_qa_json_valid(self):
        files = sorted((ROOT / "qa_ciclo3").glob("*.json"))
        self.assertGreaterEqual(len(files), 10)
        for f in files:
            json.loads(f.read_text(encoding="utf-8"))

    def test_scripts_present(self):
        files = list((ROOT / "ciclo3_scripts").rglob("*"))
        self.assertGreaterEqual(len([f for f in files if f.is_file()]), 15)

    def test_runner_present(self):
        self.assertTrue((ROOT / "runner").is_dir())
        self.assertGreaterEqual(len(list((ROOT / "runner").rglob("*.*"))), 15)


if __name__ == "__main__":
    unittest.main()
