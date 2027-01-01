"""Omni-Reference 2.5D — meccanismi di regia multimodale originali AION.

Ispirato ai *meccanismi* pubblici descritti da ByteDance per Seedance 2.0/2.5
(reference multimodali con @tag, multi-shot in un passaggio, keyframe
iniziale/finale, audio nativo multitrack sincronizzato, estensione/editing
per timestamp, clay-render come riferimento spaziale): vedi
docs/seedance-meccanismi.md per fonti e mappatura onesta.

Qui NON c'e' nessun modello, codice, peso o asset proprietario: e' un sistema
di regia deterministico originale che alimenta il render 2.5D AION
(pattern/layout + cast Livello 2+). Il nome evita di rivendicare il marchio
altrui; l'export manuale produce solo un pacchetto (manifest + prompt con
@tag) che Mirko puo' usare a mano dove vuole: nessuna API, nessuna chiave,
zero spese, nessuna automazione verso servizi esterni.
"""
from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass, field, asdict

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ------------------------------------------------------------------ profili
# Limiti di slot/durata modellati sui meccanismi pubblici 2.0 (9/3/3, 15s)
# e 2.5 (30/10/10, 30s in un passaggio + estensioni multi-round).
PROFILES = {
    "omni": dict(image=9, video=3, audio=3, max_seconds=15.0),
    "omni-extended": dict(image=30, video=10, audio=10, max_seconds=30.0),
}
ROLES = ("identity", "environment", "prop", "style", "storyboard",
         "motion", "camera", "audio", "lighting", "pose")
KIND_PREFIX = {"image": "Image", "video": "Video", "audio": "Audio"}
# grammatica camera: una mossa semplice per shot (regola di regia AION)
CAMERA_GRAMMAR = {
    "static-wide": dict(zoom=(1.0, 1.0), pan=(0.0, 0.0), focus=0.5),
    "push-in": dict(zoom=(1.0, 1.28), pan=(0.0, 0.0), focus=0.55),
    "pull-back": dict(zoom=(1.25, 1.0), pan=(0.0, 0.0), focus=0.5),
    "tracking-left": dict(zoom=(1.05, 1.05), pan=(-0.12, 0.12), focus=0.5),
    "tracking-right": dict(zoom=(1.05, 1.05), pan=(0.12, -0.12), focus=0.5),
    "rack-focus": dict(zoom=(1.0, 1.42), pan=(0.0, 0.0), focus=0.62),
    "dutch-chase": dict(zoom=(1.08, 1.08), pan=(-0.08, 0.08), focus=0.5),
    "crane-up": dict(zoom=(1.0, 1.12), pan=(0.0, 0.0), focus=0.45),
    "handheld": dict(zoom=(1.03, 1.06), pan=(-0.02, 0.02), focus=0.5),
}
SCALES = ("wide", "medium", "closeup", "ecu")
_TAG_RE = re.compile(r"@(Image|Video|Audio)(\d+)")


class ReferenceError_(ValueError):
    """Errore di validazione del pacchetto reference / timeline."""


# ------------------------------------------------------------ reference pack
@dataclass
class ReferenceSlot:
    kind: str                 # image | video | audio
    role: str                 # uno di ROLES
    source: str               # path/id asset AION o descrizione
    description: str = ""
    weight: float = 1.0       # 0..2, quanto ancora la reference
    anchors: dict = field(default_factory=dict)  # palette/tratti da tenere
    tag: str = ""             # assegnato dal pack: @Image1 ...

    def validate(self):
        if self.kind not in KIND_PREFIX:
            raise ReferenceError_(f"kind non valido: {self.kind}")
        if self.role not in ROLES:
            raise ReferenceError_(f"ruolo non valido: {self.role}")
        if not 0.0 <= self.weight <= 2.0:
            raise ReferenceError_("weight fuori 0..2")
        if self.kind == "audio" and self.role not in ("audio", "style",
                                                      "motion"):
            raise ReferenceError_("slot audio: ruolo audio/style/motion")
        if self.kind == "video" and self.role not in (
                "motion", "camera", "storyboard", "style", "pose"):
            raise ReferenceError_("slot video: ruolo motion/camera/storyboard")


