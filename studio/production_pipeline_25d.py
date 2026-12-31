"""Pipeline di produzione animata AION: le 8 fasi di uno studio, in codice.

Accanto alle 7 regole di regia (director_system_25d), il motore impara
COME si produce un cartone, fase per fase, con gate di qualita' che
impediscono di saltare i passaggi costosi da rifare:

 1 scrittura_storyboard  script -> pannelli, camera annotata, revisioni
 2 musiche_dialoghi      scratch track PRIMA: l'animazione si sincronizza
                         all'audio, non il contrario
 3 animatic              storyboard montato sullo scratch: qui si tagliano
                         timing e storia; mai animare scene tagliate
 4 layout_timing         model sheet/turnaround/espressioni, design dei
                         fondali, art direction/color script, Xsheet
 5 animazione            key -> assistant -> clean-up -> inbetween;
                         animazione SFX separata (oggetti, veicoli, fuoco,
                         pioggia, esplosioni); loop di revisione
 6 background            pittura che guida l'occhio: colore/luce/emozione,
                         regola dei terzi, versioni per scena
 7 compositing_vfx       assemblaggio, montaggio, unificazione colore,
                         VFX pianificati, colonna sonora finale
 8 esportazione          formati, crediti, eventuale scena post-credits

Tecniche (il brief sceglie, il direttore adatta timing e look):
 tradizionale frame-by-frame digitale, rotoscoping (traccia il movimento
 da dati di riferimento/keyframe forniti: onesto, nessuna CV su video),
 stop-motion look (timing a scatti + texture materiche), cut-out con
 pupazzi riggati (il motore attuale).

Ruoli della troupe virtuale come moduli con input/output/QA, visibili
nello stato live. Zero spesa, offline, deterministico.
"""
import csv
import io
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

ENGINE = "aion-production-pipeline-v1"

# ---------------------------------------------------------------- fasi
PHASES = (
    {"id": "scrittura_storyboard", "numero": 1, "nome": "Scrittura e storyboard",
     "obiettivo": "dallo script ai pannelli disegnati, camera annotata su ogni pannello",
     "input": ("brief", "script"), "output": ("pannelli_storyboard",),
     "ruoli": ("storyboard_artist",), "gate": ("pannelli_storyboard",),
     "revisione_a": "scrittura_storyboard"},
    {"id": "musiche_dialoghi", "numero": 2, "nome": "Musiche e dialoghi",
     "obiettivo": "scratch track registrata prima: l'animazione si sincronizza all'audio",
     "input": ("pannelli_storyboard",), "output": ("scratch_track", "marcatori_audio"),
     "ruoli": ("compositore_suono",), "gate": ("scratch_track",),
     "revisione_a": "scrittura_storyboard"},
    {"id": "animatic", "numero": 3, "nome": "Animatic / story reel",
     "obiettivo": "storyboard montato sullo scratch: si correggono timing e storia a costo zero; le scene tagliate qui non si animano mai",
     "input": ("pannelli_storyboard", "scratch_track"), "output": ("animatic", "scene_tagliate"),
     "ruoli": ("storyboard_artist", "montatore_compositor"), "gate": ("animatic",),
     "revisione_a": "scrittura_storyboard"},
    {"id": "layout_timing", "numero": 4, "nome": "Layout e timing",
     "obiettivo": "model sheet (turnaround/espressioni), design fondali, art direction e color script, Xsheet pose/frame/camera",
     "input": ("animatic",), "output": ("model_sheet", "color_script", "xsheet"),
     "ruoli": ("character_designer", "background_designer", "art_director_colorista"),
     "gate": ("model_sheet", "color_script", "xsheet"), "revisione_a": "animatic"},
    {"id": "animazione", "numero": 5, "nome": "Animazione",
     "obiettivo": "key -> assistant -> clean-up -> inbetween; SFX animati su livello separato; loop di revisione per segmento",
     "input": ("xsheet", "model_sheet"), "output": ("frame_animati", "livello_sfx"),
     "ruoli": ("key_animator", "assistant", "clean_up", "inbetweener", "sfx_artist"),
     "gate": ("frame_animati",), "revisione_a": "layout_timing"},
    {"id": "background", "numero": 6, "nome": "Background",
     "obiettivo": "fondali dipinti che guidano l'occhio: colore, luce, emozione, regola dei terzi, una versione per scena",
     "input": ("color_script",), "output": ("fondali",),
     "ruoli": ("background_designer", "art_director_colorista"),
     "gate": ("fondali",), "revisione_a": "layout_timing"},
    {"id": "compositing_vfx", "numero": 7, "nome": "Compositing e VFX",
     "obiettivo": "assemblaggio livelli, montaggio, unificazione colore, VFX pianificati, colonna sonora finale",
     "input": ("frame_animati", "fondali", "livello_sfx"),
     "output": ("montaggio_finale", "colonna_sonora"),
     "ruoli": ("montatore_compositor", "compositore_suono", "sfx_artist"),
     "gate": ("montaggio_finale",), "revisione_a": "animazione"},
    {"id": "esportazione", "numero": 8, "nome": "Esportazione",
     "obiettivo": "formati di consegna, crediti completi, eventuale scena post-credits",
     "input": ("montaggio_finale",), "output": ("export", "crediti"),
     "ruoli": ("montatore_compositor",), "gate": ("export", "crediti"),
     "revisione_a": "compositing_vfx"},
)
PHASE_IDS = tuple(p["id"] for p in PHASES)
PHASE_BY_ID = {p["id"]: p for p in PHASES}

