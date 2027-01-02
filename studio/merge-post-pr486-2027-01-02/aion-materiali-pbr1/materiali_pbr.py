"""MaterialiPBR1 — software/app materiali PBR dentro AION (originale, numpy+Pillow).

Non copia codice/asset proprietari. Integra i *formati e meccanismi* aperti:
glTF 2.0 metallic-roughness (+KHR clearcoat/sheen/emissive strength),
MaterialX/OpenPBR (export XML), three.js MeshPhysicalMaterial, Babylon PBR,
Godot StandardMaterial3D, Blender Principled BSDF. App esterne gratuite
registrate con licenza e modo d'uso (mai linkate se GPL, solo processo esterno
o export): Material Maker, ArmorPaint, Blender.
Zero spend, niente carta, niente GPU.
"""
from __future__ import annotations
import json, math
import numpy as np

# ---------------------------------------------------------------- registro app
SOFTWARE = [
    # nome, licenza, ruolo in AION, integrazione
    ("MaterialX", "Modified Apache-2.0", "grafo materiali portabile VFX", "export .mtlx XML"),
    ("OpenPBR", "Apache-2.0", "modello superficie standard (base/clearcoat/sheen/fuzz)", "parametri sorgente, lowering glTF dichiarato"),
    ("glTF 2.0 / GLB", "Khronos open standard", "consegna runtime metallic-roughness", "export JSON materiali + estensioni KHR"),
    ("three.js MeshPhysicalMaterial", "MIT", "preview WebGPU/WebGL nel sito/runner PC", "export config JS"),
    ("Babylon.js PBRMaterial", "Apache-2.0", "preview alternativa WebGPU", "stessi parametri glTF"),
    ("Godot StandardMaterial3D", "MIT", "volume/previs motore", "parametri metallic/roughness/emission"),
    ("Filament", "Apache-2.0", "renderer PBR real-time di controllo", "legge glTF esportato"),
    ("Material Maker", "MIT", "authoring procedurale nodi (app gratuita)", "import/export mappe PBR tileable"),
    ("ArmorPaint", "GPL-3.0 (sorgente)", "pittura PBR 3D", "solo processo esterno, output mappe libero"),
    ("Blender Principled BSDF", "GPL-3.0", "lookdev/hero Cycles CPU", "solo processo esterno, parametri generati"),
]

# ---------------------------------------------------------------- preset AION
# base sRGB, metallic, roughness, clearcoat, sheen, emissive sRGB, emissive_strength,
# ior, specular, pattern (frequenza dettaglio), bump
PRESET = {
    "pelle-squalo-aion":   dict(base=(0.36,0.52,0.58), metallic=0.0, roughness=0.38, clearcoat=0.55, sheen=0.0, emissive=(0,0,0), estr=0.0, ior=1.40, specular=0.65, pattern=26, bump=0.35),
    "criniera-oro":        dict(base=(0.85,0.58,0.16), metallic=0.15, roughness=0.42, clearcoat=0.0, sheen=0.85, emissive=(0.25,0.12,0.0), estr=0.25, ior=1.45, specular=0.6, pattern=48, bump=0.8),
    "smoking-battaglia":   dict(base=(0.05,0.06,0.11), metallic=0.0, roughness=0.62, clearcoat=0.15, sheen=0.9, emissive=(0,0,0), estr=0.0, ior=1.45, specular=0.5, pattern=60, bump=0.25),
    "cravatta-oro-gazzelle":dict(base=(0.80,0.55,0.12), metallic=0.35, roughness=0.34, clearcoat=0.4, sheen=0.6, emissive=(0,0,0), estr=0.0, ior=1.5, specular=0.7, pattern=18, bump=0.3),
    "dente-oro":           dict(base=(1.00,0.71,0.29), metallic=1.0, roughness=0.22, clearcoat=0.0, sheen=0.0, emissive=(0,0,0), estr=0.0, ior=1.5, specular=1.0, pattern=8, bump=0.08),
    "pelo-gorilla-rivale": dict(base=(0.16,0.14,0.15), metallic=0.0, roughness=0.78, clearcoat=0.0, sheen=0.7, emissive=(0,0,0), estr=0.0, ior=1.45, specular=0.4, pattern=52, bump=0.9),
    "petto-tan-rivale":    dict(base=(0.62,0.48,0.38), metallic=0.0, roughness=0.55, clearcoat=0.25, sheen=0.2, emissive=(0,0,0), estr=0.0, ior=1.4, specular=0.55, pattern=30, bump=0.45),
    "occhio-rosso-rivale": dict(base=(0.45,0.03,0.02), metallic=0.0, roughness=0.18, clearcoat=0.9, sheen=0.0, emissive=(1.0,0.08,0.03), estr=2.4, ior=1.45, specular=0.9, pattern=6, bump=0.05),
    "basalto-arena":       dict(base=(0.20,0.18,0.22), metallic=0.0, roughness=0.88, clearcoat=0.0, sheen=0.0, emissive=(0,0,0), estr=0.0, ior=1.5, specular=0.35, pattern=22, bump=1.0),
    "lava-crepe":          dict(base=(0.25,0.05,0.02), metallic=0.0, roughness=0.7, clearcoat=0.0, sheen=0.0, emissive=(1.0,0.32,0.04), estr=3.2, ior=1.5, specular=0.4, pattern=14, bump=0.7),
    "acqua-turchese":      dict(base=(0.05,0.55,0.60), metallic=0.0, roughness=0.12, clearcoat=0.8, sheen=0.0, emissive=(0.0,0.10,0.12), estr=0.35, ior=1.33, specular=1.0, pattern=20, bump=0.5),
    "anello-oro-arena":    dict(base=(0.90,0.66,0.22), metallic=1.0, roughness=0.30, clearcoat=0.2, sheen=0.0, emissive=(0.2,0.1,0.0), estr=0.2, ior=1.5, specular=1.0, pattern=10, bump=0.15),
}