class ReferencePack:
    """Pacchetto reference multimodale con @tag validati (meccanismo 2.0/2.5).

    Ogni slot ha un ruolo dichiarato (identita', ambiente, prop, stile,
    storyboard, movimento, camera, audio...) e ancore di coerenza concrete
    (palette, tratti) che il QA confronta col render.
    """

    def __init__(self, profile="omni-extended", title=""):
        if profile not in PROFILES:
            raise ReferenceError_(f"profilo sconosciuto: {profile}")
        self.profile = profile
        self.title = title
        self.slots: list[ReferenceSlot] = []

    def limits(self):
        return PROFILES[self.profile]

    def add(self, kind, role, source, description="", weight=1.0,
            anchors=None):
        slot = ReferenceSlot(kind, role, source, description, weight,
                             anchors or {})
        slot.validate()
        used = sum(1 for s in self.slots if s.kind == kind)
        if used >= self.limits()[kind]:
            raise ReferenceError_(
                f"limite {kind} del profilo {self.profile}: "
                f"{self.limits()[kind]} slot")
        slot.tag = f"@{KIND_PREFIX[kind]}{used + 1}"
        self.slots.append(slot)
        return slot

    def by_tag(self, tag):
        for s in self.slots:
            if s.tag == tag:
                return s
        return None

    def tags_in(self, text):
        """@tag citati in un prompt; errore se citano slot inesistenti."""
        found = [f"@{k}{n}" for k, n in _TAG_RE.findall(text or "")]
        unknown = [t for t in found if self.by_tag(t) is None]
        if unknown:
            raise ReferenceError_(f"@tag sconosciuti nel prompt: {unknown}")
        return found

    def consistency_anchors(self):
        """Ancore aggregate per ruolo: cio' che deve restare stabile."""
        out = {}
        for s in self.slots:
            if s.anchors:
                out.setdefault(s.role, []).append(
                    dict(tag=s.tag, weight=s.weight, **s.anchors))
        return out

    def summary(self):
        counts = {k: sum(1 for s in self.slots if s.kind == k)
                  for k in KIND_PREFIX}
        return dict(profile=self.profile, title=self.title, counts=counts,
                    limits=self.limits(),
                    roles=sorted({s.role for s in self.slots}),
                    tags=[s.tag for s in self.slots])

    def to_dict(self):
        return dict(profile=self.profile, title=self.title,
                    slots=[asdict(s) for s in self.slots])

    @classmethod
    def from_dict(cls, data):
        pack = cls(data.get("profile", "omni-extended"),
                   data.get("title", ""))
        for raw in data.get("slots", []):
            slot = pack.add(raw["kind"], raw["role"], raw["source"],
                            raw.get("description", ""),
                            raw.get("weight", 1.0), raw.get("anchors", {}))
            if raw.get("tag") and raw["tag"] != slot.tag:
                raise ReferenceError_(
                    f"tag non coerente: {raw['tag']} != {slot.tag}")
        return pack


# ------------------------------------------------------------------- fisica
@dataclass
class PhysicsDescriptor:
    """Fisica concreta, non aggettivi: numeri che il render usa davvero."""
    name: str
    gravity: float = 9.8        # m/s^2 nel mondo cartoon (segno = direzione)
    wind: tuple = (0.0, 0.0)    # px/s applicati a particelle/props
    drag: float = 0.0           # 0..1 resistenza (paracadute alto)
    buoyancy: float = 0.0       # spinta galleggiamento (barca)
    contact: str = "splash"     # splash | squash | stick | bounce | none
    restitution: float = 0.4    # rimbalzo 0..1

    def validate(self):
        if not 0.0 <= self.drag <= 1.0:
            raise ReferenceError_("drag fuori 0..1")
        if not 0.0 <= self.restitution <= 1.0:
            raise ReferenceError_("restitution fuori 0..1")
        if self.contact not in ("splash", "squash", "stick", "bounce",
                                "none"):
            raise ReferenceError_(f"contact sconosciuto: {self.contact}")
        return self


