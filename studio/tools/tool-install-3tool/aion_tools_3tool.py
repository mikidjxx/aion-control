#!/usr/bin/env python3
"""AION 3-tool integration: OpenCV + trimesh + pygltflib. Zero spend, CPU light.
Tool1 OpenCV: optical-flow motion QA + CLAHE/sharpen finishing.
Tool2 trimesh: mesh audit + Laplacian smoothing (forme piu' rotonde).
Tool3 pygltflib: GLB material/animation audit + PBR factor correction.
"""
import json, os, sys
sys.path.insert(0, os.path.expanduser('~/workspace/aion-tool-install/vendor'))
import numpy as np, cv2, trimesh
from pygltflib import GLTF2
from PIL import Image, ImageDraw

YF = os.path.expanduser('~/workspace/your_files')
OUT = os.path.join(YF, 'aion-tool-install-3tool'); os.makedirs(OUT, exist_ok=True)
gate = {}

# --- Tool 1 OpenCV: motion QA + finishing on real arena proof ---
cap = cv2.VideoCapture(os.path.join(YF, 'aion-agente2-pubblico-lava-cielo-beauty.mp4'))
frames = []
while len(frames) < 17:
    ok, f = cap.read()
    if not ok: break
    frames.append(cv2.resize(f, (270, 480)))
cap.release()
flows, frozen = [], 0
for a, b in zip(frames, frames[1:]):
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    fl = cv2.calcOpticalFlowFarneback(ga, gb, None, .5, 2, 11, 2, 5, 1.1, 0)
    mag = float(np.mean(np.hypot(fl[...,0], fl[...,1]))); flows.append(mag)
    frozen += int(mag < 0.01)
mid = frames[len(frames)//2]
lab = cv2.cvtColor(mid, cv2.COLOR_BGR2LAB); l, a, b = cv2.split(lab)
l = cv2.createCLAHE(2.0, (8,8)).apply(l)
enh = cv2.cvtColor(cv2.merge((l,a,b)), cv2.COLOR_LAB2BGR)
blur = cv2.GaussianBlur(enh, (0,0), 2); enh = cv2.addWeighted(enh, 1.6, blur, -0.6, 0)
gate['opencv'] = {'frames': len(frames), 'flow_mean': round(float(np.mean(flows)),3),
  'frozen_pairs': frozen, 'contrast_before': round(float(mid.std()),2),
  'contrast_after': round(float(enh.std()),2)}
contact = Image.new('RGB', (540, 510), (20,20,30)); d = ImageDraw.Draw(contact)
contact.paste(Image.fromarray(cv2.cvtColor(mid, cv2.COLOR_BGR2RGB)), (0,30))
contact.paste(Image.fromarray(cv2.cvtColor(enh, cv2.COLOR_BGR2RGB)), (270,30))
d.text((8,8), 'PRIMA arena proof', fill=(255,255,255)); d.text((278,8), 'DOPO OpenCV CLAHE+sharpen', fill=(255,220,120))
contact.save(os.path.join(OUT, 'prima-dopo-opencv.png'))

# --- Tool 2 trimesh: audit + smoothing forme ---
mesh_info = {}
for name in ('aion', 'rivale'):
    sc = trimesh.load(os.path.join(YF, f'aion-agente1-c2-{name}-v003.glb'))
    geoms = list(sc.geometry.values()) if hasattr(sc, 'geometry') else [sc]
    tris = sum(len(g.faces) for g in geoms); verts = sum(len(g.vertices) for g in geoms)
    # smoothing su copia della mesh piu' grande: forme piu' rotonde, volume quasi conservato
    g = max(geoms, key=lambda x: len(x.faces)).copy()
    v0 = g.vertices.copy(); trimesh.smoothing.filter_laplacian(g, lamb=0.35, iterations=3)
    disp = float(np.mean(np.linalg.norm(g.vertices - v0, axis=1)))
    mesh_info[name] = {'meshes': len(geoms), 'tris': int(tris), 'verts': int(verts),
      'smooth_mean_disp_m': round(disp,5)}
gate['trimesh'] = mesh_info

# --- Tool 3 pygltflib: audit + correzione fattori PBR su copia ---
src = os.path.join(YF, 'aion-agente1-c2-aion-v003.glb')
gltf = GLTF2().load(src)
mats = [m.name for m in gltf.materials]
fixed = 0
for m in gltf.materials:
    n = (m.name or '').lower(); pbr = m.pbrMetallicRoughness
    if pbr is None: continue
    if 'gold' in n or 'oro' in n: pbr.metallicFactor, pbr.roughnessFactor = 1.0, 0.28; fixed += 1
    elif 'fur' in n or 'pelo' in n or 'mane' in n or 'criniera' in n: pbr.metallicFactor, pbr.roughnessFactor = 0.0, 0.95; fixed += 1
    elif 'eye' in n or 'occhio' in n: m.emissiveFactor = [1.0, 0.15, 0.05]; fixed += 1
out_glb = os.path.join(OUT, 'aion-v003-pbr-fixed.glb'); gltf.save(out_glb)
gate['pygltflib'] = {'materials': len(mats), 'animations': len(gltf.animations or []),
  'skins': len(gltf.skins or []), 'pbr_fixed': fixed, 'out_glb_kb': os.path.getsize(out_glb)//1024}

gate['PASS'] = bool(gate['opencv']['frames'] >= 10 and gate['opencv']['frozen_pairs'] == 0
  and gate['opencv']['contrast_after'] > gate['opencv']['contrast_before']
  and mesh_info['aion']['tris'] > 1000 and mesh_info['rivale']['tris'] > 1000
  and gate['pygltflib']['materials'] > 0)
json.dump(gate, open(os.path.join(OUT,'gate.json'),'w'), indent=2)
print(json.dumps(gate, indent=2))