# ---------------------------------------------------------------- ruoli
ROLES = {
    "storyboard_artist": {"nome": "Storyboard artist", "fasi": (1, 3),
        "input": "script", "output": "pannelli con camera annotata",
        "qa": "ogni pannello: azione leggibile, camera dichiarata, niente testo in scena"},
    "character_designer": {"nome": "Character designer", "fasi": (4,),
        "input": "brief personaggi", "output": "model sheet: turnaround + espressioni",
        "qa": "proporzioni e palette identiche in tutte le viste"},
    "background_designer": {"nome": "Background designer", "fasi": (4, 6),
        "input": "color script, layout", "output": "design e pittura dei fondali",
        "qa": "regola dei terzi, punto focale libero per l'azione"},
    "art_director_colorista": {"nome": "Art director / colorista", "fasi": (4, 6, 7),
        "input": "brief, stagione/ora", "output": "color script e palette per scena",
        "qa": "emozione e luce coerenti tra scene adiacenti"},
    "key_animator": {"nome": "Key animator", "fasi": (5,),
        "input": "xsheet, layout", "output": "pose chiave (estremi dell'azione)",
        "qa": "silhouette leggibile, anticipazione e follow-through presenti"},
    "assistant": {"nome": "Assistant animator", "fasi": (5,),
        "input": "pose chiave", "output": "pose di passaggio e dettagli secondari",
        "qa": "volumi coerenti con le pose chiave"},
    "clean_up": {"nome": "Clean-up artist", "fasi": (5,),
        "input": "disegni grezzi", "output": "linea pulita e chiusa, pronta colore",
        "qa": "nessuna linea doppia, forme chiuse, on-model"},
    "inbetweener": {"nome": "Inbetweener", "fasi": (5,),
        "input": "key + assistant + xsheet", "output": "frame intermedi secondo timing",
        "qa": "spaziatura secondo xsheet (slow-in/slow-out rispettati)"},
    "sfx_artist": {"nome": "SFX artist", "fasi": (5, 7),
        "input": "xsheet livello effetti", "output": "oggetti/veicoli/fuoco/pioggia/esplosioni su livello separato",
        "qa": "effetti sincronizzati ai marcatori audio, mai fusi coi personaggi"},
    "compositore_suono": {"nome": "Compositore / sound designer", "fasi": (2, 7),
        "input": "pannelli, timing", "output": "scratch track prima, colonna finale dopo",
        "qa": "beat e dialoghi marcati al frame per la sincronia labiale"},
    "montatore_compositor": {"nome": "Editor / compositor", "fasi": (3, 7, 8),
        "input": "animatic, livelli, fondali", "output": "animatic, montaggio, export e crediti",
        "qa": "raccordi, unificazione colore, formati e crediti completi"},
}

# ---------------------------------------------------------------- tecniche
TECHNIQUES = {
    "tradizionale": {"nome": "Tradizionale frame-by-frame digitale",
        "fps_disegni": 12, "hold": 2, "look": "linea viva, leggero boil del tratto",
        "timing": "on-twos, spacing disegnato posa per posa"},
    "rotoscoping": {"nome": "Rotoscoping (traccia da riferimento)",
        "fps_disegni": 24, "hold": 1, "look": "movimento realistico tracciato",
        "timing": "segue i keyframe di riferimento forniti, interpolati e smussati"},
    "stop_motion": {"nome": "Stop-motion look",
        "fps_disegni": 8, "hold": 3, "look": "texture materiche, micro-imperfezioni",
        "timing": "a scatti: pose tenute 3 frame, niente interpolazione"},
    "cut_out": {"nome": "Cut-out, pupazzi riggati",
        "fps_disegni": 24, "hold": 1, "look": "parti rigide articolate (motore attuale)",
        "timing": "interpolazione fluida delle articolazioni del rig"},
}
_TECH_KEYWORDS = (
    ("rotoscoping", ("rotoscop", "traccia", "riferimento video", "dal vero")),
    ("stop_motion", ("stop-motion", "stop motion", "plastilina", "pupazzi veri", "a scatti")),
    ("tradizionale", ("tradizionale", "frame by frame", "frame-by-frame", "disegnato a mano", "cel")),
    ("cut_out", ("cut-out", "cut out", "riggat", "pupazzi 2d")),
)


def select_technique(brief):
    """Il brief sceglie la tecnica (campo esplicito o parole chiave)."""
    if isinstance(brief, dict):
        explicit = str(brief.get("tecnica") or brief.get("technique") or "").lower()
        text = (explicit + " " + str(brief.get("testo") or brief.get("brief") or "")).lower()
    else:
        explicit, text = "", str(brief or "").lower()
    if explicit in TECHNIQUES:
        return explicit
    for tech, words in _TECH_KEYWORDS:
        if any(w in text for w in words):
            return tech
    return "cut_out"  # motore attuale: default onesto


