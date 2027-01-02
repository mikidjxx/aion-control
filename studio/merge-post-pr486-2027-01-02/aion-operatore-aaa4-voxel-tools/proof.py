"""Proof OperatoreAAA4 Voxel Tools: arena voxel distruttibile, slam del rivale
scava un cratere (brush subtract + detriti), poi ricostruzione oro (brush add).
Render isometrico CPU originale, personaggi stilizzati sopra il mondo voxel."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from voxel_tools import VoxelWorld, build_arena, MATERIALI, _hash3

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 540, 960
FPS, DUR = 12, 3.0
N = int(FPS * DUR)
random.seed(20270102)

def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)

def project(x, y, z, s, cx, cy):
    return (cx + (x - z) * 0.866 * s, cy + (x + z) * 0.5 * s - y * s)

def draw_world(img, world, s, cx, cy, flat=False, t=0.0):
    d = ImageDraw.Draw(img, "RGBA")
    # colonne: voxel piu' alto per (x,z) + strati laterali visibili
    cols = {}
    for (x, y, z), m in world.vox.items():
        if (x, z) not in cols or y > cols[(x, z)][0]:
            cols[(x, z)] = (y, m)
    for (x, z), (top, m) in sorted(cols.items(), key=lambda kv: kv[0][0] + kv[0][1]):
        name, base, emi = MATERIALI[m]
        if m == 3 and not flat:  # lava pulsante
            base = shade(base, 0.9 + 0.25 * math.sin(t * 6 + x))
        if m == 4 and not flat:
            base = shade(base, 0.92 + 0.13 * math.sin(t * 4 + x * 0.7 + z))
        var = 1.0 if flat else 0.86 + 0.28 * _hash3(x, top, z)
        y0 = top
        # facce laterali (destra e sinistra) su 2 strati
        for layer in range(2):
            yy = y0 - layer
            if yy < 0: break
            lm = world.get(x, yy, z) or m
            lb = MATERIALI[lm][1]
            f = (0.55 if layer else 0.72) * var
            p = [project(x+1, yy+1, z, s, cx, cy), project(x+1, yy+1, z+1, s, cx, cy),
                 project(x+1, yy, z+1, s, cx, cy), project(x+1, yy, z, s, cx, cy)]
            d.polygon(p, fill=shade(lb, 1.0 if flat else f))
            p = [project(x, yy+1, z+1, s, cx, cy), project(x+1, yy+1, z+1, s, cx, cy),
                 project(x+1, yy, z+1, s, cx, cy), project(x, yy, z+1, s, cx, cy)]
            d.polygon(p, fill=shade(lb, 1.0 if flat else f * 0.78))
            if not flat:
                for k in range(2):
                    sx, sy = project(x + 0.15 + 0.7*_hash3(x,k,z+9), yy + 0.25 + 0.55*_hash3(z,k,x+9), z + 1, s, cx, cy)
                    d.ellipse([sx-2.2, sy-2.2, sx+2.2, sy+2.2], fill=shade(lb, 1.5 if k % 2 else 0.45))
        # faccia superiore
        p = [project(x, y0+1, z, s, cx, cy), project(x+1, y0+1, z, s, cx, cy),
             project(x+1, y0+1, z+1, s, cx, cy), project(x, y0+1, z+1, s, cx, cy)]
        d.polygon(p, fill=shade(base, 1.0 if flat else var * 1.12),
                  outline=None if flat else (16, 10, 28, 160))
        if not flat:  # micro-dettaglio superficie voxel (speckle deterministico)
            for k in range(7):
                fx = 0.2 + 0.6 * _hash3(x, k, z); fz = 0.2 + 0.6 * _hash3(z, k, x)
                sx, sy = project(x + fx, y0 + 1, z + fz, s, cx, cy)
                d.ellipse([sx-2.4, sy-1.6, sx+2.4, sy+1.6],
                          fill=shade(base, 1.45 if k % 2 else 0.55))

def draw_aion(d, x, y, h, crouch=0.0):
    """Aion sx 2.6m: testa squalo turchese, criniera oro, smoking, 1 dente oro."""
    u = h / 10.0
    yb = y + crouch * u
    d.ellipse([x-2.6*u, yb-0.4*u, x+2.6*u, yb+0.5*u], fill=(0,0,0,90))  # ombra
    d.polygon([(x-1.5*u,yb),(x+1.5*u,yb),(x+1.9*u,yb-5.2*u),(x-1.9*u,yb-5.2*u)], fill=(18,20,38))  # smoking
    d.polygon([(x-0.5*u,yb-5.2*u),(x+0.5*u,yb-5.2*u),(x,yb-2.6*u)], fill=(245,240,225))  # camicia
    d.polygon([(x-0.32*u,yb-5.0*u),(x+0.32*u,yb-5.0*u),(x+0.18*u,yb-3.4*u),(x-0.18*u,yb-3.4*u)], fill=(240,178,44))  # cravatta oro
    d.line([(x-1.7*u,yb-4.8*u),(x-3.0*u,yb-2.6*u)], fill=(18,20,38), width=int(u*1.1))  # braccia
    d.line([(x+1.7*u,yb-4.8*u),(x+3.1*u,yb-3.4*u)], fill=(18,20,38), width=int(u*1.1))
    for i in range(9):  # criniera oro a ciocche
        a = math.pi * (0.05 + 0.9 * i / 8)
        d.polygon([(x+math.cos(a)*1.5*u, yb-7.6*u-math.sin(a)*1.5*u),
                   (x+math.cos(a)*2.9*u, yb-7.6*u-math.sin(a)*2.9*u),
                   (x+math.cos(a+0.35)*1.5*u, yb-7.6*u-math.sin(a+0.35)*1.5*u)],
                  fill=(242,164,32) if i % 2 else (255,196,64))
    d.ellipse([x-1.7*u,yb-9.4*u,x+1.7*u,yb-6.0*u], fill=(64,178,196))  # testa squalo
    d.polygon([(x+0.6*u,yb-8.6*u),(x+2.6*u,yb-7.9*u),(x+0.6*u,yb-7.2*u)], fill=(64,178,196))  # muso
    d.ellipse([x+0.7*u,yb-8.9*u,x+1.25*u,yb-8.3*u], fill=(10,12,24))  # occhio
    d.polygon([(x+1.2*u,yb-7.45*u),(x+1.65*u,yb-7.45*u),(x+1.42*u,yb-6.85*u)], fill=(255,205,60))  # 1 dente oro
    d.polygon([(x+1.75*u,yb-7.45*u),(x+2.1*u,yb-7.45*u),(x+1.92*u,yb-7.0*u)], fill=(250,250,245))

def draw_rival(d, x, y, h, slam=0.0):
    """Rivale dx 4.2m: gorilla gigante originale, solo occhio destro rosso."""
    u = h / 10.0
    yb = y
    d.ellipse([x-3.4*u, yb-0.4*u, x+3.4*u, yb+0.6*u], fill=(0,0,0,100))
    d.ellipse([x-3.0*u,yb-6.4*u,x+3.0*u,yb-0.6*u], fill=(52,44,58))  # corpo
    d.ellipse([x-1.9*u,yb-5.6*u,x+1.9*u,yb-2.2*u], fill=(196,158,116))  # petto tan
    d.line([(x+2.6*u,yb-5.4*u),(x+4.2*u,yb-1.2*u)], fill=(52,44,58), width=int(u*1.7))  # braccio dx
    ax = x - 4.4*u; ay = yb - 6.8*u + slam * 5.6*u  # braccio slam verso centro
    d.line([(x-2.6*u,yb-5.4*u),(ax,ay)], fill=(52,44,58), width=int(u*1.7))
    d.ellipse([ax-1.1*u,ay-1.1*u,ax+1.1*u,ay+1.1*u], fill=(70,58,72))  # pugno
    d.ellipse([x-2.0*u,yb-9.6*u,x+2.0*u,yb-6.2*u], fill=(62,52,68))  # testa
    d.ellipse([x-1.5*u,yb-8.6*u,x+1.5*u,yb-6.6*u], fill=(120,96,88))  # muso
    d.ellipse([x-1.15*u,yb-9.0*u,x-0.55*u,yb-8.4*u], fill=(255,40,40))  # occhio destro anatomico rosso (sx schermo)
    d.line([(x+0.55*u,yb-9.05*u),(x+1.15*u,yb-8.35*u)], fill=(30,24,34), width=max(2,int(u*0.28)))  # cicatrice sx
    d.arc([x-0.9*u,yb-7.6*u,x+0.9*u,yb-6.7*u], 15, 165, fill=(40,28,30), width=max(2,int(u*0.3)))

def metrics(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    gray = a.mean(2)
    det = float((np.abs(np.gradient(gray, axis=0)).mean() +
                 np.abs(np.gradient(gray, axis=1)).mean()) / 2)
    con = float(gray.std())
    return sat, det, con

def frame(world, t, debris, flat=False):
    img = Image.new("RGB", (W, H), (26, 18, 52))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(90):  # stelle
        sx, sy = _hash3(i, 1, 2) * W, _hash3(i, 3, 4) * 330
        d.ellipse([sx, sy, sx+2, sy+2], fill=(220, 220, 255, 160))
    d.ellipse([408, 52, 478, 122], fill=(238, 232, 210))  # luna
    d.ellipse([392, 40, 462, 110], fill=(26, 18, 52))
    s = 14.0 + t * 1.1  # unico push-in
    cx, cy = W/2, 450
    draw_world(img, world, s, cx, cy, flat=flat, t=t)
    d = ImageDraw.Draw(img, "RGBA")
    # pinna megalodonte nel fossato (esattamente 1)
    fx, fy = project(-15 + t * 3, 1, 7, s, cx, cy)
    d.polygon([(fx, fy), (fx+16, fy-30), (fx+30, fy)], fill=(90, 110, 140))
    # detriti voxel volanti
    for (px, py, pz, vx, vy, vz, m, born) in debris:
        age = t - born
        if age < 0 or age > 0.9: continue
        X, Y, Z = px + vx*age, py + vy*age - 9.8*age*age, pz + vz*age
        sx, sy = project(X, Y, Z, s, cx, cy)
        r = 4 + 5 * _hash3(int(px), int(pz), 9)
        c = MATERIALI[m][1]
        d.polygon([(sx, sy-r), (sx+r, sy-r*0.4), (sx, sy+r*0.3), (sx-r, sy-r*0.4)], fill=shade(c, 1.15))
        d.polygon([(sx-r, sy-r*0.4), (sx, sy+r*0.3), (sx, sy+r), (sx-r, sy+r*0.4)], fill=shade(c, 0.6))
        d.polygon([(sx+r, sy-r*0.4), (sx, sy+r*0.3), (sx, sy+r), (sx+r, sy+r*0.4)], fill=shade(c, 0.8))
    if not flat:  # braci lava in scena (dettaglio vero, non grana post)
        for i in range(280):
            ex = _hash3(i, 11, 3) * W
            ey = 700 - ((_hash3(i, 5, 7) * 620 + t * (26 + 30*_hash3(i,2,2))) % 620)
            r = 1 + 2.2 * _hash3(i, 8, 8)
            d.ellipse([ex-r, ey-r, ex+r, ey+r], fill=(255, 150, 50, 190))
    # personaggi: Aion sx, rivale dx, scala 1.615
    bob = math.sin(t * 5) * 4
    crouch = 0.9 if 0.75 < t < 1.15 else 0.0
    slam = 0.0
    if 0.7 <= t < 1.0: slam = (t - 0.7) / 0.3
    elif 1.0 <= t < 1.5: slam = 1 - (t - 1.0) / 0.5 * 0.7
    elif t >= 1.5: slam = 0.3 * max(0, 1 - (t - 1.5))
    ax, ay = project(-7.5, 3, 2.5, s, cx, cy)
    rx, ry = project(8.5, 3, 2.5, s, cx, cy)
    draw_aion(d, ax, ay + bob, 150 * s / 10.5, crouch)
    draw_rival(d, rx, ry, 150 * 1.615 * s / 10.5, slam)
    if 0.95 < t < 1.35 and not flat:  # shockwave impatto
        k = (t - 0.95) / 0.4
        ix, iy = project(2.5, 3, 2.5, s, cx, cy)
        d.ellipse([ix-190*k, iy-60*k, ix+190*k, iy+60*k], outline=(255, 200, 90, int(200*(1-k))), width=5)
    return img

def main():
    world = build_arena()
    base_vox = len(world.vox)
    faces0 = len(world.exposed_faces())
    top_faces, top_quads = world.greedy_top_quads()
    naive_faces = base_vox * 6
    # PRIMA: mondo piatto senza shading/dettaglio
    before = frame(world, 0.0, [], flat=True)
    before.save(os.path.join(OUT, "prima.png"))
    # timeline: 0-0.95 idle, 1.0 slam scava cratere, 1.9-2.7 ricostruzione oro
    crater = (1.0, 3.0, 3.0)
    removed_snapshot = {}
    debris = []
    frames = []
    stats = {}
    dug = rebuilt = 0
    for i in range(N):
        t = i / FPS
        if i == 12:  # t=1.0 impatto: brush subtract
            for (x, y, z), m in list(world.vox.items()):
                if (x-crater[0])**2 + (y-crater[1])**2 + (z-crater[2])**2 <= 5.4**2:
                    removed_snapshot[(x, y, z)] = m
            dug = world.brush_sphere(*crater, 5.4, 0)
            ch, fc = world.remesh_dirty()
            stats["chunk_sporchi_scavo"] = ch
            stats["facce_remesh_scavo"] = fc
            for (x, y, z), m in list(removed_snapshot.items())[::3]:
                debris.append((x, y+1, z, random.uniform(-6, 6),
                               random.uniform(6, 13), random.uniform(-5, 5), m, 1.0))
        if 24 <= i < 32 and removed_snapshot:  # ricostruzione progressiva dal basso
            items = sorted(removed_snapshot.items(), key=lambda kv: kv[0][1])
            per = math.ceil(len(items) / 8)
            for (x, y, z), m in items[(i-24)*per:(i-23)*per]:
                world.set(x, y, z, m); rebuilt += 1
            if i == 31:
                ch, fc = world.remesh_dirty()
                stats["chunk_sporchi_ricostruzione"] = ch
        img = frame(world, t, debris)
        img.save(os.path.join(OUT, "frames", f"f{i:03d}.png"))
        frames.append(img)
    after = frames[15]  # picco cratere+detriti
    after.save(os.path.join(OUT, "dopo.png"))
    # prima/dopo affiancati
    pair = Image.new("RGB", (W*2, H), (10, 8, 20))
    pair.paste(before, (0, 0)); pair.paste(after, (W, 0))
    pair.resize((810, 720)).save(os.path.join(OUT, "prima-dopo.png"))
    # contact sheet 6 frame
    contact = Image.new("RGB", (W*3//2, H), (10, 8, 20))
    for j, idx in enumerate([0, 9, 12, 15, 21, 30]):
        contact.paste(frames[idx].resize((W//2, H//2)), ((j % 3) * W//2, (j // 3) * H//2))
    contact.save(os.path.join(OUT, "contact.png"))
    # metriche
    sb, db, cb = metrics(before)
    sa, da, ca = metrics(after)
    arr = [np.asarray(f.convert("L")).astype(np.float32) for f in frames]
    diffs = [float(np.abs(arr[i+1]-arr[i]).mean()) for i in range(len(arr)-1)]
    frozen = sum(1 for x in diffs if x < 0.05)
    total_chunks = len({VoxelWorld.chunk_of(*k) for k in world.vox})
    gate = {
        "voxel_arena": base_vox, "facce_naive": naive_faces,
        "facce_esposte_culling": faces0,
        "culling_risparmio_pct": round(100*(1-faces0/naive_faces), 1),
        "top_faces": top_faces, "top_quad_greedy": top_quads,
        "greedy_riduzione_pct": round(100*(1-top_quads/top_faces), 1),
        "voxel_scavati_slam": dug, "voxel_ricostruiti": rebuilt,
        "chunk_totali": total_chunks, **stats,
        "remesh_solo_sporchi_pct": round(100*stats.get("chunk_sporchi_scavo",0)/total_chunks, 1),
        "detriti_volanti": len(debris),
        "pixel_prima": {"sat": round(sb,4), "dettaglio": round(db,4), "contrasto": round(cb,4)},
        "pixel_dopo": {"sat": round(sa,4), "dettaglio": round(da,4), "contrasto": round(ca,4)},
        "benchmark_mecha_cat": {"sat": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "soglie_monitor": {"sat": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
        "gate_pixel_pass": bool(sa >= 0.30 and da >= 0.025 and ca >= 0.14),
        "motion_medio": round(float(np.mean(diffs)), 3), "frozen": frozen,
        "frame_nativi": N, "fps_nativi": FPS, "risoluzione": f"{W}x{H}",
        "scala_rivale_aion": 1.615, "megalodonti": 1, "testo_in_scena": False,
        "ricetta": world.recipe(20270102),
    }
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
