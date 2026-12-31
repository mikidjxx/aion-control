"""Test reporter stato live: contratto JSON, fasi, percent/ETA, log, preview."""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image
import progress_25d as prog

FIELDS = {"job", "mode", "template", "brief", "phase", "scene", "shot", "frame",
          "total_frames", "percent", "eta_s", "elapsed_s", "workers", "queue",
          "log", "preview", "updated_at"}


class ReporterTest(unittest.TestCase):
    def make(self, tmp, **kw):
        return prog.ProgressReporter(
            job="test-job", mode="film", template="battaglia-squadre",
            brief="eroi contro mostri", state_path=Path(tmp) / "stato.json",
            preview_path=Path(tmp) / "anteprima.jpg", total_frames=1440,
            workers=3, **kw)

    def test_contract_fields_and_phases(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp)
            for phase in prog.PHASES:
                state = r.update(phase=phase, force=True)
                self.assertTrue(FIELDS <= set(state), FIELDS - set(state))
                self.assertEqual(state["phase"], phase)
            saved = json.loads((Path(tmp) / "stato.json").read_text())
            self.assertTrue(FIELDS <= set(saved))
            self.assertEqual(saved["job"], "test-job")
            self.assertTrue(saved["updated_at"])

    def test_percent_and_eta(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp)
            r.update(phase="render", frame=0, force=True)
            time.sleep(0.25)
            state = r.update(frame=240, force=True)
            self.assertGreater(state["percent"], 10)
            self.assertLess(state["percent"], 94)
            self.assertIsNotNone(state["eta_s"])
            self.assertGreater(state["eta_s"], 0)
            done = r.done()
            self.assertEqual(done["percent"], 100.0)
            self.assertEqual(done["eta_s"], 0)
            self.assertEqual(done["status"], "done")

    def test_log_italian_and_capped(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp)
            r.update(phase="render", force=True)
            self.assertTrue(any("Render" in line for line in r.log))
            for i in range(60):
                r.update(message=f"passo {i}", force=True)
            self.assertLessEqual(len(r.state()["log"]), 40)

    def test_preview_thumbnail_light(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp)
            img = Image.new("RGB", (720, 1280), (200, 80, 60))
            r.update(phase="render", frame=10, preview_img=img, force=True)
            preview = Path(tmp) / "anteprima.jpg"
            self.assertTrue(preview.exists())
            self.assertLess(preview.stat().st_size, 60_000)
            with Image.open(preview) as thumb:
                self.assertLessEqual(thumb.width, 270)
            self.assertEqual(r.state()["preview"], str(preview))

    def test_throttle_overhead(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp, min_interval_s=0.5)
            r.update(phase="render", frame=0, force=True)
            writes_before = r.writes
            t0 = time.time()
            for i in range(2000):
                r.update(frame=i)
            elapsed = time.time() - t0
            self.assertLess(elapsed, 0.5)  # 2000 update quasi gratuiti
            self.assertLessEqual(r.writes - writes_before, 2)

    def test_invalid_phase_and_error_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp)
            with self.assertRaises(ValueError):
                r.update(phase="banana")
            state = r.error("ffmpeg caduto")
            self.assertEqual(state["status"], "error")
            self.assertTrue(any("Errore" in line for line in state["log"]))

    def test_payload_matches_engine_live_contract(self):
        # docs/motore-live.md: job {id,title}, queue array,
        # preview {frame, image data-URL <= 45000 caratteri}.
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {}, clear=True):
                r = self.make(tmp)
            self.assertIsNone(r.endpoint)  # senza token: nessun POST
            img = Image.new("RGB", (720, 1280), (30, 120, 200))
            r.update(phase="render", frame=612, preview_img=img, force=True)
            payload = r.payload()
            self.assertEqual(payload["job"], {"id": "test-job",
                                              "title": "eroi contro mostri"})
            self.assertEqual(payload["queue"], [])
            self.assertEqual(payload["preview"]["frame"], 612)
            self.assertTrue(payload["preview"]["image"].startswith(
                "data:image/jpeg;base64,"))
            self.assertLessEqual(len(payload["preview"]["image"]),
                                 prog.PREVIEW_MAX_CHARS)
            for field in FIELDS:
                self.assertIn(field, payload)
            # il JSON locale conserva invece il path della miniatura
            self.assertEqual(r.state()["preview"],
                             str(Path(tmp) / "anteprima.jpg"))

    def test_default_endpoint_from_token_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ,
                                 {"AION_ENGINE_TOKEN": "x"}, clear=True):
                r = self.make(tmp)
            self.assertEqual(r.endpoint, prog.DEFAULT_ENDPOINT)
            self.assertTrue(r.endpoint.endswith("/api/engine-live"))
            with mock.patch.dict(os.environ,
                                 {"ENGINE_RUNNER_TOKEN": "x",
                                  "AION_PROGRESS_ENDPOINT": "off"}, clear=True):
                r = self.make(tmp)
            self.assertIsNone(r.endpoint)  # "off" disattiva il POST

    def test_post_failure_never_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.make(tmp, endpoint="http://127.0.0.1:9/stato")
            state = r.update(phase="render", frame=5, force=True)
            self.assertEqual(state["phase"], "render")
            self.assertGreaterEqual(r.post_errors, 0)


if __name__ == "__main__":
    unittest.main()