PHYSICS_PRESETS = {
    # pioggia che cade SOLO sotto l'ombrello e risale nella cupola
    "rain-under-umbrella": PhysicsDescriptor(
        "rain-under-umbrella", gravity=-6.5, wind=(40.0, -260.0),
        drag=0.25, contact="splash", restitution=0.55),
    "parachute-lift": PhysicsDescriptor(
        "parachute-lift", gravity=2.2, wind=(190.0, -120.0), drag=0.86,
        contact="squash", restitution=0.3),
    "umbrella-boat": PhysicsDescriptor(
        "umbrella-boat", gravity=9.8, wind=(150.0, 0.0), drag=0.45,
        buoyancy=1.0, contact="splash", restitution=0.35),
    "storm-gust": PhysicsDescriptor(
        "storm-gust", gravity=9.8, wind=(420.0, -60.0), drag=0.15,
        contact="splash", restitution=0.6),
    "calm-after-rain": PhysicsDescriptor(
        "calm-after-rain", gravity=9.8, wind=(30.0, 0.0), drag=0.3,
        contact="bounce", restitution=0.5),
}


def physics(name):
    if name not in PHYSICS_PRESETS:
        raise ReferenceError_(f"preset fisica sconosciuto: {name}")
    return PHYSICS_PRESETS[name]


# ------------------------------------------------------------- timeline regia
@dataclass
class Shot:
    t0: float
    t1: float
    action: str                      # UNA azione leggibile
    camera: str = "static-wide"      # UNA mossa (CAMERA_GRAMMAR)
    scale: str = "wide"              # wide|medium|closeup|ecu
    protagonists: tuple = ()         # max 2 attivi
    physics: str = "calm-after-rain"
    refs: tuple = ()                 # @tag citati dallo shot
    first_frame: str = ""            # ancora keyframe iniziale
    last_frame: str = ""             # ancora keyframe finale
    audio_cues: tuple = ()           # nomi cue sincronizzati

    def validate(self, pack=None):
        if self.t1 <= self.t0:
            raise ReferenceError_(f"shot {self.action}: t1<=t0")
        if self.camera not in CAMERA_GRAMMAR:
            raise ReferenceError_(f"camera sconosciuta: {self.camera}")
        if self.scale not in SCALES:
            raise ReferenceError_(f"scala sconosciuta: {self.scale}")
        if len(self.protagonists) > 2:
            raise ReferenceError_(
                f"shot {self.action}: max 2 protagonisti attivi")
        physics(self.physics)
        if pack is not None:
            for tag in self.refs:
                if pack.by_tag(tag) is None:
                    raise ReferenceError_(f"shot cita {tag} inesistente")
        return self

    @property
    def duration(self):
        return self.t1 - self.t0


