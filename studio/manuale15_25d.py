"""Manuale 15 minuti -> sostituti gratuiti AION, gate M0-M4, bible cavernicoli.

Fonte: AION_Manuale_Tecnico_Produzione_Cartone_15_Minuti.pdf v1.0 2027-01-02
(sha256 a540e400...797). Ogni requisito del manuale e' mappato su un
sostituto gratuito gia' nel motore o da costruire, con stato onesto.
Nessun servizio a pagamento, nessuna carta, upload sempre manuale Mirko.
Serie cavernicoli: personaggi salvati in libreria, continuazione BLOCCATA
finche' AION non fa progressi (decisione Mirko 2027-01-02).
"""
from __future__ import annotations

SPEC = {"durata_s": 900, "fps": 24, "frame_totali": 21600, "shot_indicativi": 150,
        "sequenze": 8, "master": "1920x1080 o 1080x1920", "audio": "WAV PCM 48kHz stem separati"}
SEQUENZE_ORBIT = [("Apertura spazio", 60, 10), ("Teletrasporto", 90, 15), ("Esplorazione", 150, 25),
                  ("Scoperta creatura", 120, 20), ("Inseguimento", 180, 30), ("Tentativo fuga", 150, 25),
                  ("Risoluzione", 120, 20), ("Finale sorpresa", 30, 5)]

# requisito manuale -> sostituto gratuito AION, stato, gap
SOSTITUTI = [
 ("Direzione piano/shot/manifest", "AION JSON+Python: director_system, describe, autonomy_fast_lane", "attivo", "schema episodio lungo da congelare"),
 ("Regia/asset 3D Blender bpy", "Blender 4.2.9 headless Cycles CPU in VM", "attivo", "Eevee bloccato no GPU/OpenGL; ~15s/frame bassa res"),
 ("Render principale EEVEE", "Godot 4.8 software-GL Movie Maker + three.js SwiftShader", "parziale", "Eevee vero solo su PC Mirko con GPU"),
 ("Cycles selettivo", "Blender Cycles CPU + Mitsuba3 path tracing still", "attivo-lento", "solo shot prioritari/keyframe"),
 ("Percorso 2.5D Pillow/NumPy/FFmpeg", "motore painted-layered/pattern-layout 69.258 ricette", "attivo", "qualita' sotto benchmark film-3D"),
 ("Godot realtime/retarget", "Godot 4.8 deterministico 720x1280", "attivo", "cast primitivo, niente sculpt"),
 ("Disegno/texture Krita", "Design Studio/Photo Lab interni + darktable; Krita manuale PC", "parziale", "niente Generative Fill/stock"),
 ("Exchange BLEND/GLB/PNG/EXR", "GLB parser/import Godot-Blender, PNG RGBA, manifest hash", "parziale", "EXR compositing da costruire"),
 ("Keyframe professionali", "CLoD FLUX free 5 img/giorno + Z-Image/Qwen ZeroGPU + benchmark gate", "attivo-quota", "diritti commerciali CLoD da confermare"),
 ("Shot animati qualita'", "LTX-2.5 ZeroGPU 1 hero/giorno + Wan key-shot 75s quota", "attivo-quota", "300s/giorno condivisi: 150 shot = mesi, non giorni"),
 ("Volume clip giornaliero", "Google Flow 5x8s/giorno + Vids 25 entro 31gen2027, manuali", "manuale", "niente API, watermark/dirittti da verificare"),
 ("Voci TTS", "Kokoro EN locale + Vaaya Kokoro EN 5k char/giorno; Piper IT su richiesta", "attivo", "voci default inglese (Mirko)"),
 ("Musica", "ACE-Step Apache nodo Kaggle/test + bed procedurali loudnorm -14 LUFS", "parziale", "MusicGen/MMAudio CC-BY-NC esclusi commerciale"),
 ("SFX/foley", "sintesi procedurale + stem separati ffmpeg", "attivo", "libreria foley da crescere"),
 ("Lip-sync/visemi", "mouth set 8 espressioni + timing TTS; ORBIT senza voci per ora", "parziale", "aligner fonemi da costruire"),
 ("Orchestrazione coda/lease", "Worker Cloudflare + queue_runner claim/heartbeat/retry 3", "attivo", "runner PC deve restare acceso per pesante"),
 ("Stato D1 episodes/shots/jobs", "KV/coda attuale + schema D1 proposto nel manuale", "da-costruire", "migrazione D1 episodio lungo"),
 ("QA ffprobe/OpenCV", "benchmark_gate, dynamism gate, contact sheet 2s, Gemini QA", "attivo", "gate G0-G6 da formalizzare in codice"),
 ("Asset library versionata", "asset_memory retrieve-first 703 record + pattern library", "attivo", "versioni immutabili v001/hash per episodio da applicare"),
 ("Rig/armature/skin", "Blender armature arena cast, pose interpolate, shell fur", "parziale", "skinning rigido primitivi, niente dita/cloth veri"),
 ("Facial rig/shape keys", "espressioni sprite 6x4 + acting mani 8 pose", "parziale", "shape key 3D veri da costruire"),
 ("Ambienti modulari/Geometry Nodes", "Godot citta'/canyon/cristalli + pattern tile seamless", "parziale", "kit modulare BLEND da costruire"),
 ("Compile shot JSON->scena", "director beat->Godot/2.5D template; compile_shot.py Blender", "da-costruire", "pezzo centrale M1"),
 ("Camera preset cinematografici", "camera rig whip/tracking/push/orbit + photographic toolkit", "attivo", "preset lens/DOF per shot lungo da tarare"),
 ("Fisica/cloth/particelle", "pymunk, spring verlet, Godot physics, bake deterministico", "parziale", "cloth/hair 3D veri assenti"),
 ("Render per intervalli/checkpoint", "power_rack tile/cache/resume + frame mancanti", "parziale", "checkpoint per-frame episodio da collegare"),
 ("Montaggio FFmpeg concat", "ffmpeg timeline/xfade/loudnorm/caption interni", "attivo", "master 900s ~922MB: proxy 84MB per sito, master locale"),
 ("Sottotitoli SRT", "pysubs2 + caption EN/IT", "attivo", "-"),
 ("Cervelli storyboard/QA", "Gemini famiglia x3 + Groq + OpenRouter free + CLoD/Vaaya", "attivo", "quote giornaliere, niente dati sensibili free tier"),
 ("GPU gratuita commerciale", "HF ZeroGPU 300s/giorno; Lightning wallet 0 bloccato", "bloccato-quota", "Kaggle solo test non commerciale; target 20h/giorno lontano"),
 ("CPU/dev gratuiti", "Tesser $5 CPU, GitHub Actions test/QA, JupyterLite/devcontainer", "attivo", "niente render farm su Actions (anti-abuso)"),
 ("Quantum ottimizzazione", "qBraid simulatore free attivo costo 0; Open Quantum da-attivare", "attivo", "non accelera render: solo palette/layout/scheduling vs classico"),
 ("Pubblicazione", "metadata EN + checklist, upload SEMPRE manuale Mirko", "manuale", "niente Buffer/YouTube diretto"),
]

