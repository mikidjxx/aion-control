import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from kokoro_tts import chunk_text, VOICES, KokoroTTS, speak_with_fallback
import ace_step_music as ace
import image_to_3d as i3d

class Kokoro(unittest.TestCase):
    def test_italian_voices(self):
        self.assertEqual(VOICES["if_sara"][0], "it"); self.assertEqual(VOICES["im_nicola"][0], "it")
    def test_chunking_never_truncates(self):
        text = ". ".join(["Frase numero %d del criceto astronauta" % i for i in range(30)]) + "."
        chunks = chunk_text(text)
        self.assertTrue(all(len(c) <= 320 for c in chunks))
        self.assertIn("numero 29", " ".join(chunks))
    def test_missing_model_piper_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            called = {}
            r = speak_with_fallback("ciao", f"{d}/x.wav", d, piper_fn=lambda t, o: called.update(t=t))
            self.assertEqual(r["engine"], "piper-fallback"); self.assertEqual(called["t"], "ciao")
    def test_unknown_voice(self):
        with self.assertRaises(ValueError):
            KokoroTTS("/nonexistent").synthesize("ciao", "/tmp/x.wav", voice="zz_nope")

class AceStep(unittest.TestCase):
    def test_license_gate(self):
        self.assertTrue(ace.license_gate("ACE-Step-v1-3.5B")["allowed"])
        self.assertFalse(ace.license_gate("musicgen-large")["allowed"])   # CC-BY-NC
        self.assertFalse(ace.license_gate("mmaudio")["allowed"])          # CC-BY-NC
        self.assertFalse(ace.license_gate("Ace-Step1.5-lora-x")["allowed"])
        self.assertFalse(ace.license_gate("mystery-model")["allowed"])
    def test_job_validation(self):
        with self.assertRaises(ValueError): ace.MusicJob(tags="x", duration_s=30).validate()
        with self.assertRaises(ValueError):
            ace.MusicJob(tags="cartoon orchestral playful", duration_s=999).validate()
    def test_quota_guard(self):
        with tempfile.TemporaryDirectory() as d:
            g = ace.QuotaGuard(f"{d}/ledger.json", daily_cap=2, cooldown_s=900)
            self.assertTrue(g.check(now=1_000_000)["allowed"])
            g.record(now=1_000_000)
            self.assertFalse(g.check(now=1_000_100)["allowed"])       # cooldown
            g.record(now=1_002_000)
            self.assertFalse(g.check(now=1_010_000)["allowed"])       # daily cap
    def test_kaggle_package_and_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            job = ace.MusicJob(tags="playful cartoon orchestral, marimba, 140 bpm", duration_s=30)
            pkg = ace.kaggle_package(job, f"{d}/pkg")
            self.assertFalse(pkg["executed"])
            meta = json.loads(Path(d, "pkg/kernel-metadata.json").read_text())
            self.assertTrue(meta["enable_gpu"])
            r = ace.hf_space_request(job, ace.QuotaGuard(f"{d}/l.json"), dry_run=True)
            self.assertEqual(r["status"], "dry-run")
            self.assertEqual(r["payload"]["finish"]["lufs"], -14.0)

class Image3D(unittest.TestCase):
    def test_license_gate(self):
        self.assertTrue(i3d.license_gate("triposr")["allowed"])                    # MIT clean
        self.assertFalse(i3d.license_gate("trellis2")["allowed"])                  # gated DINOv3
        self.assertTrue(i3d.license_gate("trellis2", ack_gated_deps=True)["allowed"])
        self.assertFalse(i3d.license_gate("unknown")["allowed"])
    def test_trellis_job_requires_ack(self):
        with self.assertRaises(ValueError):
            i3d.Image3DJob(image="x.png", backend="trellis2").validate()
    def test_glb_import_bundle(self):
        glb = Path(__file__).parent.parent / "proof/hamster_prop.glb"
        if not glb.exists(): self.skipTest("proof GLB not generated yet")
        plan = i3d.import_plan(glb, target_height_m=1.0)
        self.assertGreater(plan["triangles"], 500); self.assertTrue(plan["pbr"])
        self.assertAlmostEqual((plan["bbox_max"][1]-plan["bbox_min"][1]) * plan["scale"], 1.0, places=3)
        with tempfile.TemporaryDirectory() as d:
            b = i3d.write_import_bundle(glb, d)
            self.assertIn("aion_prop.tscn", b["files"]); self.assertIn("import_blender.py", b["files"])
            self.assertIn("Transform3D", Path(d, "aion_prop.tscn").read_text())
            self.assertIn("import_scene.gltf", Path(d, "import_blender.py").read_text())
    def test_bad_glb_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "bad.glb"); p.write_bytes(b"not a glb at all........")
            with self.assertRaises(ValueError): i3d.parse_glb(p)

if __name__ == "__main__":
    unittest.main(verbosity=2)
