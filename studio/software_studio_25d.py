"""Bridge software dello studio AION: inventario, detection, routing, adapter.

Risposta a Mirko: "integra nel motore software di animazione e software che
possono servirci". Regole: zero spesa, nessuna installazione pesante da qui,
nessuna AI esterna automatizzata. Questo modulo:

- cataloga i software candidati (licenza, costo, fasi di pipeline, headless
  CLI, stime RAM/disco, note di installazione portable);
- rileva cosa e' DAVVERO presente (which / find_spec, mai import pesanti,
  mai avviare GUI) con stati onesti: pronto / mancante / troppo_pesante /
  da_verificare;
- instrada ogni fase (storyboard/layout/sfondo/animazione/compositing/
  montaggio/audio/voce/export) al tool pronto migliore, altrimenti al
  modulo procedurale interno (fallback sempre dichiarato);
- integra in profondita' ffmpeg/ffprobe (presenti e verificati) e offre
  contratti adapter (costruzione comando testata, esecuzione NON verificata)
  per i tool assenti: nessun "pronto" finto;
- esegue subprocess solo con guardie: allowlist binari, niente shell,
  timeout, tetto thread, rifiuto se la RAM stimata supera quella libera.

CLI:
    python3 studio/software_studio_25d.py --tools-status          # tabella IT
    python3 studio/software_studio_25d.py --tools-status --json   # JSON
    python3 studio/software_studio_25d.py --tools-status --phase animation
Lo stesso flag esiste su autonomous_25d.py (--tools-status).
Dettagli: docs/software-studio.md
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ENGINE = "aion-software-studio-v2"

PHASES = ("storyboard", "layout", "background", "animation", "compositing",
          "editing", "audio", "voice", "export", "qa")
PHASE_LABELS_IT = {
    "storyboard": "Storyboard (vignette/beat)",
    "layout": "Layout (inquadratura/camera)",
    "background": "Sfondi/plate",
    "animation": "Animazione personaggi",
    "compositing": "Compositing/effetti",
    "editing": "Montaggio/transizioni",
    "audio": "Audio (mix/master)",
    "voice": "Voce (TTS offline)",
    "export": "Export/codifica finale",
    "qa": "QA (metriche movimento/controllo frame)",
}
# Fallback procedurale interno per fase: il motore non si ferma mai per un
# tool esterno assente, ma dichiara sempre che sta usando il fallback.
PHASE_FALLBACK = {
    "storyboard": "storyboard_25d.py + photoshop_25d.py",
    "layout": "camera_25d.py + multiplane.py",
    "background": "photoshop_25d.py + procedural_25d.py",
    "animation": "pupazzi 2.5D (cartoon_25d/film_25d/rig2d)",
    "compositing": "photoshop_25d.py (livelli/maschere/chroma)",
    "editing": "editing_25d.py + ffmpeg xfade/concat",
    "audio": "sound.py + audio_25d.py (procedurale)",
    "voice": "nessuna voce: sottotitoli + SFX (Kokoro assente)",
    "export": "ffmpeg (obbligatorio: senza, niente file finale)",
    "qa": "metriche numpy interne (frame-diff) senza optical flow",
}
# Ordine di preferenza per fase (solo tool con status "pronto" vengono scelti).
PHASE_PREFERENCE = {
    "storyboard": ["krita", "pencil2d", "opentoonz", "gimp", "pillow_numpy"],
    "layout": ["threejs", "blender", "godot", "opentoonz", "krita", "pillow_numpy"],
    "background": ["threejs", "krita", "gimp", "inkscape", "blender", "pillow_numpy"],
    "animation": ["threejs", "blender", "godot", "babylonjs", "opentoonz", "synfig", "pencil2d", "manim"],
    "compositing": ["natron", "blender", "ffmpeg", "opencv", "pillow_numpy"],
    "editing": ["kdenlive", "shotcut", "ffmpeg"],
    "audio": ["ffmpeg", "audacity", "sox"],
    "voice": ["kokoro", "piper", "espeak_ng", "ffmpeg_flite"],
    "export": ["ffmpeg"],
    "qa": ["opencv", "ffmpeg", "pillow_numpy"],
}

STATUS_LABELS_IT = {
    "pronto": "PRONTO",
    "mancante": "mancante",
    "troppo_pesante": "presente ma troppo pesante ora",
    "da_verificare": "presente, da verificare",
}


def _tool(**kw):
    kw.setdefault("cost_eur", 0)
    kw.setdefault("binaries", [])
    kw.setdefault("python_module", None)
    kw.setdefault("verified_here", False)
    kw.setdefault("heavy", False)
    return kw


# Stime RAM/disco: ordini di grandezza per l'uso batch headless su scene
# piccole, NON misure. Le misure reali sono solo per ffmpeg/demo (docs).
CATALOG = {t["id"]: t for t in [
    _tool(id="ffmpeg", name="FFmpeg (+ffprobe)", binaries=["ffmpeg"],
          phases=["compositing", "editing", "audio", "export"],
          license="LGPL/GPL a seconda della build (questa: GPL, --enable-gpl)",
          headless="ottimo", ram_mb=(80, 600), disk_mb=80, portable="si (build statica)",
          verified_here=True,
          use_it="Encode/mux, compositing overlay/chroma, xfade, zoompan, "
                 "loudnorm/mix, sottotitoli, contact sheet QA, probe JSON.",
          install_it="Gia' presente di sistema; in alternativa build statica "
                     "portable in workspace/tools/ffmpeg/."),
    _tool(id="ffmpeg_flite", name="FFmpeg filtro flite (TTS)", binaries=["ffmpeg"],
          phases=["voice"], license="CMU Flite (BSD-like) via ffmpeg",
          headless="ottimo", ram_mb=(60, 200), disk_mb=0, portable="con ffmpeg",
          verified_here=True,
          use_it="Voce robotica di emergenza offline. Italiano scarso: solo "
                 "fallback, meglio sottotitoli finche' Kokoro/Piper mancano.",
          install_it="Nessuna: dipende dal filtro flite nella build ffmpeg "
                     "(rilevato a runtime, non presunto)."),
    _tool(id="pillow_numpy", name="Pillow + numpy (+scipy)", python_module="PIL",
          phases=["storyboard", "layout", "background", "compositing"],
          license="Pillow HPND / numpy+scipy BSD-3", headless="ottimo",
          ram_mb=(60, 500), disk_mb=120, portable="venv workspace",
          verified_here=True,
          use_it="Motore 2.5D interno: disegno frame, suite Photoshop-like, "
                 "storyboard, plate, grading. E' il fallback di quasi tutto.",
          install_it="requirements.txt in venv locale; gia' presenti."),
    _tool(id="blender", name="Blender (3D/Grease Pencil, Eevee/Cycles)",
          binaries=["blender"], phases=["layout", "background", "animation", "compositing"],
          license="GPL-3.0-or-later (output dell'utente libero)",
          headless="buono (Cycles CPU; Eevee vuole contesto OpenGL/GPU)",
          ram_mb=(700, 4000), disk_mb=600, portable="si (tarball ufficiale in workspace)",
          heavy=True, verified_here=True,
          use_it="Salto di qualita' vero: personaggi 3D/Grease Pencil, camera e "
                 "luci reali, plate 3D. Verificato qui: Blender 4.2.9 portable "
                 "Cycles CPU, still 512px in ~17s (pianeta gelatina Ep.1 "
                 "remake). Eevee/Workbench NON usabili: manca libEGL.",
          install_it="Tarball portable ufficiale in workspace/tools/"
                     "blender-4.2.9/ (gia' presente, rilevato da disco). "
                     "Scene piccole, Cycles CPU, guardia RAM obbligatoria."),
    _tool(id="threejs", name="three.js WebGL headless (Chrome SwiftShader)",
          binaries=[], phases=["layout", "background", "animation", "compositing"],
          license="MIT", headless="ottimo (chrome-headless-shell portable)",
          ram_mb=(300, 1200), disk_mb=250, portable="npm in workspace/tools/threejs",
          verified_here=True,
          use_it="3D VERO animato nel motore: astronauta riggato a gerarchia, "
                 "pianeta gelatina con ripple vertici, particelle teleport, "
                 "ombre morbide, camera cinematografica (studio/orbit3d/). "
                 "Verificato: WebGL 2.0 SwiftShader, frame deterministici "
                 "540x960 catturati con puppeteer-core. Il Chrome di sistema "
                 "NON e' usabile (policy WebGL): serve headless-shell portable.",
          install_it="npm install three puppeteer-core in workspace/tools/threejs "
                     "+ chrome-headless-shell portable in workspace/tools/browsers."),
    _tool(id="godot", name="Godot Engine 4 (3D realtime)",
          binaries=["godot"], phases=["layout", "animation"],
          license="MIT", headless="buono sotto Xvfb/llvmpipe (NON --headless dummy)",
          ram_mb=(400, 1800), disk_mb=200, portable="binario portable workspace/tools/godot",
          verified_here=True,
          use_it="Motore 3D realtime: scene, rig, particelle, fisica, Movie "
                 "Maker frame deterministici. Verificato 4.8 sotto Xvfb/"
                 "llvmpipe OpenGL 4.5: 30 frame 640x360 in 4,75s, 392MB RSS.",
          install_it="Binario portable ufficiale in workspace/tools/godot/."),
    _tool(id="babylonjs", name="Babylon.js WebGL",
          binaries=[], phases=["animation", "background"],
          license="Apache-2.0", headless="ottimo (stessa pipeline Chrome headless)",
          ram_mb=(300, 1200), disk_mb=120, portable="npm workspace/tools",
          verified_here=True,
          use_it="Alternativa WebGL a three.js: renderizza SwiftShader ma "
                 "warm-up shader ~90 frame e piu' pesante; three.js preferito.",
          install_it="npm install @babylonjs/core in workspace/tools."),
    _tool(id="trimesh", name="trimesh (mesh Python)",
          binaries=[], python_module="trimesh", phases=["layout", "background"],
          license="MIT", headless="ottimo (libreria)",
          ram_mb=(100, 600), disk_mb=60, portable="pip --target workspace/tools",
          verified_here=True,
          use_it="Boolean CSG, GLB/OBJ/STL, raycast, QA mesh (82MB RSS). "
                 "Installare --no-deps: numpy 2.6 rompe scipy di sistema.",
          install_it="pip install --target workspace/tools/trimesh-deps trimesh."),
    _tool(id="opentoonz", name="OpenToonz", binaries=["opentoonz", "tcomposer"],
          phases=["storyboard", "layout", "animation"],
          license="BSD-3-Clause", headless="buono (tcomposer batch)",
          ram_mb=(600, 2500), disk_mb=500, portable="AppImage/tarball",
          heavy=True,
          use_it="Animazione 2D professionale (studio Ghibli): livelli, "
                 "cleanup, effetti. Utile se passiamo a disegno frame-by-frame.",
          install_it="AppImage/tarball portable in workspace/tools/; tcomposer "
                     "per il render batch senza GUI."),
    _tool(id="synfig", name="Synfig Studio", binaries=["synfig"],
          phases=["animation"], license="GPL-3.0", headless="buono (CLI render)",
          ram_mb=(300, 1200), disk_mb=250, portable="AppImage",
          use_it="Animazione vettoriale 2D con bones/interpolazione: vicino al "
                 "nostro rig pupazzi ma con editor vero.",
          install_it="AppImage portable in workspace/tools/synfig/."),
    _tool(id="pencil2d", name="Pencil2D", binaries=["pencil2d"],
          phases=["storyboard", "animation"], license="GPL-2.0",
          headless="buono via Xvfb (export CLI -o/--start/--end)",
          ram_mb=(200, 800), disk_mb=120, portable="AppImage/tarball",
          verified_here=True,
          use_it="Storyboard e animazione disegnata leggera, bitmap+vettoriale. "
                 "Verificato: 0.7.2 AppImage estratta in workspace/tools/"
                 "pencil2d, --help/export CLI via xvfb-run (niente plugin "
                 "offscreen Qt).",
          install_it="AppImage ufficiale 0.7.2 (~60MB, sha256 verificato) "
                     "estratta portable; eseguire con xvfb-run -a."),
    _tool(id="krita", name="Krita", binaries=["krita"],
          phases=["storyboard", "layout", "background"], license="GPL-3.0",
          headless="buono per export/batch, GUI per disegnare",
          ram_mb=(500, 2000), disk_mb=600, portable="AppImage",
          heavy=True,
          use_it="Schede personaggio, plate dipinti, storyboard: il miglior "
                 "pennello gratuito. Nel motore: export PNG batch da .kra.",
          install_it="AppImage portable in workspace/tools/krita/ (~300MB)."),
    _tool(id="natron", name="Natron", binaries=["NatronRenderer", "natron"],
          phases=["compositing"], license="GPL-2.0", headless="buono (NatronRenderer)",
          ram_mb=(600, 3000), disk_mb=400, portable="tarball portable",
          heavy=True,
          use_it="Compositing a nodi tipo Nuke: keying, tracking, grade su "
                 "clip importate (anche AI manuali).",
          install_it="Tarball portable in workspace/tools/natron/; progetto "
                     ".ntp renderizzato headless."),
    _tool(id="kdenlive", name="Kdenlive (MLT/melt)", binaries=["kdenlive", "melt"],
          phases=["editing"], license="GPL-2.0-or-later",
          headless="buono via melt (il motore MLT), GUI per montare",
          ram_mb=(500, 2000), disk_mb=700, portable="AppImage",
          heavy=True,
          use_it="Montaggio multi-traccia; nel motore basta melt per render "
                 "batch di progetti .mlt generati da noi.",
          install_it="AppImage portable, oppure solo melt se disponibile."),
    _tool(id="shotcut", name="Shotcut (MLT/melt)", binaries=["shotcut", "melt"],
          phases=["editing"], license="GPL-3.0",
          headless="buono via melt, GUI per montare",
          ram_mb=(500, 2000), disk_mb=500, portable="tarball portable",
          heavy=True,
          use_it="Alternativa a Kdenlive, stesso motore MLT: per noi conta melt.",
          install_it="Tarball portable in workspace/tools/shotcut/."),
    _tool(id="audacity", name="Audacity", binaries=["audacity"],
          phases=["audio"], license="GPL-3.0",
          headless="scarso (macro GUI, niente CLI batch affidabile)",
          ram_mb=(300, 1000), disk_mb=200, portable="AppImage",
          use_it="Pulizia voci/rumore a mano. Nel motore NON automatizzato: "
                 "mix/master li fa ffmpeg (loudnorm, sidechain, amix).",
          install_it="AppImage portable solo per uso manuale di Mirko."),
    _tool(id="gimp", name="GIMP", binaries=["gimp"],
          phases=["storyboard", "background"], license="GPL-3.0",
          headless="parziale (batch Script-Fu/Python, avvio lento)",
          ram_mb=(500, 1800), disk_mb=500, portable="AppImage",
          heavy=True,
          use_it="Ritocco/scontorno avanzato; la suite interna copre gia' i "
                 "bisogni del motore, GIMP serve per lavori manuali fini.",
          install_it="AppImage portable in workspace/tools/gimp/."),
    _tool(id="inkscape", name="Inkscape", binaries=["inkscape"],
          phases=["background"], license="GPL-2.0-or-later",
          headless="ottimo (export SVG->PNG/PDF da CLI)",
          ram_mb=(250, 900), disk_mb=350, portable="AppImage",
          use_it="Asset vettoriali (loghi, insegne arena, icone) renderizzati "
                 "a qualsiasi risoluzione da SVG generati dal motore.",
          install_it="AppImage portable in workspace/tools/inkscape/."),
    _tool(id="imagemagick", name="ImageMagick", binaries=["magick", "convert"],
          phases=["background", "compositing"],
          license="ImageMagick License (stile Apache)", headless="ottimo",
          ram_mb=(50, 400), disk_mb=60, portable="AppImage/binario statico",
          use_it="Batch immagini rapido (resize, montage, convert). Pillow "
                 "copre gia' quasi tutto: utile solo per formati esotici.",
          install_it="Binario portable in workspace/tools/imagemagick/."),
    _tool(id="opencv", name="OpenCV (python headless)", python_module="cv2",
          phases=["compositing", "animation", "qa"], license="Apache-2.0",
          headless="ottimo (libreria)", ram_mb=(150, 800), disk_mb=90,
          portable="venv workspace (wheel)", verified_here=True,
          use_it="Tracking, optical flow, scontorno, stabilizzazione, QA "
                 "visiva. Verificato qui: opencv-headless 4.14 in "
                 "workspace/tools/pydeps (PYTHONPATH), usato per QA "
                 "jerk/frame-diff/flow del remake Ep.1.",
          install_it="Gia' presente in workspace/tools/pydeps: il motore lo "
                     "rileva da disco e aggiunge pydeps a sys.path da solo."),
    _tool(id="manim", name="Manim Community", binaries=["manim"],
          python_module="manim", phases=["animation"], license="MIT",
          headless="ottimo (CLI render)", ram_mb=(300, 1200), disk_mb=400,
          portable="venv workspace",
          use_it="Animazioni vettoriali precise (titoli animati, diagrammi, "
                 "effetti grafici). Dipendenze pesanti (ffmpeg+cairo+pango).",
          install_it="pip nel venv locale; valutare solo per titoli/effetti."),
    _tool(id="kokoro", name="Kokoro TTS (onnx)", python_module="kokoro_onnx",
          phases=["voice"], license="Apache-2.0 (codice e modello)",
          headless="ottimo (libreria)", ram_mb=(300, 900), disk_mb=350,
          portable="venv + modello locale",
          use_it="Voce offline di qualita' per i personaggi (hook gia' in "
                 "sound.speak). Runtime/modello assenti in questo ambiente.",
          install_it="pip kokoro-onnx + modello ONNX in workspace/models/; "
                     "verificare voce italiana disponibile prima di prometterla."),
    _tool(id="piper", name="Piper TTS", binaries=["piper"],
          phases=["voice"], license="MIT (voci: licenza per-voce, da controllare)",
          headless="ottimo (CLI)", ram_mb=(100, 400), disk_mb=80,
          portable="binario + voce .onnx in workspace",
          use_it="TTS offline leggerissimo con voci italiane: miglior "
                 "candidato voce se Kokoro resta pesante. NON usato in "
                 "AION ORBIT (niente voci per scelta di Mirko).",
          install_it="Presente in workspace/tools/piper-venv + piper/ "
                     "(rilevato da disco); licenza per-voce da controllare."),
    _tool(id="espeak_ng", name="eSpeak NG", binaries=["espeak-ng", "espeak"],
          phases=["voice"], license="GPL-3.0", headless="ottimo (CLI)",
          ram_mb=(20, 80), disk_mb=15, portable="binario di sistema/AppImage",
          use_it="TTS robotico ma con italiano vero: fallback voce comprensibile.",
          install_it="Piccolo; binario portable o pacchetto di sistema."),
    _tool(id="sox", name="SoX", binaries=["sox"], phases=["audio"],
          license="GPL/LGPL (per modulo)", headless="ottimo (CLI)",
          ram_mb=(20, 150), disk_mb=10, portable="binario di sistema",
          use_it="Effetti audio CLI (riverbero, pitch). ffmpeg copre gia' il "
                 "mix: SoX solo se serve un effetto specifico.",
          install_it="Piccolo; non prioritario."),
    _tool(id="fluidsynth", name="FluidSynth/TiMidity (MIDI->audio)",
          binaries=["fluidsynth", "timidity"], phases=["audio"],
          license="FluidSynth LGPL-2.1 / TiMidity GPL-2.0",
          headless="ottimo (CLI)", ram_mb=(50, 300), disk_mb=150,
          portable="binario + soundfont in workspace",
          use_it="Musica da MIDI con soundfont: alternativa alla musica "
                 "procedurale numpy. Soundfont libero da scegliere con cura.",
          install_it="Binario + soundfont .sf2 libero in workspace/tools/; "
                     "verificare licenza soundfont."),
]}

ALLOWED_BINARIES = {b for t in CATALOG.values() for b in t["binaries"]} | {
    "ffprobe", "python3"}


class AdapterUnavailable(RuntimeError):
    """Tool assente o senza CLI affidabile: usare il fallback dichiarato."""


# ------------------------------------------------------------------ sistema
def available_ram_mb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except Exception:
        pass
    return None


def _default_runner(cmd, timeout, env):
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, env=env, stdin=subprocess.DEVNULL)


def run_guarded(cmd, timeout_s=120, est_ram_mb=0, runner=None,
                avail_ram_mb=None, max_threads=2, tail_chars=2000):
    """Esegue un comando adapter con guardie. Mai shell, mai GUI.

    Rifiuta (senza eseguire) binari fuori allowlist e job la cui RAM stimata
    supera l'80% della RAM libera nota. Timeout obbligatorio e limitato.
    """
    if not isinstance(cmd, (list, tuple)) or not cmd or not all(
            isinstance(c, str) and c for c in cmd):
        raise ValueError("comando adapter non valido")
    base = Path(cmd[0]).name
    if base not in ALLOWED_BINARIES:
        raise AdapterUnavailable(f"binario non in allowlist: {base}")
    timeout_s = max(1, min(int(timeout_s), 3600))
    avail = available_ram_mb() if avail_ram_mb is None else avail_ram_mb
    if est_ram_mb and avail is not None and est_ram_mb > 0.8 * avail:
        return {"ok": False, "ran": False, "cmd": list(cmd),
                "error": "troppo_pesante_ora",
                "detail_it": f"servono ~{est_ram_mb}MB, liberi ~{avail}MB: "
                             "rimandato, usare fallback o liberare RAM"}
    env = dict(os.environ)
    threads = str(max(1, min(int(max_threads), os.cpu_count() or 1)))
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        env[var] = threads
    runner = runner or _default_runner
    t0 = time.perf_counter()
    try:
        proc = runner(list(cmd), timeout_s, env)
    except subprocess.TimeoutExpired:
        return {"ok": False, "ran": True, "cmd": list(cmd),
                "error": "timeout", "timeout_s": timeout_s,
                "seconds": round(time.perf_counter() - t0, 3),
                "detail_it": f"ucciso dopo {timeout_s}s (guardia anti-blocco)"}
    except OSError as exc:
        return {"ok": False, "ran": False, "cmd": list(cmd),
                "error": "avvio_fallito", "detail_it": str(exc)[:200]}
    if isinstance(proc, dict):
        rc, out, err = proc.get("returncode", 0), proc.get("stdout", ""), proc.get("stderr", "")
    else:
        rc, out, err = proc.returncode, proc.stdout or "", proc.stderr or ""
    return {"ok": rc == 0, "ran": True, "cmd": list(cmd), "returncode": rc,
            "seconds": round(time.perf_counter() - t0, 3),
            "stdout_tail": out[-tail_chars:], "stderr_tail": err[-tail_chars:]}


# ---------------------------------------------------------------- detection
def _probe_version(binary, runner):
    """Versione solo per binari leggeri e sicuri (ffmpeg/ffprobe)."""
    if Path(binary).name not in ("ffmpeg", "ffprobe"):
        return None
    res = run_guarded([binary, "-hide_banner", "-version"], timeout_s=5,
                      runner=runner, avail_ram_mb=10 ** 9)
    if res.get("ok"):
        first = (res["stdout_tail"] or res["stderr_tail"]).strip().splitlines()
        return first[0][:120] if first else None
    return None


def _flite_filter_present(ffmpeg_path, runner):
    res = run_guarded([ffmpeg_path, "-hide_banner", "-filters"], timeout_s=5,
                      runner=runner, avail_ram_mb=10 ** 9, tail_chars=300000)
    if not res.get("ran"):
        return None
    return " flite " in (res["stdout_tail"] + res["stderr_tail"])


def tools_dir():
    """Cartella tool portable: AION_TOOLS_DIR o ~/workspace/tools."""
    env = os.environ.get("AION_TOOLS_DIR")
    return Path(env) if env else Path.home() / "workspace" / "tools"


def portable_candidates():
    """Binari/moduli portable noti su disco (mai scaricati da qui).

    Ritorna {tool_id: percorso} solo per file DAVVERO esistenti ed eseguibili
    (o package cv2 presente in pydeps). Nessun avvio di GUI.
    """
    base = tools_dir()
    found = {}
    if not base.is_dir():
        return found
    def exe(*parts):
        p = base.joinpath(*parts)
        return str(p) if p.is_file() and os.access(p, os.X_OK) else None
    for d in sorted(base.glob("blender-*")):
        hit = exe(d.name, "blender")
        if hit:
            found["blender"] = hit
    for cand in (("piper-venv", "bin", "piper"), ("piper", "piper")):
        hit = exe(*cand)
        if hit:
            found["piper"] = hit
            break
    if (base / "pydeps" / "cv2" / "__init__.py").is_file():
        found["opencv"] = str(base / "pydeps")
    if (base / "threejs/node_modules/three/build/three.module.js").is_file() \
            and list(base.glob("browsers/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome-headless-shell")):
        found["threejs"] = str(base / "threejs")
    if (base / "babylon/node_modules/@babylonjs/core").is_dir() or \
            (base / "threejs/node_modules/@babylonjs/core").is_dir():
        found["babylonjs"] = str(base / "babylon")
    for d in sorted(base.glob("godot/Godot_*")):
        if d.is_file() and os.access(d, os.X_OK):
            found["godot"] = str(d)
    if (base / "trimesh-deps/trimesh/__init__.py").is_file():
        found["trimesh"] = str(base / "trimesh-deps")
    hit = exe("pencil2d", "squashfs-root", "AppRun")
    if hit:
        found["pencil2d"] = hit
    for tid, names in (("inkscape", ("inkscape",)), ("krita", ("krita",)),
                       ("gimp", ("gimp",)), ("natron", ("NatronRenderer",)),
                       ("opentoonz", ("tcomposer",)), ("synfig", ("synfig",)),
                       ("pencil2d", ("pencil2d",)), ("kdenlive", ("melt",)),
                       ("shotcut", ("melt",)), ("audacity", ("audacity",)),
                       ("imagemagick", ("magick",))):
        for n in names:
            hit = exe(tid, n) or exe(n)
            if hit:
                found.setdefault(tid, hit)
    return found


def ensure_opencv():
    """Importa cv2 aggiungendo pydeps portable a sys.path se serve.

    Ritorna il modulo o None (fallback dichiarato, mai eccezione muta).
    """
    try:
        import cv2
        return cv2
    except Exception:
        pass
    pydeps = tools_dir() / "pydeps"
    if (pydeps / "cv2").is_dir() and str(pydeps) not in sys.path:
        sys.path.insert(0, str(pydeps))
        try:
            import cv2
            return cv2
        except Exception:
            return None
    return None


def detect_tools(which_fn=None, module_fn=None, runner=None, avail_ram_mb=None,
                 probe=True, portable=None):
    """Stato onesto di ogni tool. Nessun import pesante, nessuna GUI avviata.

    probe=True aggiunge solo controlli leggeri su ffmpeg (versione, filtro
    flite). which_fn/module_fn/runner iniettabili per i test.
    """
    real_detection = which_fn is None
    which_fn = which_fn or shutil.which
    module_fn = module_fn or (lambda m: importlib.util.find_spec(m) is not None)
    avail = available_ram_mb() if avail_ram_mb is None else avail_ram_mb
    # Con which_fn iniettato (test/mock) niente disco vero: isolamento.
    if portable is None:
        portable = portable_candidates() if real_detection else {}
    out = {}
    for tid, t in CATALOG.items():
        path = next((which_fn(b) for b in t["binaries"] if which_fn(b)), None)
        source = "sistema" if path else None
        if not path and portable.get(tid) and tid != "opencv":
            path, source = portable[tid], "portable workspace/tools"
        module_ok = bool(t["python_module"]) and bool(module_fn(t["python_module"]))
        if tid == "opencv" and not module_ok and portable.get("opencv"):
            module_ok, source = True, "portable workspace/tools/pydeps"
            path = portable["opencv"]
        # Manim conta presente se binario O modulo; pillow/kokoro/opencV: modulo.
        found = bool(path) or module_ok
        if t["python_module"] and not t["binaries"]:
            found = module_ok or bool(portable.get(tid))
        if tid in ("threejs", "babylonjs") and portable.get(tid):
            found, path, source = True, portable[tid], "portable workspace/tools"
        version, note = None, ""
        if tid == "ffmpeg_flite" and path and probe:
            flite = _flite_filter_present(path, runner)
            if flite is False:
                found, note = False, "ffmpeg presente ma filtro flite assente"
            elif flite:
                note = "filtro flite rilevato in ffmpeg -filters"
        if found and probe and tid in ("ffmpeg",):
            version = _probe_version(path, runner)
        if found and probe and tid == "blender" and path:
            res = run_guarded([path, "--version"], timeout_s=20,
                              runner=runner, avail_ram_mb=10 ** 9)
            if res.get("ok"):
                lines = (res["stdout_tail"] or "").strip().splitlines()
                version = lines[0][:80] if lines else None
        if not found:
            status = "mancante"
        elif avail is not None and t["ram_mb"][0] > 0.8 * avail:
            status = "troppo_pesante"
            note = note or f"minimo stimato {t['ram_mb'][0]}MB > RAM libera ~{avail}MB"
        elif t["headless"].startswith(("scarso", "parziale")) and not t["verified_here"]:
            status = "da_verificare"
            note = note or "CLI batch non affidabile/verificata: non scelto in automatico"
        else:
            status = "pronto"
        out[tid] = {
            "id": tid, "name": t["name"], "status": status,
            "status_label_it": STATUS_LABELS_IT[status],
            "path": path, "source": source,
            "python_module": t["python_module"],
            "module_present": module_ok, "version": version,
            "phases": list(t["phases"]),
            "phase_labels_it": [PHASE_LABELS_IT[p] for p in t["phases"]],
            "license": t["license"], "cost_eur": t["cost_eur"],
            "headless": t["headless"], "ram_mb_est": list(t["ram_mb"]),
            "disk_mb_est": t["disk_mb"], "portable": t["portable"],
            "heavy": t["heavy"], "verified_here": t["verified_here"],
            "use_it": t["use_it"], "install_it": t["install_it"], "note_it": note,
        }
    return out


def tools_status(which_fn=None, module_fn=None, runner=None, avail_ram_mb=None,
                 probe=True):
    avail = available_ram_mb() if avail_ram_mb is None else avail_ram_mb
    tools = detect_tools(which_fn, module_fn, runner, avail, probe)
    counts = {s: sum(1 for t in tools.values() if t["status"] == s)
              for s in STATUS_LABELS_IT}
    return {
        "engine": ENGINE,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "system": {"cpu": os.cpu_count(), "ram_available_mb": avail,
                   "disk_free_gb": round(shutil.disk_usage(
                       Path.home() / "workspace").free / 1e9, 1)
                   if (Path.home() / "workspace").exists() else None},
        "counts": counts,
        "tools": [tools[k] for k in CATALOG],
        "routes": plan_pipeline(tools),
        "honesty_it": "pronto = rilevato ora; contratti adapter dei tool "
                      "assenti sono testati nella costruzione comando, NON "
                      "nell'esecuzione. Nessuna installazione e' stata fatta.",
    }


def format_tools_status_it(status):
    lines = ["=== SOFTWARE STUDIO AION (zero spesa, offline) ===",
             f"CPU {status['system']['cpu']} · RAM libera "
             f"~{status['system']['ram_available_mb']}MB · disco libero "
             f"~{status['system']['disk_free_gb']}GB", ""]
    for t in status["tools"]:
        lines.append(f"[{t['status_label_it']}] {t['name']} — "
                     f"{', '.join(t['phase_labels_it'])}")
        lines.append(f"    licenza: {t['license']} · costo: {t['cost_eur']} EUR · "
                     f"headless: {t['headless']}")
        lines.append(f"    RAM stimata {t['ram_mb_est'][0]}-{t['ram_mb_est'][1]}MB · "
                     f"disco ~{t['disk_mb_est']}MB · portable: {t['portable']}")
        if t["path"]:
            lines.append(f"    percorso: {t['path']}"
                         + (f" · {t['version']}" if t["version"] else ""))
        if t["note_it"]:
            lines.append(f"    nota: {t['note_it']}")
        lines.append(f"    uso motore: {t['use_it']}")
    lines += ["", "--- Routing fasi (tool scelto / fallback) ---"]
    for r in status["routes"]:
        lines.append(f"{r['phase_label_it']}: {r['chosen_label_it']} "
                     f"({r['reason_it']})")
    lines += ["", status["honesty_it"]]
    return "\n".join(lines)


# ------------------------------------------------------------------- routing
def route_phase(phase, tools):
    """Sceglie il tool pronto migliore per la fase, o dichiara il fallback."""
    if phase not in PHASES:
        raise ValueError(f"fase non valida: {phase} (usa {list(PHASES)})")
    chain = []
    for tid in PHASE_PREFERENCE[phase]:
        info = tools.get(tid)
        if info is None:
            continue
        chain.append({"tool": tid, "name": info["name"], "status": info["status"]})
        if info["status"] == "pronto":
            return {"phase": phase, "phase_label_it": PHASE_LABELS_IT[phase],
                    "chosen": tid, "chosen_label_it": info["name"],
                    "fallback": PHASE_FALLBACK[phase], "chain": chain,
                    "reason_it": "primo tool pronto in ordine di preferenza"
                    + (" (voce robotica, italiano scarso: valutare sottotitoli)"
                       if tid == "ffmpeg_flite" else "")
                    + (" (motore interno, non software esterno)"
                       if tid == "pillow_numpy" else "")}
    return {"phase": phase, "phase_label_it": PHASE_LABELS_IT[phase],
            "chosen": None, "chosen_label_it": "fallback interno: "
            + PHASE_FALLBACK[phase],
            "fallback": PHASE_FALLBACK[phase], "chain": chain,
            "reason_it": "nessun tool esterno pronto per questa fase: "
                         "il motore usa il modulo procedurale interno"}


def plan_pipeline(tools, phases=None):
    """Piano Director/pipeline: un routing per fase, tutto dichiarato."""
    return [route_phase(p, tools) for p in (phases or PHASES)]


# ------------------------------------------------------------- adapter ffmpeg
def _num(value, lo, hi, name):
    if type(value) not in (int, float) or not lo <= value <= hi:
        raise ValueError(f"{name} fuori range [{lo},{hi}]: {value!r}")
    return value


def _escape_filter_text(text):
    # Testo dentro filtergraph ffmpeg: niente caratteri che rompano il parsing.
    clean = "".join(c if c not in "\\:'\"[];,=%\n\r" else " " for c in str(text))
    return " ".join(clean.split())[:300]


class FFmpegAdapter:
    """Adapter profondo ffmpeg/ffprobe: costruzione pura + esecuzione guardata."""

    def __init__(self, ffmpeg="ffmpeg", ffprobe="ffprobe", runner=None,
                 avail_ram_mb=None):
        self.ffmpeg, self.ffprobe = ffmpeg, ffprobe
        self.runner, self.avail_ram_mb = runner, avail_ram_mb

    def _run(self, cmd, timeout_s=180, est_ram_mb=150, tail_chars=2000):
        return run_guarded(cmd, timeout_s=timeout_s, est_ram_mb=est_ram_mb,
                           runner=self.runner, avail_ram_mb=self.avail_ram_mb,
                           tail_chars=tail_chars)

    # -- costruzione comandi (pura, testabile con mock) --
    def cmd_encode_frames(self, pattern, out, fps=24, crf=19, preset="medium"):
        _num(fps, 1, 60, "fps"); _num(crf, 0, 51, "crf")
        if preset not in ("ultrafast", "veryfast", "fast", "medium", "slow"):
            raise ValueError(f"preset non valido: {preset}")
        return [self.ffmpeg, "-y", "-v", "error", "-framerate", str(fps),
                "-i", str(pattern), "-an", "-c:v", "libx264", "-preset", preset,
                "-crf", str(crf), "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out)]

    def cmd_concat(self, list_file, out, reencode=False):
        cmd = [self.ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0",
               "-i", str(list_file)]
        cmd += (["-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
                 "-c:a", "aac"] if reencode else ["-c", "copy"])
        return cmd + [str(out)]

    def cmd_composite_chroma(self, plate, char_video, out, key="0x00FF00",
                             similarity=0.25, blend=0.08, x=0, y=0, crf=19):
        _num(similarity, 0.01, 1, "similarity"); _num(blend, 0, 1, "blend")
        fc = (f"[1:v]chromakey={key}:{similarity}:{blend}[fg];"
              f"[0:v][fg]overlay=x={int(x)}:y={int(y)}:shortest=1[v]")
        return [self.ffmpeg, "-y", "-v", "error", "-i", str(plate),
                "-i", str(char_video), "-filter_complex", fc, "-map", "[v]",
                "-an", "-c:v", "libx264", "-crf", str(crf),
                "-pix_fmt", "yuv420p", str(out)]

    def cmd_overlay_moving(self, plate, fg_image, out, duration_s=2, fps=24,
                           x_expr="t*60", y=40, crf=20):
        _num(duration_s, 0.1, 120, "duration_s"); _num(fps, 1, 60, "fps")
        if not all(c.isalnum() or c in "t*+-/(). " for c in x_expr):
            raise ValueError("x_expr non valida")
        fc = f"[0:v][1:v]overlay=x='{x_expr}':y={int(y)}[v]"
        return [self.ffmpeg, "-y", "-v", "error", "-loop", "1", "-t",
                str(duration_s), "-i", str(plate), "-i", str(fg_image),
                "-filter_complex", fc, "-map", "[v]", "-r", str(fps),
                "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p",
                str(out)]

    def cmd_xfade(self, a, b, out, duration_s=0.5, offset_s=2.0,
                  transition="fade"):
        _num(duration_s, 0.05, 5, "duration_s"); _num(offset_s, 0, 3600, "offset_s")
        if transition not in ("fade", "wipeleft", "wiperight", "slideleft",
                              "slideright", "circleopen", "dissolve"):
            raise ValueError(f"transizione non valida: {transition}")
        fc = (f"[0:v][1:v]xfade=transition={transition}:"
              f"duration={duration_s}:offset={offset_s}[v]")
        return [self.ffmpeg, "-y", "-v", "error", "-i", str(a), "-i", str(b),
                "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264",
                "-crf", "19", "-pix_fmt", "yuv420p", str(out)]

    def cmd_ken_burns(self, image, out, duration_s=3, fps=24, width=720,
                      height=1280, zoom_end=1.15):
        _num(duration_s, 0.5, 60, "duration_s"); _num(zoom_end, 1.0, 2.0, "zoom_end")
        frames = int(duration_s * fps)
        step = (zoom_end - 1.0) / max(1, frames)
        vf = (f"scale={width * 2}:{height * 2},"
              f"zoompan=z='min(zoom+{step:.6f},{zoom_end})':d={frames}:"
              f"s={width}x{height}:fps={fps}")
        return [self.ffmpeg, "-y", "-v", "error", "-loop", "1", "-i", str(image),
                "-vf", vf, "-t", str(duration_s), "-an", "-c:v", "libx264",
                "-crf", "19", "-pix_fmt", "yuv420p", str(out)]

    def cmd_mix_loudnorm(self, video, music, out, voice=None,
                         music_db=-18, target_lufs=-14):
        _num(music_db, -60, 0, "music_db"); _num(target_lufs, -30, -8, "target_lufs")
        inputs = [self.ffmpeg, "-y", "-v", "error", "-i", str(video),
                  "-i", str(music)]
        if voice:
            inputs += ["-i", str(voice)]
            fc = (f"[1:a]volume={music_db}dB[m];[2:a][m]amix=inputs=2:"
                  f"duration=first:dropout_transition=0,"
                  f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11[a]")
        else:
            fc = (f"[1:a]volume={music_db}dB,"
                  f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11[a]")
        return inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                         "-shortest", str(out)]

    def cmd_contact_sheet(self, video, out, every_s=2, cols=4, thumb_w=270):
        _num(every_s, 0.25, 30, "every_s"); _num(cols, 1, 10, "cols")
        vf = f"fps=1/{every_s},scale={int(thumb_w)}:-2,tile={int(cols)}x10"
        return [self.ffmpeg, "-y", "-v", "error", "-i", str(video), "-vf", vf,
                "-frames:v", "1", str(out)]

    def cmd_thumbnail(self, video, out, at_s=1.0, width=1280):
        _num(at_s, 0, 3600, "at_s")
        return [self.ffmpeg, "-y", "-v", "error", "-ss", str(at_s), "-i",
                str(video), "-frames:v", "1", "-vf", f"scale={int(width)}:-2",
                str(out)]

    def cmd_burn_subtitles(self, video, srt, out, crf=19):
        # libass: percorso senza caratteri speciali di filtergraph.
        srt_s = str(srt)
        if any(c in srt_s for c in ":'\"[];,"):
            raise ValueError("percorso sottotitoli con caratteri non sicuri")
        return [self.ffmpeg, "-y", "-v", "error", "-i", str(video), "-vf",
                f"subtitles={srt_s}", "-c:v", "libx264", "-crf", str(crf),
                "-c:a", "copy", str(out)]

    def cmd_tts_flite(self, text, out_wav, voice="slt"):
        if voice not in ("slt", "rms", "awb", "kal", "awb_time"):
            raise ValueError(f"voce flite non valida: {voice}")
        clean = _escape_filter_text(text)
        if not clean:
            raise ValueError("testo TTS vuoto dopo pulizia")
        return [self.ffmpeg, "-y", "-v", "error", "-f", "lavfi", "-i",
                f"flite=text='{clean}':voice={voice}", str(out_wav)]

    def cmd_finishing(self, video, out, saturation=1.12, contrast=1.04,
                      brightness=0.01, vignette=0.32, sharpen=0.6,
                      target_lufs=-14, crf=19, minterpolate_fps=None):
        """Catena finishing: grade (curves/eq) + unsharp + vignette + loudnorm.

        minterpolate_fps opzionale (es. 60): interpolazione movimento vera,
        costosa: solo su richiesta, mai di default su RAM scarsa.
        """
        _num(saturation, 0, 3, "saturation"); _num(contrast, 0.5, 2, "contrast")
        _num(brightness, -0.5, 0.5, "brightness"); _num(vignette, 0, 1, "vignette")
        _num(sharpen, 0, 2, "sharpen"); _num(target_lufs, -30, -8, "target_lufs")
        _num(crf, 0, 51, "crf")
        vf = (f"curves=preset=medium_contrast,"
              f"eq=saturation={saturation}:contrast={contrast}:"
              f"brightness={brightness},"
              f"unsharp=5:5:{sharpen}:5:5:0.0,"
              f"vignette=angle={vignette:.3f},format=yuv420p")
        if minterpolate_fps:
            _num(minterpolate_fps, 24, 120, "minterpolate_fps")
            vf = (f"minterpolate=fps={int(minterpolate_fps)}:mi_mode=mci:"
                  f"mc_mode=aobmc:me_mode=bidir:vsbmc=1," + vf)
        af = f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"
        return [self.ffmpeg, "-y", "-v", "error", "-i", str(video),
                "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "medium",
                "-crf", str(int(crf)), "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                str(out)]

    def cmd_probe(self, media):
        return [self.ffprobe, "-v", "error", "-show_format", "-show_streams",
                "-of", "json", str(media)]

    # -- esecuzione guardata --
    def probe(self, media, timeout_s=30):
        res = self._run(self.cmd_probe(media), timeout_s=timeout_s, est_ram_mb=80,
                        tail_chars=200000)
        if res.get("ok"):
            try:
                res["probe"] = json.loads(res["stdout_tail"])
            except ValueError:
                res["probe"] = None
        return res

    def run_command(self, cmd, timeout_s=180, est_ram_mb=150):
        return self._run(cmd, timeout_s=timeout_s, est_ram_mb=est_ram_mb)


# ------------------------------------------------- contratti adapter esterni
def build_command(tool_id, job):
    """Costruisce il comando batch per un tool esterno (contratto).

    job: dict con chiavi input/output e opzioni specifiche. Per i tool
    assenti questo e' SOLO il contratto: esecuzione da verificare alla
    prima installazione (verified_here=False nel catalogo).
    """
    if tool_id not in CATALOG:
        raise ValueError(f"tool sconosciuto: {tool_id}")
    t = CATALOG[tool_id]
    inp, out = job.get("input"), job.get("output")
    def need(*keys):
        missing = [k for k in keys if not job.get(k)]
        if missing:
            raise ValueError(f"{tool_id}: mancano {missing} nel job")
    if tool_id == "ffmpeg":
        need("input", "output")
        return FFmpegAdapter().cmd_encode_frames(
            inp, out, fps=job.get("fps", 24), crf=job.get("crf", 19))
    if tool_id == "audacity":
        raise AdapterUnavailable(
            "Audacity non ha CLI batch affidabile: uso manuale; nel motore "
            "mix/master via ffmpeg (loudnorm/amix/sidechain)")
    if tool_id in ("pillow_numpy", "opencv", "kokoro"):
        raise AdapterUnavailable(
            f"{t['name']} e' una libreria Python: si usa in-process, "
            "non via subprocess")
    if tool_id == "blender":
        need("input", "output")
        engine = job.get("engine", "CYCLES")
        if engine not in ("CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
            raise ValueError(f"engine Blender non valido: {engine}")
        cmd = ["blender", "-b", str(inp), "-E", engine, "-o", str(out),
               "-F", job.get("format", "PNG")]
        cmd += ["-a"] if job.get("animation") else ["-f", str(job.get("frame", 1))]
        return cmd
    if tool_id == "opentoonz":
        need("input", "output")
        return ["tcomposer", str(inp), "-o", str(out),
                "-range", str(job.get("start", 1)), str(job.get("end", 24))]
    if tool_id == "synfig":
        need("input", "output")
        return ["synfig", "-o", str(out), str(inp)]
    if tool_id == "pencil2d":
        need("input", "output")
        return ["pencil2d", "--export", str(out), str(inp)]  # da verificare
    if tool_id == "krita":
        need("input", "output")
        return ["krita", "--export", "--export-filename", str(out), str(inp)]
    if tool_id == "natron":
        need("input", "output")
        return ["NatronRenderer", "-w", job.get("writer", "Writer1"),
                "-o", str(out), str(inp)]
    if tool_id in ("kdenlive", "shotcut"):
        need("input", "output")
        return ["melt", str(inp), "-consumer", f"avformat:{out}",
                "vcodec=libx264", "acodec=aac"]
    if tool_id == "gimp":
        need("input", "output")
        script = ("(python-fu-eval -b \"import pdb; "
                  f"pdb.file_png_save_defaults(1, pdb.gimp_file_load(1, '{inp}', '{inp}'), "
                  f"pdb.gimp_image_get_active_layer(pdb.gimp_file_load(1, '{inp}', '{inp}')), "
                  f"'{out}', '{out}')\")")
        return ["gimp", "-i", "-b", script, "-b", "(gimp-quit 0)"]
    if tool_id == "inkscape":
        need("input", "output")
        cmd = ["inkscape", str(inp), "--export-type=png",
               f"--export-filename={out}"]
        if job.get("width"):
            cmd.append(f"--export-width={int(job['width'])}")
        return cmd
    if tool_id == "imagemagick":
        need("input", "output")
        cmd = ["magick", str(inp)]
        if job.get("resize"):
            cmd += ["-resize", str(job["resize"])]
        return cmd + [str(out)]
    if tool_id == "manim":
        need("input", "output")
        return ["manim", "render", "-qm", "--format=mp4",
                "-o", str(out), str(inp), job.get("scene", "Scene")]
    if tool_id == "piper":
        need("model", "output", "text")
        # Piper legge il testo da stdin: il runner guardato usa DEVNULL,
        # quindi il testo va passato da file con --input_file se supportato;
        # contratto da verificare alla prima installazione.
        return ["piper", "--model", str(job["model"]),
                "--output_file", str(out), "--input_file",
                str(job.get("text_file", "testo.txt"))]
    if tool_id == "espeak_ng":
        need("output", "text")
        return ["espeak-ng", "-v", job.get("voice", "it"), "-w", str(out),
                _escape_filter_text(job["text"])]
    if tool_id == "sox":
        need("input", "output")
        return ["sox", str(inp), str(out)] + list(job.get("effects", []))
    if tool_id == "fluidsynth":
        need("input", "output", "soundfont")
        return ["fluidsynth", "-ni", "-F", str(out), str(job["soundfont"]),
                str(inp)]
    if tool_id == "ffmpeg_flite":
        need("output", "text")
        return FFmpegAdapter().cmd_tts_flite(job["text"], out,
                                             voice=job.get("voice", "slt"))
    raise AdapterUnavailable(f"nessun contratto adapter per {tool_id}")


def run_tool_job(tool_id, job, tools=None, runner=None, timeout_s=300,
                 avail_ram_mb=None):
    """Esegue un job adapter solo se il tool e' pronto; altrimenti fallback."""
    tools = tools if tools is not None else detect_tools(runner=runner,
                                                        avail_ram_mb=avail_ram_mb)
    info = tools.get(tool_id)
    if info is None:
        raise ValueError(f"tool sconosciuto: {tool_id}")
    if info["status"] != "pronto":
        return {"ok": False, "ran": False, "tool": tool_id,
                "status": info["status"], "error": "tool_non_pronto",
                "detail_it": f"{info['name']}: {info['status_label_it']}; "
                             "usare il fallback interno dichiarato nel routing"}
    cmd = build_command(tool_id, job)
    # Usa il percorso rilevato al posto del nome nudo, se disponibile.
    if info.get("path") and Path(cmd[0]).name == Path(info["path"]).name:
        cmd[0] = info["path"]
    res = run_guarded(cmd, timeout_s=timeout_s,
                      est_ram_mb=CATALOG[tool_id]["ram_mb"][0],
                      runner=runner, avail_ram_mb=avail_ram_mb)
    res["tool"] = tool_id
    return res


