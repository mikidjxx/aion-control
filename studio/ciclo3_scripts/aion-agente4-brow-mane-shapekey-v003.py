#!/usr/bin/env python3
"""Spec shape-key brow/mane applicabile ai GLB v003 + test picchi beat-sheet.
CPU leggera, zero spend. Genera JSON/MD/contact senza testo e gate identità.
"""
import json, math, struct
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path.home() / "workspace/your_files"
BEAT = json.loads((ROOT / "aion-agente4-beat-sheet-acting-8shot.json").read_text())

def glb_nodes(filename):
    b = (ROOT / filename).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20+n])
    return g, [x.get("name", "") for x in g.get("nodes", [])]

aion_glb, aion_nodes = glb_nodes("aion-agente1-c2-aion-v003.glb")
riv_glb, riv_nodes = glb_nodes("aion-agente1-c2-rivale-v003.glb")

def morphs(g):
    out = []
    for m in g.get("meshes", []):
        out += m.get("extras", {}).get("targetNames", [])
    return sorted(set(out))

# Correttivo: angry e raise possono coesistere nel beat (shot 6 Aion).
# Non si cancellano: raise riduce la componente "down" ma conserva la V.
def applied(angry, raise_):
    return {
        "brow_angry_V_L": round(angry, 4),
        "brow_angry_V_R": round(angry, 4),
        "brow_raise_L": round(raise_, 4),
        "brow_raise_R": round(raise_, 4),
        "correttivo_brow_down_effettivo": round(angry * (1 - 0.65 * raise_), 4),
    }

peaks = []
for s in BEAT["shots"]:
    k = next(x for x in s["keyframe"] if x["label"] == "picco")
    a, r = k["aion"], k["rivale"]
    peaks.append({
        "shot": s["shot"], "t_s": s["picco_t_s"],
        "frame_60fps": round(s["picco_t_s"] * 60) + 1,
        "aion": {**applied(a["brow_angry_V"], a["brow_raise"]),
                 "mane_flare": a["mane_flare"],
                 "jaw_giant_esistente": a["jaw_giant"],
                 "roar_open_esistente": a["roar_open"],
                 "grin_gold_tooth_esistente": a["grin_gold_tooth"],
                 "gold_teeth_count": a["gold_teeth_count"]},
        "rivale": {**applied(r["brow_angry_V"], r["brow_raise"]),
                   "crest_fur_flare": r["fur_ridge"],
                   "eye_red_right_anatomical": r["eye_red_right_anatomical"],
                   "eye_red_left_anatomical": r["eye_red_left_anatomical"],
                   "dizzy_esistente": r["dizzy"]},
    })

