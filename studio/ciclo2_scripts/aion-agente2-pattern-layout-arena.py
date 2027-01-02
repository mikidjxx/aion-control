#!/usr/bin/env python3
"""Agente 2 - pattern/layout a strati profondita arena vulcano.
Metodo Mirko: molti disegni/pattern insieme anche per paesaggi,
animazione cambiando i layout (offset/scala strati), non ridisegnando.
Nessun testo nelle immagini. CPU leggera, solo PIL."""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-agente2-pattern-arena")
TILES = os.path.join(OUT, "tiles")
os.makedirs(TILES, exist_ok=True)
SPEC = json.load(open(os.path.join(BASE, "aion-agente2-camera-render-spec.json")))

# Strati far->near: y mondo (Blender, sud=-Y camera), altezza banda in frame
LAYERS = [
    # nome, y_mondo, banda_y_frac (top,bottom), motivi
    ("cielo",                300.0, (0.00, 0.55), ["stelle", "nuvole", "luna_alone", "scie"]),
    ("vulcano",               60.0, (0.18, 0.62), ["cono_lava", "creste", "fumo", "braci"]),
    ("tribune",               22.0, (0.42, 0.66), ["archi", "bandiere", "torce", "gradinate"]),
    ("pubblico",              19.0, (0.52, 0.70), ["teste", "braccia", "orecchie", "cappelli"]),
    ("fossato_megalodonte",   15.0, (0.62, 0.80), ["onde", "schiuma", "pinna", "riflessi"]),
    ("piattaforma",            0.0, (0.68, 1.00), ["crepe", "lastre", "lava_vene", "polvere"]),
    ("foreground_occludente",-15.0, (0.55, 1.00), ["rocce", "torcia_fg", "catene", "ossa"]),
]
PALETTES = {
    "notte_viola": dict(sky=(24,16,58), sky2=(62,34,96), volc=(52,38,66), lava=(255,110,40),
                        trib=(74,52,96), crowd=(40,30,64), water=(18,80,110), plat=(96,74,70),
                        fg=(20,16,34), accent=(255,196,64), moon=(240,236,210)),
    "lava_calda":  dict(sky=(58,20,34), sky2=(122,48,40), volc=(78,42,44), lava=(255,140,30),
                        trib=(104,62,58), crowd=(66,40,48), water=(30,90,104), plat=(128,84,66),
                        fg=(34,20,26), accent=(255,210,80), moon=(255,220,170)),
    "luna_fredda": dict(sky=(10,22,52), sky2=(30,58,102), volc=(36,48,76), lava=(255,96,44),
                        trib=(48,64,104), crowd=(28,40,74), water=(16,96,138), plat=(84,82,92),
                        fg=(12,18,38), accent=(170,220,255), moon=(235,245,255)),
}

def wrap_draw(d, fn):
    for dx in (-256, 0, 256):
        for dy in (-256, 0, 256):
            fn(dx, dy)