def technique_timing(technique, n_frames, fps=24):
    """Indici di posa per frame secondo la tecnica (hold/stepped/fluidi)."""
    hold = TECHNIQUES[technique]["hold"]
    return [min(n_frames - 1, (i // hold) * hold) for i in range(n_frames)]


def motion_trace(reference, fps=24, smoothing=0.35):
    """Rotoscoping onesto: traccia pose da keyframe di riferimento forniti.

    reference: [{t, x, y, angolo}] (dati tracciati a mano o da un rig).
    Ritorna pose per frame interpolate e smussate. Nessuna computer
    vision su video: senza dati di riferimento non inventa movimento.
    """
    if not reference or len(reference) < 2:
        raise ValueError("rotoscoping: servono almeno 2 keyframe di riferimento")
    ref = sorted(reference, key=lambda r: float(r["t"]))
    total = max(1, int(round(float(ref[-1]["t"]) * fps)) + 1)
    poses = []
    for i in range(total):
        t = i / fps
        a, b = ref[0], ref[-1]
        for j in range(len(ref) - 1):
            if float(ref[j]["t"]) <= t <= float(ref[j + 1]["t"]):
                a, b = ref[j], ref[j + 1]
                break
        span = max(1e-6, float(b["t"]) - float(a["t"]))
        k = min(1.0, max(0.0, (t - float(a["t"])) / span))
        poses.append({key: float(a.get(key, 0)) + k * (float(b.get(key, 0)) - float(a.get(key, 0)))
                      for key in ("x", "y", "angolo")} | {"t": round(t, 3), "frame": i})
    for _ in range(2):  # smussamento leggero, estremi fermi
        for i in range(1, len(poses) - 1):
            for key in ("x", "y", "angolo"):
                poses[i][key] += smoothing * (
                    (poses[i - 1][key] + poses[i + 1][key]) / 2 - poses[i][key])
    return poses


# ---------------------------------------------------------------- competenze
PRINCIPLES_12 = (
    "squash & stretch", "anticipazione", "staging", "pose-to-pose / straight-ahead",
    "follow-through e overlapping", "slow-in e slow-out", "archi",
    "azione secondaria", "timing", "esagerazione", "disegno solido", "appeal",
)

_PALETTES = {  # stagione x momento: (cielo_alto, cielo_basso, terreno, accento, luce)
    ("primavera", "mattina"): ((150, 205, 240), (225, 245, 220), (110, 185, 95), (245, 150, 180), (255, 245, 200)),
    ("primavera", "tramonto"): ((250, 170, 120), (255, 220, 170), (95, 150, 85), (240, 110, 140), (255, 190, 120)),
    ("estate", "mattina"): ((90, 180, 245), (200, 240, 250), (90, 175, 80), (250, 210, 60), (255, 250, 210)),
    ("estate", "tramonto"): ((245, 130, 90), (255, 200, 140), (80, 140, 70), (235, 80, 70), (255, 170, 100)),
    ("autunno", "mattina"): ((190, 200, 220), (245, 225, 190), (165, 120, 70), (220, 110, 50), (255, 235, 190)),
    ("autunno", "tramonto"): ((210, 110, 90), (250, 190, 130), (130, 90, 55), (200, 70, 40), (255, 180, 110)),
    ("inverno", "mattina"): ((170, 200, 230), (235, 242, 248), (225, 232, 240), (90, 140, 200), (240, 248, 255)),
    ("inverno", "tramonto"): ((150, 140, 200), (245, 200, 190), (205, 215, 230), (240, 160, 90), (255, 200, 160)),
    ("notte", "notte"): ((25, 35, 80), (60, 70, 120), (35, 55, 60), (250, 220, 130), (200, 215, 255)),
}


def palette(stagione="estate", momento="mattina"):
    """Teoria del colore: palette coerente per stagione e ora del giorno."""
    key = (str(stagione).lower(), str(momento).lower())
    if key[1] == "notte":
        key = ("notte", "notte")
    raw = _PALETTES.get(key) or _PALETTES[("estate", "mattina")]
    names = ("cielo_alto", "cielo_basso", "terreno", "accento", "luce")
    return dict(zip(names, raw))


def perspective_guides(w, h, horizon=0.62, vanishing=(0.5,)):
    """Costruzione prospettica: orizzonte + fughe (1 o 2 punti)."""
    hy = int(h * horizon)
    lines = [((0, hy), (w, hy))]
    for vx in vanishing:
        px = int(w * vx)
        for x in range(0, w + 1, max(40, w // 8)):
            lines.append(((px, hy), (x, h)))
            lines.append(((px, hy), (x, 0)))
    thirds = {"verticali": [w // 3, 2 * w // 3], "orizzontali": [h // 3, 2 * h // 3]}
    return {"orizzonte_y": hy, "fughe": lines, "terzi": thirds}


REFERENCE_OBSERVATION = (
    "osserva il riferimento a rallentatore: dove parte il peso?",
    "segna le pose estreme prima degli intermedi",
    "misura i tempi reali (anticipazione, tenuta, recupero)",
    "nota cosa si muove per ultimo (follow-through: orecchie, coda, vestiti)",
    "ridisegna a memoria, poi confronta col riferimento",
)

SOFTWARE_MASTERY = {  # padronanza strumenti: equivalente studio -> modulo AION
    "storyboard": "studio/production_pipeline_25d.py (pannelli+animatic)",
    "regia": "studio/director_system_25d.py (7 regole validate)",
    "animazione 2.5d": "studio/film_25d.py + puppet_25d.py (rig cut-out)",
    "qualita movimento": "studio/animation_quality_25d.py (12 principi)",
    "pittura/ritocco": "studio/photoshop_25d.py (livelli/maschere/grading)",
    "audio": "studio/audio_25d.py + scratch track di questo modulo",
    "montaggio/qa": "studio/editing_25d.py + qa_25d.py (contact sheet)",
    "stato live": "studio/progress_25d.py (fase + ruolo troupe)",
}

# Quote di tempo indicative per fase (scadenze/gate di pipeline).
DEADLINE_SHARES = {"scrittura_storyboard": .15, "musiche_dialoghi": .08,
                   "animatic": .10, "layout_timing": .15, "animazione": .30,
                   "background": .08, "compositing_vfx": .09, "esportazione": .05}


def deadline_plan(giorni_totali):
    plan, start = [], 0.0
    for phase in PHASES:
        dur = giorni_totali * DEADLINE_SHARES[phase["id"]]
        plan.append({"fase": phase["id"], "nome": phase["nome"],
                     "inizio_giorno": round(start, 2), "fine_giorno": round(start + dur, 2),
                     "gate": list(phase["gate"])})
        start += dur
    return plan


# ---------------------------------------------------------------- job / gate
class PipelineError(ValueError):
    """Gate violato: la pipeline rifiuta, non salta le fasi."""


class PipelineJob:
    """Stato di produzione: fase corrente, artefatti, troupe attiva."""

    def __init__(self, brief="", tecnica=None, scene=None):
        self.brief = brief if isinstance(brief, str) else json.dumps(brief, ensure_ascii=False)
        self.tecnica = tecnica or select_technique(brief)
        if self.tecnica not in TECHNIQUES:
            raise PipelineError("tecnica non valida: " + str(self.tecnica))
        self.scene = list(scene or [])
        self.index = 0
        self.artifacts = {}
        self.history = []
        self.revisioni = 0

    @property
    def phase(self):
        return PHASES[min(self.index, len(PHASES) - 1)]

    @property
    def done(self):
        return self.index >= len(PHASES)

    def crew(self):
        return [{"id": r, "nome": ROLES[r]["nome"], "qa": ROLES[r]["qa"]}
                for r in self.phase["ruoli"]]

    def scene_da_animare(self):
        """Mai animare scene tagliate in animatic."""
        return [s for s in self.scene if s.get("stato") != "tagliata"]

    def advance(self, artifacts=None, qa_ok=True):
        """Chiude la fase corrente solo se il gate e' soddisfatto."""
        if self.done:
            raise PipelineError("pipeline gia' completata")
        self.artifacts.update(artifacts or {})
        missing = [g for g in self.phase["gate"] if not self.artifacts.get(g)]
        if missing:
            raise PipelineError(
                f"gate fase {self.phase['numero']} ({self.phase['nome']}): "
                f"mancano {', '.join(missing)}")
        if not qa_ok:
            raise PipelineError(f"QA non superata in fase {self.phase['nome']}: revisione richiesta")
        if self.phase["id"] == "animazione" and not self.artifacts.get("animatic"):
            raise PipelineError("niente animazione senza animatic approvato")
        self.history.append({"fase": self.phase["id"], "esito": "approvata"})
        self.index += 1
        return self.live_state()

    def revise(self, motivo=""):
        """Loop di revisione: torna alla fase indicata dalla fase corrente."""
        target = PHASE_IDS.index(self.phase["revisione_a"])
        self.history.append({"fase": self.phase["id"], "esito": "revisione",
                             "torna_a": self.phase["revisione_a"], "motivo": motivo})
        self.index = target
        self.revisioni += 1
        return self.live_state()

    def live_state(self):
        """Stato per live monitor / coda: fase produzione + troupe virtuale."""
        return {
            "engine": ENGINE, "tecnica": self.tecnica,
            "tecnica_nome": TECHNIQUES[self.tecnica]["nome"],
            "production_phase": "completata" if self.done else self.phase["id"],
            "production_phase_numero": 8 if self.done else self.phase["numero"],
            "production_phase_nome": "Completata" if self.done else self.phase["nome"],
            "crew": [] if self.done else self.crew(),
            "crew_role": "" if self.done else ROLES[self.phase["ruoli"][0]]["nome"],
            "gate": [] if self.done else list(self.phase["gate"]),
            "artifacts": sorted(self.artifacts),
            "percent_pipeline": round(100.0 * min(self.index, 8) / 8, 1),
            "revisioni": self.revisioni,
            "scene_da_animare": len(self.scene_da_animare()),
            "scene_tagliate": len(self.scene) - len(self.scene_da_animare()),
        }


# ---------------------------------------------------------------- artefatti
def script_to_panels(scene):
    """Fase 1: script -> pannelli con camera annotata (regola regia n.4)."""
    panels, t = [], 0.0
    for i, s in enumerate(scene):
        dur = float(s.get("durata", 2.0))
        panels.append({
            "id": f"P{i+1:02}", "scena": s.get("id", f"s{i+1:02}"),
            "azione": s.get("azione", ""), "dialogo": s.get("dialogo", ""),
            "camera": s.get("camera", "statico"),
            "personaggi": list(s.get("personaggi", [])),
            "sfx": list(s.get("sfx", [])), "stato": s.get("stato", "attiva"),
            "inizio": round(t, 3), "fine": round(t + dur, 3), "durata": dur,
            "nota_camera": f"camera: {s.get('camera', 'statico')} (un solo movimento)",
        })
        t += dur
    return panels


def scratch_track(panels, path, sample_rate=22050):
    """Fase 2: scratch track (metronomo + tono dialogo) PRIMA dell'animazione.

    Onesta': non sono voci; sono marcatori ritmici su cui sincronizzare
    timing e labiale finche' non arrivano dialoghi/musica veri.
    """
    total = max((p["fine"] for p in panels), default=0) or 1.0
    n = int(total * sample_rate)
    samples = [0.0] * n
    markers = []
    for p in panels:
        if p["stato"] == "tagliata":
            continue
        markers.append({"pannello": p["id"], "t": p["inizio"],
                        "dialogo": p["dialogo"], "tipo": "dialogo" if p["dialogo"] else "beat"})
        freq = 330.0 if p["dialogo"] else 196.0
        start = int(p["inizio"] * sample_rate)
        for i in range(int(0.35 * sample_rate)):
            if start + i < n:
                env = 1 - i / (0.35 * sample_rate)
                samples[start + i] += 0.5 * env * math.sin(2 * math.pi * freq * i / sample_rate)
        beat = p["inizio"]
        while beat < p["fine"]:  # metronomo 120 bpm
            b = int(beat * sample_rate)
            for i in range(int(0.03 * sample_rate)):
                if b + i < n:
                    samples[b + i] += 0.25 * math.sin(2 * math.pi * 880 * i / sample_rate)
            beat += 0.5
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate)
        wf.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 30000))
                                 for s in samples))
    return {"path": str(path), "durata": round(total, 3), "marcatori": markers}


def _draw_character(d, cx, cy, scale, kind, pose=0.0, view="fronte", expr="neutra"):
    """Pupazzo semplice ma leggibile: criceto / papera / eroe generico."""
    body = {"criceto": (215, 160, 95), "papera": (250, 230, 120)}.get(kind, (120, 170, 230))
    belly = (255, 240, 215)
    s = scale
    squash = 1 + 0.08 * math.sin(pose * math.pi * 2)
    bw, bh = 46 * s * squash, 40 * s / squash
    leg = math.sin(pose * math.pi * 2) * 14 * s
    for dx in (-leg, leg):  # gambe in corsa
        d.line([(cx + dx * .4, cy + bh * .35), (cx + dx, cy + bh * .95)],
               fill=(60, 45, 35), width=max(2, int(5 * s)))
    d.ellipse([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2],
              fill=body, outline=(60, 45, 35), width=max(1, int(2 * s)))
    d.ellipse([cx - bw / 4, cy - bh / 8, cx + bw / 4, cy + bh / 2.2], fill=belly)
    hx = cx + (bw * .28 if view == "lato" else 0)
    hy = cy - bh * .62
    hr = 17 * s
    if kind == "criceto":
        for dx in (-hr * .7, hr * .7):
            d.ellipse([hx + dx - 7 * s, hy - hr - 6 * s, hx + dx + 7 * s, hy - hr + 8 * s],
                      fill=body, outline=(60, 45, 35))
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=body, outline=(60, 45, 35),
              width=max(1, int(2 * s)))
    if kind == "papera":
        d.polygon([(hx + hr * .5, hy), (hx + hr * 1.9, hy + 4 * s), (hx + hr * .5, hy + 8 * s)],
                  fill=(245, 140, 40), outline=(60, 45, 35))
    if view != "retro":
        eye_y = hy - 3 * s
        for dx in ((-6 * s,) if view == "lato" else (-6 * s, 6 * s)):
            d.ellipse([hx + dx - 2.5 * s, eye_y - 3 * s, hx + dx + 2.5 * s, eye_y + 3 * s],
                      fill=(30, 25, 20))
        mouth = {"neutra": 4, "felice": 8, "sorpresa": 10, "stanca": 2}.get(expr, 4) * s
        if expr == "sorpresa":
            d.ellipse([hx - 4 * s, hy + 5 * s, hx + 4 * s, hy + 5 * s + mouth], fill=(120, 60, 50))
        else:
            d.arc([hx - 7 * s, hy + 2 * s, hx + 7 * s, hy + 2 * s + mouth * 2],
                  15, 165, fill=(60, 45, 35), width=max(1, int(2 * s)))


def _background(w, h, pal, guides=False, seed=0):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    top, bot = pal["cielo_alto"], pal["cielo_basso"]
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + k * (bot[i] - top[i])) for i in range(3)))
    hy = int(h * 0.68)
    d.ellipse([w * .78, h * .06, w * .78 + h * .16, h * .06 + h * .16], fill=pal["luce"])
    d.polygon([(0, hy), (w * .3, hy - h * .22), (w * .55, hy)], fill=tuple(
        max(0, c - 35) for c in pal["terreno"]))
    d.rectangle([0, hy, w, h], fill=pal["terreno"])
    d.line([(0, hy), (w, hy)], fill=(70, 55, 40), width=2)
    for i in range(6):  # alberi/fiori sull'accento, fuori dal centro azione
        x = (i * 173 + seed * 37) % w
        if w * .35 < x < w * .65:
            continue
        d.rectangle([x, hy - h * .14, x + 5, hy], fill=(90, 65, 45))
        d.ellipse([x - h * .07, hy - h * .30, x + h * .07 + 5, hy - h * .12], fill=pal["accento"])
    if guides:
        g = perspective_guides(w, h, horizon=0.68)
        for a, b in g["fughe"]:
            d.line([a, b], fill=(255, 80, 80), width=1)
        for x in g["terzi"]["verticali"]:
            d.line([(x, 0), (x, h)], fill=(80, 80, 255), width=1)
        for y in g["terzi"]["orizzontali"]:
            d.line([(0, y), (w, y)], fill=(80, 80, 255), width=1)
    return img