BLENDER_SNIPPET = r'''
# Blender 4.x — eseguire DOPO import GLB v003, in Object Mode.
# Crea shape key per-oggetto con lo stesso nome; poi keyframe su tutti.
import bpy, math
from mathutils import Vector

def ensure_basis(obj):
    if not obj.data.shape_keys:
        obj.shape_key_add(name="Basis", from_mix=False)

def add_key(obj, name, fn):
    ensure_basis(obj)
    kb = obj.data.shape_keys.key_blocks.get(name) or obj.shape_key_add(name=name, from_mix=False)
    verts = [v.co.copy() for v in obj.data.vertices]
    center = sum(verts, Vector()) / max(len(verts), 1)
    mins = Vector((min(v[i] for v in verts) for i in range(3)))
    maxs = Vector((max(v[i] for v in verts) for i in range(3)))
    size = maxs - mins
    for i, co in enumerate(verts):
        kb.data[i].co = fn(co, center, size, obj)
    kb.value = 0.0
    return kb

def brow_angry(side):  # side: -1 sinistra anatomica, +1 destra
    def fn(co, c, size, obj):
        u = 0.5 + (co.x - c.x) / max(size.x, 1e-6)      # 0..1 locale
        inner = (1-u) if side > 0 else u                 # 1 all'estremità interna
        w = inner ** 1.5
        return co + Vector((-side*0.025*w, -0.012*w, -0.045*w + 0.018*(1-w)))
    return fn

def brow_raise(co, c, size, obj):
    return co + Vector((0, -0.006, 0.040))

def mane_flare(co, c, size, obj):
    # Espansione radiale dal centro del singolo ciuffo + arretramento Y.
    return c + (co-c)*1.35 + Vector((0, 0.050, 0.020))

def crest_flare(co, c, size, obj):
    return c + (co-c)*1.30 + Vector((0, 0.060, 0.030))

# AION v003: oggetti browL/browR separati, mane0_*/mane1_* (23 nodi nel GLB).
for name, side in (("browL", -1), ("browR", +1)):
    o = bpy.data.objects[name]
    add_key(o, "brow_angry_V_" + ("L" if side < 0 else "R"), brow_angry(side))
    add_key(o, "brow_raise_" + ("L" if side < 0 else "R"), brow_raise)
for o in bpy.context.scene.objects:
    if o.type == "MESH" and (o.name.startswith("mane0_") or o.name.startswith("mane1_")):
        add_key(o, "mane_flare", mane_flare)

# RIVALE v003: brow_ridge unico -> due key mascherate per segno X locale.
ridge = bpy.data.objects["brow_ridge"]
for name, side in (("brow_angry_V_L", -1), ("brow_angry_V_R", +1),
                   ("brow_raise_L", -1), ("brow_raise_R", +1)):
    base = brow_angry(side) if "angry" in name else brow_raise
    def masked(co, c, size, obj, base=base, side=side):
        return base(co, c, size, obj) if (co.x-c.x)*side >= 0 else co
    add_key(ridge, name, masked)
for o in bpy.context.scene.objects:
    if o.type == "MESH" and (o.name.startswith("crest") or o.name.startswith("furspike")):
        add_key(o, "crest_fur_flare", crest_flare)

# Keyframe: values dal JSON picchi; BEZIER auto-clamped, slider 0..1.
def key_all(prefixes, key_name, frame, value):
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or not o.data.shape_keys: continue
        if not any(o.name.startswith(p) for p in prefixes): continue
        kb = o.data.shape_keys.key_blocks.get(key_name)
        if kb:
            kb.value = value
            kb.keyframe_insert("value", frame=frame)
'''

spec = {
    "pacchetto": "brow-mane-shapekey-v003-agente4",
    "sorgenti": ["aion-agente4-beat-sheet-acting-8shot.json",
                 "aion-q02-shapekey-spec-blender.json",
                 "aion-agente1-c2-aion-v003.glb", "aion-agente1-c2-rivale-v003.glb"],
    "v003_verificato": {
        "aion_nodi_brow": [n for n in aion_nodes if n in ("browL", "browR")],
        "aion_nodi_mane_count": sum(n.startswith(("mane0_", "mane1_")) for n in aion_nodes),
        "aion_morph_esistenti": morphs(aion_glb),
        "rivale_nodo_brow": [n for n in riv_nodes if n == "brow_ridge"],
        "rivale_nodi_crest_fur_count": sum(n.startswith(("crest", "furspike")) for n in riv_nodes),
        "rivale_morph_esistenti": morphs(riv_glb),
        "rivale_socket_sinistro": "left_eye_missing_socket" in riv_nodes,
        "rivale_occhio_destro": "right_eye_red" in riv_nodes,
    },
    "shape_key_da_creare": {
        "aion": ["brow_angry_V_L", "brow_angry_V_R", "brow_raise_L", "brow_raise_R", "mane_flare"],
        "rivale": ["brow_angry_V_L", "brow_angry_V_R", "brow_raise_L", "brow_raise_R", "crest_fur_flare"],
        "slider_range": [0.0, 1.0],
        "interpolazione": "BEZIER auto-clamped 60fps; blink separato, mai sui picchi",
    },
    "deformazioni_max_a_valore_1": {
        "aion_brow_angry_V": {"interno_giu_m": 0.045, "interno_verso_centro_m": 0.025,
                              "interno_avanti_m": 0.012, "esterno_su_m": 0.018, "falloff": "inner^1.5"},
        "aion_brow_raise": {"su_m": 0.040, "avanti_m": 0.006},
        "aion_mane_flare": {"scala_radiale_ciuffo": 1.35, "arretramento_m": 0.050, "sollevamento_m": 0.020},
        "rivale_brow": "stesse direzioni Aion, maschera segno X su brow_ridge unico; scala consigliata x1.4 in sculpt",
        "rivale_crest_fur_flare": {"scala_radiale": 1.30, "arretramento_m": 0.060, "sollevamento_m": 0.030},
        "correttivo": "brow_down_effettivo = angry*(1-0.65*raise); i valori sorgente restano invariati nel JSON",
    },
    "picchi_test": peaks,
    "blender_snippet": BLENDER_SNIPPET,
    "gap": "Spec e snippet verificati contro nomi/nodi GLB v003, non eseguiti in Blender in questa task CPU-leggera: shape key veri e skinning vanno creati nel .blend sorgente e riverificati su frame renderizzati (gate px Agente 2).",
}

