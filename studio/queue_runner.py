#!/usr/bin/env python3
"""Runner locale della coda motore AION: il pezzo che mancava.

Il sito accoda i job (POST /api/engine-25d) ma il Worker non puo' eseguire
Python. Questo runner gira sul computer, reclama il job piu' vecchio
(action=claim), lo rende con studio/autonomous_25d.py, carica l'mp4 in
Libreria con l'upload a pezzi esistente (/api/video-imports open/part) e
chiude il job (action=complete). Durante il render manda heartbeat
(action=heartbeat, rinnova il lease) e stato live a /api/engine-live
(contratto docs/motore-live.md), cosi' #engine-live mostra il lavoro vero.

Uso (un comando):
    AION_ENGINE_TOKEN=... python3 studio/queue_runner.py

Token: stesso valore del segreto Worker ENGINE_RUNNER_TOKEN (oppure il
token dashboard). Mai nel repository, mai in chat: solo in env.

Opzioni:
    --once         processa al massimo un job, poi esce
    --until-empty  processa finche' la coda e' vuota, poi esce
    --poll N       secondi tra un controllo e l'altro (predefinito 10)
    --site URL     base del sito (predefinito produzione, o env AION_SITE_URL)
    --out-dir DIR  dove tenere mp4/thumbnail/metadata (predefinito studio/out-queue)

Senza flag gira in loop: e' il modo normale, lascialo acceso.
Se il runner si ferma a meta' render, il lease scade (120 s) e il job
torna in coda da solo; dopo 3 tentativi il pannello lo segna fallito con
il motivo in italiano e il pulsante Riprova.
"""
import argparse
import base64
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SITE = "https://aion-control.mikistassi97.workers.dev"
BOOL_PARAMS = ("replay", "captions", "thumbnail", "metadata",
               "contact_sheet", "cinematography", "depth_of_field")


def log(msg):
    print(f"[queue-runner] {msg}", flush=True)


class Site:
    """Client HTTP minimo del sito. Il token vive solo in env e in header."""

    def __init__(self, base, token):
        self.base = base.rstrip("/")
        self.token = token

    def call(self, path, payload=None, method="POST", raw=None, timeout=120):
        url = self.base + path
        data = raw if raw is not None else json.dumps(payload or {}).encode()
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + self.token,
            "Content-Type": "application/octet-stream" if raw is not None else "application/json",
            "Content-Length": str(len(data)),
            # Senza UA esplicito Cloudflare blocca urllib (403, error 1010).
            "User-Agent": "AION-Queue-Runner/1.0 (+https://aion-control.mikistassi97.workers.dev)",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {body}") from None

    def engine(self, action, **kw):
        return self.call("/api/engine-25d", {"action": action, **kw})

    def live(self, state):
        try:
            self.call("/api/engine-live", state, timeout=30)
        except Exception as e:  # il monitor non deve mai bloccare il render
            log(f"monitor live non raggiungibile ({e}); continuo")


def engine_params(params):
    """Params del pannello (si/no, racers stringa) -> params del motore."""
    p = dict(params or {})
    for key in BOOL_PARAMS:
        if isinstance(p.get(key), str):
            p[key] = p[key].strip().lower() in ("si", "sì", "yes", "true", "1")
    if isinstance(p.get("racers"), str):
        p["racers"] = [r.strip() for r in p["racers"].split(",") if r.strip()]
    # Thumbnail e metadata sempre: servono a Libreria e pubblicazione.
    p["thumbnail"] = True
    p["metadata"] = True
    return p


def probe_seconds(path, fallback):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=60)
        return round(float(out.stdout.strip()), 2)
    except Exception:
        return fallback


