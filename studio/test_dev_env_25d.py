import json, os, tempfile, unittest
from dev_env_25d import (BATCHES, codespaces_guard, devcontainer, generate,
                         godot_project_template, jupyterlite_build_command,
                         playground_notebook, status)

class TestDevEnv(unittest.TestCase):
    def test_batch3_licenses(self):
        self.assertEqual(sorted(BATCHES), [1, 2, 3])
        for b in BATCHES.values():
            for n, i in b["strumenti"].items():
                self.assertTrue(i["license"], n); self.assertTrue(i["uso"], n)
    def test_webcontainers_quarantine(self):
        w = BATCHES[1]["strumenti"]["webcontainers"]
        self.assertEqual(w["stato"], "manuale-quarantena")
    def test_codespaces_guard(self):
        self.assertTrue(codespaces_guard("dev test QA motore", 2, 2)["ok"])
        self.assertFalse(codespaces_guard("render farm episodi", 2, 2)["ok"])
        self.assertFalse(codespaces_guard("mining crypto", 1, 2)["ok"])
        self.assertFalse(codespaces_guard("dev test", 10, 4)["ok"])  # 40 core-hours
    def test_devcontainer_small_machine(self):
        d = devcontainer()
        self.assertEqual(d["hostRequirements"]["cpus"], 2)  # free-tier friendly
        json.dumps(d)
    def test_generate_files(self):
        with tempfile.TemporaryDirectory() as td:
            written = generate(td)
            self.assertEqual(len(written), 6)
            for rel in written:
                self.assertTrue(os.path.getsize(os.path.join(td, rel)) > 10, rel)
            dc = json.load(open(os.path.join(td, ".devcontainer/devcontainer.json")))
            self.assertEqual(dc["name"], "AION-STUDIO dev")
            nb = json.load(open(os.path.join(td, "studio/playground/aion-orbit.ipynb")))
            self.assertEqual(nb["metadata"]["kernelspec"]["name"], "python")
    def test_templates(self):
        self.assertIn("720", godot_project_template())
        self.assertEqual(jupyterlite_build_command()[0:2], ["jupyter", "lite"])
        self.assertEqual(playground_notebook()["nbformat"], 4)
    def test_status_honest(self):
        s = status()
        for i in s["game_env"].values():
            self.assertEqual(i["installed"], bool(i["path"]))
        self.assertTrue(s["zero_spese"])

if __name__ == "__main__":
    unittest.main()
