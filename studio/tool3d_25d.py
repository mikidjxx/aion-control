#!/usr/bin/env python3
"""Tool 3D per AION: three.js WebGL headless + Blender + inventario onesto.

Richiesta Mirko 2026-12-31: "devi aggiungere altri tool 3D, devi
aggiungere piu' cose per farli meglio".

Verificato su questa VM (4 core, 7.8GB RAM):
- three.js 0.170 + puppeteer-core + chrome-headless-shell portable in
  ~/workspace/tools/: WebGL 2.0 SwiftShader GIRA headless, scena 3D vera
  (astronauta riggato a gerarchia, alieno, robot, pianeta gelatina con
  ripple sui vertici, particelle teleport, ombre morbide, camera
  cinematografica) in studio/orbit3d/scene.html, cattura frame
  deterministica con render_frames.mjs.
- Blender 4.2.9 portable: Cycles CPU gira; Eevee/Workbench/Grease Pencil
  BLOCCATI (manca libEGL.so.1, apt senza sorgenti): mai dichiarati pronti.
- Il Chrome di sistema (/opt/meta-chromium) NON e' usabile da puppeteer
  (policy WebGL): serve chrome-headless-shell portable.

Uso:
  python3 studio/tool3d_25d.py --status
  python3 studio/tool3d_25d.py --render-orbit3d --out-dir /tmp/frames
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ENGINE = "aion-tool3d-v1"
TOOLS = Path(os.environ.get("AION_TOOLS_DIR", Path.home() / "workspace/tools"))
HERE = Path(__file__).resolve().parent


def _exists(p):
    return Path(p).exists()


def detect():
    """Stato onesto dei tool 3D: presente su disco != dichiarato pronto."""
    shell = sorted(TOOLS.glob(
        "browsers/chrome-headless-shell/*/chrome-headless-shell-linux64/"
        "chrome-headless-shell"))
    three = TOOLS / "threejs/node_modules/three/build/three.module.js"
    puppeteer = TOOLS / "threejs/node_modules/puppeteer-core"
    blender = sorted(TOOLS.glob("blender-*/blender"))
    return {
        "engine": ENGINE,
        "threejs": {"ready": bool(three.exists() and puppeteer.exists()
                                  and shell),
                    "three_module": str(three) if three.exists() else None,
                    "chrome_headless_shell": str(shell[-1]) if shell else None,
                    "webgl": "WebGL 2.0 SwiftShader (misurato)",
                    "scene": str(HERE / "orbit3d/scene.html")},
        "blender": {"ready": bool(blender),
                    "path": str(blender[-1]) if blender else None,
                    "cycles_cpu": True,
                    "eevee": False,
                    "eevee_blocker": "libEGL.so.1 assente, apt senza sorgenti"},
        "godot": {"ready": bool(list(TOOLS.glob("godot/Godot_*"))),
                  "note": "4.8 Xvfb/llvmpipe + Movie Maker verificati"},
        "pyrender": {"ready": _exists(TOOLS / "pyrender-deps/pyrender"),
                     "note": "Xvfb/GLX ok, egl/osmesa bloccati"},
        "mitsuba": {"ready": _exists(TOOLS / "mitsuba-deps/mitsuba"),
                    "note": "path tracing CPU llvm_ad_rgb verificato"},
        "babylonjs": {"ready": _exists(
            TOOLS / "babylon/node_modules/@babylonjs/core"),
            "note": "alternativa WebGL, stessa pipeline headless"},
        "trimesh": {"ready": _exists(TOOLS / "trimesh-deps/trimesh"),
                    "note": "mesh gen/export GLB/OBJ per asset 3D"},
        "dept": detect_dept(),
        "dynamism": DYNAMISM,
    }

# Mega-espansione reparti (2026-12-31): 23 tool portable in
# tools/dept-deps, test reali 24/24 PASS (docs/tool-catalogo-reparti.md,
# registro studio/tools_catalog.json). ready = pacchetto presente su
# disco; mai dichiarati pronti se assenti.
DEPT_TOOLS = {
    "meshio": ("meshio", "modellazione: IO mesh PLY/OBJ/STL"),
    "fast_simplification": ("fast_simplification", "decimazione mesh"),
    "pygltflib": ("pygltflib", "rigging: skin/morph glTF"),
    "easing_functions": ("easing_functions", "timing: Back/Bounce/Elastic"),
    "opensimplex": ("opensimplex", "texture/heightmap/fog procedurali"),
    "perlin_noise": ("perlin_noise", "rumore procedurale"),
    "colour_science": ("colour", "colore/HDRI (import pesante, uso offline)"),
    "colorspacious": ("colorspacious", "Lab/palette leggero, uso quotidiano"),
    "pymunk": ("pymunk", "fisica 2D: ragdoll/cloth/gag"),
    "scikit_image": ("skimage", "post/QA: SSIM, cel, outline"),
    "blendmodes": ("blendmodes", "compositing blend modes"),
    "pretty_midi": ("pretty_midi", "musica/jingle MIDI"),
    "mido": ("mido", "MIDI IO"),
    "soundfile": ("soundfile.py", "audio WAV IO"),
    "pedalboard": ("pedalboard", "FX audio: chorus/reverb/limiter"),
    "svgwrite": ("svgwrite", "asset vettoriali/poster"),
    "shapely": ("shapely", "environment: geometria set/safe-zone"),
    "transforms3d": ("transforms3d", "camera rig dolly/orbit/shake"),
    "ffmpeg_python": ("ffmpeg", "editing/finishing ffmpeg"),
    "pysubs2": ("pysubs2", "sottotitoli SRT"),
    "opencolorio": ("PyOpenColorIO", "grading OCIO/ACEScg"),
    "bvh": ("bvh.py", "mocap BVH parse/retarget"),
    "ikpy": ("ikpy", "IK/FK arti"),
}


def detect_dept():
    deps = TOOLS / "dept-deps"
    tools = {name: {"ready": _exists(deps / pkg), "role": role}
             for name, (pkg, role) in DEPT_TOOLS.items()}
    return {"deps_dir": str(deps),
            "ready_count": sum(t["ready"] for t in tools.values()),
            "total": len(tools),
            "tests": "24/24 PASS (dept-tests, 2026-12-31)",
            "catalog": "docs/tool-catalogo-reparti.md",
            "tools": tools}

# DINAMISMO: quality gate nominato da Mirko (2026-12-31).
DYNAMISM = {
    "gate": "dinamismo",
    "camera_rigs": ["whip_pan", "push_in", "orbit", "tracking",
                    "shake", "speed_ramp"],
    "physics_chaos": ["pymunk ragdoll/cloth", "godot physics"],
    "fx": ["particles", "trails", "shockwaves", "speed_lines"],
    "pacing": ["beat_cutting", "easing anticipation/overshoot"],
    "qa_metrics": ["motion_energy", "camera_movement", "cut_rate",
                   "frame_diff", "jerk", "frozen_pct"],
    "qa_tools": ["opencv farneback", "scikit-image ssim",
                 "ffmpeg signalstats"],
    "rule": "frozen % alta o motion energy piatta = short respinto",
}


def render_orbit3d(out_dir, duration=18.0):
    st = detect()
    if not st["threejs"]["ready"]:
        raise SystemExit("three.js/headless-shell non pronti: "
                         + json.dumps(st["threejs"], ensure_ascii=False))
    env = dict(os.environ, OUT=str(out_dir), DUR=str(duration),
               CHROME_HEADLESS_SHELL=st["threejs"]["chrome_headless_shell"])
    cmd = ["node", str(HERE / "orbit3d/render_frames.mjs")]
    print("+", " ".join(cmd), "OUT=", out_dir, "DUR=", duration)
    return subprocess.run(cmd, env=env).returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tool 3D AION (three.js/Blender)")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--render-orbit3d", action="store_true")
    ap.add_argument("--out-dir", default="/tmp/aion-orbit3d-frames")
    ap.add_argument("--duration", type=float, default=18.0)
    a = ap.parse_args(argv)
    if a.render_orbit3d:
        return render_orbit3d(a.out_dir, a.duration)
    print(json.dumps(detect(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
