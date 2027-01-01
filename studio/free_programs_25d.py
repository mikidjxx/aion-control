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
    exe = find("tiled")
    if not exe: return dict(ok=False, program="tiled", error="non installato", fallback="layout PIL interno")
    import os
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    try:
        r = subprocess.run([exe, "--export-image", str(png), str(tmx)],
                           capture_output=True, text=True, timeout=180, env=env)
        return dict(ok=r.returncode == 0 and Path(png).exists(), program="tiled",
                    log=(r.stdout + r.stderr)[-800:])
    except Exception as e:
        return dict(ok=False, program="tiled", error=str(e))

def melt_render(inputs, dst, width=720, height=1280, fps=60):
    exe = find("melt")
    if not exe: return dict(ok=False, program="shotcut/melt", error="non installato", fallback="ffmpeg interno")
    cmd = [exe, "-profile", f"custom_w={width}_h={height}_fps={fps}"]
    for i, src in enumerate(inputs):
        if i: cmd += ["-mix", "15", "-mixer", "luma"]
        cmd += [str(src)]
    cmd += ["-consumer", f"avformat:{dst}", "vcodec=libx264", "acodec=aac", "crf=18"]
    code, log = _run(cmd, timeout=300)
    return dict(ok=code == 0 and Path(dst).exists(), program="shotcut/melt", log=log)

if __name__ == "__main__":
    print(json.dumps(status(), indent=1, ensure_ascii=False))

# --- Batch1 (2027-01-01): adapter reali aggiuntivi + dispatch onesto ---
# LDtk (MIT): formato JSON documentato -> leggiamo/scriviamo livelli senza binario.
# Material Maker (MIT, assente): generiamo mappe PBR procedurali interne dichiarate.
# Krita/OpenToonz/Natron/Kdenlive/Ardour/OBS/Inkscape/Synfig/Meshroom/COLMAP:
# se assenti, manual_guide() dice come usarli a mano sul PC: mai fingere installati.
EXTRA_PATHS = {"blender": "workspace/tools/blender-4.2.9/blender",
               "godot": "workspace/tools/godot/Godot_v4.8-stable_linux.x86_64",
               "pencil2d": "workspace/tools/pencil2d/pencil2d"}
PROGRAMS.setdefault("blender", dict(dept="3D/render", license="GPL-3.0", batch=0,
    headless="blender -b --python script.py", use="cast 3D, Cycles CPU, texture paint"))
PROGRAMS.setdefault("godot", dict(dept="3D/2D engine", license="MIT", batch=0,
    headless="Godot --headless --script", use="ambienti 3D, render scene"))

def find_any(name):
    exe = find(name)
    if exe: return exe
    rel = EXTRA_PATHS.get(name)
    if rel:
        p = Path.home() / rel
        if p.exists(): return str(p)
    return find("darktable-cli") if name == "darktable" else None

def status_full():
    return {n: {**i, "installed": bool(find_any(n)), "path": find_any(n)}
            for n, i in PROGRAMS.items()}

def manual_guide(name):
    info = PROGRAMS.get(name)
    if not info: return dict(ok=False, error=f"programma sconosciuto: {name}")
    exe = find_any(name)
    return dict(ok=True, program=name, installed=bool(exe), path=exe,
                license=info["license"], dept=info["dept"], use=info["use"],
                headless=info.get("headless", "-"),
                mode="headless" if exe else "manuale sul PC (non installato in VM)",
                note="Output tuoi: la licenza copre il software, non i video.")

def ldtk_write_level(path, width=24, height=14, tiles=None, entities=None):
    """Livello LDtk-compatibile (JSON): tile grid + entita tipizzate."""
    tiles = tiles or [1 if y == height - 1 else 0 for y in range(height) for _ in range(width)]
    doc = {"__header__": {"fileType": "LDtk Project JSON", "app": "AION", "appVersion": "batch1"},
           "jsonVersion": "1.5.3", "worldLayout": "Free",
           "levels": [{"identifier": "AION_Level", "pxWid": width * 32, "pxHei": height * 32,
                       "layerInstances": [{"__identifier": "Tiles", "__type": "Tiles",
                                           "__cWid": width, "__cHei": height,
                                           "intGridCsv": tiles},
                                          {"__identifier": "Entities", "__type": "Entities",
                                           "entityInstances": entities or []}]}]}
    Path(path).write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return dict(ok=True, program="ldtk", path=str(path), tiles=len(tiles))

