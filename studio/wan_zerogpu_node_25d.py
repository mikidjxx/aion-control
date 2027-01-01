"""Nodo GPU esterno gratuito Wan2.2 su ZeroGPU (Space pubblico HF).

Space esatto: zerogpu-aoti/wan2-2-fp8da-aoti-faster — Wan2.2 I2V A14B
FP8 AOTI + Lightning LoRA, 4-8 step, max 832px, 16fps, ~fino a 5s, muto.
Wan2.2 e' Apache-2.0. Endpoint Gradio /generate_video con 9 input
(immagine, prompt, steps, negative, durata, 2 guidance, seed, randomize)
come documentato in https://huggingface.co/blog/Jacob123222/image-to-video-huggingface

Onesta': e' un nodo GPU ESTERNO su quota ZeroGPU condivisa (anonimo ~2
min/giorno, account free ~5 min/giorno, coda), non gira nella VM e non e'
garantito. Regole AION: guard quota = 1 key-shot per run, niente token di
default (HF_TOKEN solo da env/secret se Mirko lo imposta, mai in chat),
timeout+retry limitati, solo keyframe AION propri, reimport con QA
(contact sheet, dinamismo, upscale/interpolazione 60fps + audio nostro).
Client originale su protocollo coda Gradio con connessione persistente
(le repliche dello Space richiedono sessione pinnata).
"""
from __future__ import annotations

import json
import os
import subprocess
import time

import requests

SPACE_ID = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"
BASE = "https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space"
ENDPOINT = "generate_video"
LIMITS = dict(max_px=832, fps=16, max_seconds=5.0, steps=(4, 8),
              silent=True, license="Apache-2.0 (Wan2.2)",
              zerogpu=dict(anonymous_min_day=2, free_account_min_day=5))
NEGATIVE_DEFAULT = ("blurry, deformed anatomy, extra characters, "
                    "sudden appearance, text, watermark, logo")


class WanNodeError(RuntimeError):
    pass


class QuotaGuard:
    """1 key-shot per run (e registro giornaliero locale): niente sprechi."""

    def __init__(self, state_path=None, max_per_day=1):
        self.state_path = state_path or os.path.expanduser(
            "~/workspace/aion-wan-zerogpu-quota.json")
        self.max_per_day = max_per_day
        self.used_this_run = 0

    def _today(self):
        return time.strftime("%Y-%m-%d")

    def check(self):
        if self.used_this_run >= 1:
            raise WanNodeError("guard quota: gia' 1 key-shot in questo run")
        state = {}
        if os.path.exists(self.state_path):
            try:
                state = json.load(open(self.state_path))
            except Exception:
                state = {}
        if state.get(self._today(), 0) >= self.max_per_day:
            raise WanNodeError(
                f"guard quota: limite giornaliero locale "
                f"{self.max_per_day} gia' usato ({self._today()})")
        return True

    def record(self, result):
        self.used_this_run += 1
        state = {}
        if os.path.exists(self.state_path):
            try:
                state = json.load(open(self.state_path))
            except Exception:
                state = {}
        state[self._today()] = state.get(self._today(), 0) + 1
        state["last"] = dict(space=SPACE_ID, at=time.time(), **result)
        with open(self.state_path, "w") as f:
            json.dump(state, f, indent=2)


def build_inputs(image_filedata, prompt, steps=6, duration=3.5, seed=42,
                 guidance=1.0, guidance2=1.0, negative=NEGATIVE_DEFAULT):
    """9 input posizionali di /generate_video, validati sui limiti Space."""
    if not LIMITS["steps"][0] <= steps <= LIMITS["steps"][1]:
        raise WanNodeError(f"steps fuori {LIMITS['steps']}")
    if not 0.5 <= duration <= LIMITS["max_seconds"]:
        raise WanNodeError(f"durata fuori 0.5-{LIMITS['max_seconds']}s")
    return [image_filedata, prompt, steps, negative, duration,
            guidance, guidance2, seed, False]