def small_preview(mp4, thumb_png, workdir):
    """Thumbnail JPEG leggera (<=45k caratteri data-URL) per #engine-live."""
    src = thumb_png if thumb_png and Path(thumb_png).exists() else None
    out = Path(workdir) / "preview.jpg"
    cmd = (["ffmpeg", "-y", "-i", str(src)] if src else
           ["ffmpeg", "-y", "-ss", "1", "-i", str(mp4), "-frames:v", "1"])
    cmd += ["-vf", "scale=320:-2", "-q:v", "7", str(out)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        data = base64.b64encode(out.read_bytes()).decode()
        url = "data:image/jpeg;base64," + data
        return url if len(url) <= 45000 else None
    except Exception:
        return None


class Heartbeat(threading.Thread):
    """Rinnova il lease e alimenta #engine-live mentre il render gira."""

    def __init__(self, site, runner, job):
        super().__init__(daemon=True)
        self.site, self.runner, self.job = site, runner, job
        self.phase = "render"
        self.preview = None
        self.started = time.time()
        self.stop_flag = threading.Event()
        self.lost_lease = False

    def run(self):
        while not self.stop_flag.wait(10):
            self.beat()

    def beat(self):
        elapsed = int(time.time() - self.started)
        params = self.job["params"]
        try:
            out = self.site.engine("heartbeat", id=self.job["id"], runner=self.runner,
                                   progress={"phase": self.phase, "elapsed_s": elapsed})
            if out.get("ok") is False:
                # Lease perso / job di un altro runner: segnala, il render
                # va fermato per non produrre doppioni in Libreria.
                self.lost_lease = True
                log(f"heartbeat respinto ({out.get('hint') or out.get('state')}): fermo il render")
        except Exception as e:
            log(f"heartbeat fallito ({e}); continuo")
        state = {
            "job": {"id": str(self.job["id"]), "title": params.get("title")},
            "mode": params.get("mode"), "template": params.get("story_template"),
            "brief": " · ".join(params.get("lines") or [])[:300],
            "phase": self.phase, "status": "running", "elapsed_s": elapsed,
            "workers": [{"name": self.runner, "state": "attivo",
                         "detail": f"job {self.job['id']} tentativo {self.job.get('attempt')}"}],
            "log": [f"Runner {self.runner}: {self.phase} job {self.job['id']} "
                    f"«{params.get('title')}» da {elapsed} s"],
        }
        if self.preview:
            state["preview"] = {"frame": 1, "image": self.preview}
        self.site.live(state)

    def stop(self):
        self.stop_flag.set()


def upload_to_library(site, job, mp4, seconds, metadata_note):
    """Upload a pezzi esistente: open -> part -> il file entra in Libreria."""
    params = job["params"]
    opened = site.call("/api/video-imports", {
        "action": "open", "source": "engine25d",
        "title": params.get("title") or f"Video motore {job['id']}",
        "filename": mp4.name, "bytes": mp4.stat().st_size, "seconds": seconds,
        "purpose": "archive",  # in Libreria, nessuna pubblicazione automatica
        "note": metadata_note,
    })
    part_bytes = int(opened["part_bytes"])
    total = mp4.stat().st_size
    parts = (total + part_bytes - 1) // part_bytes
    last = {}
    with open(mp4, "rb") as fh:  # streaming: mai tutto l'mp4 in RAM
        for i in range(parts):
            fh.seek(i * part_bytes)
            chunk = fh.read(part_bytes)
            for attempt in range(3):  # PUT stesso pezzo: idempotente, retry sicuro
                try:
                    last = site.call(
                        f"/api/video-imports/part?id={opened['id']}&part={i}&version={opened['version']}",
                        method="PUT", raw=chunk)
                    break
                except Exception as e:
                    if attempt == 2:
                        raise
                    log(f"upload pezzo {i + 1}/{parts} tentativo {attempt + 1} fallito ({e}); riprovo")
                    time.sleep(2 * (attempt + 1))
            log(f"upload pezzo {i + 1}/{parts} -> {last.get('state')}")
    if last.get("state") not in ("imported", "queued", "awaiting_review"):
        raise RuntimeError(f"upload non completato: {last}")
    return opened["id"]


def process(site, runner, job, out_dir):
    params = engine_params(job["params"])
    workdir = Path(out_dir) / f"job-{job['id']}"
    workdir.mkdir(parents=True, exist_ok=True)
    params_file = workdir / "params.json"
    params_file.write_text(json.dumps(params, ensure_ascii=False, indent=2), encoding="utf-8")
    mp4 = workdir / f"aion-25d-{job['id']}.mp4"
    log(f"job {job['id']} «{params.get('title')}» tentativo {job.get('attempt')}: render {params.get('duration')} s")
    heart = Heartbeat(site, runner, job)
    heart.beat()
    heart.start()
    try:
        timeout_s = float(os.environ.get("AION_RENDER_TIMEOUT_S") or 0) or \
            max(900.0, float(params.get("duration") or 30) * 60.0)
        proc = subprocess.Popen(
            [sys.executable, str(HERE / "autonomous_25d.py"),
             "--params", str(params_file), "--out", str(mp4)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            while True:
                try:
                    out_text, err_text = proc.communicate(timeout=5)
                    break
                except subprocess.TimeoutExpired:
                    if heart.lost_lease:
                        proc.kill(); proc.communicate()
                        raise RuntimeError("lease perso: job di un altro runner, render fermato")
                    if time.time() - heart.started > timeout_s:
                        proc.kill(); proc.communicate()
                        raise RuntimeError(f"render oltre timeout {int(timeout_s)} s: fermato, il job riprova da solo")
        finally:
            pass
        proc.stdout_text, proc.stderr_text = out_text, err_text
        if proc.returncode != 0 or not mp4.exists():
            tail = (getattr(proc, "stderr_text", "") or getattr(proc, "stdout_text", "") or "").strip()[-400:]
            raise RuntimeError(f"render fallito: {tail or 'nessun file prodotto'}")
        result = {}
        try:
            result = json.loads(proc.stdout_text.strip().splitlines()[-1])
        except Exception:
            pass
        extras = result.get("extras") or {}
        thumb = extras.get("thumbnail") or str(mp4.with_suffix("")) + ".thumb.png"
        meta = extras.get("metadata") or str(mp4.with_suffix("")) + ".json"
        seconds = probe_seconds(mp4, params.get("duration"))
        heart.phase = "pubblicazione"
        heart.preview = small_preview(mp4, thumb, workdir)
        heart.beat()
        note = (f"Motore 2.5D autonomo, job {job['id']}, modalità {params.get('mode')}, "
                f"tema {params.get('theme')}, seme {params.get('seed')}. "
                f"Thumbnail: {Path(thumb).name}; metadata: {Path(meta).name}.")
        import_id = upload_to_library(site, job, mp4, seconds, note)
        done = site.engine("complete", id=job["id"], runner=runner, import_id=import_id,
                           filename=mp4.name, bytes=mp4.stat().st_size, seconds=seconds,
                           thumbnail=Path(thumb).name, metadata=Path(meta).name)
        site.live({
            "job": {"id": str(job["id"]), "title": params.get("title")},
            "mode": params.get("mode"), "phase": "completato", "status": "done",
            "percent": 100, "elapsed_s": int(time.time() - heart.started),
            "workers": [{"name": runner, "state": "libero", "detail": "pronto per il prossimo job"}],
            "log": [f"Job {job['id']} completato: video in Libreria (import {import_id})."],
            **({"preview": {"frame": 1, "image": heart.preview}} if heart.preview else {}),
        })
        log(f"job {job['id']} completato -> Libreria import {import_id} "
            f"({mp4.stat().st_size} byte, {seconds} s) {done.get('hint', '')}")
        return True
    except Exception as e:
        log(f"job {job['id']} fallito: {e}")
        try:
            out = site.engine("fail", id=job["id"], runner=runner, error=str(e)[:300])
            log(f"server: job {job['id']} -> {out.get('state')}. {out.get('error', '')}")
        except Exception as e2:
            log(f"impossibile segnalare il fallimento ({e2}); il lease scadrà e il job tornerà in coda")
        site.live({
            "job": {"id": str(job["id"]), "title": params.get("title")},
            "mode": params.get("mode"), "phase": "errore", "status": "error",
            "log": [f"Job {job['id']} fallito: {str(e)[:200]}"],
        })
        return False
    finally:
        heart.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Runner locale della coda motore AION")
    ap.add_argument("--once", action="store_true", help="processa al massimo un job, poi esce")
    ap.add_argument("--until-empty", action="store_true", help="processa finché la coda è vuota, poi esce")
    ap.add_argument("--poll", type=float, default=10, help="secondi tra i controlli (predefinito 10)")
    ap.add_argument("--site", default=os.environ.get("AION_SITE_URL", DEFAULT_SITE))
    ap.add_argument("--out-dir", default=str(HERE / "out-queue"))
    ap.add_argument("--runner", default=socket.gethostname() or "runner-locale")
    args = ap.parse_args(argv)

    token = os.environ.get("AION_ENGINE_TOKEN") or os.environ.get("ENGINE_RUNNER_TOKEN")
    if not token:
        print("Manca il token: AION_ENGINE_TOKEN=… python3 studio/queue_runner.py\n"
              "(stesso valore del segreto Worker ENGINE_RUNNER_TOKEN, o token dashboard; mai nel repo)",
              file=sys.stderr)
        return 2
    site = Site(args.site, token)
    log(f"runner «{args.runner}» collegato a {args.site}: controllo la coda ogni {args.poll:g} s")
    done = 0
    claim_fails = 0
    while True:
        try:
            claimed = site.engine("claim", runner=args.runner)
        except Exception as e:
            claim_fails += 1
            wait = min(120.0, args.poll * (2 ** min(claim_fails - 1, 4)))
            log(f"claim fallito ({e}); riprovo tra {wait:g} s")
            if args.once or args.until_empty:
                return 1
            time.sleep(wait)
            continue
        claim_fails = 0
        job = claimed.get("job")
        if not job:
            if args.once or args.until_empty:
                log(f"coda vuota: {done} job completati in questa sessione, esco")
                return 0
            time.sleep(args.poll)
            continue
        ok = process(site, args.runner, job, args.out_dir)
        if ok:
            done += 1
        if args.once:
            return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
