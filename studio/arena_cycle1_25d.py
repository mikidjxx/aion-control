"""Arena vulcano ciclo 1 (5 agenti, 2027-01-02): specifiche motore riutilizzabili.

Consolida in forma importabile i risultati verificati del ciclo 1:
- Agente 1: audit GLB v002 (metriche reali, scala arena, texture assenti)
- Agente 2: shot list metrica arena 12s/8 shot + gate di continuita'
- Agente 3: 6 transizioni VFX con ancore/easing/durate (proof 6s, QA in qa_ciclo1/)
- Agente 4: beat di acting facciale q02 (curve brow/jaw/eye/mane da trasferire su shape key)
- Agente 5: logo canale vero + Buffer MCP (stato in docs/ciclo1-5-agenti-arena.md)

Niente render qui dentro: solo dati e validazione, cosi' Director/QA possono
importare le specifiche senza rieseguire i proof. I video proof restano fuori
dal repo (workspace/your_files), nel repo entrano script/spec/QA.
"""
import json
import math
import os

_HERE = os.path.dirname(os.path.abspath(__file__))

# --- Geometria arena (Agente 2) ---
ARENA_DIAMETRO_M = 42.0
PIATTAFORMA_R_M = 13.0
FOSSATO_R_M = (13.0, 17.0)
AION_ALTEZZA_M = 2.6
RIVALE_ALTEZZA_M = 4.2
MEGALODONTE_COUNT = 1
MEGALODONTE_LUNGHEZZA_M = 8.5
FORMATO = (720, 1280)

# --- Audit GLB v002 (Agente 1, parse reale dei file) ---
GLB_V002 = {
    "aion": {"tris": 24552, "giunti": 17, "morph": 8, "animazioni": 5, "primitive": 105},
    "rivale": {"tris": 22856, "giunti": 16, "morph": 5, "animazioni": 5, "primitive": 94},
    "megalodonte": {"tris": 8652, "giunti": 7, "morph": 3, "animazioni": 3, "primitive": 54},
    "arena_lod_tris": [11076, 7874, 6944],
    "texture": 0,  # solo fattori PBR piatti: da correggere prima del frame Godot
    "arena_bbox_m": 180.0,
}
# Arena GLB 180x180 vs diametro dichiarato 42 m: scala obbligatoria in scena.
ARENA_SCALA_SCENA = ARENA_DIAMETRO_M / GLB_V002["arena_bbox_m"]  # 0.2333

# --- Transizioni VFX (Agente 3, proof aion-vfx09-transitions-proof-6s.mp4) ---
TRANSIZIONI_VFX = [
    {"id": "iris-ruggito-dorato", "durata_s": 1.0, "ancora": "bocca Aion", "colore": "oro"},
    {"id": "bite-chomp-cut", "durata_s": 1.0, "ancora": "denti/mascella", "colore": "neutro"},
    {"id": "zoom-occhio-rosso", "durata_s": 1.0, "ancora": "occhio destro rivale", "colore": "rosso"},
    {"id": "wipe-lava-acqua-pinna", "durata_s": 1.0, "ancora": "pinna megalodonte nel fossato", "colore": "lava/acqua"},
    {"id": "dissolve-braci", "durata_s": 1.0, "ancora": "braci vulcano", "colore": "arancio"},
    {"id": "gate-arena", "durata_s": 1.0, "ancora": "cancello arena", "colore": "neutro"},
]
VFX_QA = {"frame_congelati_pct": 0.0, "flash_max_per_s": 3, "testo_in_scena": False}

# --- Acting facciale q02 (Agente 4, proof 720x1280 60fps 8s, zero testo) ---
FACIAL_ACTING_BEATS = [
    {"beat": "neutro", "note": "blink, respiro"},
    {"beat": "anticipazione", "note": "sopracciglia su, squash 0.96"},
    {"beat": "determinato", "note": "sopracciglia a V 30 gradi, palpebre angolate"},
    {"beat": "ruggito-dorato", "note": "mascella 144px, criniera flare 1.16, anelli oro, shake"},
    {"beat": "dizzy", "note": "occhi a spirale, stelle orbitanti, wobble"},
    {"beat": "vittoria", "note": "grin con 1 dente oro, sparkle, pugno artigliato, confetti"},
]
FACIAL_QA = {"squash_stretch": (0.96, 1.05), "follow_through": ["criniera", "cravatta gazzelle"]}

# --- Errori noti da correggere (audit Agenti 1+4, non fingere che siano ok) ---
PROOF_ROTTI_NOTI = [
    "aion-q06-body-acting-physics-8s.mp4 (moov atom not found)",
    "aion-quality6-fisica-movimento-8s.mp4 (moov atom not found)",
    "aion-q11-color-script-proof-6s.mp4 (48 byte, vuoto)",
    "q04/q08/render10-01 video proof (48 byte)",
    "q15 finishing proof (0 byte, encode mai completato)",
    "q05 lighting: 1.96s/24fps senza audio, non 6s come da nome",
]


def apparent_px(altezza_m, distanza_m, focale_mm, altezza_frame_px=FORMATO[1]):
    """Altezza apparente in px: f_px = focale/24 * H; px = f_px * h / Z."""
    if distanza_m <= 0:
        raise ValueError("distanza_m deve essere > 0")
    f_px = focale_mm / 24.0 * altezza_frame_px
    return f_px * altezza_m / distanza_m


def eyeline_deg(separazione_m, delta_altezza_m=RIVALE_ALTEZZA_M - AION_ALTEZZA_M):
    """Angolo di eyeline Aion -> rivale per una separazione orizzontale."""
    if separazione_m <= 0:
        raise ValueError("separazione_m deve essere > 0")
    return math.degrees(math.atan2(delta_altezza_m, separazione_m))


def load_shotlist(path=None):
    path = path or os.path.join(_HERE, "arena_camera_shotlist.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def validate_shotlist(spec=None):
    """Gate continuita' Agente 2: ritorna lista di errori (vuota = gate superato)."""
    spec = spec if spec is not None else load_shotlist()
    errori = []
    geo = spec.get("geometria", {})
    if geo.get("megalodonte_count") != MEGALODONTE_COUNT:
        errori.append("megalodonte_count deve essere esattamente 1")
    if geo.get("arena_diametro_m") != ARENA_DIAMETRO_M:
        errori.append("arena_diametro_m deve essere 42")
    shots = spec.get("shots", [])
    if len(shots) != 8:
        errori.append(f"shot attesi 8, trovati {len(shots)}")
    t = 0.0
    for shot in shots:
        if shot.get("megalodonte_count", MEGALODONTE_COUNT) != MEGALODONTE_COUNT:
            errori.append(f"shot {shot.get('shot')}: megalodonte_count != 1")
        if shot.get("testo_in_immagine"):
            errori.append(f"shot {shot.get('shot')}: testo in immagine vietato")
        if not shot.get("unico_movimento_camera"):
            errori.append(f"shot {shot.get('shot')}: manca unico movimento camera")
        inizio, fine = shot.get("t_s", [None, None])
        if inizio is None or abs(inizio - t) > 1e-6 or fine <= inizio:
            errori.append(f"shot {shot.get('shot')}: timeline non continua a {t}s")
        else:
            t = fine
    if abs(t - 12.0) > 1e-6:
        errori.append(f"durata totale attesa 12s, calcolata {t}s")
    return errori