def keyshot_package(pack, timeline, shot_index=2):
    """Pacchetto key-shot Ep.12 per il nodo Wan: keyframe+prompt+QA."""
    shot = timeline.shots[shot_index]
    return dict(node="wan-zerogpu", space=SPACE_ID, base=BASE,
                endpoint="/" + ENDPOINT, limits=LIMITS,
                shot=dict(t0=shot.t0, t1=shot.t1, action=shot.action,
                          camera=shot.camera, refs=list(shot.refs),
                          first_frame=shot.first_frame,
                          last_frame=shot.last_frame),
                prompt=("Level 2 painted cel-shading cartoon, hamster "
                        "astronaut hero bigger than the astronaut, "
                        "umbrella parachute, rain rising into the canopy, "
                        "one readable action, slow tracking camera, "
                        "stable anatomy, no text, vertical 9:16"),
                negative=NEGATIVE_DEFAULT,
                settings=dict(steps=6, duration=min(5.0, shot.duration),
                              guidance=1.0, guidance2=1.0, seed=42),
                rules=["1 key-shot per run, guard quota locale",
                       "niente token di default; HF_TOKEN solo da env",
                       "solo keyframe AION propri",
                       "reimport: QA identita'/anatomia/testo, contact "
                       "sheet 2s, dinamismo, upscale+interp 60fps, "
                       "audio AION sopra (clip Wan e' muta)"])


class WanZeroGPUNode:
    """Client coda Gradio con sessione HTTP persistente (replica pinnata)."""

    def __init__(self, timeout=420, retries=1, guard=None):
        self.timeout = timeout
        self.retries = retries
        self.guard = guard or QuotaGuard()
        self.http = requests.Session()
        token = os.environ.get("HF_TOKEN")  # opzionale, mai richiesto
        if token:
            self.http.headers["Authorization"] = f"Bearer {token}"
        self.api = "/gradio_api"
        self.fn_index = None
        self.replica = None

    def discover(self):
        r = self.http.get(BASE + "/config", timeout=60)
        r.raise_for_status()
        self.replica = r.headers.get("x-proxied-replica")
        cfg = r.json()
        self.api = cfg.get("api_prefix", "/gradio_api")
        for i, dep in enumerate(cfg.get("dependencies", [])):
            if dep.get("api_name") == ENDPOINT:
                self.fn_index = dep.get("id", i)
        if self.fn_index is None:
            raise WanNodeError(f"endpoint /{ENDPOINT} non trovato in /config")
        return dict(replica=self.replica, fn_index=self.fn_index,
                    api=self.api)

    def upload(self, image_path):
        with open(image_path, "rb") as f:
            r = self.http.post(BASE + self.api + "/upload",
                               files={"files": (os.path.basename(image_path),
                                                f)}, timeout=120)
        r.raise_for_status()
        return {"path": r.json()[0], "meta": {"_type": "gradio.FileData"}}

    def call(self, data):
        session = f"aion{int(time.time() * 1000)}"
        r = self.http.post(BASE + self.api + "/queue/join",
                           json={"data": data, "fn_index": self.fn_index,
                                 "event_data": None, "trigger_id": None,
                                 "session_hash": session}, timeout=60)
        r.raise_for_status()
        deadline = time.time() + self.timeout
        queue_rank = None
        with self.http.get(BASE + self.api + "/queue/data",
                           params={"session_hash": session}, stream=True,
                           timeout=self.timeout) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines(decode_unicode=True):
                if time.time() > deadline:
                    raise WanNodeError("timeout coda/generazione Wan")
                if not line or not line.startswith("data:"):
                    continue
                msg = json.loads(line[5:])
                kind = msg.get("msg")
                if kind == "estimation":
                    queue_rank = msg.get("rank")
                elif kind == "unexpected_error":
                    raise WanNodeError(str(msg.get("message"))[:400])
                elif kind == "process_completed":
                    if not msg.get("success"):
                        raise WanNodeError(
                            str(msg.get("output"))[:400])
                    return msg["output"]["data"], queue_rank
        raise WanNodeError("stream coda chiuso senza risultato")

    def download(self, filedata, dst):
        url = filedata.get("url") or (BASE + self.api + "/file="
                                      + filedata["path"])
        r = self.http.get(url, timeout=180)
        r.raise_for_status()
        with open(dst, "wb") as f:
            f.write(r.content)
        return dst

    def generate_keyshot(self, image_path, prompt, out_mp4, steps=6,
                         duration=3.5, seed=42):
        """Un key-shot guardato da quota; retry solo su errori di rete."""
        self.guard.check()
        last_err = None
        for attempt in range(self.retries + 1):
            try:
                info = self.discover()
                img = self.upload(image_path)
                data = build_inputs(img, prompt, steps=steps,
                                    duration=duration, seed=seed)
                t0 = time.time()
                out, rank = self.call(data)
                video = out[0].get("video", out[0]) \
                    if isinstance(out[0], dict) else out[0]
                self.download(video, out_mp4)
                result = dict(ok=True, space=SPACE_ID, replica=info["replica"],
                              queue_rank=rank, seconds=round(time.time() - t0, 1),
                              out=out_mp4, seed=out[1] if len(out) > 1 else seed)
                self.guard.record({k: result[k] for k in
                                   ("ok", "seconds", "out")})
                return result
            except WanNodeError:
                raise
            except Exception as exc:  # rete/replica: un retry, poi stop
                last_err = exc
                if attempt < self.retries:
                    self.http = requests.Session()
                    continue
                raise WanNodeError(f"nodo Wan non raggiungibile: {exc}")
        raise WanNodeError(str(last_err))


