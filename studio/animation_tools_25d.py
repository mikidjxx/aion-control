#!/usr/bin/env python3
"""Tool di ANIMAzione per AION: xsheet, tween, ossa/IK, inbetween ottico.

Risposta a Mirko: "Aggiungi anche tool di animazione". Realta' misurata
2026-12-31 (docs/tool-animazione.md):
- Pencil2D 0.7.2 AppImage portable: GIRA headless via Xvfb (export CLI).
- Blender 4.2.9 portable: GIRA (Cycles CPU; Grease Pencil = contratto,
  Workbench/Eevee bloccati da libEGL assente).
- OpenCV headless in pydeps: GIRA (optical flow inbetween + QA).
- ffmpeg 9.1: GIRA (minterpolate finishing opzionale).
- Synfig AppImage: scaricato ma NON eseguibile qui (manca libfuse.so.2,
  immagine non estraibile): contratto .sif generato, esecuzione no.
- OpenToonz/Krita/Natron/Manim/Rive: contratti/bridge, non installati
  (pesanti/GUI, RAM libera ~1.3GB): mai dichiarati pronti.

Questo modulo porta nel motore i CONCETTI di quei tool, usati davvero nel
remake Ep.1: xsheet (beat/key/hold), tween con easing (Synfig/Rive-style),
ossa a due segmenti con IK (Synfig/Blender rig), inbetween con optical
flow OpenCV, export keyframe JSON stile Lottie.
"""
import json
import math
import os
from pathlib import Path

ENGINE = "aion-animation-tools-v1"

# ------------------------------------------------------------------ easing
EASINGS = {
    "linear": lambda k: k,
    "ease_in": lambda k: k * k,
    "ease_out": lambda k: 1 - (1 - k) ** 2,
    "ease_in_out": lambda k: k * k * (3 - 2 * k),
    "anticipation": lambda k: (2.7 * k ** 3 - 1.7 * k ** 2) if k < 0.5
                    else 0.5 + 0.5 * (1 - (1 - (k - 0.5) * 2) ** 2),
    "overshoot": lambda k: 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2,
    "bounce_out": lambda k: 1 - abs(math.cos(k * math.pi * 1.5)) * (1 - k),
}


def tween(a, b, k, easing="ease_in_out"):
    """Interpolazione tween (concetto Synfig/Rive): a->b con curva."""
    if easing not in EASINGS:
        raise ValueError(f"easing sconosciuto: {easing}")
    k = max(0.0, min(1.0, k))
    return a + (b - a) * EASINGS[easing](k)


def squash_from_velocity(vy, amount=0.15, vmax=900.0):
    """Squash&stretch dalla velocita' verticale: sale=stretch, cade=squash.

    Ritorna (sx, sy) a volume ~costante (sx*sy circa 1).
    """
    k = max(-1.0, min(1.0, vy / vmax))  # vy>0: sta cadendo
    sy = 1.0 - amount * k if k > 0 else 1.0 - amount * 0.8 * k
    return (1.0 / max(0.5, sy), sy)


