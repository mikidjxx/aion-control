import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
from mari_photoshop_aion import *

OUT = Path(__file__).parent
base = Image.open(OUT.parent / "aion-qualita1-acting-occhio-v008-dopo.png").convert("RGB").resize((540, 960))
img = np.asarray(base, np.float32) / 255
h, w = img.shape[:2]
rng = np.random.default_rng(8)

# ---- Photoshop-like: stack non distruttivo su frame arena reale ----
doc = Document(img)
doc.add_adjustment("Curves filmiche", "curves", [(0,0.02),(0.25,0.22),(0.5,0.55),(0.75,0.82),(1,0.99)])
doc.add_adjustment("Levels", "levels", (0.03, 0.98, 1.08))
# maschera color-range sul teal/ciano di Aion: desatura selettiva via ciano
teal_mask = selection_color_range(doc.flatten(), (0.15, 0.55, 0.55), tol=0.17, feather=0.10)
doc.add_adjustment("HueSat via-ciano (maschera)", "hue_sat", (0.02, 0.65, 0.98), mask=teal_mask)
doc.add_adjustment("Color balance ombre viola / alte oro", "color_balance",
                   ((0.02,0,0.06), (0.01,0,0.02), (0.05,0.02,-0.04)))
# livello pennello: glow oro ruggito (screen) + braci (add)
glow_a = brush_stroke(np.zeros((h,w),np.float32), [(90,430),(150,400),(210,430)], 55, 0.15, 0.8)
doc.add(Layer("Pennello glow oro", np.broadcast_to([0.55,0.38,0.05],(h,w,3)).copy(), glow_a, None, "screen", 0.85))
ember_a = np.zeros((h,w),np.float32)
for _ in range(60):
    ember_a = brush_dab(ember_a, rng.uniform(20,w-20), rng.uniform(h*0.45,h-30), rng.uniform(2,6), 0.3, 0.9)
doc.add(Layer("Pennello braci", np.broadcast_to([0.9,0.35,0.05],(h,w,3)).copy(), ember_a, None, "add", 0.7))
# vignetta multiply con maschera ellittica invertita
vig = 1 - selection_ellipse(h, w, w/2, h/2, w*0.62, h*0.58, feather=140)
doc.add(Layer("Vignetta", np.full((h,w,3),0.55,np.float32), vig, None, "multiply", 0.8))
ps_after = unsharp(hue_sat(doc.flatten(), 0.0, 1.28, 1.02), 2.0, 0.7)  # smart filter non distruttivo

# clone/heal misurati a parte (non sul frame finale)
cloned, clone_m = clone_stamp(img, (80, 700), (300, 700), 45)
healed, heal_m = heal_patch(img, 270, 480, 60)

# ---- Mari-like: canali + UDIM + projection + bleed + bake ----
mari = MariPaint(tile=256, udims=(1001, 1002))
# UDIM 1001 Aion: albedo grigio-blu + ciocche oro criniera, roughness, bump
mari.paint(1001, "albedo", [(0,128),(255,128)], (0.16,0.30,0.42), radius=200, hardness=0.9)
for i in range(26):
    x = rng.uniform(20,235); mari.paint(1001,"albedo",[(x,10),(x+rng.uniform(-30,30),120)],
                                        (0.95,0.62,0.10), radius=rng.uniform(5,11), hardness=0.35)
mari.paint(1001, "roughness", [(0,60),(255,60)], (0.85,0.85,0.85), radius=90, hardness=0.4)
mari.paint(1001, "bump", [(0,40),(255,40)], (0.9,0.9,0.9), radius=70, hardness=0.3)
# UDIM 1002 rivale: pelo carbone caldo + petto tan
mari.paint(1002, "albedo", [(0,128),(255,128)], (0.23,0.16,0.12), radius=200, hardness=0.9)
mari.paint(1002, "albedo", [(128,190),(128,255)], (0.62,0.45,0.30), radius=70, hardness=0.3)
for i in range(30):
    x = rng.uniform(10,245); mari.paint(1002,"bump",[(x,0),(x+rng.uniform(-20,20),150)],
                                        (0.85,0.85,0.85), radius=rng.uniform(4,9), hardness=0.3)
# projection painting: buffer camera (dente oro + occhio rosso) -> UV sfera
S = 256
yy, xx = np.mgrid[0:S, 0:S]; nx, ny = (xx-S/2)/(S/2), (yy-S/2)/(S/2)
r2 = nx**2 + ny**2; inside = r2 < 1; nz = np.sqrt(np.clip(1-r2,0,None))
uv_u = 0.5 + np.arctan2(nx, np.maximum(nz,1e-6)) / np.pi
uv_v = 0.5 - np.arcsin(np.clip(ny,-1,1)) / np.pi
paint_buf = np.zeros((S,S,3),np.float32); paint_buf[:] = (0.16,0.30,0.42)
gold_m = selection_ellipse(S,S,100,150,16,22,6); red_m = selection_ellipse(S,S,165,105,13,13,5)
paint_buf[gold_m > 0.5] = (1.0,0.78,0.15)   # dente oro
paint_buf[red_m > 0.5] = (1.0,0.05,0.05)   # occhio rosso
weight = (np.where(inside, np.clip(nz,0,1)**1.5, 0) * np.maximum(gold_m, red_m)).astype(np.float32)
proj_cov = mari.project_paint(1001, "albedo", paint_buf, uv_u, uv_v, weight)
# bleed anti-seam su isola UV ellittica
island = selection_ellipse(256,256,128,128,95,80,2)
bled, bleed_gain = mari.bleed(1001, "albedo", island, px=10)
height = mari.flatten(1001, "bump").mean(-1)
curv, ao = bake_curvature_ao(height)

