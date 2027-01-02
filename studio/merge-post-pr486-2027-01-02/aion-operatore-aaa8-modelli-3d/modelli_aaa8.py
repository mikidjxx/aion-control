"""Operatore AAA8 - modelli 3D AAA in AION (originale, stdlib+numpy+Pillow).
Pipeline: audit GLB reali v004, budget AAA hero/LOD, decimazione vertex-clustering
misurata, render painter prima (decimato piatto) / dopo (mesh piena shade PBR-toon).
Nessun codice/asset esterno copiato; riferimenti solo ruolo/licenza (glTF Khronos,
Blender GPL esterno, Godot MIT)."""
import json, struct, hashlib, math, os
import numpy as np
from PIL import Image, ImageDraw

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-operatore-aaa8-modelli-3d")
MODELS = {"aion": "aion-agente1-c3-aion-v004-static.glb",
          "rivale": "aion-agente1-c3-rivale-v004-static.glb",
          "arena": "aion-agente1-c3-arena-v004.glb",
          "megalodonte": "aion-agente1-c3-megalodonte-v004-static.glb"}

def parse_glb(path):
    d = open(path, "rb").read()
    assert d[:4] == b"glTF"
    ln = struct.unpack("<I", d[12:16])[0]
    gltf = json.loads(d[20:20+ln])
    off = 20 + ln
    bln = struct.unpack("<I", d[off:off+4])[0]
    buf = d[off+8:off+8+bln]
    return gltf, buf

def accessor(gltf, buf, idx):
    a = gltf["accessors"][idx]; bv = gltf["bufferViews"][a["bufferView"]]
    comp = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4), 5121: ("B", 1)}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", comp[1]*ncomp)
    dt = np.dtype(comp[0]).newbyteorder("<")
    if stride == comp[1]*ncomp:
        arr = np.frombuffer(buf, dtype=dt, count=a["count"]*ncomp, offset=start)
    else:
        raw = np.frombuffer(buf, dtype=np.uint8, count=stride*a["count"], offset=start).reshape(a["count"], stride)
        arr = raw[:, :comp[1]*ncomp].copy().view(dt).ravel()
    return arr.reshape(a["count"], ncomp) if ncomp > 1 else arr.ravel()

def load_mesh(gltf, buf):
    verts, faces, voff = [], [], 0
    for m in gltf.get("meshes", []):
        for p in m["primitives"]:
            v = accessor(gltf, buf, p["attributes"]["POSITION"]).astype(np.float64)
            if "indices" in p:
                idx = accessor(gltf, buf, p["indices"]).astype(np.int64).reshape(-1, 3)
            else:
                idx = np.arange(len(v)).reshape(-1, 3)
            verts.append(v); faces.append(idx + voff); voff += len(v)
    return np.vstack(verts), np.vstack(faces)

def audit(name, path):
    gltf, buf = parse_glb(path)
    v, f = load_mesh(gltf, buf)
    skins = gltf.get("skins", [])
    joints = max([len(s.get("joints", [])) for s in skins], default=0)
    return {"nome": name, "file": os.path.basename(path), "byte": os.path.getsize(path),
            "vertici": int(len(v)), "triangoli": int(len(f)),
            "mesh": len(gltf.get("meshes", [])), "materiali": len(gltf.get("materials", [])),
            "nodi": len(gltf.get("nodes", [])), "skin": len(skins), "giunti_max": joints,
            "animazioni": len(gltf.get("animations", [])),
            "bbox_m": [round(float(x), 3) for x in (v.max(0)-v.min(0))],
            "sha256_16": hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]}, v, f

def cluster_lod(v, f, cells):
    mn, mx = v.min(0), v.max(0); ext = np.maximum(mx-mn, 1e-9)
    key = np.floor((v-mn)/ext*cells).astype(np.int64)
    code = (key[:, 0]*1000003 + key[:, 1]*1009 + key[:, 2])
    uniq, inv = np.unique(code, return_inverse=True)
    nv = np.zeros((len(uniq), 3)); cnt = np.zeros(len(uniq))
    np.add.at(nv, inv, v); np.add.at(cnt, inv, 1); nv /= cnt[:, None]
    nf = inv[f]
    ok = (nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])
    nf = np.unique(np.sort(nf[ok], axis=1), axis=0)
    bbox_err = float(np.abs((nv.max(0)-nv.min(0))-(mx-mn)).max())
    return nv, nf, bbox_err