GATE = {
 "M0": "benchmark hardware runner: Blender headless, FFmpeg, 3 shot prova, RAM/VRAM/disco misurati",
 "M1": "20s, 3-5 shot, 1 personaggio, 1 ambiente, rig, audio, export, approvazione Mirko",
 "M2": "60s, 10 shot, 2 ambienti, 2 personaggi, continuita', lip-sync, checkpoint",
 "M3": "3min, 30 shot, 2 sequenze, mix completo, interruzione simulata recuperata",
 "M4": "15min, 8 sequenze, ~150 shot, 21600 frame, master+proxy, visione integrale Mirko",
}

BENCHMARK_TRAITS = ["materiali subsurface/pelo/vetro/metallo", "facce e mani che recitano",
 "luce cinematografica DOF/bloom", "peso e contatto polvere/crepe", "camera wide/medium/ECU",
 "gag escalation leggibile", "ambiente profondo riflessi/vegetazione", "24fps finish, non frenesia"]

def timeline_ok(sequenze=SEQUENZE_ORBIT):
    return sum(s for _, s, _ in sequenze) == 900 and sum(n for _, _, n in sequenze) == 150

def render_ore(sec_per_frame, frame=21600):
    return round(sec_per_frame * frame / 3600, 2)

def hero_shot_giorni(shot=150, hero_al_giorno=1):
    """LTX hero 1/giorno: giorni minimi solo per hero shot, onesto."""
    return shot // hero_al_giorno

def guard_cavernicoli(azione):
    if azione == "continua-serie":
        return False, "bloccato: prima progressi AION (Mirko 2027-01-02); personaggi solo in libreria"
    return True, "ok libreria/bible/reference"

if __name__ == "__main__":
    print(SPEC); print("timeline", timeline_ok(), "render 1s/f =", render_ore(1), "h",
          "hero150 =", hero_shot_giorni(), "giorni quota")
    for r, s, st, g in SOSTITUTI: print(f"[{st}] {r} -> {s} | gap: {g}")