# render sfera texturizzata (prima piatto grigio / dopo Mari albedo+rough+bump)
def render_sphere(tex, rough, bump):
    grad = np.gradient(bump); n = np.stack([nx - grad[1]*0.6, ny - grad[0]*0.6, nz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    light = np.array([-0.5,-0.6,0.62]); light /= np.linalg.norm(light)
    diff = np.clip((n*light).sum(-1), 0, 1)[..., None]
    spec = (np.clip((n*np.array([0,0,1.])).sum(-1),0,1)**(8+40*(1-rough.mean())))[:, :, None] * (1-rough)
    alb = tex[np.clip((uv_v*255).astype(int),0,255), np.clip((uv_u*255).astype(int),0,255)]
    out = alb * (0.22 + 0.95*diff) + spec * 0.5
    out[~inside] = (0.05,0.03,0.10)
    return np.clip(out,0,1).astype(np.float32)
sphere_before = render_sphere(np.full((256,256,3),0.5,np.float32), np.full((256,256,3),0.9,np.float32), np.full((256,256),0.5,np.float32))
sphere_after = render_sphere(bled, mari.flatten(1001,"roughness"), height)

def metrics(a):
    hsv = rgb_to_hsv(a); gray = a.mean(-1)
    grad = np.abs(np.gradient(gray, axis=0)).mean() + np.abs(np.gradient(gray, axis=1)).mean()
    return {"saturazione": round(float(hsv[...,1].mean()),4),
            "dettaglio_gradiente": round(float(grad/2),4),
            "contrasto": round(float(gray.std()),4)}
m_before, m_after = metrics(img), metrics(ps_after)
# unit check blend + non distruttivo
blend_ok = bool(np.allclose(blend(np.full((2,2,3),0.5,np.float32), np.full((2,2,3),0.5,np.float32), "screen"), 0.75))
doc.layers[-1].visible = False; no_vig = doc.flatten(); doc.layers[-1].visible = True
nondestr = float(np.abs(no_vig - doc.flatten()).mean())

gate = {
 "pass": bool(m_after["dettaglio_gradiente"] > m_before["dettaglio_gradiente"] and blend_ok
              and proj_cov > 0.01 and bleed_gain > 0.02 and nondestr > 0.001),
 "photoshop": {"livelli": len(doc.layers), "maschera_teal_copertura": round(float(teal_mask.mean()),4),
   "clone_copertura": round(float(clone_m.mean()),4), "heal_copertura": round(float(heal_m.mean()),4),
   "blend_unit_ok": blend_ok, "non_distruttivo_diff": round(nondestr,4),
   "prima": m_before, "dopo": m_after, "benchmark_mechacat": {"sat":0.337,"grad":0.0562,"contrasto":0.155}},
 "mari": {"udim": [1001,1002], "canali": list(CHANNELS), "tile_px": 256,
   "projection_copertura_uv": round(proj_cov,4), "bleed_gain": round(bleed_gain,4),
   "curvature_std": round(float(curv.std()),4), "ao_min": round(float(ao.min()),4),
   "sfera_prima": metrics(sphere_before), "sfera_dopo": metrics(sphere_after)},
 "gap": "Replica meccanismi 2D/UV CPU originale: non e' Mari/Photoshop, niente sculpt/rig/acting nuovi; monitor film-3D resta FAIL su mesh primitive."}
(OUT/"gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

def save(a, name): Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(OUT/name)
save(img, "prima.png"); save(ps_after, "dopo-photoshop.png")
save(sphere_before, "sfera-prima.png"); save(sphere_after, "sfera-dopo-mari.png")
save(bled, "udim1001-albedo-bleed.png"); save(mari.flatten(1002,"albedo"), "udim1002-albedo.png")
save(np.stack([curv]*3,-1), "bake-curvature.png"); save(np.stack([ao]*3,-1), "bake-ao.png")
# contact prima/dopo
panels = [Image.fromarray((np.clip(x,0,1)*255).astype(np.uint8)).resize((360,640)) for x in (img, ps_after)]
sp = Image.fromarray((sphere_after*255).astype(np.uint8)).resize((360,360))
tile = Image.fromarray((bled*255).astype(np.uint8)).resize((360,280))
right = Image.new("RGB",(360,640)); right.paste(sp,(0,0)); right.paste(tile,(0,360))
contact = Image.new("RGB",(1080,640)); contact.paste(panels[0],(0,0)); contact.paste(panels[1],(360,0)); contact.paste(right,(720,0))
contact.save(OUT/"prima-dopo.png")
# video reveal livelli 2s: 24 frame nativi 12fps -> 24fps duplicazione dichiarata
frames = OUT/"frames"; frames.mkdir(exist_ok=True)
a = np.asarray(Image.fromarray((img*255).astype(np.uint8)).resize((360,640)),np.float32)
b = np.asarray(Image.fromarray((ps_after*255).astype(np.uint8)).resize((360,640)),np.float32)
for i in range(24):
    t=i/23; t=t*t*(3-2*t)
    Image.fromarray((a*(1-t)+b*t).astype(np.uint8)).save(frames/f"f{i:03d}.png")
subprocess.run(["ffmpeg","-y","-framerate","12","-i",str(frames/"f%03d.png"),
  "-vf","fps=24,format=yuv420p","-c:v","libx264","-crf","20",str(OUT/"proof-reveal-livelli-2s.mp4")],
  check=True, capture_output=True)
print(json.dumps(gate, indent=2, ensure_ascii=False))