# ------------------------------------------------------- rack / live-monitor
def software_rack_status(tools=None, runner=None, avail_ram_mb=None):
    """Sezione software per rack/pannello: JSON compatibile progress_25d.

    Stesse chiavi base del contratto #engine-live + sezione "software_rack"
    con etichette italiane oneste (pronto/mancante/troppo pesante).
    """
    status = tools_status(runner=runner, avail_ram_mb=avail_ram_mb) \
        if tools is None else None
    if tools is not None:
        status = {"tools": [tools[k] for k in CATALOG if k in tools],
                  "routes": plan_pipeline(tools),
                  "counts": {s: sum(1 for t in tools.values()
                                    if t["status"] == s)
                             for s in STATUS_LABELS_IT},
                  "system": {"cpu": os.cpu_count(),
                             "ram_available_mb": avail_ram_mb,
                             "disk_free_gb": None}}
    ready = [t["name"] for t in status["tools"] if t["status"] == "pronto"]
    return {
        "job": "software-studio", "mode": "software-rack", "template": "",
        "brief": "rack software: " + (", ".join(ready) if ready else "nessuno pronto"),
        "phase": "director", "scene": "", "shot": 0, "frame": 0,
        "total_frames": 0, "percent": 0.0, "eta_s": None, "elapsed_s": 0.0,
        "workers": 1, "queue": 0, "log": [], "preview": "",
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "status": "running",
        "software_rack": {
            "engine": ENGINE, "counts": status["counts"],
            "system": status["system"],
            "tools": [{"id": t["id"], "name": t["name"], "status": t["status"],
                       "status_label_it": t["status_label_it"],
                       "phases": t["phases"], "license": t["license"],
                       "version": t.get("version"), "source": t.get("source"),
                       "cost_eur": t["cost_eur"], "heavy": t["heavy"],
                       "verified_here": t["verified_here"]}
                      for t in status["tools"]],
            "routes": status["routes"],
        },
    }