def panel_image(panel, w=480, h=270, pal=None, pose=0.0, guides=False):
    pal = pal or palette()
    img = _background(w, h, pal, guides=guides, seed=len(panel.get("id", "")))
    d = ImageDraw.Draw(img)
    chars = panel.get("personaggi") or ["criceto"]
    for i, kind in enumerate(chars[:2]):  # max 2 protagonisti attivi
        cx = w * (0.38 + 0.24 * i) + math.sin(pose * math.pi) * w * 0.05 * (1 if i == 0 else -1)
        _draw_character(d, cx, h * 0.66, h / 270, str(kind).lower(), pose=pose + i * .3)
    return img


def storyboard_sheet(panels, path, pal=None, cols=3):
    """Fase 1/3: foglio storyboard con camera annotata sotto ogni pannello."""
    pw, ph, label = 320, 180, 34
    rows = max(1, math.ceil(len(panels) / cols))
    sheet = Image.new("RGB", (cols * pw + 16, rows * (ph + label) + 16), (245, 242, 235))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(panels):
        x, y = 8 + (i % cols) * pw, 8 + (i // cols) * (ph + label)
        sheet.paste(panel_image(p, pw - 8, ph - 8, pal, pose=i * .25), (x + 4, y + 4))
        tag = " [TAGLIATA]" if p["stato"] == "tagliata" else ""
        d.text((x + 6, y + ph + 2), f"{p['id']} {p['inizio']:.1f}-{p['fine']:.1f}s{tag}",
               fill=(30, 30, 30))
        d.text((x + 6, y + ph + 17), f"{p['camera']} | {p['azione'][:34]}",
               fill=(90, 90, 90))
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return str(path)


def animatic(panels, scratch_wav, path, w=480, h=270, fps=12, pal=None):
    """Fase 3: storyboard montato sullo scratch, PRIMA del render pieno.

    Pannelli attivi tenuti per la loro durata con micro-pan secondo la
    camera annotata; scene tagliate escluse. ffmpeg per mux audio.
    """
    active = [p for p in panels if p["stato"] != "tagliata"]
    if not active:
        raise PipelineError("animatic: nessuna scena attiva")
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for p in active:
            frames = max(1, int(round(p["durata"] * fps)))
            base = panel_image(p, int(w * 1.12), int(h * 1.12), pal, pose=0.2)
            for f in range(frames):
                k = f / max(1, frames - 1)
                pan = {"tracking_laterale": (k, .5), "push_in_lento": (.5, .5),
                       "pull_back": (.5, .5)}.get(p["camera"], (.5, .5))
                zoom = 1.12 - 0.10 * k if p["camera"] == "push_in_lento" else \
                    1.02 + 0.10 * k if p["camera"] == "pull_back" else 1.12
                cw, ch = int(w * zoom / 1.12 * 1.12), int(h * zoom / 1.12 * 1.12)
                cw, ch = min(base.width, int(w * zoom)), min(base.height, int(h * zoom))
                x = int((base.width - cw) * pan[0]); y = int((base.height - ch) * pan[1])
                frame = base.crop((x, y, x + cw, y + ch)).resize((w, h))
                fd = ImageDraw.Draw(frame)
                fd.rectangle([0, h - 22, w, h], fill=(20, 20, 25))
                fd.text((8, h - 17), f"ANIMATIC {p['id']}  {p['camera']}  {p['dialogo'][:34]}",
                        fill=(255, 240, 200))
                frame.save(Path(tmp) / f"f{n:05d}.png"); n += 1
        cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(Path(tmp) / "f%05d.png")]
        if scratch_wav and Path(scratch_wav).exists():
            cmd += ["-i", str(scratch_wav), "-shortest", "-c:a", "aac"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), str(path)]
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if run.returncode != 0 or not path.exists():
            raise PipelineError("animatic ffmpeg fallito: " + run.stderr[-300:])
    return {"path": str(path), "frame": n, "fps": fps,
            "durata": round(sum(p["durata"] for p in active), 3)}


