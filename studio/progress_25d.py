"""Stato live del motore AION: cosa sta facendo, in tempo reale.

La pipeline (director/render/audio/QA/encode) aggiorna un JSON di stato che
il sito aion-control puo' mostrare in una pagina "motore live" con
auto-refresh. Contratto completo in docs/film-25d.md.

- Scrittura atomica su file locale (tmp + rename): il sito non legge mai un
  JSON a meta'.
- POST al monitor live del sito (contratto docs/motore-live.md):
  endpoint predefinito DEFAULT_ENDPOINT (/api/engine-live), sovrascrivibile
  con --progress-endpoint o env AION_PROGRESS_ENDPOINT ("off" disattiva).
  Si attiva da solo quando il token e' presente in env AION_ENGINE_TOKEN
  (alias ENGINE_RUNNER_TOKEN, stesso valore del segreto Worker omonimo);
  mai segreti nel repo. Errori di rete non bloccano mai il render.
  Nel payload POST: job {id,title}, queue come array, preview come
  {frame, image: data-URL JPEG <= 45000 caratteri} (il JSON locale tiene
  invece il path della miniatura).
- Anteprima: miniatura JPEG leggera dell'ultimo frame renderizzato.
- Aggiornamenti limitati (throttle): overhead trascurabile sul render.
"""
import base64
import io
import json
import os
import time
import urllib.request
from pathlib import Path

PHASES = ("director", "storyboard", "render", "audio", "QA", "encode", "publish")
# Monitor live del sito (docs/motore-live.md): POST /api/engine-live.
DEFAULT_ENDPOINT = "https://aion-control.mikistassi97.workers.dev/api/engine-live"
TOKEN_ENVS = ("AION_ENGINE_TOKEN", "ENGINE_RUNNER_TOKEN")
PREVIEW_MAX_CHARS = 45000  # limite server per thumbnail data-URL
PHASE_LABELS_IT = {
    "director": "Regia: preparo la storia e gli shot",
    "storyboard": "Storyboard: disegno le vignette",
    "render": "Render: disegno i frame del video",
    "audio": "Audio: compongo musica ed effetti",
    "QA": "Controllo qualita': verifico il video",
    "encode": "Codifica: assemblo il file finale",
    "publish": "Pronto per la pubblicazione dal pannello",
}