def ldtk_read_level(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    lv = doc["levels"][0]
    layers = {l["__identifier"]: l for l in lv["layerInstances"]}
    return dict(ok=True, program="ldtk", level=lv["identifier"],
                width=layers["Tiles"]["__cWid"], height=layers["Tiles"]["__cHei"],
                solid=sum(1 for t in layers["Tiles"]["intGridCsv"] if t),
                entities=len(layers.get("Entities", {}).get("entityInstances", [])))

def pbr_maps(outdir, size=256, seed=7, base=(180, 90, 60)):
    """Mappe PBR procedurali interne (fallback dichiarato di Material Maker):
    albedo/roughness/normal da rumore deterministico, tileabili per wrap."""
    import random
    from PIL import Image
    rng = random.Random(seed)
    grid = [[rng.random() for _ in range(16)] for _ in range(16)]
    def noise(x, y):
        gx, gy = x / size * 16, y / size * 16
        x0, y0 = int(gx) % 16, int(gy) % 16
        fx, fy = gx - int(gx), gy - int(gy)
        v = lambda a, b: grid[b % 16][a % 16]  # noqa: E731
        return (v(x0, y0) * (1 - fx) * (1 - fy) + v(x0 + 1, y0) * fx * (1 - fy)
                + v(x0, y0 + 1) * (1 - fx) * fy + v(x0 + 1, y0 + 1) * fx * fy)
    alb, rgh, nrm = Image.new("RGB", (size, size)), Image.new("L", (size, size)), Image.new("RGB", (size, size))
    for y in range(size):
        for x in range(size):
            n = noise(x, y)
            alb.putpixel((x, y), tuple(min(255, int(c * (0.65 + 0.7 * n))) for c in base))
            rgh.putpixel((x, y), int(90 + 140 * n))
            dx, dy = noise(x + 2, y) - n, noise(x, y + 2) - n
            nrm.putpixel((x, y), (int(128 + dx * 900) % 256, int(128 + dy * 900) % 256, 235))
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, img in (("albedo", alb), ("roughness", rgh), ("normal", nrm)):
        p = out / f"pbr_{name}.png"; img.save(p); paths[name] = str(p)
    return dict(ok=True, program="material-maker", mode="fallback interno dichiarato",
                maps=paths, size=size)

ADAPTERS = {"darktable": "darktable_grade", "tiled": "tiled_export_image",
            "inkscape": "inkscape_export", "shotcut": "melt_render",
            "kdenlive": "melt_render", "ldtk": "ldtk_write_level",
            "material-maker": "pbr_maps"}
def adapter_for(name):
    """Nome funzione adapter reale, o guida manuale onesta se non automatizzabile."""
    if name in ADAPTERS: return dict(program=name, adapter=ADAPTERS[name],
                                     installed=bool(find_any(name)) or name in ("ldtk", "material-maker"))
    g = manual_guide(name)
    return dict(program=name, adapter=None, installed=g.get("installed", False), guide=g)

def tiled_export_map(tmx, out_json):
    """Tiled reale headless: --export-map TMX -> JSON (questa build non ha
    --export-image; il PNG layout lo rende tiled_layout_png dal JSON vero)."""
    exe = find("tiled")
    if not exe: return dict(ok=False, program="tiled", error="non installato", fallback="layout PIL interno")
    import os
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_RUNTIME_DIR="/tmp/runtime-root")
    try:
        r = subprocess.run([exe, "--export-map", str(tmx), str(out_json)],
                           capture_output=True, text=True, timeout=180, env=env)
        return dict(ok=r.returncode == 0 and Path(out_json).exists(), program="tiled",
                    log=(r.stdout + r.stderr)[-400:])
    except Exception as e:
        return dict(ok=False, program="tiled", error=str(e))

def tiled_layout_png(map_json, tileset_png, png, tile=32):
    """Render layout dal JSON esportato da Tiled (pattern paesaggio riusabile)."""
    from PIL import Image
    doc = json.loads(Path(map_json).read_text())
    layer = next(l for l in doc["layers"] if l.get("type") == "tilelayer")
    w, h, data = layer["width"], layer["height"], layer["data"]
    tiles = Image.open(tileset_png).convert("RGB")
    out = Image.new("RGB", (w * tile, h * tile))
    cols = tiles.width // tile
    for i, gid in enumerate(data):
        if not gid: continue
        t = gid - 1
        crop = tiles.crop(((t % cols) * tile, (t // cols) * tile,
                           (t % cols + 1) * tile, (t // cols + 1) * tile))
        out.paste(crop, ((i % w) * tile, (i // w) * tile))
    out.save(png)
    return dict(ok=True, program="tiled", png=str(png), size=out.size)