def xsheet(panels, fps=24, tecnica="cut_out"):
    """Fase 4: Xsheet pose/frame/camera/dialogo + livello SFX separato."""
    hold = TECHNIQUES[tecnica]["hold"]
    rows, frame = [], 0
    for p in panels:
        if p["stato"] == "tagliata":
            continue
        n = max(1, int(round(p["durata"] * fps)))
        for i in range(n):
            kind = ("key" if i in (0, n - 1) else
                    "assistant" if i % (hold * 2) == 0 else "inbetween")
            if tecnica == "stop_motion" and i % hold:
                kind = "tenuta"
            rows.append({
                "frame": frame, "tempo_s": round(frame / fps, 3), "pannello": p["id"],
                "pose": kind, "camera": p["camera"],
                "dialogo": p["dialogo"] if i == 0 else "",
                "sfx_livello_separato": ",".join(p["sfx"]) if i == 0 else "",
                "clean_up": kind in ("key", "assistant"),
            })
            frame += 1
    return rows


def xsheet_export(rows, json_path=None, csv_path=None):
    out = {}
    if json_path:
        Path(json_path).parent.mkdir(parents=True, exist_ok=True)
        Path(json_path).write_text(json.dumps(rows, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
        out["json"] = str(json_path)
    if csv_path:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0]) if rows else ["frame"])
        writer.writeheader(); writer.writerows(rows)
        Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
        Path(csv_path).write_text(buf.getvalue(), encoding="utf-8")
        out["csv"] = str(csv_path)
    return out