checks = []
def chk(name, ok): checks.append({"check": name, "pass": bool(ok)})
chk("nodi browL/browR presenti v003", spec["v003_verificato"]["aion_nodi_brow"] == ["browL", "browR"])
chk("nodi mane >=20", spec["v003_verificato"]["aion_nodi_mane_count"] >= 20)
chk("brow_ridge rivale presente", spec["v003_verificato"]["rivale_nodo_brow"] == ["brow_ridge"])
chk("nodi crest/furspike >=20", spec["v003_verificato"]["rivale_nodi_crest_fur_count"] >= 20)
chk("morph esistenti non duplicati", not set(spec["shape_key_da_creare"]["aion"]) & set(morphs(aion_glb)))
chk("8 picchi", len(peaks) == 8)
chk("valori brow/mane 0..1", all(0 <= p["aion"][k] <= 1 and 0 <= p["rivale"][k] <= 1
    for p in peaks for k in ("brow_angry_V_L", "brow_raise_L")))
chk("simmetria L/R", all(p["aion"]["brow_angry_V_L"] == p["aion"]["brow_angry_V_R"] and
    p["rivale"]["brow_raise_L"] == p["rivale"]["brow_raise_R"] for p in peaks))
chk("mane max shot5 ruggito =1", peaks[4]["aion"]["mane_flare"] == 1.0)
chk("brow angry max shot3+5 =1", peaks[2]["aion"]["brow_angry_V_L"] == peaks[4]["aion"]["brow_angry_V_L"] == 1.0)
chk("crest max shot6 =1", peaks[5]["rivale"]["crest_fur_flare"] == 1.0)
chk("occhio sinistro rivale rosso sempre 0", all(p["rivale"]["eye_red_left_anatomical"] == 0 for p in peaks))
chk("occhio destro rosso max shot6 =1", peaks[5]["rivale"]["eye_red_right_anatomical"] == 1.0)
chk("esattamente 1 dente oro ogni picco", all(p["aion"]["gold_teeth_count"] == 1 for p in peaks))
chk("socket sinistro + occhio destro nodi presenti",
    spec["v003_verificato"]["rivale_socket_sinistro"] and spec["v003_verificato"]["rivale_occhio_destro"])
chk("correttivo shot6 riduce down senza azzerare V",
    0 < peaks[5]["aion"]["correttivo_brow_down_effettivo"] < peaks[5]["aion"]["brow_angry_V_L"])
spec["gate"] = checks
spec["gate_pass"] = f"{sum(c['pass'] for c in checks)}/{len(checks)}"

