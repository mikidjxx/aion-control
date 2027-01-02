"""Test del runner coda: conversione params e flusso claim->render->upload->complete
con sito finto in locale (niente rete vera, niente token veri)."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import queue_runner


class FakeSite:
    """Registra le chiamate e risponde come il Worker vero."""

    def __init__(self, jobs):
        self.jobs = list(jobs)
        self.calls = []
        self.parts = {}

    def engine(self, action, **kw):
        self.calls.append((action, kw))
        if action == "claim":
            return {"job": self.jobs.pop(0) if self.jobs else None, "queued": len(self.jobs)}
        return {"ok": True, "state": "done" if action == "complete" else "queued"}

    def call(self, path, payload=None, method="POST", raw=None, timeout=120):
        self.calls.append((path, payload or {"raw": len(raw or b"")}))
        if payload and payload.get("action") == "open":
            return {"id": 42, "version": "v1", "part_bytes": 4, "parts": 99}
        if "/part" in path:
            return {"state": "imported"}
        return {"ok": True}

    def live(self, state):
        self.calls.append(("live", state))


JOB = {"id": 7, "attempt": 1, "params": {
    "title": "Prova coda", "lines": ["Ciao!"], "duration": 3, "mode": "presentazione",
    "mood": "giorno", "theme": "vulcano", "seed": 7, "replay": "no",
    "thumbnail": "no", "metadata": "no", "racers": "criceto,papera"}}


class QueueRunnerTest(unittest.TestCase):
    def test_params_si_no_e_racers(self):
        p = queue_runner.engine_params(JOB["params"])
        self.assertIs(p["replay"], False)
        self.assertIs(p["thumbnail"], True)   # forzati per Libreria
        self.assertIs(p["metadata"], True)
        self.assertEqual(p["racers"], ["criceto", "papera"])

    def test_flusso_completo_con_render_finto(self):
        site = FakeSite([JOB])
        claimed = site.engine("claim", runner="pc")
        with tempfile.TemporaryDirectory() as tmp:
            # Render finto: autonomous_25d sostituito da uno script che crea l'mp4.
            fake = Path(tmp) / "fake_engine.py"
            fake.write_text(
                "import json,sys\n"
                "out=sys.argv[sys.argv.index('--out')+1]\n"
                "open(out,'wb').write(b'0123456789')\n"
                "print(json.dumps({'file':out,'bytes':10,'extras':{}}))\n")
            original = queue_runner.HERE
            try:
                # process() chiama HERE/autonomous_25d.py: puntiamolo alla cartella finta.
                (Path(tmp) / "autonomous_25d.py").write_text(fake.read_text())
                queue_runner.HERE = Path(tmp)
                ok = queue_runner.process(site, "pc", claimed["job"], tmp)
            finally:
                queue_runner.HERE = original
            self.assertTrue(ok)
            actions = [c[0] for c in site.calls]
            self.assertIn("heartbeat", actions)
            self.assertIn("complete", actions)
            complete = [kw for a, kw in site.calls if a == "complete"][0]
            self.assertEqual(complete["import_id"], 42)
            self.assertEqual(complete["id"], 7)
            opens = [kw for a, kw in site.calls if a == "/api/video-imports"]
            self.assertEqual(opens[0]["purpose"], "archive")  # Libreria, niente auto-pubblicazione
            self.assertEqual(opens[0]["source"], "engine25d")
            parts = [kw for a, kw in site.calls if "/part" in str(a)]
            self.assertEqual(len(parts), 3)  # 10 byte, pezzi da 4

    def test_user_agent_esplicito_antiblocco_cloudflare(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["ua"] = self.headers.get("User-Agent")
                body = b'{"ok": true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        try:
            site = queue_runner.Site(f"http://127.0.0.1:{server.server_port}", "token-finto")
            self.assertEqual(site.call("/api/engine-25d", {"action": "claim"}), {"ok": True})
        finally:
            thread.join(timeout=5)
            server.server_close()
        self.assertTrue(seen["ua"].startswith("AION-Queue-Runner/1.0"))

    def test_render_fallito_segnala_fail(self):
        site = FakeSite([JOB])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "autonomous_25d.py").write_text(
                "import sys; print('boom', file=sys.stderr); sys.exit(3)\n")
            original = queue_runner.HERE
            try:
                queue_runner.HERE = Path(tmp)
                ok = queue_runner.process(site, "pc", JOB, tmp)
            finally:
                queue_runner.HERE = original
            self.assertFalse(ok)
            fails = [kw for a, kw in site.calls if a == "fail"]
            self.assertEqual(len(fails), 1)
            self.assertIn("boom", fails[0]["error"])


if __name__ == "__main__":
    unittest.main()


class Audit3RunnerTest(unittest.TestCase):
    def test_upload_streaming_retry_pezzo(self):
        import queue_runner as qr
        class Flaky(FakeSite):
            def __init__(self):
                super().__init__([]); self.tries = 0
            def call(self, path, payload=None, method="POST", raw=None, timeout=120):
                if payload and payload.get("action") == "open":
                    return {"id": 9, "version": "v1", "part_bytes": 4}
                self.tries += 1
                if self.tries == 1:
                    raise RuntimeError("rete giu un attimo")
                return {"state": "imported"}
        with tempfile.TemporaryDirectory() as tmp:
            mp4 = Path(tmp) / "v.mp4"; mp4.write_bytes(b"12345678")
            site = Flaky()
            job = {"id": 3, "params": {"title": "T"}}
            self.assertEqual(qr.upload_to_library(site, job, mp4, 3, "nota"), 9)
            self.assertGreaterEqual(site.tries, 3)  # 1 fallito + 2 pezzi ok

    def test_heartbeat_respinto_segna_lease_perso(self):
        import queue_runner as qr
        class Site:
            def engine(self, action, **kw):
                return {"ok": False, "state": "running", "hint": "altro runner"}
            def live(self, state):
                pass
        heart = qr.Heartbeat(Site(), "pc-stale", {"id": 1, "attempt": 1, "params": {}})
        heart.beat()
        self.assertTrue(heart.lost_lease)