def model_sheet(personaggio="criceto", path=None):
    """Fase 4: turnaround fronte/lato/retro + espressioni."""
    img = Image.new("RGB", (760, 420), (248, 246, 240))
    d = ImageDraw.Draw(img)
    d.text((16, 10), f"MODEL SHEET - {personaggio} (turnaround + espressioni)", fill=(30, 30, 30))
    for i, view in enumerate(("fronte", "lato", "retro")):
        cx = 120 + i * 180
        _draw_character(d, cx, 170, 1.5, personaggio, view=view)
        d.text((cx - 24, 255), view, fill=(90, 90, 90))
    for i, expr in enumerate(("neutra", "felice", "sorpresa", "stanca")):
        cx = 110 + i * 170
        _draw_character(d, cx, 345, 0.95, personaggio, expr=expr)
        d.text((cx - 24, 398), expr, fill=(90, 90, 90))
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        return str(path)
    return img


def color_script(panels, path, stagione="estate", momento="mattina"):
    """Fase 4: striscia color script, una vignetta-palette per scena."""
    pal = palette(stagione, momento)
    emotions = [(255, 200, 90), (120, 180, 255), (255, 120, 110), (150, 230, 160)]
    active = [p for p in panels if p["stato"] != "tagliata"] or panels
    w, h = 220, 150
    img = Image.new("RGB", (w * len(active) + 16, h + 56), (245, 242, 235))
    d = ImageDraw.Draw(img)
    d.text((10, 8), f"COLOR SCRIPT - {stagione} / {momento}", fill=(30, 30, 30))
    for i, p in enumerate(active):
        x = 8 + i * w
        img.paste(panel_image(p, w - 8, h - 8, pal, pose=i * .3), (x + 4, 30))
        d.rectangle([x + 4, 30 + h, x + w - 4, 38 + h], fill=emotions[i % len(emotions)])
        d.text((x + 6, 40 + h), p["id"], fill=(60, 60, 60))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return {"path": str(path), "palette": {k: list(v) for k, v in pal.items()}}