def render(v, f, W=540, H=760, flat=False, seed=0):
    img = np.zeros((H, W, 3), np.float64)
    # sfondo arena viola/lava
    yy = np.linspace(0, 1, H)[:, None]
    img[:] = (np.array([26, 14, 54])*(1-yy) + np.array([74, 22, 66])*yy)[:, :, None].transpose(0, 2, 1) if False else img
    for c, (a, b) in enumerate(zip([26, 14, 54], [80, 24, 60])):
        img[:, :, c] = a*(1-yy) + b*yy
    mn, mx = v.min(0), v.max(0); c = (mn+mx)/2; ext = max(mx[0]-mn[0], mx[1]-mn[1], 1e-9)
    s = 0.86*min(W, H)/ext
    px = (v[:, 0]-c[0])*s + W/2; py = H*0.54 - (v[:, 1]-c[1])*s
    tri = f
    z = v[tri, 2].mean(1)
    order = np.argsort(z)
    im = Image.fromarray(img.astype(np.uint8)); dr = ImageDraw.Draw(im)
    light = np.array([-0.5, 0.8, 0.6]); light /= np.linalg.norm(light)
    for i in order:
        t = tri[i]; pts = [(px[j], py[j]) for j in t]
        if flat:
            col = (105, 108, 118)
        else:
            n = np.cross(v[t[1]]-v[t[0]], v[t[2]]-v[t[0]]); ln = np.linalg.norm(n)
            n = n/ln if ln > 0 else np.array([0, 0, 1.0])
            diff = 0.35 + 0.65*abs(float(n @ light))
            hfrac = (v[t, 1].mean()-mn[1])/max(mx[1]-mn[1], 1e-9)
            base = np.array([32, 150, 160])*(1-hfrac) + np.array([240, 180, 60])*hfrac
            rim = 40*abs(n[0])
            col = tuple(np.clip(base*diff + rim, 0, 255).astype(int))
        dr.polygon(pts, fill=col)
    return np.asarray(im).astype(np.float64)

def metrics(a):
    x = a/255.0; mx, mn = x.max(2), x.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-9), 0)))
    g = x.mean(2); det = float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0))))/2
    con = float(g.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4), "contrasto": round(con, 4)}

def main():
    os.makedirs(OUT, exist_ok=True)
    audits, meshes = {}, {}
    for name, fn in MODELS.items():
        a, v, f = audit(name, os.path.join(BASE, fn)); audits[name] = a; meshes[name] = (v, f)
    v, f = meshes["aion"]
    lods = {}
    for label, cells in [("LOD1", 42), ("LOD2", 24), ("LOD3", 13)]:
        nv, nf, err = cluster_lod(v, f, cells)
        lods[label] = {"celle": cells, "vertici": int(len(nv)), "triangoli": int(len(nf)),
                       "riduzione_tris_pct": round(100*(1-len(nf)/len(f)), 1),
                       "errore_bbox_m": round(err, 4)}
    lv, lf, _ = cluster_lod(v, f, 13)
    prima = render(lv, lf, flat=True)
    dopo = render(v, f, flat=False)
    pd = Image.new("RGB", (1080, 760)); pd.paste(Image.fromarray(prima.astype(np.uint8)), (0, 0))
    pd.paste(Image.fromarray(dopo.astype(np.uint8)), (540, 0)); pd.save(os.path.join(OUT, "prima-dopo.png"))
    # proof 2s: rotazione yaw simulata su X/Z, 24 frame nativi 12fps
    frames = []
    for k in range(24):
        ang = 0.35*math.sin(2*math.pi*k/24)
        ca, sa = math.cos(ang), math.sin(ang)
        rv = v.copy(); rv[:, 0] = v[:, 0]*ca + v[:, 2]*sa; rv[:, 2] = -v[:, 0]*sa + v[:, 2]*ca
        fr = render(rv, f, W=540, H=960)
        frames.append(fr); Image.fromarray(fr.astype(np.uint8)).save(os.path.join(OUT, f"f{k:02d}.png"))
    contact = Image.new("RGB", (540, 480))
    for i, k in enumerate([0, 6, 12, 18]):
        contact.paste(Image.fromarray(frames[k].astype(np.uint8)).resize((270, 480)), (i % 2*270, 0)) if i < 2 else None
    contact.save(os.path.join(OUT, "contact.png"))
    mp, md = metrics(prima), metrics(dopo)
    motion = float(np.mean([np.abs(frames[i+1]-frames[i]).mean() for i in range(23)]))
    frozen = int(sum(1 for i in range(23) if np.abs(frames[i+1]-frames[i]).mean() < 0.01))
    bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
    gate = {"operatore": "AAA8 modelli 3D", "modelli": audits, "lod_aion": lods,
            "pixel_prima": mp, "pixel_dopo": md, "benchmark_mecha_cat": bench,
            "motion": round(motion, 3), "frozen": frozen,
            "gate_modelli": "PASS" if all(a["triangoli"] > 1000 for a in audits.values()) and lods["LOD3"]["riduzione_tris_pct"] > 50 else "FAIL",
            "gate_pixel": "PASS" if md["saturazione"] >= 0.30 and md["dettaglio"] >= 0.025 and md["contrasto"] >= 0.14 else "FAIL",
            "monitor_film3d": "FAIL forme/acting da verificare in scena, audit modelli non basta"}
    json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
    json.dump({"budget_aaa": {"hero_tris_target": "30-60k personaggio", "lod": "LOD1 -50% LOD2 -75% LOD3 -90%",
               "texel": "512px hero, ORM packed", "rig": "giunti da skin GLB"},
               "modelli": audits, "lod_aion": lods},
              open(os.path.join(OUT, "registro-modelli.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