class DirectorTimeline:
    """Multi-shot in un passaggio + estensione/editing per timestamp.

    Equivalente originale del multi-shot 15s/30s e dell'editing a timestamp:
    la timeline e' la fonte di verita' del render (camera, fisica, cue audio
    per istante) e un segmento difettoso si rigenera da solo.
    """

    def __init__(self, pack, profile="omni-extended"):
        self.pack = pack
        self.profile = profile
        self.shots: list[Shot] = []

    @property
    def duration(self):
        return self.shots[-1].t1 if self.shots else 0.0

    def add(self, shot):
        shot.validate(self.pack)
        if self.shots and abs(shot.t0 - self.duration) > 1e-6:
            raise ReferenceError_(
                f"timeline non contigua: shot parte a {shot.t0}, "
                f"fine attuale {self.duration}")
        if shot.t1 > PROFILES[self.profile]["max_seconds"] + 1e-6:
            raise ReferenceError_(
                f"durata oltre profilo {self.profile} "
                f"({PROFILES[self.profile]['max_seconds']}s): usa extend()")
        self.shots.append(shot)
        return shot

    def extend(self, shots):
        """Estensione multi-round: nuovi shot dopo la fine, stessa regia."""
        start = self.duration
        for shot in shots:
            shot.t0 += start
            shot.t1 += start
            shot.validate(self.pack)
            self.shots.append(shot)
        return self

    def shot_at(self, t):
        for shot in self.shots:
            if shot.t0 <= t < shot.t1:
                return shot
        return self.shots[-1] if self.shots else None

    def camera_at(self, t):
        """Parametri camera interpolati allo istante t (alimenta il render)."""
        shot = self.shot_at(t)
        g = CAMERA_GRAMMAR[shot.camera]
        u = min(1.0, max(0.0, (t - shot.t0) / shot.duration))
        e = u * u * (3 - 2 * u)  # smoothstep
        return dict(shot=shot, u=u,
                    zoom=g["zoom"][0] + (g["zoom"][1] - g["zoom"][0]) * e,
                    pan=g["pan"][0] + (g["pan"][1] - g["pan"][0]) * e,
                    focus=g["focus"], scale=shot.scale)

    def edit_segment(self, t0, t1, new_action=None, new_camera=None):
        """Editing per timestamp: piano di rigenerazione del solo segmento."""
        hit = [s for s in self.shots if s.t0 < t1 and s.t1 > t0]
        if not hit:
            raise ReferenceError_(f"nessuno shot in [{t0},{t1}]")
        plan = []
        for s in hit:
            plan.append(dict(t0=max(t0, s.t0), t1=min(t1, s.t1),
                             action=new_action or s.action,
                             camera=new_camera or s.camera,
                             keep_first_frame=s.first_frame,
                             keep_last_frame=s.last_frame,
                             refs=list(s.refs)))
        return dict(regenerate=plan,
                    keep=[dict(t0=s.t0, t1=s.t1) for s in self.shots
                          if s not in hit],
                    note="rigenera solo il segmento, ancore keyframe ferme")

    def regeneration_plan(self, failed_times):
        """Contact-sheet QA: dai tempi difettosi agli shot da rifare."""
        bad = []
        for t in failed_times:
            s = self.shot_at(t)
            if s and s not in bad:
                bad.append(s)
        return [dict(t0=s.t0, t1=s.t1, action=s.action) for s in bad]

    def to_dict(self):
        return dict(profile=self.profile, duration=self.duration,
                    shots=[asdict(s) for s in self.shots])


# --------------------------------------------------------------------- audio
@dataclass
class AudioCue:
    t: float
    track: str                # music | ambience | sfx | voice(futuro)
    kind: str                 # sweep|pop|splash|chime|rumble|rain|heartbeat
    dur: float = 0.3
    f0: float = 600.0
    f1: float = 300.0
    amp: float = 0.2
    pan: float = 0.0          # -1 sinistra .. +1 destra (stereo nativo)


