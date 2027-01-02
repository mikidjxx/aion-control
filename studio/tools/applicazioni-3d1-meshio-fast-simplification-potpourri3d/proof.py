import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from applicazioni_3d1 import converti_mesh, lod_decima, distanze_geodetiche
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

# Mesh originale: sfera scolpita (blob criniera/testa) alta risoluzione
nu, nv = 96, 64
verts = []
for i in range(nv + 1):
    phi = math.pi * i / nv
    for j in range(nu):
        th = 2 * math.pi * j / nu
        r = 1.0 + 0.16*math.sin(5*th)*math.sin(3*phi) + 0.08*math.sin(9*th + 2*phi)
        verts.append([r*math.sin(phi)*math.cos(th), r*math.cos(phi)*1.15,
                      r*math.sin(phi)*math.sin(th)])
verts = np.array(verts)
faces = []
for i in range(nv):
    for j in range(nu):
        a = i*nu + j; b = i*nu + (j+1) % nu; c = (i+1)*nu + j; d = (i+1)*nu + (j+1) % nu
        faces += [[a, c, b], [b, c, d]]
faces = np.array(faces)

def area(v, f):
    t = v[f]
    return float(np.sum(np.linalg.norm(np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0]), axis=1))/2)

# 1) meshio roundtrip 3 formati
rt = {}
for ext in ("obj", "ply", "stl"):
    p = os.path.join(OUT, f"proof-mesh.{ext}")
    v2, f2 = converti_mesh(verts, faces, p)
    rt[ext] = {"verts": int(len(v2)), "faces": int(len(f2)),
               "ok": bool(len(f2) == len(faces))}

# 2) fast-simplification LOD 90%
v_lod, f_lod = lod_decima(verts, faces, 0.9)
area0, area1 = area(verts, faces), area(v_lod, f_lod)
bbox_err = float(np.max(np.abs(verts.max(0) - v_lod.max(0))))

# 3) potpourri3d geodesic distance (pesi skinning / gradiente shell fur)
src = int(np.argmax(verts[:, 1]))
dist = distanze_geodetiche(verts, faces, src)
dist_n = dist / dist.max()

gate = {
  "tool": [
    {"nome": "meshio", "versione": "5.3.5", "licenza": "MIT",
     "uso_aion": "I/O conversione mesh OBJ/PLY/STL/VTK tra Blender/Godot/motore"},
    {"nome": "fast-simplification", "versione": "0.2.0", "licenza": "MIT",
     "uso_aion": "LOD quadrico arena/pubblico/props, dieta RAM/render"},
    {"nome": "potpourri3d", "versione": "1.4.0", "licenza": "MIT",
     "uso_aion": "distanze geodetiche heat-method: pesi skinning, gradiente shell fur, falloff VFX sulla superficie"},
  ],
  "meshio_roundtrip": rt,
  "lod": {"faces_prima": int(len(faces)), "faces_dopo": int(len(f_lod)),
          "riduzione_pct": round(100*(1-len(f_lod)/len(faces)), 1),
          "area_prima": round(area0, 3), "area_dopo": round(area1, 3),
          "errore_area_pct": round(100*abs(area1-area0)/area0, 2),
          "errore_bbox_max": round(bbox_err, 4)},
  "geodetica": {"sorgente_vertice": src, "dist_max": round(float(dist.max()), 3),
                "dist_media": round(float(dist.mean()), 3),
                "monotona_finita": bool(np.all(np.isfinite(dist)))},
}
gate["pass"] = bool(all(x["ok"] for x in rt.values())
                    and gate["lod"]["riduzione_pct"] > 85
                    and gate["lod"]["errore_area_pct"] < 5
                    and gate["geodetica"]["monotona_finita"])
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=1)
print(json.dumps(gate, indent=1))

# Prima/dopo: wireframe denso vs LOD colorato per distanza geodetica
def render(v, f, colors, W=540, H=540):
    img = Image.new("RGB", (W, H), (18, 14, 38)); dr = ImageDraw.Draw(img)
    az, el = 0.6, 0.35
    Rz = np.array([[math.cos(az),0,math.sin(az)],[0,1,0],[-math.sin(az),0,math.cos(az)]])
    Rx = np.array([[1,0,0],[0,math.cos(el),-math.sin(el)],[0,math.sin(el),math.cos(el)]])
    p = v @ Rz.T @ Rx.T
    tris = sorted(range(len(f)), key=lambda k: p[f[k],2].mean())
    light = np.array([0.4, 0.7, 0.6]); light /= np.linalg.norm(light)
    for k in tris:
        t = p[f[k]]
        n = np.cross(t[1]-t[0], t[2]-t[0]); ln = np.linalg.norm(n)
        sh = 0.35 + 0.65*abs(float(n @ light)/ln) if ln else 0.4
        base = colors[k]
        col = tuple(int(min(255, c*sh)) for c in base)
        pts = [(W/2 + x*190, H/2 - y*190) for x, y in t[:, :2]]
        dr.polygon(pts, fill=col, outline=(10, 8, 24))
    return img

c0 = np.tile(np.array([90, 140, 170]), (len(faces), 1))
# colori LOD da distanza geodetica interpolata sul vertice piu vicino
from scipy.spatial import cKDTree
_, idx = cKDTree(verts).query(v_lod)
dn = dist_n[idx][f_lod].mean(1)
c1 = np.stack([255*dn + 40*(1-dn), 190*(1-dn) + 60*dn, 60 + 120*dn], 1)
img = Image.new("RGB", (1080, 600), (18, 14, 38))
img.paste(render(verts, faces, c0), (0, 60)); img.paste(render(v_lod, f_lod, c1), (540, 60))
dr = ImageDraw.Draw(img)
dr.text((20, 18), f"PRIMA {len(faces)} tris", fill=(255, 220, 120))
dr.text((560, 18), f"DOPO LOD {len(f_lod)} tris + geodetica", fill=(255, 220, 120))
img.save(os.path.join(OUT, "prima-dopo.png"))
print("PASS" if gate["pass"] else "FAIL")