def valida(p: dict) -> list[str]:
    err = []
    for k in ("metallic","roughness","clearcoat","sheen","specular"):
        if not 0.0 <= p[k] <= 1.0: err.append(f"{k} fuori 0..1")
    if not 1.0 <= p["ior"] <= 2.5: err.append("ior fuori 1..2.5")
    if any(not 0.0 <= c <= 1.0 for c in p["base"]): err.append("base fuori gamut")
    if p["metallic"] > 0.9 and p["sheen"] > 0.5: err.append("metallo+sheen incoerente")
    return err

# ---------------------------------------------------------------- export
def export_gltf() -> dict:
    mats = []
    for nome, p in PRESET.items():
        m = {"name": nome,
             "pbrMetallicRoughness": {"baseColorFactor": [*p["base"], 1.0],
                                      "metallicFactor": p["metallic"],
                                      "roughnessFactor": p["roughness"]},
             "emissiveFactor": list(p["emissive"]), "extensions": {}}
        if p["clearcoat"] > 0:
            m["extensions"]["KHR_materials_clearcoat"] = {
                "clearcoatFactor": p["clearcoat"], "clearcoatRoughnessFactor": 0.25}
        if p["sheen"] > 0:
            m["extensions"]["KHR_materials_sheen"] = {
                "sheenColorFactor": [round(c*p["sheen"],4) for c in p["base"]],
                "sheenRoughnessFactor": 0.55}
        if p["estr"] > 1.0:
            m["extensions"]["KHR_materials_emissive_strength"] = {"emissiveStrength": p["estr"]}
        m["extensions"]["KHR_materials_ior"] = {"ior": p["ior"]}
        m["extensions"]["KHR_materials_specular"] = {"specularFactor": p["specular"]}
        mats.append(m)
    return {"asset": {"version": "2.0", "generator": "AION MaterialiPBR1"},
            "extensionsUsed": ["KHR_materials_clearcoat","KHR_materials_sheen",
                               "KHR_materials_emissive_strength","KHR_materials_ior",
                               "KHR_materials_specular"],
            "materials": mats}

