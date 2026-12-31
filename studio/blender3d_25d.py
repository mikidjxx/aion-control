"""3D VERO per AION: scena cartoon stilizzata in Blender headless (Cycles CPU).

Mirko: «Deve essere un 3D cartoon». Qui i personaggi sono mesh 3D low-poly
stilizzate (sfere/capsule modellate, rig a pivot con keyframe), l'arena e'
geometria vera, la camera orbita davvero, luci/ombre/DOF sono del renderer.

Fattibilita' misurata in questo ambiente (2026-12-31):
- Blender 4.2.9 LTS portable: download 355.259.956 byte (mirror ufficiale),
  estratto ~1,3 GB in ~/workspace/tools/, licenza GPL-3.0-or-later (gli
  output renderizzati sono dell'utente). Nessun account, nessuna chiave.
- Eevee headless NON parte qui: manca libEGL.so.1 (contesto OpenGL/EGL
  assente, niente GPU). Workbench idem. Cycles CPU invece gira headless
  senza display e con poca RAM di scena (proof 180x320: picco ~15 MB di
  scena, processo leggero).
- Quindi: Cycles CPU, campioni bassi + denoiser, thread limitati e nice,
  per non destabilizzare una macchina con ~8 GB quasi pieni.

Uso host (Python normale):
    python studio/blender3d_25d.py --probe
    python studio/blender3d_25d.py --out clip.mp4 --duration 12 --fps 12 \
        --width 360 --height 640 --samples 16 --report report.json
    python studio/blender3d_25d.py --sprites DIR   # sprite trasparenti ibridi

Lo stesso file viene eseguito dentro Blender (--python) con un JSON di
configurazione dopo "--": costruisce la scena, anima e renderizza i PNG.
Se Blender manca, il preset ricade sul pseudo-3D di cartoon3d_25d.py.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLENDER_VERSION_PIN = "4.2.9"
BLENDER_DOWNLOAD_BYTES = 355259956
BLENDER_LICENSE = "GPL-3.0-or-later (output dell'utente liberi)"
BLENDER_MIRROR = ("https://mirrors.ocf.berkeley.edu/blender/release/"
                  "Blender4.2/blender-4.2.9-linux-x64.tar.xz")


# --- Lato host: trovare Blender, misurare, comporre -------------------------
def find_blender():
    """Blender portable in workspace, env AION_BLENDER, o PATH. None se manca."""
    env = os.environ.get("AION_BLENDER")
    if env and Path(env).exists():
        return env
    tools = Path.home() / "workspace" / "tools"
    for cand in sorted(tools.glob("blender-*/blender"), reverse=True):
        if cand.exists():
            return str(cand)
    return shutil.which("blender")


def mem_available_mb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except Exception:
        pass
    return None


def blender_status():
    exe = find_blender()
    status = {
        "blender": exe, "presente": bool(exe),
        "versione_pinnata": BLENDER_VERSION_PIN,
        "download_byte": BLENDER_DOWNLOAD_BYTES,
        "download_url": BLENDER_MIRROR, "licenza": BLENDER_LICENSE,
        "eevee": "non disponibile qui: manca libEGL.so.1 (niente contesto "
                 "OpenGL/EGL, niente GPU) — verificato, abortisce",
        "cycles_cpu": "Cycles CPU, percorso usato: headless senza display, thread "
                      "limitati, campioni bassi + denoiser",
        "ram_disponibile_mb": mem_available_mb(),
        "fallback": "pseudo-3D volumetrico (cartoon3d_25d.py) se Blender manca",
    }
    if exe:
        try:
            out = subprocess.run([exe, "--version"], capture_output=True,
                                 text=True, timeout=60)
            status["versione"] = out.stdout.splitlines()[0] if out.stdout else "?"
        except Exception as exc:  # pragma: no cover
            status["versione"] = "errore: %s" % exc
    return status


def _run_blender(cfg, timeout=1800):
    exe = find_blender()
    if not exe:
        raise RuntimeError(
            "Blender non trovato: scarica il portable %s (%d byte, %s) in "
            "~/workspace/tools/ oppure usa il preset 3d-cartoon pseudo-3D"
            % (BLENDER_VERSION_PIN, BLENDER_DOWNLOAD_BYTES, BLENDER_LICENSE))
    cfg_path = Path(cfg["frames_dir"]).parent / "blender3d-config.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    cmd = [exe, "-b", "--factory-startup", "-noaudio",
           "--python", str(Path(__file__).resolve()), "--", str(cfg_path)]
    start = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout,
                          preexec_fn=lambda: os.nice(10))
    elapsed = time.time() - start
    report = None
    for line in proc.stdout.splitlines():
        if line.startswith("AION3D_REPORT "):
            report = json.loads(line[len("AION3D_REPORT "):])
    if proc.returncode != 0 or report is None:
        tail = (proc.stdout + proc.stderr)[-1200:]
        raise RuntimeError("Blender fallito (rc=%s): %s" % (proc.returncode, tail))
    report["host_seconds"] = round(elapsed, 2)
    report["blender_exe"] = exe
    return report


def render_clip(out_path, duration=12.0, fps=12, width=360, height=640,
                samples=16, threads=2, freestyle=False, work_dir=None, denoise=True,
                title="AION ARENA 3D"):
    """Renderizza la clip 3D vera: PNG Cycles -> mp4 con audio procedurale."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work_dir) if work_dir else out_path.with_suffix(".blender-work")
    frames_dir = work / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()
    cfg = {"mode": "clip", "frames_dir": str(frames_dir), "duration": duration,
           "fps": fps, "width": width, "height": height, "samples": samples,
           "threads": threads, "freestyle": freestyle, "transparent": False,
           "denoise": denoise}
    report = _run_blender(cfg)
    sys.path.insert(0, str(HERE))
    import cartoon3d_25d
    wav = work / "audio.wav"
    cartoon3d_25d._sample_audio(wav, duration)
    start = time.time()
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i",
           str(frames_dir / "frame_%04d.png"), "-i", str(wav),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k",
           "-shortest", "-movflags", "+faststart", str(out_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg: " + proc.stderr[-500:])
    report.update({
        "file": str(out_path), "bytes": out_path.stat().st_size,
        "duration": duration, "fps": fps, "width": width, "height": height,
        "samples": samples, "encode_seconds": round(time.time() - start, 2),
        "title": title, "engine": "Blender %s Cycles CPU" % BLENDER_VERSION_PIN,
    })
    return report


def export_sprites(out_dir, width=512, height=512, samples=24, threads=2):
    """Ibrido: sprite 3D trasparenti (turntable eroe) per il motore 2.5D."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    cfg = {"mode": "sprites", "frames_dir": str(frames_dir), "duration": 1,
           "fps": 4, "width": width, "height": height, "samples": samples,
           "threads": threads, "freestyle": False, "transparent": True}
    report = _run_blender(cfg)
    sprites = []
    for i, png in enumerate(sorted(frames_dir.glob("frame_*.png"))):
        dest = out_dir / ("eroe-3d-%02d.png" % i)
        shutil.copyfile(png, dest)
        sprites.append(str(dest))
    report["sprites"] = sprites
    (out_dir / "sprites.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def composite_sprite(sprite_path, background, out_path, scale=0.62,
                     cx=0.5, ground=0.90):
    """Mette uno sprite 3D trasparente dentro un frame 2.5D (ibrido vero)."""
    from PIL import Image
    bg = background.convert("RGBA") if hasattr(background, "convert") \
        else Image.open(background).convert("RGBA")
    spr = Image.open(sprite_path).convert("RGBA")
    target_h = int(bg.height * scale)
    target_w = int(spr.width * target_h / spr.height)
    spr = spr.resize((target_w, target_h), Image.LANCZOS)
    x = int(bg.width * cx - target_w / 2)
    y = int(bg.height * ground - target_h)
    bg.alpha_composite(spr, (x, y))
    bg.convert("RGB").save(out_path)
    return str(out_path)


# --- Lato Blender: scena, rig, animazione, render ---------------------------
def _blender_main(cfg):
    import random
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    fps = int(cfg["fps"])
    duration = float(cfg["duration"])
    n_frames = max(1, int(round(duration * fps))) if cfg["mode"] == "clip" else 4
    scene.frame_start = 1
    scene.frame_end = n_frames
    scene.render.fps = fps
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(cfg["samples"])
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.10
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = bool(cfg.get("denoise", True))
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.render.use_persistent_data = True
    scene.cycles.transparent_max_bounces = 2
    scene.render.threads_mode = "FIXED"
    scene.render.threads = int(cfg.get("threads", 2))
    scene.render.resolution_x = int(cfg["width"])
    scene.render.resolution_y = int(cfg["height"])
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = bool(cfg.get("transparent"))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25
    if cfg.get("freestyle"):
        scene.render.use_freestyle = True

    mats = {}

    def mat(name, color, rough=0.55, emission=0.0, subsurface=0.0):
        if name in mats:
            return mats[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = rough
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1)
            bsdf.inputs["Emission Strength"].default_value = emission
        mats[name] = m
        return m

    def link(obj, parent=None, collection=None):
        if collection is not None:
            for col in list(obj.users_collection):
                col.objects.unlink(obj)
            collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj

    def sphere(name, loc, scale, material, parent=None, collection=None,
               segments=24):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=segments, ring_count=max(8, segments // 2), location=loc)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(material)
        bpy.ops.object.shade_smooth()
        return link(obj, parent, collection)

    def box(name, loc, scale, material, parent=None, collection=None,
            rotation=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rotation)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(material)
        bevel = obj.modifiers.new("bevel", "BEVEL")
        bevel.width = 0.03
        bevel.segments = 2
        bpy.ops.object.shade_smooth()
        return link(obj, parent, collection)

    def cylinder(name, loc, radius, depth, material, parent=None,
                 collection=None, rotation=(0, 0, 0), vertices=24):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=radius, depth=depth,
            location=loc, rotation=rotation)
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(material)
        bpy.ops.object.shade_smooth()
        return link(obj, parent, collection)

    def cone(name, loc, r1, r2, depth, material, parent=None, collection=None,
             rotation=(0, 0, 0)):
        bpy.ops.mesh.primitive_cone_add(
            vertices=24, radius1=r1, radius2=r2, depth=depth,
            location=loc, rotation=rotation)
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(material)
        bpy.ops.object.shade_smooth()
        return link(obj, parent, collection)

    def torus(name, loc, major, minor, material, parent=None, collection=None,
              rotation=(0, 0, 0), scale=(1, 1, 1)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=major, minor_radius=minor, major_segments=48,
            minor_segments=12, location=loc, rotation=rotation)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(material)
        bpy.ops.object.shade_smooth()
        return link(obj, parent, collection)

    def empty(name, loc, parent=None):
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        obj.location = loc
        if parent is not None:
            obj.parent = parent
        return obj

    # Palette (lineare approssimato: valori pensati per Standard view).
    SKIN = mat("pelle", (0.98, 0.62, 0.38), 0.5, subsurface=0.08)
    HAIR = mat("capelli", (0.16, 0.08, 0.04), 0.7)
    TUNIC = mat("tunica", (0.95, 0.36, 0.08), 0.6)
    BELT = mat("cintura", (0.30, 0.14, 0.05), 0.65)
    GOLD = mat("oro", (1.0, 0.72, 0.10), 0.28)
    WOOD = mat("legno", (0.42, 0.22, 0.08), 0.7)
    MON = mat("mostro", (0.30, 0.24, 0.42), 0.62)
    MON_D = mat("mostro-scuro", (0.20, 0.16, 0.30), 0.65)
    BELLY = mat("pancia", (0.85, 0.74, 0.72), 0.6)
    PINK = mat("cresta", (1.0, 0.30, 0.62), 0.5)
    WHITE = mat("bianco", (1, 1, 1), 0.35)
    BLACK = mat("nero", (0.02, 0.02, 0.05), 0.4)
    SAND = mat("sabbia", (0.92, 0.62, 0.30), 0.85, subsurface=0)
    SAND_D = mat("sabbia-scura", (0.72, 0.42, 0.18), 0.85, subsurface=0)
    STONE = mat("pietra", (0.82, 0.68, 0.48), 0.8, subsurface=0)
    STONE_D = mat("pietra-scura", (0.58, 0.44, 0.30), 0.8, subsurface=0)
    RED = mat("stendardo-rosso", (0.78, 0.08, 0.16), 0.65)
    BLUE = mat("stendardo-blu", (0.08, 0.28, 0.85), 0.65)
    GREEN = mat("prato", (0.25, 0.62, 0.30), 0.9, subsurface=0)
    MOUNT = mat("montagne", (0.30, 0.42, 0.72), 0.9, subsurface=0)
    CLOUD = mat("nuvole", (0.98, 0.99, 1.0), 0.9)
    SUN_M = mat("sole", (1.0, 0.80, 0.25), 0.4, emission=1.6)

    arena_col = bpy.data.collections.new("arena")
    scene.collection.children.link(arena_col)

    # --- Arena: pavimento, anelli, gradinate, folla, pilastri, stendardi ---
    cylinder("pavimento", (0, 0, -0.18), 4.3, 0.36, SAND, collection=arena_col,
             vertices=48)
    torus("anello-esterno", (0, 0, 0.02), 3.55, 0.07, SAND_D,
          collection=arena_col, scale=(1, 1, 0.45))
    torus("anello-interno", (0, 0, 0.02), 2.15, 0.06, SAND_D,
          collection=arena_col, scale=(1, 1, 0.45))
    cylinder("emblema", (0, 0, 0.03), 0.60, 0.06, GOLD, collection=arena_col,
             vertices=5)
    cylinder("terreno", (0, 0, -0.42), 26, 0.12, GREEN, collection=arena_col,
             vertices=48)
    torus("muro", (0, 0, 0.34), 5.05, 0.55, STONE, collection=arena_col,
          scale=(1, 1, 0.85))
    crowd_root = empty("folla-root", (0, 0, 0))
    crowd_mats = [mat("folla-%d" % i, c, 0.7) for i, c in enumerate(
        [(0.9, 0.25, 0.25), (0.2, 0.5, 0.95), (0.98, 0.78, 0.2),
         (0.3, 0.85, 0.45), (0.85, 0.45, 0.9), (0.95, 0.92, 0.85)])]
    rng = random.Random(7)
    for tier in range(3):
        radius = 5.55 + tier * 0.62
        z = 1.25 + tier * 0.68
        torus("gradinata-%d" % tier, (0, 0, z - 0.32), radius, 0.34,
              STONE if tier % 2 == 0 else STONE_D, collection=arena_col,
              scale=(1, 1, 0.8))
        count = 38 + tier * 5
        for i in range(count):
            a = i / count * math.tau + tier * 0.07
            # Lascia libera la visuale frontale bassa (settore camera).
            if math.sin(a) < -0.52:
                continue
            x, y = math.cos(a) * radius, math.sin(a) * radius
            sphere("spettatore", (x, y, z + rng.uniform(-0.03, 0.05)),
                   (0.16, 0.16, 0.20), crowd_mats[rng.randrange(6)],
                   parent=crowd_root, collection=arena_col, segments=10)
            sphere("testa-spettatore", (x, y, z + 0.26),
                   (0.11, 0.11, 0.11), SKIN, parent=crowd_root,
                   collection=arena_col, segments=10)
    for i in range(8):
        a = i / 8 * math.tau + math.pi / 8
        if math.sin(a) < -0.30:
            continue  # niente pilastri davanti alla camera in orbita
        x, y = math.cos(a) * 4.95, math.sin(a) * 4.95
        cylinder("pilastro", (x, y, 1.85), 0.27, 3.7, STONE,
                 collection=arena_col)
        box("capitello", (x, y, 3.82), (0.42, 0.42, 0.16), STONE_D,
            collection=arena_col, rotation=(0, 0, -a))
        box("base-pilastro", (x, y, 0.12), (0.42, 0.42, 0.14), STONE_D,
            collection=arena_col, rotation=(0, 0, -a))
        if i % 2 == 0:
            bx, by = math.cos(a) * 4.55, math.sin(a) * 4.55
            box("stendardo", (bx, by, 2.75), (0.34, 0.05, 0.78),
                RED if i % 4 == 0 else BLUE, collection=arena_col,
                rotation=(0, 0, -a + math.pi / 2))
            sphere("stendardo-emblema", (bx * 0.985, by * 0.985, 3.05),
                   (0.13, 0.13, 0.13), GOLD, collection=arena_col)
    # Sfondo: montagne, nuvole, sole.
    for i, (x, y, r, hh) in enumerate([(-14, 17, 6, 6.5), (-5, 21, 8, 8),
                                       (13, 15, 6, 6.5), (-19, 8, 5, 5),
                                       (19, 8, 5, 5.5)]):
        cone("montagna", (x, y, hh / 2 - 0.4), r, 0.2, hh, MOUNT,
             collection=arena_col)
        cone("neve", (x, y, hh - 0.9), r * 0.30, 0.15, hh * 0.28, CLOUD,
             collection=arena_col)
    for i, (x, y, z) in enumerate([(-8, 13, 7.5), (6, 15, 8.5), (12, 10, 6.5),
                                   (-13, 9, 6.0)]):
        for dx, r in ((0, 1.5), (1.4, 1.05), (-1.4, 1.0), (0.6, 1.2)):
            sphere("nuvola", (x + dx, y, z + (r - 1.2) * 0.3),
                   (r, r * 0.62, r * 0.52), CLOUD, collection=arena_col,
                   segments=16)
    sphere("sole", (9.5, 14, 9.5), (1.15, 1.15, 1.15), SUN_M,
           collection=arena_col)

    # --- Personaggi (rig a pivot: root, spalle, testa) ----------------------
    def face(parent, cy, cz, spread, eye_r, look=0.0, brow=True):
        for side in (-1, 1):
            sphere("occhio", (side * spread, cy, cz),
                   (eye_r, eye_r * 0.72, eye_r * 1.18), WHITE, parent=parent)
            sphere("pupilla", (side * spread + look, cy - eye_r * 0.62, cz),
                   (eye_r * 0.48, eye_r * 0.3, eye_r * 0.58), BLACK,
                   parent=parent)
            sphere("riflesso", (side * spread + look - eye_r * 0.18,
                                cy - eye_r * 0.85, cz + eye_r * 0.34),
                   (eye_r * 0.16,) * 3, WHITE, parent=parent)
            if brow:
                box("sopracciglio", (side * spread, cy - eye_r * 0.4,
                                     cz + eye_r * 1.55),
                    (eye_r * 1.15, eye_r * 0.28, eye_r * 0.30), HAIR,
                    parent=parent, rotation=(0, side * 0.28, 0))

    def build_hero():
        root = empty("eroe-root", (-1.30, 0.15, 0))
        for side in (-1, 1):
            sphere("gamba-eroe", (side * 0.22, 0, 0.42), (0.17, 0.17, 0.44),
                   BELT, parent=root)
            sphere("scarpa-eroe", (side * 0.24, -0.10, 0.09),
                   (0.20, 0.30, 0.11), WOOD, parent=root)
        cone("tunica", (0, 0, 1.18), 0.56, 0.40, 0.95, TUNIC, parent=root)
        torus("cintura-eroe", (0, 0, 0.86), 0.50, 0.09, BELT, parent=root,
              scale=(1, 1, 0.8))
        sphere("emblema-eroe", (0, -0.44, 1.32), (0.14, 0.08, 0.14), GOLD,
               parent=root)
        arm_l = empty("spalla-sx-eroe", (-0.46, 0, 1.52), parent=root)
        sphere("braccio-sx-eroe", (-0.10, 0, -0.34), (0.15, 0.15, 0.40),
               SKIN, parent=arm_l)
        sphere("mano-sx-eroe", (-0.14, 0, -0.74), (0.17, 0.17, 0.17), SKIN,
               parent=arm_l)
        arm_r = empty("spalla-dx-eroe", (0.46, 0, 1.52), parent=root)
        sphere("braccio-dx-eroe", (0.10, 0, -0.34), (0.15, 0.15, 0.40),
               SKIN, parent=arm_r)
        sphere("mano-dx-eroe", (0.14, 0, -0.74), (0.17, 0.17, 0.17), SKIN,
               parent=arm_r)
        cylinder("clava-manico", (0.20, 0, -0.95), 0.07, 0.62, WOOD,
                 parent=arm_r, rotation=(0.5, 0, 0))
        sphere("clava-testa", (0.20, -0.16, -1.24), (0.20, 0.20, 0.26), WOOD,
               parent=arm_r)
        head = empty("testa-eroe", (0, 0, 1.95), parent=root)
        sphere("testa-eroe-mesh", (0, 0, 0.18), (0.46, 0.42, 0.44), SKIN,
               parent=head)
        sphere("naso-eroe", (0, -0.42, 0.10), (0.10, 0.10, 0.10), SKIN,
               parent=head)
        sphere("guancia-sx", (-0.30, -0.34, 0.02), (0.13, 0.08, 0.10),
               mat("guance", (0.98, 0.45, 0.40), 0.6), parent=head)
        sphere("guancia-dx", (0.30, -0.34, 0.02), (0.13, 0.08, 0.10),
               mat("guance", (0.98, 0.45, 0.40), 0.6), parent=head)
        for i in range(7):
            a = math.pi * (0.06 + i * 0.147)
            sphere("capelli-eroe",
                   (-math.cos(a) * 0.38, 0.05, 0.18 + math.sin(a) * 0.38),
                   (0.20, 0.20, 0.24), HAIR, parent=head)
        face(head, -0.38, 0.24, 0.17, 0.105, look=0.03)
        sphere("bocca-eroe", (0.02, -0.41, -0.04), (0.13, 0.05, 0.07),
               mat("bocca", (0.45, 0.06, 0.10), 0.5), parent=head)
        return root, arm_l, arm_r, head

    def build_monster():
        root = empty("mostro-root", (1.38, 0.05, 0))
        for side in (-1, 1):
            sphere("gamba-mostro", (side * 0.34, 0, 0.46), (0.24, 0.24, 0.48),
                   MON_D, parent=root)
            sphere("piede-mostro", (side * 0.38, -0.12, 0.10),
                   (0.27, 0.36, 0.13), MON_D, parent=root)
        sphere("corpo-mostro", (0, 0, 1.28), (0.78, 0.66, 0.86), MON,
               parent=root)
        sphere("pancia-mostro", (0, -0.42, 1.12), (0.52, 0.36, 0.62), BELLY,
               parent=root)
        arms = []
        for side in (-1, 1):
            pivot = empty("spalla-mostro", (side * 0.72, 0, 1.72), parent=root)
            sphere("braccio-mostro", (side * 0.16, 0, -0.55),
                   (0.23, 0.23, 0.62), MON, parent=pivot)
            sphere("pugno-mostro", (side * 0.22, 0, -1.18),
                   (0.27, 0.27, 0.27), MON_D, parent=pivot)
            arms.append(pivot)
        head = empty("testa-mostro", (0, 0, 2.28), parent=root)
        sphere("testa-mostro-mesh", (0, 0, 0.16), (0.50, 0.44, 0.46), MON,
               parent=head)
        sphere("muso-mostro", (0, -0.34, -0.02), (0.36, 0.26, 0.28), BELLY,
               parent=head)
        box("brow-mostro", (0, -0.38, 0.34), (0.42, 0.12, 0.11), MON_D,
            parent=head)
        face(head, -0.40, 0.18, 0.18, 0.10, look=-0.03, brow=False)
        sphere("bocca-mostro", (0, -0.52, -0.14), (0.20, 0.10, 0.15),
               mat("bocca", (0.45, 0.06, 0.10), 0.5), parent=head)
        for dx in (-0.16, 0.16):
            cone("zanna", (dx, -0.54, -0.06), 0.055, 0.0, 0.20, WHITE,
                 parent=head)
        for i in range(5):
            sphere("cresta-mostro",
                   (-0.28 + i * 0.14, 0.02,
                    0.58 + math.sin(i / 4 * math.pi) * 0.14),
                   (0.11, 0.11, 0.16), PINK, parent=head)
        return root, arms[0], arms[1], head

    def build_aion():
        # Arbitro AION sul podio: corpo leone, testa squalo, smoking, dente oro.
        cylinder("podio-aion", (0, 3.15, 0.55), 0.85, 1.1, STONE_D,
                 collection=arena_col)
        torus("podio-anello", (0, 3.15, 1.12), 0.85, 0.08, GOLD,
              collection=arena_col, scale=(1, 1, 0.6))
        root = empty("aion-root", (0, 3.15, 1.10))
        LION = mat("leone", (0.92, 0.55, 0.16), 0.6)
        MANE = mat("criniera", (0.78, 0.36, 0.06), 0.7)
        SHARK = mat("squalo", (0.36, 0.62, 0.85), 0.45)
        TUX = mat("smoking", (0.07, 0.07, 0.16), 0.55)
        CREAM = mat("cravatta", (0.98, 0.86, 0.60), 0.6)
        for side in (-1, 1):
            sphere("gamba-aion", (side * 0.17, 0, 0.30), (0.13, 0.13, 0.32),
                   TUX, parent=root)
            sphere("scarpa-aion", (side * 0.18, -0.08, 0.06),
                   (0.15, 0.23, 0.08), BLACK, parent=root)
        sphere("corpo-aion", (0, 0, 0.92), (0.46, 0.38, 0.52), TUX, parent=root)
        sphere("camicia-aion", (0, -0.28, 0.96), (0.27, 0.18, 0.40), WHITE,
               parent=root)
        cone("cravatta-aion", (0, -0.44, 0.98), 0.13, 0.03, 0.52, CREAM,
             parent=root, rotation=(math.pi, 0, 0))
        sphere("coda-aion", (-0.52, 0.30, 0.55), (0.10, 0.34, 0.10), LION,
               parent=root)
        sphere("ciuffo-aion", (-0.56, 0.58, 0.92), (0.16, 0.16, 0.18), MANE,
               parent=root)
        arm_l = empty("spalla-sx-aion", (-0.42, 0, 1.28), parent=root)
        sphere("braccio-sx-aion", (-0.10, 0, -0.28), (0.12, 0.12, 0.34), TUX,
               parent=arm_l)
        sphere("mano-sx-aion", (-0.13, 0, -0.62), (0.14, 0.14, 0.14), LION,
               parent=arm_l)
        arm_r = empty("spalla-dx-aion", (0.42, 0, 1.28), parent=root)
        sphere("braccio-dx-aion", (0.10, 0, -0.28), (0.12, 0.12, 0.34), TUX,
               parent=arm_r)
        sphere("mano-dx-aion", (0.13, 0, -0.62), (0.14, 0.14, 0.14), LION,
               parent=arm_r)
        head = empty("testa-aion", (0, 0, 1.62), parent=root)
        for i in range(12):
            a = i / 12 * math.tau
            sphere("criniera-aion",
                   (math.cos(a) * 0.44, 0.10, 0.22 + math.sin(a) * 0.42),
                   (0.19, 0.19, 0.19), MANE, parent=head)
        sphere("testa-aion-mesh", (0, -0.04, 0.22), (0.40, 0.42, 0.38), SHARK,
               parent=head)
        sphere("muso-aion", (0, -0.36, 0.08), (0.30, 0.20, 0.22), WHITE,
               parent=head)
        cone("pinna-aion", (0, 0.08, 0.72), 0.20, 0.0, 0.42, SHARK,
             parent=head, rotation=(-0.35, 0, 0))
        face(head, -0.40, 0.34, 0.16, 0.095)
        sphere("bocca-aion", (0, -0.50, 0.0), (0.17, 0.06, 0.09),
               mat("bocca", (0.45, 0.06, 0.10), 0.5), parent=head)
        cone("dente-oro", (0.10, -0.52, -0.06), 0.05, 0.0, 0.16, GOLD,
             parent=head, rotation=(math.pi, 0, 0))
        for dx in (-0.14, 0.0, 0.22):
            cone("dente-aion", (dx, -0.52, -0.06), 0.045, 0.0, 0.14, WHITE,
                 parent=head, rotation=(math.pi, 0, 0))
        return root, arm_l, arm_r, head

    hero, hero_arm_l, hero_arm_r, hero_head = build_hero()
    monster, mon_arm_l, mon_arm_r, mon_head = build_monster()
    aion, aion_arm_l, aion_arm_r, aion_head = build_aion()
    hero.rotation_euler = (0, 0, math.radians(-16))
    monster.rotation_euler = (0, 0, math.radians(16))

    # --- Luci e mondo --------------------------------------------------------
    world = bpy.data.worlds.new("mondo")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    bg = nodes["Background"]
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (1.0, 0.72, 0.45, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.20, 0.48, 0.95, 1)
    coord = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coord.outputs["Window"], sep.inputs["Vector"])
    links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55

    def add_light(name, kind, loc, energy, color=(1, 1, 1), rotation=(0, 0, 0),
                  size=4.0):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = color
        if kind == "AREA":
            data.shape = "DISK"
            data.size = size
        if kind == "SUN":
            data.angle = 0.35
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = rotation
        return obj

    add_light("sole-luce", "SUN", (6, -4, 9), 2.7, (1.0, 0.88, 0.72),
              rotation=(math.radians(52), math.radians(18), math.radians(-32)))
    add_light("key", "AREA", (-5, -6, 6), 380, (1.0, 0.92, 0.80),
              rotation=(math.radians(62), 0, math.radians(-38)), size=5)
    add_light("rim", "POINT", (0, 6.5, 4.5), 300, (0.45, 0.75, 1.0))
    add_light("fill", "POINT", (4, -6, 2.5), 90, (0.85, 0.90, 1.0))

    # --- Camera con orbita vera + DOF ---------------------------------------
    cam_data = bpy.data.cameras.new("camera")
    cam_data.lens = 44
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = hero
    cam_data.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = empty("camera-target", (0, 0.4, 1.45))
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    def key(obj, frame, loc=None, rot=None, scale=None):
        if loc is not None:
            obj.location = loc
            obj.keyframe_insert("location", frame=frame)
        if rot is not None:
            obj.rotation_euler = rot
            obj.keyframe_insert("rotation_euler", frame=frame)
        if scale is not None:
            obj.scale = scale
            obj.keyframe_insert("scale", frame=frame)

    sprites_mode = cfg["mode"] == "sprites"
    if sprites_mode:
        # Ibrido: solo eroe, trasparente, turntable 4 angoli.
        arena_col.hide_render = True
        for obj in (monster, aion):
            for child in [obj] + list(obj.children_recursive):
                child.hide_render = True
        crowd_root.hide_render = True
        hero.location = (0, 0, 0)
        cam.location = (0, -6.4, 1.7)
        cam_data.dof.use_dof = False
        for i, ang in enumerate((-38, -14, 14, 38)):
            key(hero, i + 1, rot=(0, 0, math.radians(ang)))
            key(hero_arm_r, i + 1,
                rot=(0, math.radians(-18 - i * 22), 0))
    else:
        step = max(1, fps // 4)
        for frame in range(1, n_frames + 1, step):
            t = (frame - 1) / fps
            # Orbita camera: arco -30..+30 gradi, leggero push-in.
            orbit = math.sin(t * 0.45)
            ang = math.radians(orbit * 30)
            radius = 10.2 - 1.0 * (0.5 + 0.5 * math.sin(t * 0.30 + 1))
            cam_loc = (math.sin(ang) * radius, -math.cos(ang) * radius,
                       4.15 + 0.45 * math.cos(t * 0.45))
            key(cam, frame, loc=cam_loc)
            # Ciclo duello 2.4 s: carica -> pugno -> impatto -> reazione.
            cycle = (t % 2.4) / 2.4
            punch = (max(0.0, math.sin(min(1.0, cycle * 1.6) * math.pi))
                     if cycle < 0.62 else 0.0)
            hit = (max(0.0, math.sin((cycle - 0.30) / 0.32 * math.pi))
                   if 0.30 < cycle < 0.62 else 0.0)
            hero_bounce = abs(math.sin(t * 4.2)) * 0.13
            key(hero, frame,
                loc=(-1.30 + punch * 0.42, 0.15, hero_bounce),
                rot=(0, 0, math.radians(-16 - punch * 14)),
                scale=(1 + punch * 0.04, 1, 1 - punch * 0.03))
            key(hero_arm_r, frame,
                rot=(0, math.radians(-14 - punch * 96), 0))
            key(hero_arm_l, frame,
                rot=(math.sin(t * 4.2) * 0.35, math.radians(18), 0))
            key(hero_head, frame, rot=(0, 0, math.radians(-6 * punch)))
            mon_bounce = abs(math.sin(t * 3.1 + 1.2)) * 0.09
            key(monster, frame,
                loc=(1.38 + hit * 0.34, 0.05, mon_bounce),
                rot=(math.radians(hit * 7), 0,
                     math.radians(16 + hit * 10)),
                scale=(1 + hit * 0.05, 1, 1 - hit * 0.04))
            key(mon_arm_l, frame,
                rot=(math.sin(t * 3.1) * 0.30 - hit * 0.7,
                     math.radians(10 + hit * 30), 0))
            key(mon_arm_r, frame,
                rot=(-math.sin(t * 3.1) * 0.30 - hit * 0.7,
                     math.radians(-10 - hit * 30), 0))
            key(mon_head, frame, rot=(math.radians(-hit * 16), 0, 0))
            key(aion, frame, loc=(0, 3.15, 1.10 + abs(math.sin(t * 3.4)) * 0.10),
                rot=(0, 0, math.sin(t * 1.7) * 0.10))
            key(aion_arm_r, frame,
                rot=(0, math.radians(-128 + math.sin(t * 7) * 26), 0))
            key(aion_arm_l, frame,
                rot=(0, math.radians(24 + math.sin(t * 3.4) * 12), 0))
            key(crowd_root, frame, loc=(0, 0, abs(math.sin(t * 5)) * 0.07))
        # Ultimo frame sempre chiave.
        if (n_frames - 1) % step:
            scene.frame_set(n_frames)

    frames_dir = Path(cfg["frames_dir"])
    frames_dir.mkdir(parents=True, exist_ok=True)
    per_frame = []
    for frame in range(1, n_frames + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(frames_dir / ("frame_%04d.png" % frame))
        start = time.time()
        bpy.ops.render.render(write_still=True)
        per_frame.append(round(time.time() - start, 3))
    objects = len(bpy.data.objects)
    triangles = 0
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.data.objects:
        if obj.type == "MESH" and not obj.hide_render:
            ev = obj.evaluated_get(deps)
            mesh = ev.to_mesh()
            mesh.calc_loop_triangles()
            triangles += len(mesh.loop_triangles)
            ev.to_mesh_clear()
    report = {
        "mode": cfg["mode"], "frames": n_frames, "fps": fps,
        "width": int(cfg["width"]), "height": int(cfg["height"]),
        "samples": int(cfg["samples"]), "threads": int(cfg.get("threads", 2)),
        "engine_render": "CYCLES CPU", "denoiser": "OpenImageDenoise",
        "oggetti": objects, "triangoli": triangles,
        "secondi_per_frame": per_frame,
        "secondi_frame_medio": round(sum(per_frame) / len(per_frame), 3),
        "secondi_frame_max": max(per_frame),
        "render_secondi_totali": round(sum(per_frame), 2),
        "personaggi": ["eroe (rig pivot spalle/testa)",
                       "mostro gorilla (rig pivot spalle/testa)",
                       "AION arbitro leone/squalo/smoking/dente oro"],
        "arena": "pavimento+anelli+gradinate+folla+8 pilastri+stendardi+"
                 "montagne+nuvole+sole, tutto procedurale",
        "camera": "orbita vera -30..+30 gradi + push-in + DOF f/4.5",
    }
    print("AION3D_REPORT " + json.dumps(report))
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:  # dentro Blender: dopo -- c'e' il JSON di configurazione
        cfg = json.loads(Path(argv[argv.index("--") + 1]).read_text())
        _blender_main(cfg)
        return 0
    import argparse
    ap = argparse.ArgumentParser(description="3D cartoon vero AION (Blender)")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--out", default="aion-3d-blender.mp4")
    ap.add_argument("--duration", type=float, default=12)
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--height", type=int, default=640)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--no-denoise", action="store_true")
    ap.add_argument("--freestyle", action="store_true",
                    help="contorni cartoon Freestyle (piu' lento)")
    ap.add_argument("--sprites", metavar="DIR",
                    help="esporta sprite 3D trasparenti per il motore 2.5D")
    ap.add_argument("--report", help="scrivi il report JSON qui")
    args = ap.parse_args(argv)
    if args.probe:
        print(json.dumps(blender_status(), ensure_ascii=False, indent=2))
        return 0
    if args.sprites:
        result = export_sprites(args.sprites, samples=max(16, args.samples),
                                threads=args.threads)
    else:
        result = render_clip(args.out, args.duration, args.fps, args.width,
                             args.height, args.samples, args.threads,
                             args.freestyle, denoise=not args.no_denoise)
    if args.report:
        Path(args.report).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
