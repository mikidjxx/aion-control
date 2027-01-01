"""Programmi gratuiti veri dentro AION (2027-01-01).

Batch 3 aggiunzioni installate/testate headless:
1 darktable (GPL-3) darktable-cli grade fotografico keyframe con XMP
2 Tiled (GPL editor/BSD lib) mappe/layout tile TMX/JSON -> render layout scena
3 Shotcut/MLT melt (GPL-3) montaggio/transizioni/titoli headless
Inkscape apt bloccato in VM da libpoppler custom hatch: catalogo batch2, fallback PIL

Catalogo completo con licenze: Krita, OpenToonz, Natron, Kdenlive, Shotcut,
Ardour, Audacity, LMMS, OBS, RawTherapee, GIMP, Synfig, Pencil2D (gia in
tools), LDtk, Material Maker, Meshroom, COLMAP. ArmorPaint e a pagamento:
escluso, alternative Material Maker/Blender texture paint.
Mai fingere: se il binario manca, adapter ritorna stato onesto e fallback
interno dichiarato. Output prodotti restano di Mirko (GPL copre il software).
"""
from __future__ import annotations
import json, shutil, subprocess, sys
from pathlib import Path

PROGRAMS = {
 "inkscape": dict(dept="vettoriale/layout", license="GPL-2.0-or-later (binari GPL-3+)",
  headless="inkscape --export-filename=out.png -w W -h H in.svg (apt bloccato poppler hatch)", batch=2,
  use="pattern/layout vettoriali, loghi, thumbnail, blueprint, sprite crisp"),
 "darktable": dict(dept="foto/grade", license="GPL-3.0-or-later",
  headless="darktable-cli in.png [xmp] out.png --width W --height H", batch=1,
  use="grade fotografico keyframe, esposizione, colore filmico non distruttivo"),
 "tiled": dict(dept="livelli/layout gioco", license="GPL-2.0-or-later editor, BSD libtiled",
  headless="tiled --export-map / --export-image (offscreen Qt)", batch=1,
  use="layout tile ambienti/pattern paesaggi, mappe TMX/JSON per Godot"),
 "krita": dict(dept="pittura/animazione 2D", license="GPL-3.0", batch=2,
  headless="krita --export --export-filename (batch limitato)",
  use="paint keyframe, storyboard, texture; GUI forte, headless debole"),
 "opentoonz": dict(dept="animazione 2D pro", license="BSD-3-Clause (modificato)", batch=2,
  headless="render farm CLI parziale", use="cleanup/inbetween/stili anime; pesante"),
 "natron": dict(dept="compositing nodi", license="GPL-2.0", batch=2,
  headless="NatronRenderer progetto.ntp", use="comp/VFX nodi tipo Nuke gratuito"),
 "kdenlive": dict(dept="montaggio video", license="GPL-3.0", batch=2,
  headless="melt (MLT) render timeline", use="montaggio, titoli, proxy; melt automatizzabile"),
 "shotcut": dict(dept="montaggio video", license="GPL-3.0",
  headless="melt (MLT) render timeline/transizioni", batch=1, use="montaggio headless pipeline: tagli, dissolvenze, titoli"),
 "ardour": dict(dept="DAW audio", license="GPL-2.0+", batch=3,
  headless="sessione export limitato", use="mix professionale; GUI, non pipeline"),
 "audacity": dict(dept="audio editor", license="GPL-3.0", batch=3,
  headless="macro/script pipe limitato", use="pulizia voci/SFX; ffmpeg resta pipeline"),
 "lmms": dict(dept="musica", license="GPL-2.0", batch=3,
  headless="lmms render progetto", use="beat/colonne sonore chiptune-cartoon"),
 "obs": dict(dept="registrazione/stream", license="GPL-2.0", batch=3,
  headless="obs --startrecording (serve display)", use="cattura live monitor; non render"),
 "rawtherapee": dict(dept="foto RAW", license="GPL-3.0", batch=3,
  headless="rawtherapee-cli -o out -c in", use="alternativa darktable grade/RAW"),
 "gimp": dict(dept="foto/paint", license="GPL-3.0", batch=3,
  headless="gimp -i -b script-fu", use="batch foto, script-fu; PIL resta piu veloce"),
 "synfig": dict(dept="animazione vettoriale", license="GPL-3.0", batch=3,
  headless="synfig file.sif -o out", use="cut-out vettoriale; gia valutato, lib mancanti in passato"),
 "pencil2d": dict(dept="animazione 2D", license="GPL-2.0", batch=0,
  headless="AppImage presente in tools", use="frame-by-frame semplice, gia integrato"),
 "ldtk": dict(dept="livelli 2D", license="MIT", batch=2,
  headless="JSON documentato, comandi on-save", use="autotile livelli, entita tipizzate"),
 "material-maker": dict(dept="materiali PBR", license="MIT", batch=2,
  headless="Godot-based, export texture", use="materiali procedurali PBR gratis"),
 "meshroom": dict(dept="fotogrammetria", license="MPL-2.0", batch=3,
  headless="meshroom_batch", use="scan 3D da foto; pesante, GPU aiuta"),
 "colmap": dict(dept="fotogrammetria/SfM", license="BSD-3-Clause", batch=3,
  headless="colmap automatic_reconstructor", use="ricostruzione 3D CPU/GPU da foto"),
 "armorpaint": dict(dept="texture paint 3D", license="A PAGAMENTO", batch=-1,
  headless="-", use="ESCLUSO zero-spese: alternative Material Maker/Blender"),
}