def export_materialx() -> str:
    righe = ['<?xml version="1.0"?>', '<materialx version="1.39">']
    for nome, p in PRESET.items():
        b = ", ".join(f"{c:.3f}" for c in p["base"])
        e = ", ".join(f"{c:.3f}" for c in p["emissive"])
        righe += [f'  <open_pbr_surface name="{nome}_surface" type="surfaceshader">',
                  f'    <input name="base_color" type="color3" value="{b}"/>',
                  f'    <input name="base_metalness" type="float" value="{p["metallic"]}"/>',
                  f'    <input name="specular_roughness" type="float" value="{p["roughness"]}"/>',
                  f'    <input name="specular_ior" type="float" value="{p["ior"]}"/>',
                  f'    <input name="coat_weight" type="float" value="{p["clearcoat"]}"/>',
                  f'    <input name="fuzz_weight" type="float" value="{p["sheen"]}"/>',
                  f'    <input name="emission_color" type="color3" value="{e}"/>',
                  f'    <input name="emission_luminance" type="float" value="{p["estr"]}"/>',
                  '  </open_pbr_surface>',
                  f'  <surfacematerial name="{nome}" type="material">',
                  f'    <input name="surfaceshader" type="surfaceshader" nodename="{nome}_surface"/>',
                  '  </surfacematerial>']
    righe.append('</materialx>')
    return "\n".join(righe)

def export_three_js() -> str:
    righe = ["// AION MaterialiPBR1 -> three.js MeshPhysicalMaterial (MIT)"]
    for nome, p in PRESET.items():
        col = "".join(f"{int(c*255):02x}" for c in p["base"])
        emi = "".join(f"{int(c*255):02x}" for c in p["emissive"])
        righe.append(
            f"export const {nome.replace('-','_')} = new THREE.MeshPhysicalMaterial({{"
            f"color:0x{col}, metalness:{p['metallic']}, roughness:{p['roughness']}, "
            f"clearcoat:{p['clearcoat']}, sheen:{p['sheen']}, ior:{p['ior']}, "
            f"emissive:0x{emi}, emissiveIntensity:{p['estr']}}});")
    return "\n".join(righe)

def export_blender() -> str:
    righe = ["# AION MaterialiPBR1 -> Blender Principled BSDF (processo esterno GPL)"]
    for nome, p in PRESET.items():
        righe.append(f"# {nome}: base={p['base']} metallic={p['metallic']} "
                     f"roughness={p['roughness']} coat={p['clearcoat']} sheen={p['sheen']} "
                     f"ior={p['ior']} emission={p['emissive']}x{p['estr']}")
    return "\n".join(righe)

# ---------------------------------------------------------------- BRDF
def _norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def brdf(p, N, V, L, albedo):
    """GGX + Smith + Schlick, clearcoat e sheen approssimati, energia <= ~1."""
    H = _norm(V + L)
    ndl = np.clip((N*L).sum(-1), 0, 1)[..., None]
    ndv = np.clip((N*V).sum(-1), 1e-4, 1)[..., None]
    ndh = np.clip((N*H).sum(-1), 0, 1)[..., None]
    vdh = np.clip((V*H).sum(-1), 0, 1)[..., None]
    rough = np.clip(p["roughness"], 0.03, 1.0)
    a2 = rough**4
    D = a2 / np.maximum(np.pi * (ndh**2*(a2-1)+1)**2, 1e-9)
    k = (rough+1)**2/8
    G = (ndl/np.maximum(ndl*(1-k)+k,1e-9)) * (ndv/np.maximum(ndv*(1-k)+k,1e-9))
    f0 = 0.04*(1-p["metallic"]) + albedo*p["metallic"]
    F = f0 + (1-f0)*(1-vdh)**5
    spec = D*G*F/np.maximum(4*ndv*ndl, 1e-4)
    diff = albedo/np.pi * (1-p["metallic"]) * (1-F)
    # clearcoat: lobo GGX stretto extra, sheen: retroriflessione morbida ai bordi
    a2c = 0.25**4
    Dc = a2c/np.maximum(np.pi*(ndh**2*(a2c-1)+1)**2, 1e-9)
    coat = p["clearcoat"]*0.04*Dc*G/np.maximum(4*ndv*ndl,1e-4)
    sheen = p["sheen"]*albedo*(1-ndv)**3*ndl*0.6
    return (diff+spec+coat)*ndl*np.pi + sheen

def _noise_periodico(h, w, cicli, seed):
    rng = np.random.default_rng(seed)
    gh, gw = cicli, cicli
    g = rng.random((gh+1, gw+1), dtype=np.float32); g[-1,:]=g[0,:]; g[:,-1]=g[:,0]
    ys = np.linspace(0, gh, h, endpoint=False); xs = np.linspace(0, gw, w, endpoint=False)
    y0 = ys.astype(int); x0 = xs.astype(int); fy = (ys-y0)[:,None]; fx = (xs-x0)[None,:]
    fy = fy*fy*(3-2*fy); fx = fx*fx*(3-2*fx)
    top = g[y0][:,x0]*(1-fx)+g[y0][:,x0+1]*fx
    bot = g[y0+1][:,x0]*(1-fx)+g[y0+1][:,x0+1]*fx
    return (top*(1-fy)+bot*fy).astype(np.float32)