def background_plate(panel, path, stagione="estate", momento="mattina", guides=False):
    """Fase 6: fondale per scena (versione con guide prospettiche/terzi)."""
    img = _background(640, 360, palette(stagione, momento), guides=guides,
                      seed=len(panel.get("id", "")))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return str(path)


def credits(assegnazioni=None, post_credits=False, titolo="AION-STUDIO"):
    """Fase 8: crediti dalla troupe virtuale + eventuale post-credits."""
    assegnazioni = assegnazioni or {}
    lines = [titolo, ""]
    for role_id, role in ROLES.items():
        lines.append(f"{role['nome']}: {assegnazioni.get(role_id, 'AION ' + role['nome'])}")
    lines += ["", "Prodotto con la pipeline AION (8 fasi, zero spesa)"]
    result = {"testo": "\n".join(lines), "ruoli": list(ROLES),
              "post_credits": None}
    if post_credits:
        result["post_credits"] = {
            "durata_s": 3, "descrizione":
            "dopo i crediti: il personaggio guarda in camera e fa l'occhiolino; "
            "una sola azione, camera statica, nessun testo in scena"}
    return result


def credits_sheet(cred, path, w=640, h=360):
    img = Image.new("RGB", (w, h), (18, 18, 28))
    d = ImageDraw.Draw(img)
    y = 24
    for line in cred["testo"].splitlines():
        d.text(((w - d.textlength(line)) / 2, y), line, fill=(245, 240, 220))
        y += 22
    if cred.get("post_credits"):
        d.text((16, h - 28), "+ scena post-credits (3s)", fill=(255, 210, 120))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return str(path)


