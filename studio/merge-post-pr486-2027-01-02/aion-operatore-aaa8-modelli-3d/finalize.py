import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelli_aaa8 import audit, cluster_lod, metrics, MODELS, BASE, OUT
audits, meshes = {}, {}
for n, fn in MODELS.items():
    a, v, f = audit(n, os.path.join(BASE, fn)); audits[n] = a; meshes[n] = (v, f)
v, f = meshes["aion"]; lods = {}
for label, cells in [("LOD1", 42), ("LOD2", 24), ("LOD3", 13)]:
    nv, nf, err = cluster_lod(v, f, cells)
    lods[label] = {"celle": cells, "vertici": int(len(nv)), "triangoli": int(len(nf)),
                   "riduzione_tris_pct": round(100*(1-len(nf)/len(f)), 1), "errore_bbox_m": round(err, 4)}
pd = np.asarray(Image.open(os.path.join(OUT, "prima-dopo.png"))).astype(float)
mp, md = metrics(pd[:, :540]), metrics(pd[:, 540:])
frames = [np.asarray(Image.open(os.path.join(OUT, f"f{k:02d}.png"))).astype(float) for k in range(8)]
motion = float(np.mean([np.abs(frames[i+1]-frames[i]).mean() for i in range(7)]))
frozen = int(sum(1 for i in range(7) if np.abs(frames[i+1]-frames[i]).mean() < 0.01))
contact = Image.new("RGB", (1080, 480))
for i, k in enumerate([0, 2, 4, 6]):
    contact.paste(Image.fromarray(frames[k].astype(np.uint8)).resize((270, 480)), (i*270, 0))
contact.save(os.path.join(OUT, "contact.png"))
gate = {"operatore": "AAA8 modelli 3D", "modelli": audits, "lod_aion": lods,
        "pixel_prima": mp, "pixel_dopo": md,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "motion": round(motion, 3), "frozen": frozen, "frame_nativi": "8 frame yaw, pingpong dichiarato",
        "gate_modelli": "PASS" if all(a["triangoli"] > 1000 for a in audits.values()) and lods["LOD3"]["riduzione_tris_pct"] > 50 else "FAIL",
        "gate_pixel": "PASS" if md["saturazione"] >= 0.30 and md["dettaglio"] >= 0.025 and md["contrasto"] >= 0.14 else "FAIL",
        "monitor_film3d": "FAIL audit modelli non prova forme/acting in scena"}
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
json.dump({"budget_aaa": {"hero": "30-60k tris personaggio", "lod": "LOD1/2/3 vertex-clustering misurato",
           "texel": "512px hero ORM packed", "rig": "skin/giunti da GLB"}, "modelli": audits, "lod_aion": lods},
          open(os.path.join(OUT, "registro-modelli.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