# ------------------------------------------------------------ QA OpenCV
def opencv_qa_metrics(video, max_frames=900, flow_every=3):
    """QA movimento con OpenCV: frame-diff, jerk, optical flow, freeze.

    Ritorna dict onesto: {"ok": False, "error": ...} se cv2/video assenti,
    cosi' il chiamante dichiara il fallback numpy invece di fingere.
    jerk = variazione dell'energia di movimento frame-su-frame (proxy
    anti-scatti); flow = magnitudine media Farneback su frame campionati.
    """
    cv2 = ensure_opencv()
    if cv2 is None:
        return {"ok": False, "error": "opencv_assente",
                "detail_it": "cv2 non importabile: usare fallback numpy"}
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        return {"ok": False, "error": "video_non_apribile",
                "detail_it": f"OpenCV non apre {video}"}
    import numpy as np
    prev = None
    diffs, flows = [], []
    frames = 0
    while frames < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(cv2.resize(frame, (360, 640)),
                            cv2.COLOR_BGR2GRAY)
        if prev is not None:
            diffs.append(float(np.mean(cv2.absdiff(gray, prev))))
            if frames % flow_every == 0:
                flow = cv2.calcOpticalFlowFarneback(
                    prev, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                flows.append(float(np.mean(mag)))
        prev = gray
        frames += 1
    cap.release()
    if len(diffs) < 2:
        return {"ok": False, "error": "troppo_corto", "frames": frames}
    d = np.array(diffs)
    jerk = np.abs(np.diff(d))
    return {"ok": True, "engine": "opencv " + cv2.__version__,
            "frames": frames,
            "frame_diff_mean": round(float(d.mean()), 3),
            "frame_diff_p95": round(float(np.percentile(d, 95)), 3),
            "jerk_mean": round(float(jerk.mean()), 3),
            "jerk_p95": round(float(np.percentile(jerk, 95)), 3),
            "flow_mean": round(float(np.mean(flows)), 3) if flows else None,
            "freeze_frames": int(np.sum(d < 0.05)),
            "freeze_pct": round(100 * float(np.mean(d < 0.05)), 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Software studio AION: inventario e routing")
    ap.add_argument("--tools-status", action="store_true",
                    help="stato software (tabella italiana, o JSON con --json)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--phase", choices=list(PHASES),
                    help="mostra solo il routing di una fase")
    ap.add_argument("--no-probe", action="store_true",
                    help="niente controlli ffmpeg (solo which/moduli)")
    args = ap.parse_args(argv)
    status = tools_status(probe=not args.no_probe)
    if args.phase:
        route = next(r for r in status["routes"] if r["phase"] == args.phase)
        print(json.dumps(route, ensure_ascii=False, indent=2) if args.json
              else f"{route['phase_label_it']}: {route['chosen_label_it']} "
                   f"({route['reason_it']})")
        return 0
    if args.json:
        print(json.dumps(status, ensure_ascii=False, indent=2))
    else:
        print(format_tools_status_it(status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