_CACHE_NOISE={}
def render_lookdev(luce_angolo=0.7, pbr=True, W=360, H=640):
    """Griglia 3x4 sfere preset, render solo bbox (VM contesa)."""
    yy=np.linspace(0,1,H,dtype=np.float32)[:,None]
    img=(np.array([0.03,0.02,0.09],np.float32)*(1-yy)+np.array([0.16,0.05,0.26],np.float32)*yy)
    img=np.repeat(img[:,None,:],W,axis=1).copy()
    L=_norm(np.array([math.sin(luce_angolo),-0.55,math.cos(luce_angolo)],np.float32))
    V=np.array([0,0,1],np.float32)
    for i,nome in enumerate(PRESET):
        p=PRESET[nome]; r,c=divmod(i,3)
        cx,cy,rad=(c+0.5)*W/3,(r+0.5)*H/4,min(W/3,H/4)*0.40
        x0,x1=int(cx-rad),int(cx+rad)+1; y0,y1=int(cy-rad),int(cy+rad)+1
        gy,gx=np.mgrid[y0:y1,x0:x1].astype(np.float32)
        dx,dy=(gx-cx)/rad,(gy-cy)/rad; d2=dx*dx+dy*dy; m=d2<1
        z=np.sqrt(np.clip(1-d2,0,1)); N=np.stack([dx,dy,z],-1)
        base=np.array(p["base"],np.float32)
        if not pbr:
            col=base*(0.35+0.65*np.clip((N*L).sum(-1),0,1)[...,None])
        else:
            if nome not in _CACHE_NOISE:
                _CACHE_NOISE[nome]=_noise_periodico(128,128,8,abs(hash(nome))%9999)
            n1=_CACHE_NOISE[nome]
            u=(np.arctan2(N[...,0],N[...,2])/(2*np.pi)+0.5)
            v=np.arccos(np.clip(N[...,1],-1,1))/np.pi
            det=n1[(v*127).astype(int)%128,(u*127).astype(int)%128]
            stripe=0.5+0.5*np.sin((u*p["pattern"]+v*p["pattern"]*0.35)*2*np.pi)
            det=np.clip(0.72*det+0.28*stripe,0,1)
            alb=np.clip(base*(0.60+0.68*det[...,None]),0,1)
            gx2=np.gradient(det,axis=1); gy2=np.gradient(det,axis=0)
            Np=_norm(N+p["bump"]*1.7*np.stack([gx2,gy2,np.zeros_like(gx2)],-1))
            col=brdf(p,Np,np.broadcast_to(V,N.shape),np.broadcast_to(L,N.shape),alb)
            # riflessione ambiente (cielo viola/orizzonte oro): i metalli senza env sono neri
            refl=Np*2*Np[...,2:3]-np.array([0,0,1],np.float32)
            env=(np.array([0.45,0.30,0.65],np.float32)*(0.5+0.5*refl[...,1:2])
                 +np.array([0.85,0.55,0.20],np.float32)*np.clip(1-np.abs(refl[...,1:2]),0,1)**3)
            f_env=(0.04*(1-p["metallic"])+alb*p["metallic"])*(1-p["roughness"]*0.65)
            col=col+env*f_env*1.15
            rim=(1-np.clip(N[...,2],0,1))[...,None]**3
            col=col+alb*0.07+rim*np.array([0.30,0.16,0.42],np.float32)*0.55
            em=np.array(p["emissive"],np.float32)*p["estr"]
            col=col+em*(0.30+0.70*np.clip(det-0.32,0,1)[...,None]*1.7)
        sub=img[y0:y1,x0:x1]; sub[m]=col[m]; img[y0:y1,x0:x1]=sub
    if pbr: img=(img/(img+0.42)*1.42)**1.12
    return np.clip(img,0,1)

if __name__ == "__main__":
    print(json.dumps({"software": len(SOFTWARE), "preset": len(PRESET),
                      "errori": {k: valida(v) for k,v in PRESET.items() if valida(v)}}))