class ProgressReporter:
    """Emette lo stato live del job. Tutti i metodi sono fail-safe."""

    def __init__(self, job, mode="film", template="", brief="",
                 state_path=None, preview_path=None, endpoint=None,
                 token_env="AION_ENGINE_TOKEN", min_interval_s=0.5,
                 total_frames=0, workers=1, plan=None, description=""):
        self.job = str(job)
        self.mode = mode
        self.template = template
        self.brief = brief
        # Piano capito dalla descrizione (describe_25d): il monitor lo mostra
        # accanto alle fasi. Solo metadati leggeri, mai blocca il render.
        self.plan = plan if isinstance(plan, dict) else None
        self.description = str(description or brief or "")[:600]
        self.state_path = Path(state_path) if state_path else None
        self.preview_path = Path(preview_path) if preview_path else None
        self._token = (os.environ.get(token_env)
                       or next((os.environ[e] for e in TOKEN_ENVS
                                if os.environ.get(e)), None))
        self.endpoint = endpoint or os.environ.get("AION_PROGRESS_ENDPOINT") or None
        if self.endpoint and self.endpoint.lower() in ("off", "none", "-"):
            self.endpoint = None
        elif not self.endpoint and self._token:
            # Con il token in env il runner riporta da solo al monitor live.
            self.endpoint = DEFAULT_ENDPOINT
        self.min_interval_s = float(min_interval_s)
        self.total_frames = int(total_frames)
        self.workers = int(workers)
        self.phase = "director"
        # Pipeline produzione (8 fasi): fase + ruolo troupe virtuale.
        self.production_phase = ""
        self.production_phase_nome = ""
        self.crew_role = ""
        self.tecnica = ""
        self.scene = ""
        self.vgpu = None  # stato scheda video virtuale (vgpu_25d.rack_status)
        self.shot = 0
        self.frame = 0
        self.queue = 0
        self.status = "running"
        self.log = []
        self.preview = str(self.preview_path) if self.preview_path else ""
        self.started = time.time()
        self._last_write = 0.0
        self._last_post = 0.0
        self._rate = None  # frame/secondo (EMA) per ETA
        self._last_frame_t = self.started
        self._last_frame_n = 0
        self.writes = 0
        self.posts = 0
        self.post_errors = 0

    # -- stato ------------------------------------------------------------
    def percent(self):
        if self.status == "done":
            return 100.0
        if self.total_frames <= 0:
            return 0.0
        # Il render pesa il 90%: audio/QA/encode chiudono il resto.
        base = {"director": 0.0, "storyboard": 2.0}.get(self.phase, 4.0)
        if self.phase == "render":
            return round(min(94.0, base + 90.0 * self.frame / self.total_frames), 1)
        return {"audio": 95.0, "QA": 97.0, "encode": 99.0,
                "publish": 100.0}.get(self.phase, round(base, 1))

    def eta_s(self):
        if self.status == "done":
            return 0
        if self.phase == "render" and self._rate and self.total_frames:
            return max(0, int((self.total_frames - self.frame) / self._rate))
        return None

    def state(self):
        return {
            "job": self.job,
            "mode": self.mode,
            "template": self.template,
            "brief": self.brief,
            "description": self.description,
            "plan": self.plan,
            "phase": self.phase,
            "production_phase": self.production_phase,
            "production_phase_nome": self.production_phase_nome,
            "crew_role": self.crew_role,
            "tecnica": self.tecnica,
            "scene": self.scene,
            "shot": self.shot,
            "frame": self.frame,
            "total_frames": self.total_frames,
            "percent": self.percent(),
            "eta_s": self.eta_s(),
            "elapsed_s": round(time.time() - self.started, 1),
            "workers": self.workers,
            "vgpu": self.vgpu,
            "queue": self.queue,
            "log": list(self.log[-40:]),
            "preview": self.preview,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "status": self.status,
        }

    # -- aggiornamenti ------------------------------------------------------
    def _log(self, message):
        stamp = time.strftime("%H:%M:%S")
        self.log.append(f"[{stamp}] {message}")
        self.log = self.log[-40:]

    def update(self, phase=None, scene=None, shot=None, frame=None,
               total_frames=None, workers=None, queue=None, message=None,
               preview_img=None, force=False, production_phase=None,
               production_phase_nome=None, crew_role=None, tecnica=None,
               pipeline_state=None, vgpu=None):
        # pipeline_state: dict da production_pipeline_25d.PipelineJob.live_state()
        if pipeline_state:
            production_phase = pipeline_state.get("production_phase", production_phase)
            production_phase_nome = pipeline_state.get(
                "production_phase_nome", production_phase_nome)
            crew_role = pipeline_state.get("crew_role", crew_role)
            tecnica = pipeline_state.get("tecnica", tecnica)
        if production_phase is not None:
            self.production_phase = str(production_phase)
        if production_phase_nome is not None:
            self.production_phase_nome = str(production_phase_nome)
        if crew_role is not None:
            self.crew_role = str(crew_role)
        if tecnica is not None:
            self.tecnica = str(tecnica)
        if vgpu is not None:
            self.vgpu = dict(vgpu) if isinstance(vgpu, dict) else None
        now = time.time()
        phase_changed = phase is not None and phase != self.phase
        if phase is not None:
            if phase not in PHASES:
                raise ValueError("phase non valida: " + str(phase))
            self.phase = phase
            if phase_changed and message is None:
                message = PHASE_LABELS_IT[phase]
        if scene is not None:
            self.scene = str(scene)
        if shot is not None:
            self.shot = int(shot)
        if total_frames is not None:
            self.total_frames = int(total_frames)
        if workers is not None:
            self.workers = int(workers)
        if queue is not None:
            self.queue = queue if isinstance(queue, list) else int(queue)
        if frame is not None:
            frame = int(frame)
            dt = now - self._last_frame_t
            if frame - self._last_frame_n > 300:
                # Salto iniziale (chunk riusati): nuova base, niente ETA falsa.
                self._last_frame_t = now
                self._last_frame_n = frame
                self._rate = None
            elif dt > 0.2 and frame > self._last_frame_n:
                rate = (frame - self._last_frame_n) / dt
                self._rate = rate if self._rate is None else 0.65 * self._rate + 0.35 * rate
                self._last_frame_t = now
                self._last_frame_n = frame
            self.frame = frame
        if message:
            self._log(message)
        if preview_img is not None:
            self.save_preview(preview_img)
        if force or phase_changed or now - self._last_write >= self.min_interval_s:
            self._emit(now)
        return self.state()

    def save_preview(self, img, max_width=270):
        """Miniatura JPEG leggera dell'ultimo frame (scrittura atomica)."""
        if not self.preview_path:
            return ""
        try:
            thumb = img.convert("RGB")
            if thumb.width > max_width:
                thumb = thumb.resize(
                    (max_width, max(2, int(thumb.height * max_width / thumb.width))))
            self.preview_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.preview_path.with_suffix(".tmp.jpg")
            thumb.save(tmp, "JPEG", quality=62)
            tmp.replace(self.preview_path)
            self.preview = str(self.preview_path)
        except Exception:
            pass
        return self.preview

    def done(self, message="Video pronto!"):
        self.status = "done"
        self.phase = "publish"
        self.frame = self.total_frames or self.frame
        self._log(message)
        self._emit(time.time(), force_post=True)
        return self.state()

    def error(self, message):
        self.status = "error"
        self._log("Errore: " + str(message)[:200])
        self._emit(time.time(), force_post=True)
        return self.state()

    # -- emissione ----------------------------------------------------------
    def _emit(self, now, force_post=False):
        self._last_write = now
        data = self.state()
        if self.state_path:
            try:
                self.state_path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.state_path.with_suffix(".tmp.json")
                tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                tmp.replace(self.state_path)
                self.writes += 1
            except Exception:
                pass
        if self.endpoint and (force_post or now - self._last_post >= 2.0):
            self._last_post = now
            self._post(data)

    def _preview_data_url(self):
        """Data-URL JPEG della miniatura entro il limite server, o None."""
        if not self.preview_path or not self.preview_path.exists():
            return None
        try:
            raw = self.preview_path.read_bytes()
            url = "data:image/jpeg;base64," + base64.b64encode(raw).decode()
            if len(url) <= PREVIEW_MAX_CHARS:
                return url
            from PIL import Image  # frame affollato: restringi finche' ci sta
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            for width, quality in ((220, 55), (180, 48), (144, 42)):
                thumb = img.resize((width, max(2, int(img.height * width / img.width))))
                buf = io.BytesIO()
                thumb.save(buf, "JPEG", quality=quality)
                url = ("data:image/jpeg;base64,"
                       + base64.b64encode(buf.getvalue()).decode())
                if len(url) <= PREVIEW_MAX_CHARS:
                    return url
        except Exception:
            pass
        return None

    def payload(self, data=None):
        """Payload POST conforme a docs/motore-live.md (POST /api/engine-live)."""
        data = dict(data or self.state())
        data["job"] = {"id": self.job, "title": self.brief or self.job}
        data["queue"] = self.queue if isinstance(self.queue, list) else []
        image = self._preview_data_url()
        if image:
            data["preview"] = {"frame": self.frame, "image": image}
        else:
            data.pop("preview", None)
        return data

    def _post(self, data):
        try:
            req = urllib.request.Request(
                self.endpoint,
                data=json.dumps(self.payload(data), ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         **({"Authorization": "Bearer " + self._token}
                            if self._token else {})},
                method="POST")
            with urllib.request.urlopen(req, timeout=2) as resp:
                resp.read(64)
            self.posts += 1
        except Exception:
            self.post_errors += 1  # il render non si ferma mai per il monitor