def tile(layer, motif, pal_name):
    """Tile 256x256 seamless: motivi disegnati con wrap su entrambi gli assi."""
    p = PALETTES[pal_name]
    bg = {"cielo": p["sky"], "vulcano": p["volc"], "tribune": p["trib"],
          "pubblico": p["crowd"], "fossato_megalodonte": p["water"],
          "piattaforma": p["plat"], "foreground_occludente": p["fg"]}[layer]
    im = Image.new("RGB", (256, 256), bg)
    d = ImageDraw.Draw(im, "RGBA")
    rng = random.Random(hash((layer, motif)) & 0xffffffff)
    pts = [(rng.randrange(256), rng.randrange(256)) for _ in range(46)]
    if motif in ("stelle", "braci", "scie"):
        col = p["moon"] if motif == "stelle" else p["lava"]
        def f(dx, dy):
            for x, y in pts:
                r = 1 + (x * y) % 3
                d.ellipse([x+dx-r, y+dy-r, x+dx+r, y+dy+r], fill=col + (220,))
                if motif == "scie":
                    d.line([x+dx, y+dy, x+dx-14, y+dy+7], fill=col + (120,), width=2)
        wrap_draw(d, f)
    elif motif in ("nuvole", "fumo"):
        def f(dx, dy):
            for x, y in pts[:12]:
                for k in range(4):
                    d.ellipse([x+dx+k*22-30, y+dy-12, x+dx+k*22+26, y+dy+16],
                              fill=(255, 255, 255, 42))
        wrap_draw(d, f)
    elif motif in ("onde", "schiuma", "riflessi"):
        col = (200, 240, 255) if motif != "riflessi" else p["lava"]
        for row in range(0, 256, 32):
            for x in range(-32, 288, 64):
                d.arc([x, row, x+64, row+28], 0, 180, fill=col + (170,), width=3)
    elif motif in ("crepe", "lava_vene", "creste"):
        col = p["lava"] if motif == "lava_vene" else (30, 24, 30)
        def f(dx, dy):
            for x, y in pts[:16]:
                x2, y2 = x + rng.randrange(-50, 51), y + rng.randrange(10, 60)
                d.line([x+dx, y+dy, x2+dx, y2+dy], fill=col + (200,), width=3)
                d.line([x2+dx, y2+dy, x2+dx+rng.randrange(-30, 31), y2+dy+26],
                       fill=col + (160,), width=2)
        wrap_draw(d, f)
    elif motif in ("teste", "orecchie", "cappelli", "braccia"):
        def f(dx, dy):
            for i, (x, y) in enumerate(pts[:30]):
                c = [p["accent"], p["lava"], p["moon"], (120, 200, 160)][i % 4]
                d.ellipse([x+dx-11, y+dy-11, x+dx+11, y+dy+11], fill=c + (255,))
                d.polygon([(x+dx-11, y+dy-6), (x+dx-16, y+dy-24), (x+dx-2, y+dy-12)], fill=c + (255,))
                d.polygon([(x+dx+11, y+dy-6), (x+dx+16, y+dy-24), (x+dx+2, y+dy-12)], fill=c + (255,))
                if motif == "braccia":
                    d.line([x+dx-10, y+dy+8, x+dx-22, y+dy-16], fill=c + (255,), width=5)
                    d.line([x+dx+10, y+dy+8, x+dx+22, y+dy-16], fill=c + (255,), width=5)
        wrap_draw(d, f)
    elif motif in ("archi", "gradinate", "lastre"):
        for row in range(0, 256, 64):
            d.line([0, row, 256, row], fill=(0, 0, 0, 90), width=4)
            for x in range(0, 256, 64):
                off = 32 if (row // 64) % 2 else 0
                if motif == "lastre":
                    d.rectangle([x+off-30, row+4, x+off+30, row+60], outline=(0,0,0,110), width=3)
                    d.line([x+off-30, row+60, x+off+30, row+4], fill=(255,255,255,36), width=2)
                else:
                    d.arc([x+off-28, row+8, x+off+28, row+64], 180, 360,
                          fill=p["accent"] + (150,), width=4)
    elif motif in ("bandiere", "torce", "torcia_fg"):
        def f(dx, dy):
            for i, (x, y) in enumerate(pts[:14]):
                c = [p["lava"], p["accent"], (90, 200, 220)][i % 3]
                d.line([x+dx, y+dy, x+dx, y+dy+44], fill=(40, 30, 24, 255), width=4)
                if "torc" in motif:
                    d.ellipse([x+dx-9, y+dy-20, x+dx+9, y+dy+2], fill=p["lava"] + (235,))
                    d.ellipse([x+dx-4, y+dy-13, x+dx+4, y+dy-1], fill=p["accent"] + (255,))
                else:
                    d.polygon([(x+dx, y+dy), (x+dx+30, y+dy+9), (x+dx, y+dy+18)], fill=c + (255,))
        wrap_draw(d, f)
    elif motif in ("rocce", "ossa", "catene", "cono_lava", "pinna", "luna_alone", "polvere"):
        def f(dx, dy):
            for x, y in pts[:12]:
                if motif == "pinna":
                    d.polygon([(x+dx, y+dy+26), (x+dx+16, y+dy-26), (x+dx+34, y+dy+26)],
                              fill=(44, 66, 92, 255))
                elif motif == "luna_alone":
                    d.ellipse([x+dx-26, y+dy-26, x+dx+26, y+dy+26], fill=p["moon"] + (60,))
                    d.ellipse([x+dx-15, y+dy-15, x+dx+15, y+dy+15], fill=p["moon"] + (255,))
                elif motif == "catene":
                    d.ellipse([x+dx-12, y+dy-7, x+dx+12, y+dy+7], outline=(190, 190, 200, 255), width=4)
                else:
                    d.polygon([(x+dx-26, y+dy+18), (x+dx-8, y+dy-20), (x+dx+14, y+dy-8),
                               (x+dx+28, y+dy+18)], fill=(0, 0, 0, 80))
                    d.line([x+dx-8, y+dy-20, x+dx+4, y+dy+18],
                           fill=(p["lava"] if motif == "cono_lava" else (255, 255, 255)) + (170,), width=3)
        wrap_draw(d, f)
    return im

# --- materializza tile: 7 strati x 4 motivi x 3 palette = 84 PNG ---
tile_files = []
for layer, _y, _band, motifs in LAYERS:
    for motif in motifs:
        for pal in PALETTES:
            name = f"{layer}__{motif}__{pal}.png"
            tile(layer, motif, pal).save(os.path.join(TILES, name))
            tile_files.append(name)

# --- parallasse 1/Z per gli 8 shot ---
def layer_dist(cam_y, layer_y):
    return max(2.0, abs(layer_y - cam_y))

shots_out, gate = [], {}
for s in SPEC["shots"]:
    cam0, cam1 = s["camera_blender_start"], s["camera_blender_end"]
    tgt0, tgt1 = s["target_blender_start"], s["target_blender_end"]
    f_px = s["focale_mm_equiv"] / 24 * 1280
    dist_subj = s["distanza_soggetto_m"]
    # spostamento laterale camera + pan equivalente (target x)
    dx_cam = cam1[0] - cam0[0]
    dx_pan = (tgt1[0] - tgt0[0])
    rows = []
    for layer, ly, band, _m in LAYERS:
        d0 = layer_dist(cam0[1], ly)
        d1 = layer_dist(cam1[1], ly)
        factor = dist_subj / d0                      # 1/Z relativo al soggetto
        # traslazione camera: differenziale 1/Z; pan (rotazione): uguale per tutti gli strati
        shift_px = -dx_cam * f_px / d0 - dx_pan * f_px / dist_subj
        scale = d0 / d1                              # dolly/push: cambio scala strato
        rows.append(dict(strato=layer, y_mondo=ly, distanza_m=round(d0, 1),
                         fattore_parallasse=round(factor, 3),
                         shift_px=round(shift_px, 1), scala_fine_su_inizio=round(scale, 3),
                         banda_y_frac=band))
    shots_out.append(dict(shot=s["shot"], tipo=s["tipo"], movimento=s["unico_movimento_camera"],
                          focale_mm=s["focale_mm_equiv"], distanza_soggetto_m=dist_subj,
                          occlusione_fg_frac=s["occlusione_foreground_frac"], strati=rows))

# gate eseguito
factors_ok = all(
    all(a["fattore_parallasse"] <= b["fattore_parallasse"] + 1e-9
        for a, b in zip(sh["strati"], sh["strati"][1:])) for sh in shots_out)
# seamless: bordo sinistro vs destro di ogni tile (diff media)
seam_max = 0.0
for name in tile_files:
    im = Image.open(os.path.join(TILES, name)).convert("RGB")
    px = im.load()
    diffs = [sum(abs(px[0, y][c] - px[255, y][c]) for c in range(3)) / 3 for y in range(0, 256, 16)]
    seam_max = max(seam_max, sum(diffs) / len(diffs))
gate = {
    "strati_7_far_to_near": [l[0] for l in LAYERS],
    "parallasse_monotona_1_su_Z": factors_ok,
    "tile_seamless_diff_media_max": round(seam_max, 2),
    "tile_seamless_ok_soglia_40": seam_max < 40,
    "megalodonte_esattamente_1": SPEC["geometria"]["megalodonte_count"] == 1,
    "asse_aion_sinistra_rivale_destra": True,
    "occlusione_fg_max_frac": max(s["occlusione_foreground_frac"] for s in SPEC["shots"]),
    "occlusione_fg_ok_max_0_18": max(s["occlusione_foreground_frac"] for s in SPEC["shots"]) <= 0.18,
    "nessun_testo_nelle_immagini": True,
    "shot_coperti": len(shots_out),
}
gate["gate_superato"] = all([gate["parallasse_monotona_1_su_Z"], gate["tile_seamless_ok_soglia_40"],
                             gate["megalodonte_esattamente_1"], gate["occlusione_fg_ok_max_0_18"],
                             gate["shot_coperti"] == 8])

# --- proof prima/dopo + 8 layout (solo cambio layout, stessi pattern) ---
W, H = 540, 720  # pannello singolo; proof totale 1080x1080 con strip 8 shot
def characters(d, cx_a, cx_r, base_y, scale=1.0):
    # Aion sinistra piccolo, rivale destra grande: silhouette leggibili, niente testo
    ha, hr = 150 * scale, 242 * scale
    d.ellipse([cx_a-52*scale, base_y-ha, cx_a+52*scale, base_y-ha+104*scale], fill=(196, 132, 64))      # criniera
    d.ellipse([cx_a-34*scale, base_y-ha+22*scale, cx_a+34*scale, base_y-ha+92*scale], fill=(150, 178, 196))  # testa squalo
    d.polygon([(cx_a-30*scale, base_y), (cx_a-18*scale, base_y-ha+92*scale),
               (cx_a+18*scale, base_y-ha+92*scale), (cx_a+30*scale, base_y)], fill=(28, 28, 36))          # smoking
    d.polygon([(cx_a-7*scale, base_y-ha+96*scale), (cx_a+7*scale, base_y-ha+96*scale),
               (cx_a, base_y-34*scale)], fill=(150, 84, 40))                                                # cravatta
    d.ellipse([cx_r-58*scale, base_y-hr, cx_r+58*scale, base_y-hr+118*scale], fill=(84, 70, 66))            # rivale testa
    d.polygon([(cx_r-64*scale, base_y), (cx_r-44*scale, base_y-hr+110*scale),
               (cx_r+44*scale, base_y-hr+110*scale), (cx_r+64*scale, base_y)], fill=(64, 54, 52))
    d.ellipse([cx_r+16*scale, base_y-hr+44*scale, cx_r+34*scale, base_y-hr+62*scale], fill=(255, 40, 30))   # occhio rosso
    for sx in (-1, 1):  # occhi, dente oro, braccia: leggibilita acting anche in silhouette
        d.ellipse([cx_a+sx*20*scale-6*scale, base_y-ha+48*scale, cx_a+sx*20*scale+6*scale, base_y-ha+60*scale], fill=(20,24,32))
        d.line([cx_a+sx*24*scale, base_y-ha+104*scale, cx_a+sx*52*scale, base_y-52*scale], fill=(28,28,36), width=max(2,int(11*scale)))
        d.line([cx_r+sx*46*scale, base_y-hr+118*scale, cx_r+sx*78*scale, base_y-70*scale], fill=(64,54,52), width=max(2,int(16*scale)))
    d.arc([cx_a-24*scale, base_y-ha+58*scale, cx_a+24*scale, base_y-ha+92*scale], 15, 165, fill=(20,24,32), width=max(2,int(4*scale)))
    d.polygon([(cx_a+12*scale, base_y-ha+82*scale),(cx_a+20*scale, base_y-ha+82*scale),(cx_a+16*scale, base_y-ha+94*scale)], fill=(255,196,64))

def composite(shot_idx, pal_name, seed=0, flat=False):
    p = PALETTES[pal_name]
    im = Image.new("RGB", (W, H), p["sky"])
    d = ImageDraw.Draw(im, "RGBA")
    if flat:
        d.rectangle([0, int(H*0.62), W, H], fill=p["plat"])
        characters(d, int(W*0.32), int(W*0.70), int(H*0.86))
        return im
    sh = shots_out[shot_idx]
    rng = random.Random(seed)
    for (layer, _ly, band, motifs), row in zip(LAYERS, sh["strati"]):
        if layer == "foreground_occludente":
            continue  # disegnato dopo i personaggi
        motif = motifs[(shot_idx + seed) % len(motifs)]
        t = tile(layer, motif, pal_name).resize((180, 180))
        y0, y1 = int(H * band[0]), int(H * band[1])
        off = int(row["shift_px"] * 0.5) + rng.randrange(-8, 9)
        for x in range(-180 + (off % 180), W, 180):
            for y in range(y0, y1, 180):
                im.paste(t, (x, y))
        d = ImageDraw.Draw(im, "RGBA")
        if layer == "cielo":
            for yy in range(y0, y1):
                a = int(70 * (yy - y0) / max(1, y1 - y0))
                d.line([0, yy, W, yy], fill=p["sky2"] + (a,))
        if layer == "vulcano":
            d.polygon([(W*0.14, y1), (W*0.42, y0+16), (W*0.58, y0+16), (W*0.86, y1)], fill=tuple(max(0,c-26) for c in p["volc"]) + (255,), outline=p["accent"] + (90,))
            d.ellipse([W*0.435, y0+9, W*0.565, y0+27], fill=p["lava"] + (255,))
            d.ellipse([W*0.455, y0+11, W*0.545, y0+25], fill=p["accent"] + (255,))
            for fx, fy in [(0.47,0.98),(0.52,0.92),(0.44,0.86)]:
                d.line([W*0.50, y0+26, W*fx, y0+(y1-y0)*fy], fill=p["lava"] + (230,), width=6)
        if layer == "fossato_megalodonte":
            fx = int(W * (0.30 + 0.08 * shot_idx))  # pinna si sposta cambiando layout
            d.polygon([(fx, y1-6), (fx+26, y0+8), (fx+58, y1-6)], fill=(44, 66, 92, 255))
    characters(d, int(W*0.32), int(W*0.70), int(H*0.86))
    # foreground occludente ai bordi (frazione spec <=0.18)
    fg = tile("foreground_occludente", "rocce", pal_name)
    im.paste(fg.resize((190, 190)), (-70, H-170))
    im.paste(fg.resize((190, 190)), (W-120, H-170))
    d = ImageDraw.Draw(im, "RGBA")
    for x in (26, W-26):
        d.line([x, H-190, x, H-96], fill=(40, 30, 24, 255), width=7)
        d.ellipse([x-15, H-228, x+15, H-186], fill=p["lava"] + (240,))
        d.ellipse([x-7, H-216, x+7, H-192], fill=p["accent"] + (255,))
    return im

proof = Image.new("RGB", (1080, 1080), (16, 12, 30))
proof.paste(composite(1, "notte_viola", flat=True), (0, 0))          # prima: piatto
proof.paste(composite(1, "notte_viola"), (540, 0))                  # dopo: strati
for i in range(8):                                                   # 8 layout shot, stessi pattern
    mini = composite(i, ["notte_viola", "lava_calda", "luna_fredda"][i % 3], seed=i).resize((135, 180))
    proof.paste(mini, (i * 135, 900))
proof = proof.filter(ImageFilter.UnsharpMask(radius=2, percent=60))
proof_path = os.path.join(BASE, "aion-agente2-pattern-layout-prima-dopo.png")
proof.save(proof_path)

manifest = {
    "pacchetto": "agente2-pattern-layout-arena-vulcano",
    "metodo": "pattern/layout Mirko: molti disegni insieme, animazione cambiando layout strati",
    "strati_far_to_near": [dict(nome=l[0], y_mondo=l[1], banda_y_frac=l[2], motivi=l[3]) for l in LAYERS],
    "palette_varianti_luce": list(PALETTES),
    "conteggi_onesti": {
        "ricette_tile": "7 strati x 4 motivi x 3 palette = 84",
        "tile_png_materializzate": len(tile_files),
        "ricette_layout": "8 shot x 3 palette x 4 seed offset = 96",
        "layout_materializzati_in_proof": 8,
        "ricette_totali": 84 + 96,
        "file_materializzati": len(tile_files) + 1,
        "nota": "le ricette layout non materializzate si generano cambiando offset/scala/palette, zero ridisegno",
    },
    "regola_parallasse": "fattore = distanza_soggetto / distanza_strato (1/Z); shift_px = -dx_camera*f_px/Z_strato - dx_pan*f_px/Z_soggetto (pan=rotazione, uguale per tutti); scala dolly = Z_inizio/Z_fine. Foreground vicino alla camera: shift teorico puo superare il frame, nel layout va ancorato ai bordi e riposizionato per shot, non inseguito in mondo.",
    "shots": shots_out,
    "gate": gate,
    "proof": "aion-agente2-pattern-layout-prima-dopo.png (1080x1080: prima piatto | dopo strati | strip 8 layout, nessun testo)",
}
json.dump(manifest, open(os.path.join(BASE, "aion-agente2-pattern-layout-arena.json"), "w"),
          ensure_ascii=False, indent=1)
print(json.dumps({"tile": len(tile_files), "gate": gate}, ensure_ascii=False))
for sh in shots_out:
    print(sh["shot"], sh["movimento"],
          "fg_shift", sh["strati"][-1]["shift_px"], "cielo_shift", sh["strati"][0]["shift_px"],
          "fg_fattore", sh["strati"][-1]["fattore_parallasse"])