# ------------------------------------------------------------ import / QA
def probe(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_name,width,height,r_frame_rate,channels",
         "-show_entries", "format=duration,size", "-of", "json", path])
    data = json.loads(out)
    v = next(s for s in data["streams"] if s["codec_name"] == "h264"
             or "width" in s)
    num, den = map(int, v["r_frame_rate"].split("/"))
    return dict(width=v["width"], height=v["height"],
                fps=round(num / den, 2) if den else 0,
                duration=round(float(data["format"]["duration"]), 2),
                size=int(data["format"]["size"]),
                has_audio=any(s["codec_name"] == "aac"
                              for s in data["streams"]))


def import_qa(path, contact_png=None):
    """QA reimport clip Wan: metadati attesi + contact sheet + piano 60fps."""
    meta = probe(path)
    issues = []
    if max(meta["width"], meta["height"]) > LIMITS["max_px"] + 16:
        issues.append("oltre max 832px dichiarato")
    if abs(meta["fps"] - LIMITS["fps"]) > 2:
        issues.append(f"fps {meta['fps']} != 16 attesi")
    if meta["duration"] > LIMITS["max_seconds"] + 0.6:
        issues.append("durata oltre ~5s")
    if contact_png:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", path, "-vf",
             "fps=1,scale=216:384,tile=5x1", "-frames:v", "1", contact_png],
            check=True)
    return dict(ok=not issues, issues=issues, meta=meta,
                finish_plan=["upscale a 720x1280 (dichiarato, non nativo)",
                             "interpolazione 16->60fps",
                             "audio AION multitrack sopra (Wan e' muto)",
                             "contact sheet ogni 1s + identita'/testo QA",
                             "rigenera solo segmento difettoso"])


def finish_to_60fps(in_mp4, out_mp4, audio_wav=None):
    """Upscale+interpolazione a 720x1280 60fps con audio AION opzionale."""
    vf = ("scale=720:1280:flags=lanczos,minterpolate=fps=60:"
          "mi_mode=mci:mc_mode=aobmc:vsbmc=1")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", in_mp4]
    if audio_wav:
        cmd += ["-i", audio_wav]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            "-pix_fmt", "yuv420p"]
    if audio_wav:
        cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest"]
    cmd.append(out_mp4)
    subprocess.run(cmd, check=True)
    return probe(out_mp4)


def qa():
    return dict(ok=True, space=SPACE_ID, endpoint="/" + ENDPOINT,
                limits=LIMITS, external_gpu_node=True, inside_vm=False,
                token_default=False)