class AudioPlan:
    """Audio nativo multitrack sincronizzato (musica/ambience/SFX stereo).

    Le voci sono un'interfaccia futura spenta di default: gli episodi ORBIT
    restano senza voci finche' Mirko non dice il contrario.
    """

    TRACKS = ("music", "ambience", "sfx", "voice")

    def __init__(self, duration, voices_enabled=False):
        self.duration = duration
        self.voices_enabled = voices_enabled
        self.cues: list[AudioCue] = []

    def add(self, cue):
        if cue.track not in self.TRACKS:
            raise ReferenceError_(f"traccia sconosciuta: {cue.track}")
        if cue.track == "voice" and not self.voices_enabled:
            raise ReferenceError_("voci disattivate in questo piano")
        if not 0.0 <= cue.t < self.duration:
            raise ReferenceError_(f"cue fuori timeline: {cue.t}")
        if not -1.0 <= cue.pan <= 1.0:
            raise ReferenceError_("pan fuori -1..1")
        self.cues.append(cue)
        return cue

    def sync_report(self, timeline):
        """Ogni shot deve avere almeno un cue SFX/ambience sincronizzato."""
        missing = []
        for s in timeline.shots:
            if not any(s.t0 <= c.t < s.t1 and c.track in ("sfx", "ambience")
                       for c in self.cues):
                missing.append(dict(t0=s.t0, t1=s.t1, action=s.action))
        return dict(cues=len(self.cues),
                    by_track={tr: sum(1 for c in self.cues
                                      if c.track == tr)
                              for tr in self.TRACKS},
                    shots_without_sync=missing,
                    voices_enabled=self.voices_enabled)

    def synth_stereo(self, path, music_notes=None, bpm=150, seed=12):
        """Sintetizza il piano in WAV stereo 44.1kHz (niente voci)."""
        sr = 44100
        n = int(sr * self.duration)
        t = np.arange(n) / sr
        left = np.zeros(n)
        right = np.zeros(n)
        rng = np.random.default_rng(seed)

        def place(sig, cue):
            i0 = int(cue.t * sr)
            seg = sig[:max(0, n - i0)]
            gl = math.sqrt((1 - cue.pan) / 2)
            gr = math.sqrt((1 + cue.pan) / 2)
            left[i0:i0 + len(seg)] += seg * gl
            right[i0:i0 + len(seg)] += seg * gr

        if music_notes:  # letto musicale sul track music, pan centrale
            beat = t * bpm / 60
            idx = (beat * 2).astype(int) % len(music_notes)
            freq = np.array(music_notes)[idx]
            env = np.exp(-((beat * 2) % 1) * 4.0)
            mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * env * 0.16
            bass_f = np.array([146.83, 110.0, 130.81, 98.0])[
                (beat // 2).astype(int) % 4]
            bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.2
            kick = np.sin(2 * np.pi * 52 * t) * np.exp(-(beat % 1) * 9) * 0.4
            mus = mel + bass + kick
            left += mus * 0.8
            right += mus * 0.8

        for cue in self.cues:
            m = max(1, int(cue.dur * sr))
            u = np.arange(m) / sr
            if cue.kind in ("sweep", "pop", "chime", "heartbeat"):
                f = np.linspace(cue.f0, cue.f1, m)
                sig = np.sin(2 * np.pi * np.cumsum(f) / sr)
                sig *= np.sin(np.pi * np.arange(m) / m) ** 1.5
            elif cue.kind in ("splash", "rain"):
                noise = rng.normal(0, 1, m)
                k = max(2, int(sr / max(cue.f0, 200)))
                sig = np.convolve(noise, np.ones(k) / k, mode="same")
                sig *= np.sin(np.pi * np.arange(m) / m)
                sig /= (np.max(np.abs(sig)) + 1e-9)
            elif cue.kind == "rumble":
                sig = np.sin(2 * np.pi * cue.f0 * u) * (
                    0.6 + 0.4 * np.sin(2 * np.pi * 7 * u))
                sig *= np.sin(np.pi * np.arange(m) / m)
            else:
                raise ReferenceError_(f"cue kind sconosciuto: {cue.kind}")
            place(sig * cue.amp, cue)

        stereo = np.stack([np.clip(left, -0.92, 0.92),
                           np.clip(right, -0.92, 0.92)], axis=1)
        import wave
        with wave.open(path, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes((stereo * 32767).astype(np.int16).tobytes())
        return dict(path=path, channels=2, sample_rate=sr,
                    duration=self.duration, cues=len(self.cues))


class LipSyncInterface:
    """Interfaccia futura lip-sync: piano visemi, spenta finche' niente voci."""

    VISEMES = {"a": "open", "e": "smile", "i": "smile", "o": "round",
               "u": "round", "m": "closed", "p": "closed", "b": "closed",
               " ": "rest"}

    def __init__(self, enabled=False):
        self.enabled = enabled

    def viseme_timeline(self, text, t0=0.0, chars_per_second=12.0):
        if not self.enabled:
            return dict(enabled=False, visemes=[],
                        note="voci ORBIT spente: solo interfaccia pronta")
        out = []
        for i, ch in enumerate(text.lower()):
            out.append(dict(t=t0 + i / chars_per_second,
                            viseme=self.VISEMES.get(ch, "open")))
        return dict(enabled=True, visemes=out)


# --------------------------------------------------------- clay / blockout
def blockout_spec(timeline, actors_by_shot):
    """Clay/blockout come riferimento spaziale (meccanismo 2.5): per shot
    posizione/posa degli attori, camera, luce — prima del render pieno."""
    out = []
    for s in timeline.shots:
        out.append(dict(t0=s.t0, t1=s.t1, scale=s.scale, camera=s.camera,
                        lighting="key calda da sinistra, fill azzurro",
                        actors=actors_by_shot.get(s.action, []),
                        physics=s.physics))
    return out


def render_clay_frame(spec_shot, w=360, h=640):
    """Frame clay grigio: siluette-box degli attori, niente colore/stile."""
    img = Image.new("RGB", (w, h), (148, 150, 158))
    d = ImageDraw.Draw(img)
    d.rectangle([0, int(h * 0.78), w, h], fill=(118, 120, 128))
    for a in spec_shot.get("actors", []):
        x, y, s = a["x"] * w, a["y"] * h, a.get("size", 0.3) * h
        shade = a.get("shade", 190)
        d.ellipse([x - s * 0.22, y - s, x + s * 0.22, y - s * 0.56],
                  fill=(shade,) * 3, outline=(70, 70, 78), width=3)
        d.rounded_rectangle([x - s * 0.26, y - s * 0.58, x + s * 0.26, y],
                            int(s * 0.12), fill=(shade - 25,) * 3,
                            outline=(70, 70, 78), width=3)
        if a.get("prop") == "umbrella":
            d.pieslice([x - s * 0.62, y - s * 1.42, x + s * 0.62,
                        y - s * 0.62], 180, 360, fill=(shade + 20,) * 3,
                       outline=(70, 70, 78), width=3)
    return img.filter(ImageFilter.GaussianBlur(0.6))


# --------------------------------------------------------------- QA coerenza
def qa_pack(pack, timeline, audio=None):
    """QA ancore: identita'/ambiente/storyboard presenti, shot coerenti."""
    issues = []
    roles = {s.role for s in pack.slots}
    for needed in ("identity", "environment", "storyboard"):
        if needed not in roles:
            issues.append(f"manca reference ruolo {needed}")
    for s in timeline.shots:
        if not s.first_frame or not s.last_frame:
            issues.append(f"shot {s.t0}-{s.t1}s senza ancore keyframe")
    if audio is not None:
        rep = audio.sync_report(timeline)
        if rep["shots_without_sync"]:
            issues.append(f"shot senza cue audio: "
                          f"{rep['shots_without_sync']}")
    return dict(ok=not issues, issues=issues,
                anchors=pack.consistency_anchors(),
                summary=pack.summary())


def palette_anchor_score(frame, expected_colors, tol=70):
    """Quanto i colori-ancora sono presenti nel frame (coerenza visiva)."""
    small = np.asarray(frame.convert("RGB").resize((90, 160)),
                       dtype=np.int16)
    hits = 0
    for col in expected_colors:
        dist = np.abs(small - np.array(col, dtype=np.int16)).sum(axis=2)
        if (dist < tol).mean() > 0.004:
            hits += 1
    return hits / max(1, len(expected_colors))


# ------------------------------------------------- export manuale (no API)
def manual_prompt(pack, timeline, style_note=""):
    """Prompt con @tag per uso MANUALE esterno (mai automazione/API)."""
    lines = [f"# {pack.title} — pacchetto key-shot manuale",
             "Uso manuale soltanto: nessuna API, nessuna chiave, zero spese "
             "automatiche. Carica le reference e cita i @tag come sotto.",
             style_note, "", "Reference:"]
    for s in pack.slots:
        lines.append(f"- {s.tag} [{s.role}] {s.source}: {s.description}")
    lines.append("\nShot (una azione, una camera per shot):")
    for s in timeline.shots:
        refs = " ".join(s.refs)
        lines.append(
            f"- {s.t0:.1f}-{s.t1:.1f}s {s.scale} camera {s.camera}: "
            f"{s.action} {refs} | fisica {s.physics} | "
            f"primo frame: {s.first_frame}; ultimo frame: {s.last_frame}")
    lines.append("\nVincoli: anatomia stabile, max 2 protagonisti attivi, "
                 "niente personaggi extra, niente testo in scena, "
                 "identita' ancorata alle reference @Image.")
    return "\n".join(lines)


def export_manual_package(pack, timeline, outdir, audio=None,
                          style_note=""):
    os.makedirs(outdir, exist_ok=True)
    manifest = dict(
        kind="aion-omni-reference-manual-package",
        note="manuale esterno soltanto; nessuna API/chiave/automazione; "
             "meccanismi originali AION, nessun modello proprietario",
        pack=pack.to_dict(), timeline=timeline.to_dict(),
        audio=(audio.sync_report(timeline) if audio else None),
        qa=qa_pack(pack, timeline, audio),
        reimport_qa=["contact sheet ogni 2s", "identita' vs ancore @Image",
                     "anatomia stabile", "niente testo inventato",
                     "gate dinamismo >650/s",
                     "rigenera solo segmento difettoso per timestamp"])
    paths = {}
    for name, data in (("manifest.json", manifest),):
        p = os.path.join(outdir, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        paths[name] = p
    p = os.path.join(outdir, "prompt.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(manual_prompt(pack, timeline, style_note))
    paths["prompt.txt"] = p
    return paths


def import_clip_qa(meta, expect_w=720, expect_h=1280, expect_fps=60,
                   expect_dur=None):
    """QA reimport clip manuale: metadati dichiarati vs attesi."""
    issues = []
    if meta.get("width") != expect_w or meta.get("height") != expect_h:
        issues.append(f"risoluzione {meta.get('width')}x"
                      f"{meta.get('height')} != {expect_w}x{expect_h}")
    if abs(meta.get("fps", 0) - expect_fps) > 1:
        issues.append(f"fps {meta.get('fps')} != {expect_fps}")
    if expect_dur and abs(meta.get("duration", 0) - expect_dur) > 0.6:
        issues.append(f"durata {meta.get('duration')} != {expect_dur}")
    return dict(ok=not issues, issues=issues)


def qa():
    pack = ReferencePack("omni", "qa")
    pack.add("image", "identity", "char/criceto", "criceto protagonista")
    pack.add("image", "environment", "pattern/ombrelli", "pianeta")
    pack.add("image", "storyboard", "board/ep12", "beat")
    tl = DirectorTimeline(pack, "omni")
    tl.add(Shot(0, 3, "arrivo teleport", "push-in", "wide",
                ("criceto", "astronauta"), "calm-after-rain",
                ("@Image1", "@Image2"), "portale aperto", "atterraggio"))
    return dict(ok=qa_pack(pack, tl)["ok"], profiles=PROFILES,
                cameras=sorted(CAMERA_GRAMMAR),
                physics=sorted(PHYSICS_PRESETS))