# ------------------------------------------------------------------- xsheet
class XSheet:
    """Foglio di esposizione (concetto OpenToonz/Pencil2D): beat e key.

    Ogni beat: (t_inizio, t_fine, nome, pose, expr, hold) dove hold = su
    quanti frame tenere il disegno (1=on ones, 2=on twos classico).
    """

    def __init__(self, beats, fps=30):
        self.fps = fps
        self.beats = sorted(beats)

    def beat_at(self, t):
        for b in self.beats:
            if b[0] <= t < b[1]:
                return {"t0": b[0], "t1": b[1], "name": b[2], "pose": b[3],
                        "expr": b[4], "hold": b[5] if len(b) > 5 else 1,
                        "k": (t - b[0]) / max(0.001, b[1] - b[0])}
        b = self.beats[-1]
        return {"t0": b[0], "t1": b[1], "name": b[2], "pose": b[3],
                "expr": b[4], "hold": b[5] if len(b) > 5 else 1, "k": 1.0}

    def held_time(self, t, hold=None):
        """Tempo quantizzato sull'hold del beat (disegno tenuto N frame)."""
        beat = self.beat_at(t)
        h = hold or beat["hold"]
        if h <= 1:
            return t
        frame = int(t * self.fps)
        return (frame // h * h) / self.fps

    def to_lottie_style(self, name="aion-orbit"):
        """Export keyframe JSON stile Lottie/Rive (vettoriale, offline)."""
        return {"v": "5.7.0", "nm": name, "fr": self.fps, "ip": 0,
                "op": int(self.beats[-1][1] * self.fps), "w": 720, "h": 1280,
                "aion_xsheet": [
                    {"t0": b[0], "t1": b[1], "beat": b[2], "pose": b[3],
                     "expr": b[4], "hold": b[5] if len(b) > 5 else 1}
                    for b in self.beats],
                "note_it": "Keyframe/beat esportabili: concetto Lottie/Rive, "
                           "nessun runtime esterno richiesto."}


# ---------------------------------------------------------------- ossa / IK
def two_bone_ik(root, target, len1, len2, bend=1):
    """IK a due ossa (concetto Synfig bones / Blender rig): ritorna gomito.

    bend=+1/-1 sceglie il lato di piega. Target irraggiungibile: clampato.
    """
    dx, dy = target[0] - root[0], target[1] - root[1]
    dist = max(1.0, math.hypot(dx, dy))
    dist = min(dist, len1 + len2 - 0.001)
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    a = (len1 ** 2 - len2 ** 2 + dist ** 2) / (2 * dist)
    h = math.sqrt(max(0.0, len1 ** 2 - a ** 2))
    mx, my = root[0] + ux * a, root[1] + uy * a
    elbow = (mx - uy * h * bend, my + ux * h * bend)
    end = (root[0] + ux * dist, root[1] + uy * dist)
    return elbow, end


def bone_chain_points(root, target, len1, len2, bend=1, segments=14):
    """Punti curva rubber-hose lungo le due ossa (per disegnare l'arto)."""
    elbow, end = two_bone_ik(root, target, len1, len2, bend)
    pts = []
    for i in range(segments + 1):
        k = i / segments
        # quadratica root->elbow->end: tubo flessibile senza giuntura dura
        x = (1 - k) ** 2 * root[0] + 2 * (1 - k) * k * elbow[0] + k ** 2 * end[0]
        y = (1 - k) ** 2 * root[1] + 2 * (1 - k) * k * elbow[1] + k ** 2 * end[1]
        pts.append((x, y))
    return pts, end


# ------------------------------------------------------- inbetween ottico
def flow_inbetween(frame_a, frame_b, alpha=0.5, cv2=None):
    """Frame intermedio via optical flow Farneback (OpenCV), warp bidirezionale.

    frame_a/b: array RGB uint8 (numpy) stessa forma. Ritorna array RGB.
    Se cv2 assente solleva RuntimeError: il chiamante dichiara il fallback
    (blend semplice o frame diretto), mai un inbetween finto.
    """
    if cv2 is None:
        import software_studio_25d as sw
        cv2 = sw.ensure_opencv()
    if cv2 is None:
        raise RuntimeError("opencv_assente: inbetween ottico non possibile")
    import numpy as np
    a = np.asarray(frame_a); b = np.asarray(frame_b)
    ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
    flow_ab = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    flow_ba = cv2.calcOpticalFlowFarneback(gb, ga, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    h, w = ga.shape
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32),
                         np.arange(h, dtype=np.float32))
    map_a = np.stack([xs + flow_ab[..., 0] * alpha,
                      ys + flow_ab[..., 1] * alpha], axis=-1)
    map_b = np.stack([xs + flow_ba[..., 0] * (1 - alpha),
                      ys + flow_ba[..., 1] * (1 - alpha)], axis=-1)
    warp_a = cv2.remap(a, map_a, None, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
    warp_b = cv2.remap(b, map_b, None, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(warp_a, 1 - alpha, warp_b, alpha, 0)


# ------------------------------------------------------------ bridge esterni
def pencil2d_path(tools_dir=None):
    """Pencil2D portable estratto (AppRun), se presente su disco."""
    base = Path(tools_dir) if tools_dir else Path.home() / "workspace" / "tools"
    cand = base / "pencil2d" / "squashfs-root" / "AppRun"
    return str(cand) if cand.is_file() and os.access(cand, os.X_OK) else None


def pencil2d_export_cmd(project_pclx, out, width=720, height=1280,
                        start=1, end="last", tools_dir=None):
    """Comando export Pencil2D headless (Xvfb: niente plugin offscreen)."""
    exe = pencil2d_path(tools_dir) or "pencil2d"
    return ["xvfb-run", "-a", exe, str(project_pclx), "-o", str(out),
            "--width", str(int(width)), "--height", str(int(height)),
            "--start", str(int(start)), "--end", str(end)]


def synfig_sif_bounce(path, duration_s=2.0, fps=24):
    """Genera .sif Synfig (XML) con cerchio che rimbalza: contratto bridge.

    Synfig non gira in questo ambiente (libfuse assente): il file e' valido
    per un'installazione vera, l'esecuzione qui NON e' verificata.
    """
    frames = int(duration_s * fps)
    waypoints = []
    for i in range(0, frames + 1, 6):
        k = i / frames
        y = 1.2 - abs(math.sin(k * math.pi * 2)) * 1.6
        waypoints.append(
            f'<waypoint time="{i / fps:.3f}s" before="linear" after="linear">'
            f'<vector><x>{-1.5 + 3 * k:.3f}</x><y>{y:.3f}</y></vector>'
            f'</waypoint>')
    sif = f'''<?xml version="1.0" encoding="UTF-8"?>
<canvas version="1.0" width="720" height="1280" xres="2834.65" yres="2834.65"
 view-box="-2.25 -4.0 2.25 4.0" antialias="2" fps="{fps}" begin-time="0s"
 end-time="{duration_s}s" bgcolor="0.17 0.11 0.33 1">
 <name>AION ORBIT bounce (bridge Synfig)</name>
 <layer type="circle" active="true" exclude_from_rendering="false" version="0.2">
  <param name="z_depth"><real value="0.0"/></param>
  <param name="amount"><real value="1.0"/></param>
  <param name="blend_method"><integer value="0"/></param>
  <param name="origin"><animated type="vector">{''.join(waypoints)}</animated></param>
  <param name="radius"><real value="0.55"/></param>
  <param name="color"><color><r>1.0</r><g>0.36</g><b>0.66</b><a>1.0</a></color></param>
  <param name="falloff"><real value="0.0"/></param>
  <param name="invert"><bool value="false"/></param>
 </layer>
</canvas>
'''
    Path(path).write_text(sif, encoding="utf-8")
    return {"path": str(path), "frames": frames, "verified_here": False,
            "note_it": "Synfig non eseguibile qui (libfuse.so.2 assente): "
                       "contratto .sif, non render verificato."}


def blender_grease_pencil_script(path):
    """Script Blender Grease Pencil (contratto): disegna keyframe 2D.

    Non eseguito qui: il render GP richiede contesto grafico (libEGL
    assente, come Eevee/Workbench). Cycles 3D invece gira (pianeta Ep.1).
    """
    script = '''# AION: Grease Pencil keyframe (da eseguire con Blender + GPU/EGL)
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
gp = bpy.data.grease_pencils.new("AION_GP")
obj = bpy.data.objects.new("AION_GP", gp)
bpy.context.scene.collection.objects.link(obj)
layer = gp.layers.new("personaggio")
for frame, x in ((1, -1.0), (12, 0.0), (24, 1.0)):
    fr = layer.frames.new(frame)
    stroke = fr.strokes.new()
    stroke.points.add(8)
    for i, p in enumerate(stroke.points):
        import math
        p.co = (x + 0.5 * math.cos(i / 8 * 6.283), 0.5 * math.sin(i / 8 * 6.283), 0)
'''
    Path(path).write_text(script, encoding="utf-8")
    return {"path": str(path), "verified_here": False,
            "note_it": "Grease Pencil: contratto, render bloccato da libEGL."}


def animation_tools_status():
    """Stato onesto tool animazione: gira davvero vs contratto."""
    import software_studio_25d as sw
    tools = sw.detect_tools()
    rows = []
    notes = {
        "opentoonz": "contratto tcomposer/xsheet; non installato (pesante GUI)",
        "synfig": "AppImage scaricata ma non eseguibile (libfuse.so.2 assente); .sif generato",
        "pencil2d": "GIRA: 0.7.2 portable via Xvfb, export CLI verificato --help",
        "krita": "contratto export .kra; non installata (~300MB GUI)",
        "blender": "GIRA: 4.2.9 Cycles CPU (pianeta Ep.1); Grease Pencil contratto (libEGL)",
        "natron": "contratto NatronRenderer; non installato",
        "opencv": "GIRA: flow inbetween + QA jerk nel remake Ep.1",
        "ffmpeg": "GIRA: finishing curves/eq/unsharp/vignette/loudnorm, minterpolate opzionale",
        "manim": "contratto; non installato (dipendenze cairo/pango)",
    }
    for tid in ("opentoonz", "synfig", "pencil2d", "krita", "blender",
                "natron", "opencv", "ffmpeg", "manim"):
        t = tools[tid]
        status = t["status"]
        if tid == "pencil2d" and pencil2d_path():
            status = "pronto"
        rows.append({"id": tid, "name": t["name"], "status": status,
                     "source": t.get("source"), "version": t.get("version"),
                     "note_it": notes[tid]})
    rows.append({"id": "rive_lottie", "name": "Rive/Lottie-style (concetto)",
                 "status": "pronto", "source": "motore interno",
                 "version": None,
                 "note_it": "xsheet+tween+easing interni, export keyframe JSON"})
    return {"engine": ENGINE, "tools": rows}


if __name__ == "__main__":
    print(json.dumps(animation_tools_status(), ensure_ascii=False, indent=2))