def final_contact(panels, path, tecnica="cut_out", pal=None, n=6):
    """Contatto frame finali: pose secondo timing della tecnica scelta."""
    active = [p for p in panels if p["stato"] != "tagliata"] or panels
    poses = technique_timing(tecnica, n * 4)
    img = Image.new("RGB", (3 * 320 + 16, 2 * 214 + 16), (245, 242, 235))
    d = ImageDraw.Draw(img)
    for i in range(n):
        p = active[i % len(active)]
        pose = poses[i * 4] / max(1, n * 4)
        x, y = 8 + (i % 3) * 320, 8 + (i // 3) * 214
        frame = panel_image(p, 312, 176, pal, pose=pose)
        if tecnica == "stop_motion":  # grana materica deterministica
            fd = ImageDraw.Draw(frame)
            for gx in range(0, 312, 17):
                fd.point((gx, (gx * 7 + i * 31) % 176), fill=(90, 75, 60))
        img.paste(frame, (x + 4, y + 4))
        d.text((x + 6, y + 188), f"{p['id']} frame {poses[i*4]} - {tecnica}", fill=(60, 60, 60))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return str(path)


SAMPLE_SCENE = [
    {"id": "s01", "azione": "il criceto parte di scatto", "dialogo": "Via!",
     "camera": "tracking_laterale", "personaggi": ["criceto", "papera"],
     "sfx": ["polvere"], "durata": 2.0},
    {"id": "s02", "azione": "la papera rimonta sul rettilineo", "dialogo": "",
     "camera": "push_in_lento", "personaggi": ["papera", "criceto"],
     "sfx": ["vento"], "durata": 2.0},
    {"id": "s03", "azione": "foto-finish al traguardo", "dialogo": "Che arrivo!",
     "camera": "statico", "personaggi": ["criceto", "papera"],
     "sfx": ["coriandoli"], "durata": 2.0},
    {"id": "s04", "azione": "scena lenta in tribuna", "dialogo": "",
     "camera": "statico", "personaggi": ["criceto"], "durata": 2.0,
     "stato": "tagliata"},
]


def run_proof(out_dir, tecnica="cut_out", scene=None):
    """Prova leggera end-to-end: 8 fasi con gate, artefatti veri su disco."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    scene = scene or SAMPLE_SCENE
    job = PipelineJob("corsa criceto contro papera", tecnica=tecnica, scene=scene)
    pal = palette("estate", "mattina")
    panels = script_to_panels(scene)
    files = {}
    files["storyboard"] = storyboard_sheet(panels, out / "aion-pipeline-storyboard.png", pal)
    job.advance({"pannelli_storyboard": files["storyboard"]})
    scratch = scratch_track(panels, out / "aion-pipeline-scratch.wav")
    files["scratch"] = scratch["path"]
    job.advance({"scratch_track": scratch["path"], "marcatori_audio": scratch["marcatori"]})
    anim = animatic(panels, scratch["path"], out / "aion-pipeline-animatic.mp4", pal=pal)
    files["animatic"] = anim["path"]
    job.advance({"animatic": anim["path"],
                 "scene_tagliate": [p["id"] for p in panels if p["stato"] == "tagliata"]})
    files["model_sheet"] = model_sheet("criceto", out / "aion-pipeline-model-sheet.png")
    cs = color_script(panels, out / "aion-pipeline-color-script.png")
    files["color_script"] = cs["path"]
    rows = xsheet(panels, tecnica=tecnica)
    xs = xsheet_export(rows, out / "aion-pipeline-xsheet.json",
                       out / "aion-pipeline-xsheet.csv")
    files.update({"xsheet_json": xs["json"], "xsheet_csv": xs["csv"]})
    job.advance({"model_sheet": files["model_sheet"], "color_script": cs["path"],
                 "xsheet": xs["json"]})
    files["final_contact"] = final_contact(panels, out / "aion-pipeline-final-contact.png",
                                           tecnica=tecnica, pal=pal)
    job.advance({"frame_animati": files["final_contact"],
                 "livello_sfx": sorted({s for p in panels for s in p["sfx"]})})
    files["background"] = background_plate(panels[0], out / "aion-pipeline-background-guide.png",
                                           guides=True)
    job.advance({"fondali": files["background"]})
    job.advance({"montaggio_finale": anim["path"], "colonna_sonora": scratch["path"]})
    cred = credits(post_credits=True)
    files["credits"] = credits_sheet(cred, out / "aion-pipeline-credits.png")
    job.advance({"export": anim["path"], "crediti": cred["testo"]})
    manifest = {"engine": ENGINE, "tecnica": tecnica, "files": files,
                "animatic": anim, "scratch_marcatori": scratch["marcatori"],
                "xsheet_righe": len(rows), "crediti": cred,
                "stato_live": job.live_state(), "storia_fasi": job.history,
                "limiti_onesti": [
                    "scratch = metronomo/toni, non voci ne' musica vera",
                    "rotoscoping traccia solo dati di riferimento forniti, nessuna CV su video",
                    "personaggi pupazzi 2.5D procedurali, non animazione cinematografica",
                    "animatic/finali di prova a bassa risoluzione, render pieno resta al motore film"]}
    (out / "aion-pipeline-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    files["manifest"] = str(out / "aion-pipeline-manifest.json")
    return manifest


def plan(brief=""):
    tecnica = select_technique(brief)
    return {"engine": ENGINE, "tecnica": tecnica, "tecnica_dettaglio": TECHNIQUES[tecnica],
            "fasi": [{k: (list(v) if isinstance(v, tuple) else v) for k, v in p.items()}
                     for p in PHASES],
            "ruoli": ROLES, "principi_12": list(PRINCIPLES_12),
            "osservazione_riferimento": list(REFERENCE_OBSERVATION),
            "software": SOFTWARE_MASTERY, "scadenze_10_giorni": deadline_plan(10)}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Pipeline produzione animata AION (8 fasi)")
    ap.add_argument("--brief", default="")
    ap.add_argument("--tecnica", choices=sorted(TECHNIQUES), default=None)
    ap.add_argument("--proof", metavar="DIR", help="genera prova leggera storyboard->animatic->contatto")
    args = ap.parse_args()
    if args.proof:
        print(json.dumps(run_proof(args.proof, tecnica=args.tecnica or
                                   select_technique(args.brief)),
                         ensure_ascii=False, indent=1))
    else:
        print(json.dumps(plan({"tecnica": args.tecnica, "testo": args.brief}),
                         ensure_ascii=False, indent=1))
