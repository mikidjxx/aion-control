"""Proof ProceduralGeometry3: render CPU painter dell'arena procedurale,
personaggi scala canonica, gate pixel+geometria, video 2s con audio."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from procedural_geometry3 import (Mesh, build_scene, displaced_icosphere, prism,
                                 crystal, tube, export_obj, RECIPE)

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 540, 960

def camera(t):
    # unico push-in lento
    d = 29 - 4 * t
    pos = np.array([1.1 * math.sin(t * 0.7), 11.5 - 1.5 * t, d])
    tgt = np.array([0.0, 0.8, -2.0])
    fwd = tgt - pos; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return pos, right, up, fwd

def project(pts, cam):
    pos, right, up, fwd = cam
    rel = pts - pos
    z = rel @ fwd
    focal = H * 1.42
    x = W / 2 + focal * (rel @ right) / np.maximum(z, 0.1)
    y = H / 2 - focal * (rel @ up) / np.maximum(z, 0.1)
    return np.stack([x, y], 1), z

def render(mesh, t, flat=False, overlays=True):
    img = Image.new("RGB", (W, H), (16, 10, 38))
    dr = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(99)
    # cielo: stelle + luna + aurora
    for _ in range(220):
        x, y = rng.uniform(0, W), rng.uniform(0, H * 0.42)
        s = rng.uniform(0.6, 2.0)
        dr.ellipse([x, y, x + s, y + s], fill=(230, 235, 255, int(rng.uniform(90, 255))))
    for k in range(26):  # aurora a strisce
        yy = 60 + k * 4 + 26 * math.sin(k * 0.35 + t * 2)
        dr.line([(0, yy + 40), (W * 0.4, yy), (W, yy + 55)],
                fill=(40, 255, 190, max(0, 46 - k * 2)), width=5)
    dr.ellipse([W - 118, 52, W - 34, 136], fill=(245, 240, 210))
    dr.ellipse([W - 96, 74, W - 78, 92], fill=(215, 208, 182))
    dr.ellipse([W - 66, 100, W - 54, 112], fill=(220, 212, 188))
    cam = camera(t)
    tri = mesh.verts[mesh.faces]                      # (n,3,3)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True); nrm = nrm / np.maximum(ln, 1e-9)
    light = np.array([-0.45, 0.8, 0.55]); light /= np.linalg.norm(light)
    diff = np.clip(nrm @ light, 0, 1)
    if flat:
        shade = np.full(len(tri), 0.55)
        cols = np.tile(np.array([0.30, 0.26, 0.42]), (len(tri), 1))
        emis = np.zeros(len(tri))
    else:
        shade = 0.44 + 0.88 * diff
        cols = mesh.colors
        emis = mesh.emissive * (0.82 + 0.30 * math.sin(t * 6.28 * 2))
    rgb = np.clip(cols * shade[:, None] + cols * emis[:, None] * 0.85, 0, 1)
    pts2, depth = project(mesh.verts, cam)
    face_depth = depth[mesh.faces].mean(1)
    order = np.argsort(-face_depth)
    fog = np.clip((face_depth - 38) / 60, 0, 0.45)
    rgb = rgb * (1 - fog[:, None]) + np.array([0.13, 0.09, 0.28]) * fog[:, None]
    polys = pts2[mesh.faces]
    for idx in order:
        p = polys[idx]
        if p[:, 0].max() < -40 or p[:, 0].min() > W + 40 or p[:, 1].max() < 0 or p[:, 1].min() > H:
            continue
        c = tuple(int(v * 255) for v in rgb[idx])
        dr.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=c)
    if overlays:
        draw_overlays(dr, cam, t)
    return img

def draw_overlays(dr, cam, t):
    rng = np.random.default_rng(99)
    # megalodonte: pinna nel fossato anteriore, si muove
    a = 1.15 + t * 0.55
    fin_base = np.array([15.0 * math.cos(a), -0.35, 15.0 * math.sin(a)])
    fin_pts = np.array([fin_base + [-0.9, 0, 0], fin_base + [0.15, 1.25, 0], fin_base + [1.0, 0, 0]])
    fp, _ = project(fin_pts, cam)
    dr.polygon([tuple(fp[0]), tuple(fp[1]), tuple(fp[2])], fill=(38, 70, 92))
    # braci
    for i in range(130):
        x = (rng.uniform(0, W) + 18 * math.sin(t * 9 + i)) % W
        y = (rng.uniform(0, H) - t * 260 - i * 7) % H
        s = rng.uniform(1, 3.2)
        dr.ellipse([x, y, x + s, y + s], fill=(255, int(rng.uniform(120, 200)), 40, 200))
    draw_characters(dr, cam, t)

def char_anchor(cam, x, height_m):
    base, _ = project(np.array([[x, 0.0, 4.2]]), cam)
    top, _ = project(np.array([[x, height_m, 4.2]]), cam)
    return base[0], base[0][1] - top[0][1]  # (cx, by), altezza px

def draw_characters(dr, cam, t, flat=False):
    bounce = abs(math.sin(t * math.pi * 4)) * 10
    # --- AION sinistra 2.6m ---
    (cx, by), hp = char_anchor(cam, -3.1, 2.6)
    by -= bounce
    u = hp / 2.6  # px per metro
    # smoking
    dr.rectangle([cx - 0.34 * u, by - 1.55 * u, cx + 0.34 * u, by - 0.25 * u], fill=(18, 20, 38))
    dr.polygon([(cx - 0.20 * u, by - 1.55 * u), (cx + 0.20 * u, by - 1.55 * u),
                (cx, by - 0.95 * u)], fill=(240, 238, 230))           # camicia
    dr.polygon([(cx - 0.07 * u, by - 1.52 * u), (cx + 0.07 * u, by - 1.52 * u),
                (cx + 0.045 * u, by - 1.02 * u), (cx - 0.045 * u, by - 1.02 * u)],
               fill=(232, 178, 40))                                    # cravatta oro
    for sx in (-1, 1):  # braccia + gambe
        dr.line([(cx + sx * 0.32 * u, by - 1.45 * u), (cx + sx * 0.52 * u, by - 0.95 * u)],
                fill=(18, 20, 38), width=max(3, int(0.15 * u)))
        dr.line([(cx + sx * 0.16 * u, by - 0.3 * u), (cx + sx * 0.20 * u, by)],
                fill=(14, 16, 32), width=max(3, int(0.17 * u)))
    # criniera dorata a ciocche
    hx, hy = cx, by - 2.02 * u
    for k in range(16):
        ang = k / 16 * 2 * math.pi
        r1, r2 = 0.34 * u, 0.58 * u
        dr.polygon([(hx + r1 * math.cos(ang - 0.16), hy + r1 * math.sin(ang - 0.16)),
                    (hx + r2 * math.cos(ang), hy + r2 * math.sin(ang)),
                    (hx + r1 * math.cos(ang + 0.16), hy + r1 * math.sin(ang + 0.16))],
                   fill=(226, 164, 34) if k % 2 else (196, 132, 22))
    # testa squalo grigio-blu (via ciano)
    dr.ellipse([hx - 0.34 * u, hy - 0.36 * u, hx + 0.34 * u, hy + 0.34 * u], fill=(86, 118, 140))
    dr.ellipse([hx - 0.24 * u, hy + 0.02 * u, hx + 0.24 * u, hy + 0.34 * u], fill=(196, 214, 222))
    dr.polygon([(hx - 0.05 * u, hy - 0.34 * u), (hx + 0.10 * u, hy - 0.62 * u),
                (hx + 0.16 * u, hy - 0.30 * u)], fill=(70, 100, 124))  # pinna
    for sx in (-1, 1):
        dr.ellipse([hx + sx * 0.16 * u - 0.045 * u, hy - 0.14 * u,
                    hx + sx * 0.16 * u + 0.045 * u, hy - 0.04 * u], fill=(10, 12, 20))
    dr.arc([hx - 0.17 * u, hy + 0.02 * u, hx + 0.17 * u, hy + 0.26 * u], 15, 165,
           fill=(30, 40, 52), width=max(2, int(0.03 * u)))
    dr.polygon([(hx + 0.06 * u, hy + 0.155 * u), (hx + 0.13 * u, hy + 0.155 * u),
                (hx + 0.095 * u, hy + 0.24 * u)], fill=(250, 196, 40))  # 1 dente oro
    # --- RIVALE destra 4.2m ---
    (cx, by), hp = char_anchor(cam, 3.1, 4.2)
    u = hp / 4.2
    sway = math.sin(t * math.pi * 4) * 0.05 * u
    dr.rectangle([cx - 0.78 * u, by - 2.9 * u, cx + 0.78 * u, by - 0.5 * u], fill=(34, 30, 40))       # torso pelo carbone
    dr.ellipse([cx - 0.48 * u, by - 2.75 * u, cx + 0.48 * u, by - 1.35 * u], fill=(168, 128, 92))
    for sx in (-1, 1):  # braccia enormi + gambe
        dr.line([(cx + sx * 0.72 * u, by - 2.7 * u), (cx + sx * 1.02 * u, by - 1.1 * u)],
                fill=(30, 26, 36), width=max(4, int(0.34 * u)))
        dr.ellipse([cx + sx * 1.02 * u - 0.20 * u, by - 1.28 * u,
                    cx + sx * 1.02 * u + 0.20 * u, by - 0.88 * u], fill=(52, 44, 52))
        dr.line([(cx + sx * 0.38 * u, by - 0.6 * u), (cx + sx * 0.46 * u, by)],
                fill=(30, 26, 36), width=max(4, int(0.36 * u)))
    hx, hy = cx + sway, by - 3.45 * u
    dr.ellipse([hx - 0.52 * u, hy - 0.55 * u, hx + 0.52 * u, hy + 0.55 * u], fill=(40, 34, 46))
    dr.ellipse([hx - 0.36 * u, hy - 0.18 * u, hx + 0.36 * u, hy + 0.48 * u], fill=(150, 112, 84))
    dr.rectangle([hx - 0.40 * u, hy - 0.34 * u, hx + 0.40 * u, hy - 0.12 * u], fill=(46, 38, 50))       # arcata brow
    # occhio anatomico DESTRO rosso (a schermo sinistra, faccia verso camera)
    dr.ellipse([hx - 0.24 * u, hy - 0.10 * u, hx - 0.08 * u, hy + 0.06 * u], fill=(255, 40, 30))
    dr.ellipse([hx - 0.19 * u, hy - 0.055 * u, hx - 0.13 * u, hy + 0.015 * u], fill=(255, 190, 160))
    # sinistro cicatrice chiusa
    dr.line([(hx + 0.10 * u, hy - 0.06 * u), (hx + 0.24 * u, hy + 0.02 * u)],
            fill=(90, 60, 48), width=max(2, int(0.045 * u)))
    dr.arc([hx - 0.20 * u, hy + 0.16 * u, hx + 0.20 * u, hy + 0.44 * u], 20, 160,
           fill=(60, 40, 34), width=max(2, int(0.04 * u)))

def metrics(img):
    a = np.asarray(img).astype(float) / 255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(2)
    detail = float((np.abs(np.diff(gray, axis=0)).mean() +
                    np.abs(np.diff(gray, axis=1)).mean()) / 2)
    return sat, detail, float(gray.std())

def main():
    scene = build_scene(0)
    scene_lod = build_scene(1)
    again = build_scene(0)
    checks = {
        "deterministico_hash_uguale": scene.hash() == again.hash(),
        "roccia_watertight": displaced_icosphere(2, 4).watertight(),
        "colonna_watertight": prism(6, 0.55, 1).watertight(),
        "cristallo_watertight": crystal().watertight(),
        "tube_watertight": tube([(0, 0, 0), (1, 0.4, 0), (2, 0, 1)], 0.15).watertight(),
        "arena_diametro_m": RECIPE["arena_diameter_m"],
        "scala_rivale_aion": round(4.2 / 2.6, 4),
        "megalodonti": 1,
    }
    export_obj(scene, os.path.join(OUT, "arena-procedurale.obj"))
    obj_bytes = os.path.getsize(os.path.join(OUT, "arena-procedurale.obj"))
    recipe_bytes = len(json.dumps(RECIPE).encode())
    plate = render(scene, 0.5, overlays=False)  # plate cache: geometria 1 render
    frames = []
    for i in range(24):  # 24 nativi 12fps = 2s, push-in via crop zoom dichiarato
        t = i / 23
        z = 1.0 + 0.07 * t
        cw, ch = int(W / z), int(H / z)
        fr = plate.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2)).resize((W, H))
        draw_overlays(ImageDraw.Draw(fr, "RGBA"), camera(t), t)
        frames.append(fr)
    before = render(scene_lod, 0.55, flat=True)
    after = frames[13]
    pd = Image.new("RGB", (W * 2, H + 44), (10, 8, 26))
    pd.paste(before, (0, 44)); pd.paste(after, (W, 44))
    d = ImageDraw.Draw(pd)
    d.text((18, 14), "PRIMA: geometria piatta LOD, niente scatter/emissivi", fill=(255, 220, 150))
    d.text((W + 18, 14), "DOPO: procedural geometry avanzata (seed)", fill=(150, 255, 210))
    pd.save(os.path.join(OUT, "prima-dopo.png"))
    contact = Image.new("RGB", (W * 3 // 2, H), (10, 8, 26))
    for i, idx in enumerate((0, 5, 10, 14, 19, 23)):
        contact.paste(frames[idx].resize((W // 2, H // 2)), ((i % 3) * W // 2, (i // 3) * H // 2))
    contact.save(os.path.join(OUT, "contact.png"))
    # audio synth: rumble + thump, loudnorm -14 LUFS in mux
    sr = 48000; tt = np.arange(sr * 2) / sr
    audio = 0.30 * np.sin(2 * np.pi * (52 + 14 * tt) * tt) * np.exp(-tt * 0.7)
    audio += 0.5 * np.sin(2 * np.pi * 68 * tt) * np.exp(-np.abs(tt - 1.1) * 14)
    audio += 0.18 * np.sin(2 * np.pi * 190 * tt) * np.exp(-np.abs(tt - 0.45) * 9)
    wav = os.path.join(OUT, "_audio.wav")
    import wave
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", "24", "-i", "-", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-shortest",
         os.path.join(OUT, "proof-2s.mp4")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for fr in frames:  # duplicazione dichiarata 12 -> 24fps
        proc.stdin.write(fr.tobytes()); proc.stdin.write(fr.tobytes())
    proc.stdin.close(); proc.wait()
    os.remove(wav)
    sat_b, det_b, con_b = metrics(before)
    sat, det, con = metrics(after)
    diffs = [float(np.abs(np.asarray(frames[i + 1], float) -
                           np.asarray(frames[i], float)).mean()) for i in range(23)]
    gate = {
        "task": "ProceduralGeometry3",
        "geometria": {"tris_hero": scene.tris, "verts_hero": len(scene.verts),
                      "tris_lod1": scene_lod.tris,
                      "lod_riduzione_pct": round(100 * (1 - scene_lod.tris / scene.tris), 1),
                      "hash": scene.hash(), "checks": checks,
                      "obj_bytes": obj_bytes, "ricetta_seed_bytes": recipe_bytes,
                      "compressione_ricetta_x": round(obj_bytes / recipe_bytes)},
        "pixel_dopo": {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
                       "contrasto": round(con, 4)},
        "pixel_prima": {"saturazione": round(sat_b, 4), "dettaglio": round(det_b, 4),
                        "contrasto": round(con_b, 4)},
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "video": {"frame_nativi": 24, "fps_nativi": 12, "output_fps": 24,
                  "duplicazione_dichiarata": True, "durata_s": 2.0,
                  "motion_media": round(float(np.mean(diffs)), 3),
                  "frozen": int(sum(1 for x in diffs if x < 0.05))},
        "gate_geometria": "PASS" if all(v is True for k, v in checks.items()
                                         if k.endswith(("uguale", "watertight"))) else "FAIL",
        "gate_pixel": "PASS" if sat >= 0.30 and det >= 0.025 and con >= 0.14 else "FAIL",
        "monitor_film3d": "FAIL",
        "gap": "geometria procedurale vera e rigenerabile da seed, ma render painter CPU "
               "e personaggi stilizzati 2.5D: niente sculpt/skinning/strand, dettaglio "
               "sotto benchmark pieno. Prossimo: OBJ in Godot/Blender con materiali PBR "
               "e personaggi GLB sculpt, scatter GPU instancing sul PC di Mirko.",
    }
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=1, ensure_ascii=False)
    with open(os.path.join(OUT, "ricetta.json"), "w") as f:
        json.dump(RECIPE, f, indent=1)
    print(json.dumps(gate, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