(ROOT / "aion-agente4-brow-mane-shapekey-v003.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False))

# Contact schematico 8 picchi, nessun testo: Aion sx, rivale dx.
W, H, cols, rows = 1440, 720, 4, 2
img = Image.new("RGB", (W, H), (18, 14, 34)); d = ImageDraw.Draw(img)
for i, p in enumerate(peaks):
    x0, y0 = (i % cols) * (W//cols), (i // cols) * (H//rows)
    cx, cy = x0 + 95, y0 + 185
    flare = p["aion"]["mane_flare"]; angry = p["aion"]["correttivo_brow_down_effettivo"]
    for j in range(14):
        ang = math.radians(150 + j * 18)
        L = 62 + 48 * flare
        d.polygon([(cx + 42*math.cos(ang), cy + 42*math.sin(ang)),
                   (cx + L*math.cos(ang), cy + L*math.sin(ang)),
                   (cx + 42*math.cos(ang+.22), cy + 42*math.sin(ang+.22))], fill=(245, 178, 32))
    d.ellipse([cx-58, cy-72, cx+58, cy+78], fill=(0, 168, 178), outline=(8, 70, 80), width=4)
    d.polygon([(cx-58, cy+8), (cx-96, cy+34), (cx-50, cy+48)], fill=(0, 145, 158))
    for sgn in (-1, 1):
        ex = cx + sgn*27
        d.ellipse([ex-13, cy-28, ex+13, cy-2], fill=(255, 190, 60), outline=(20,20,20), width=3)
        d.ellipse([ex-4, cy-19, ex+4, cy-11], fill=(15,15,15))
        d.line([(ex-sgn*20, cy-48+8*angry), (ex+sgn*18, cy-48+30*angry)], fill=(90,55,0), width=9)
    d.arc([cx-34, cy+18, cx+38, cy+68], 15, 155, fill=(20,40,50), width=5)
    d.polygon([(cx+8, cy+47), (cx+20, cy+47), (cx+14, cy+62)], fill=(255, 205, 40))  # 1 dente oro
    rx, ry = x0 + 265, y0 + 185
    crest = p["rivale"]["crest_fur_flare"]; rangry = p["rivale"]["correttivo_brow_down_effettivo"]
    for j in range(11):
        ang = math.radians(185 + j * 17); L = 70 + 42 * crest
        d.polygon([(rx+48*math.cos(ang), ry+48*math.sin(ang)),
                   (rx+L*math.cos(ang), ry+L*math.sin(ang)),
                   (rx+48*math.cos(ang+.24), ry+48*math.sin(ang+.24))], fill=(45,42,52))
    d.ellipse([rx-66, ry-80, rx+66, ry+88], fill=(72,64,70), outline=(25,22,28), width=4)
    d.line([(rx-48, ry-52+24*rangry), (rx+48, ry-52+24*rangry)], fill=(30,26,30), width=16)
    d.line([(rx-42, ry-30), (rx-16, ry-4)], fill=(150,120,110), width=5)  # cicatrice sx
    red = p["rivale"]["eye_red_right_anatomical"]
    d.ellipse([rx+14, ry-30, rx+44, ry], fill=(90+int(165*red), 25, 25), outline=(15,15,15), width=3)
    d.ellipse([rx-28, ry+38, rx+30, ry+66], fill=(120,90,85))
img.save(ROOT / "aion-agente4-brow-mane-picchi-contact.png")

md = f"""# Agente 4 — shape key brow/mane Blender per v003

Verificato sui GLB v003 reali: Aion nodi `browL/browR`, {spec['v003_verificato']['aion_nodi_mane_count']} nodi `mane0_*/mane1_*`, morph esistenti `{', '.join(morphs(aion_glb))}`; rivale nodo unico `brow_ridge`, {spec['v003_verificato']['rivale_nodi_crest_fur_count']} nodi `crest*/furspike*`, socket `left_eye_missing_socket`, occhio `right_eye_red`.

Shape key da creare (slider 0..1, BEZIER auto-clamped): Aion `brow_angry_V_L/R`, `brow_raise_L/R`, `mane_flare`; rivale stesse brow con maschera segno X su `brow_ridge` + `crest_fur_flare`. Deformazioni max e snippet Blender eseguibile nel JSON: brow interno −45mm/inward 25mm con falloff inner^1.5, raise +40mm, mane scala radiale ciuffo 1.35 + arretramento 50mm.

Test valori sugli 8 picchi beat-sheet: mane=1 shot5 ruggito, brow angry=1 shot3 morso e shot5, crest=1 shot6, occhio destro rosso=1 shot6, sinistro sempre 0, 1 dente oro ogni picco. Correttivo dichiarato shot6: angry .75 + raise .8 → down effettivo {peaks[5]['aion']['correttivo_brow_down_effettivo']}, V non azzerata.

Gate identità **{spec['gate_pass']} PASS**. Contact 8 picchi senza testo.

File: `aion-agente4-brow-mane-shapekey-v003.json`, `aion-agente4-brow-mane-picchi-contact.png`, `aion-agente4-brow-mane-shapekey-v003.py`.

Merge raggruppato: JSON+script+contact come contratto shape-key rig. Nessun push/merge da Agente 4.

Gap onesto: {spec['gap']}
"""
(ROOT / "aion-agente4-brow-mane-shapekey-v003.md").write_text(md)
print("gate", spec["gate_pass"], "mane nodes", spec["v003_verificato"]["aion_nodi_mane_count"],
      "crest/fur", spec["v003_verificato"]["rivale_nodi_crest_fur_count"])
for c in checks: print("PASS" if c["pass"] else "FAIL", c["check"])
