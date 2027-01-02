import numpy as np, json, subprocess, os
from PIL import Image, ImageDraw
from procedural_geometry2 import build_scene, render, metrics, scene_hash

os.chdir(os.path.dirname(os.path.abspath(__file__)))
before, _, _ = build_scene(detail=False)
after, crack_cov, n_inst = build_scene(detail=True, lod=0)
after_lod, _, n_lod = build_scene(detail=True, lod=1)
again, _, _ = build_scene(detail=True, lod=0)

img_b = render(before, t=0.25)
img_a = render(after, t=0.25)
mb, ma = metrics(img_b), metrics(img_a)

# prima/dopo con etichette fuori scena
W, H = 360, 640
sheet = Image.new('RGB', (W * 2 + 12, H + 34), (10, 8, 24))
sheet.paste(Image.fromarray((img_b * 255).astype('uint8')), (0, 34))
sheet.paste(Image.fromarray((img_a * 255).astype('uint8')), (W + 12, 34))
d = ImageDraw.Draw(sheet)
d.text((10, 10), 'PRIMA primitive', fill=(255, 220, 120))
d.text((W + 22, 10), 'DOPO procedural geometry', fill=(140, 255, 200))
sheet.save('prima-dopo.png')

# proof video 2s, 24 frame nativi 12fps -> 24fps duplicazione dichiarata
os.makedirs('frames', exist_ok=True)
prev, motions, frozen = None, [], 0
for i in range(12):
    # plate cache dichiarata: geometria statica, pan camera +-4px + braci animate
    fr = np.roll(img_a, int(round(4*np.sin(i/12*2*np.pi))), axis=1).copy()
    rng = np.random.default_rng(9)
    bx=(rng.random(140)*360).astype(int); by=((rng.random(140)+i/12*0.25)%1.0*640).astype(int)
    fr[by,bx]=[1.0,0.55,0.15]
    if prev is not None:
        m = float(np.abs(fr - prev).mean() * 255); motions.append(m)
        if m < 0.01: frozen += 1
    prev = fr
    Image.fromarray((fr * 255).astype('uint8')).save(f'frames/f{i:03d}.png')
subprocess.run(['ffmpeg', '-y', '-framerate','6', '-i', 'frames/f%03d.png',
                '-vf', 'fps=24,scale=540:960', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                'proof-2s.mp4'], capture_output=True)
probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', 'proof-2s.mp4'], capture_output=True, text=True).stdout.strip()

sb, sa, sl = before.stats(), after.stats(), after_lod.stats()
gate = {
  "prima": {**sb, **mb}, "dopo": {**sa, **ma},
  "istanze_scatter": n_inst, "istanze_lod1": n_lod,
  "triangoli_lod1": sl["triangoli"],
  "riduzione_lod_pct": round(100 * (1 - sl["triangoli"] / sa["triangoli"]), 1),
  "copertura_crepe_lava": round(crack_cov, 4),
  "deterministico": scene_hash(after) == scene_hash(again),
  "hash_scena": scene_hash(after),
  "video_durata_s": float(probe) if probe else None,
  "frame_nativi": 12, "fps_nativi": 6, "output": "540x960 24fps duplicazione dichiarata",
  "motion_media": round(float(np.mean(motions)), 3), "congelati": frozen,
  "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
  "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
  "invarianti": "Aion sx 2.6m 1 dente oro; rivale dx 4.2m scala 1.615 solo occhio dx rosso; 1 megalodonte; niente testo in scena",
}
gate["gate_pixel"] = ("PASS" if ma["saturazione"] >= 0.30 and ma["dettaglio"] >= 0.025
                      and ma["contrasto"] >= 0.14 else "FAIL")
gate["gate_geometria"] = ("PASS" if gate["deterministico"] and n_inst >= 60
                          and sa["triangoli"] > 8 * sb["triangoli"] and frozen == 0 else "FAIL")
json.dump(gate, open('gate.json', 'w'), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
