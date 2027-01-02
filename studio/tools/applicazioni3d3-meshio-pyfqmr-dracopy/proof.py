"""Proof Applicazioni3D3: mesh roccia-lava arena originale -> meshio -> pyfqmr LOD -> Draco."""
import json, math, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/aion-applicazioni3d3/vendor"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from applicazioni3d3 import converti_mesh, lod_quadrico, draco_roundtrip, volume_mesh

OUT = os.path.dirname(os.path.abspath(__file__))

def icosfera(sub=4):
    t = (1 + math.sqrt(5)) / 2
    verts = [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    faces = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    verts = [np.array(v, float)/np.linalg.norm(v) for v in verts]
    for _ in range(sub):
        cache, nf = {}, []
        def mid(a, b):
            k = tuple(sorted((a, b)))
            if k not in cache:
                m = (verts[a] + verts[b]); m /= np.linalg.norm(m)
                verts.append(m); cache[k] = len(verts) - 1
            return cache[k]
        for a, b, c in faces:
            ab, bc, ca = mid(a,b), mid(b,c), mid(c,a)
            nf += [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]
        faces = nf
    return np.array(verts), np.array(faces)

# Roccia lava arena: sfera scolpita da rumore deterministico multi-frequenza
v, f = icosfera(4)
rng = np.random.default_rng(20270102)
dirs = rng.normal(size=(24, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
amp = rng.uniform(0.04, 0.16, 24)
disp = 1.0 + (np.sin(v @ dirs.T * 3.0) * amp).sum(axis=1)
v = v * disp[:, None] * np.array([1.25, 1.55, 1.25])  # roccia alta tipo vulcano
vol0 = volume_mesh(v, f)

# 1) meshio: roundtrip OBJ / PLY / STL
rt = {}
for ext in ("obj", "ply", "stl"):
    p = os.path.join(OUT, f"roccia-arena.{ext}")
    pv, pf = converti_mesh(v, f, p)
    rt[ext] = {"vertici": int(len(pv)), "triangoli": int(len(pf)),
               "byte": os.path.getsize(p),
               "errore_max_vertici": float(np.abs(np.sort(pv,axis=0)-np.sort(v,axis=0)).max()) if len(pv)==len(v) else None}

# 2) pyfqmr: LOD 25% e 8%
lods = {}
for nome, frac in (("lod25", 0.25), ("lod8", 0.08)):
    lv, lf = lod_quadrico(v, f, int(len(f)*frac))
    lods[nome] = (lv, lf)
    rt[nome] = {"vertici": int(len(lv)), "triangoli": int(len(lf)),
                "volume": volume_mesh(lv, lf),
                "errore_volume_pct": abs(volume_mesh(lv, lf)-vol0)/vol0*100}

# 3) DracoPy: compressione mesh piena e LOD25
raw = v.astype(np.float32).nbytes + f.astype(np.uint32).nbytes
blob, dv, df = draco_roundtrip(v, f, 14)
lv, lf = lods["lod25"]
blob_lod, _, _ = draco_roundtrip(lv, lf, 14)
with open(os.path.join(OUT, "roccia-arena.drc"), "wb") as fh: fh.write(blob)
err_draco = float(np.abs(np.sort(dv,axis=0)-np.sort(v,axis=0)).max()) if len(dv)==len(v) else None

gate = {
  "mesh_piena": {"vertici": int(len(v)), "triangoli": int(len(f)), "volume": vol0, "byte_grezzi": int(raw)},
  "meshio_roundtrip": rt,
  "draco": {"byte_piena": len(blob), "rapporto_piena": raw/len(blob),
            "byte_lod25": len(blob_lod), "errore_quantizzazione_max": err_draco,
            "vertici_decodificati": int(len(dv)), "triangoli_decodificati": int(len(df))},
}
checks = {
  "meshio_obj_triangoli_esatti": rt["obj"]["triangoli"] == len(f),
  "meshio_ply_triangoli_esatti": rt["ply"]["triangoli"] == len(f),
  "lod25_riduzione": rt["lod25"]["triangoli"] < len(f)*0.35,
  "lod25_volume_entro_5pct": rt["lod25"]["errore_volume_pct"] < 5.0,
  "draco_comprime_almeno_5x": raw/len(blob) > 5.0,
  "draco_triangoli_esatti": len(df) == len(f),
  "draco_errore_sotto_1mm_scala_m": (err_draco is not None and err_draco < 0.001),
}
gate["checks"] = checks
gate["PASS"] = all(checks.values())
with open(os.path.join(OUT, "gate.json"), "w") as fh: json.dump(gate, fh, indent=1)

# Render prima/dopo painter CPU: piena vs LOD8 wireframe
def render(verts, faces, W=430, H=560, wire=False):
    img = Image.new("RGB", (W, H), (16, 10, 38)); d = ImageDraw.Draw(img)
    th, ph = 0.7, 0.45
    R = np.array([[math.cos(th),0,math.sin(th)],[0,1,0],[-math.sin(th),0,math.cos(th)]]) @ \
        np.array([[1,0,0],[0,math.cos(ph),-math.sin(ph)],[0,math.sin(ph),math.cos(ph)]])
    p = verts @ R.T
    tris = p[faces]; z = tris[:,:,2].mean(axis=1)
    n = np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0])
    n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    luce = np.clip(n @ np.array([-0.5,0.8,0.6]), 0, 1)
    s = min(W,H)*0.30
    xy = np.stack([W/2 + tris[:,:,0]*s, H/2 - tris[:,:,1]*s], axis=2)
    for i in np.argsort(z):
        l = luce[i]
        col = (int(60+170*l), int(28+70*l), int(90+40*(1-l))) if not wire else (30,18,60)
        d.polygon([tuple(xy[i,j]) for j in range(3)], fill=col,
                  outline=(255,180,60) if wire else None)
    return img

a = render(v, f); b = render(lods["lod8"][0], lods["lod8"][1], wire=True)
sheet = Image.new("RGB", (880, 620), (10, 6, 26)); d = ImageDraw.Draw(sheet)
sheet.paste(a, (5, 50)); sheet.paste(b, (445, 50))
d.text((20, 15), f"PRIMA mesh piena {len(f)} triangoli", fill=(255,220,120))
d.text((460, 15), f"DOPO LOD8 pyfqmr {len(lods['lod8'][1])} triangoli + Draco {len(blob_lod)}B", fill=(255,220,120))
sheet.save(os.path.join(OUT, "prima-dopo.png"))
print(json.dumps(gate, indent=1))