def find(name):
    p = shutil.which(name)
    if p: return p
    for cand in [Path.home()/f"workspace/tools/{name}", Path(f"/usr/bin/{name}")]:
        if cand.exists(): return str(cand)
    return None

def status():
    out = {}
    for name, info in PROGRAMS.items():
        exe = find(name) or (find("darktable-cli") if name == "darktable" else None)
        out[name] = {**info, "installed": bool(exe), "path": exe}
    return out

def _run(cmd, timeout=180):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-800:]
    except Exception as e:
        return -1, str(e)

def inkscape_export(svg, png, width=720, height=1280):
    exe = find("inkscape")
    if not exe: return dict(ok=False, program="inkscape", error="non installato", fallback="PIL interno")
    code, log = _run([exe, f"--export-filename={png}", "-w", str(width), "-h", str(height), str(svg)])
    return dict(ok=code == 0 and Path(png).exists(), program="inkscape", log=log)

def darktable_grade(src, dst, xmp=None, width=720, height=1280):
    exe = find("darktable-cli")
    if not exe: return dict(ok=False, program="darktable", error="non installato", fallback="grade PIL interno")
    cmd = [exe, str(src)] + ([str(xmp)] if xmp else []) + [str(dst),
           "--width", str(width), "--height", str(height), "--hq", "true"]
    code, log = _run(cmd, timeout=300)
    return dict(ok=code == 0 and Path(dst).exists(), program="darktable", log=log)

def tiled_export_image(tmx, png):
    exe = find("tmxrasterizer") or find("tiled")
    if not exe: return dict(ok=False, program="tiled", error="non installato", fallback="layout PIL interno")
    import os
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    try:
        r = subprocess.run([exe, str(tmx), str(png)] if "tmxrasterizer" in exe else [exe, "--export-image", str(png), str(tmx)],
                           capture_output=True, text=True, timeout=180, env=env)
        return dict(ok=r.returncode == 0 and Path(png).exists(), program="tiled",
                    log=(r.stdout + r.stderr)[-800:])
    except Exception as e:
        return dict(ok=False, program="tiled", error=str(e))

def melt_render(inputs, dst, width=720, height=1280, fps=60):
    exe = find("melt")
    if not exe: return dict(ok=False, program="shotcut/melt", error="non installato", fallback="ffmpeg interno")
    cmd = [exe, "-profile", "atsc_1080p_60"]
    for i, src in enumerate(inputs):
        if i: cmd += ["-mix", "15", "-mixer", "luma"]
        cmd += [str(src), "in=0", "out=119"]
    cmd += ["-consumer", f"avformat:{dst}", "vcodec=libx264", "acodec=aac", "crf=18", f"width={width}", f"height={height}"]
    code, log = _run(cmd, timeout=300)
    return dict(ok=code == 0 and Path(dst).exists(), program="shotcut/melt", log=log)

if __name__ == "__main__":
    print(json.dumps(status(), indent=1, ensure_ascii=False))
