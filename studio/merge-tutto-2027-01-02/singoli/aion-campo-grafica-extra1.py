#!/usr/bin/env python3
"""CampoGraficaExtra1: pipeline grafica superiore CPU, originale, zero spend.
Input: frame arena esistente. Output: prima/dopo, proof 2s, gate JSON, report.
Non inventa geometria: migliora materiali, profondita, luci, dettaglio e movimento.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.expanduser('~/workspace/your_files')
SRC = os.path.join(ROOT, 'aion-grafica-sup5-colori-dopo.png')
OUT = os.path.join(ROOT, 'aion-campo-grafica-extra1')
os.makedirs(OUT, exist_ok=True)
W, H = 540, 960
rng = np.random.default_rng(20270102)

base = Image.open(SRC).convert('RGB').resize((W, H), Image.LANCZOS)
a0 = np.asarray(base).astype(np.float32) / 255.0

# Coordinate normalizzate
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
xn, yn = xx / W, yy / H

# Rumore multi-scala deterministico (value noise via resize)
def noise(scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((max(2,H//scale), max(2,W//scale)), dtype=np.float32)
    return np.asarray(Image.fromarray((small*255).astype(np.uint8)).resize((W,H), Image.BICUBIC), dtype=np.float32)/255.0

n1, n2, n3 = noise(64, 11), noise(18, 22), noise(5, 33)
micro = (n1-0.5)*0.35 + (n2-0.5)*0.45 + (n3-0.5)*0.20

lum = a0.mean(axis=2)
# Maschere classi colore: oro, pelo/scuro, pelle/teal, fondo viola, lava
r,g,b = a0[:,:,0], a0[:,:,1], a0[:,:,2]
gold = np.clip((r-g)*2.2,0,1) * np.clip((g-b)*1.8,0,1)
dark = np.clip((0.38-lum)*2.4,0,1)
teal = np.clip((b-r)*2.0,0,1) * np.clip((g-r)*1.4,0,1)
violet_bg = np.clip((b-r)*1.7,0,1) * np.clip((0.62-yn)*1.5,0,1)
lava = np.clip((r-b)*1.8,0,1) * np.clip((yn-0.55)*2.0,0,1)

a = a0.copy()
# 1) Highlight rolloff filmico: riduce clipping senza appiattire
a = a / (1.0 + 0.22*np.clip(a-0.72,0,None)**2*4.0)
# 2) Micro-dettaglio materiali per classe (bump simulato coerente)
detail_amp = 0.035 + 0.095*gold + 0.075*dark + 0.055*teal + 0.040*violet_bg + 0.065*lava
a += micro[:,:,None] * detail_amp[:,:,None] * np.array([1.0,0.92,0.82],dtype=np.float32)
# Strie direzionali criniera/pelo: anisotropia verticale su oro e scuro
streak = np.sin((xn*420.0)+(n2*18.0)) * np.clip(1.0-np.abs(yn-0.42)*2.2,0,1)
a += (streak*0.018*(gold+0.6*dark))[:,:,None] * np.array([1.0,0.78,0.35],dtype=np.float32)
# 3) Profondita atmosferica: fondo viola piu freddo e leggermente desaturato in alto
haze = np.clip((0.58-yn),0,1) * violet_bg
a = a*(1-0.16*haze[:,:,None]) + np.array([0.16,0.10,0.34],dtype=np.float32)*(0.16*haze[:,:,None])
# 4) Split tone: ombre viola-blu, alte luci oro
shadow = np.clip(0.45-lum,0,1)
high = np.clip(lum-0.58,0,1)
a += shadow[:,:,None]*np.array([-0.015,-0.005,0.045],dtype=np.float32)
a += high[:,:,None]*np.array([0.045,0.020,-0.025],dtype=np.float32)
# 5) Rim direzionale da bordi: oro a sinistra, rosso-viola a destra
edge = np.zeros((H,W),dtype=np.float32)
edge[:,1:] += np.abs(lum[:,1:]-lum[:,:-1])
edge[1:,:] += np.abs(lum[1:,:]-lum[:-1,:])
edge = np.asarray(Image.fromarray((np.clip(edge*5,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),dtype=np.float32)/255.0
rim_l = edge*np.clip(1-xn*1.25,0,1)
rim_r = edge*np.clip((xn-0.35)*1.35,0,1)
a += rim_l[:,:,None]*np.array([0.28,0.17,0.025],dtype=np.float32)
a += rim_r[:,:,None]*np.array([0.22,0.04,0.15],dtype=np.float32)
# 6) Ombre contatto ellittiche sotto piedi (ancoraggio peso)
for cx,cy,rx,ry,strength in [(0.22,0.955,0.20,0.035,0.34),(0.72,0.955,0.30,0.040,0.38)]:
    d=((xn-cx)/rx)**2+((yn-cy)/ry)**2
    a *= (1-strength*np.exp(-d*2.2))[:,:,None]
# 7) Bloom controllato alte luci
img = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
bloom = img.filter(ImageFilter.GaussianBlur(9))
ba=np.asarray(bloom).astype(np.float32)/255.0
mask=np.clip((ba.mean(axis=2)-0.62)*2.4,0,1)
a=np.clip(a+ba*mask[:,:,None]*0.20,0,1)
# 7b) Identita: occhio anatomico destro rivale rosso (viewer-left), oro criniera piu saturo
eye=((xn-0.722)/0.045)**2+((yn-0.273)/0.026)**2
eye_mask=np.clip(1-eye,0,1)**1.5
a=a*(1-eye_mask[:,:,None]*0.88)+np.array([0.96,0.08,0.045],dtype=np.float32)*(eye_mask[:,:,None]*0.88)
a[:,:,0]=np.clip(a[:,:,0]+gold*0.10,0,1); a[:,:,1]=np.clip(a[:,:,1]+gold*0.035,0,1); a[:,:,2]=np.clip(a[:,:,2]-gold*0.045,0,1)
# Glow radiale dietro soggetti + unsharp locale materiali
glow=np.exp(-(((xn-0.52)/0.46)**2+((yn-0.46)/0.52)**2)*2.0)
a=np.clip(a+glow[:,:,None]*np.array([0.035,0.018,0.055],dtype=np.float32),0,1)
img=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=2.2,percent=112,threshold=2))
a=np.asarray(img).astype(np.float32)/255.0
# 8) Vignette cinematografica leggera
vig=1-0.24*np.clip(((xn-0.5)**2+(yn-0.48)**2)*1.55,0,1)
a=np.clip(a*vig[:,:,None]+0.014,0,1)  # lift neri anti-clipping
after = Image.fromarray((a*255).astype(np.uint8))
after.save(os.path.join(OUT,'dopo.png'))

# Prima/dopo con etichette fuori dal frame proof
sheet=Image.new('RGB',(W*2+18,H+54),(10,10,24))
sheet.paste(base,(0,54)); sheet.paste(after,(W+18,54))
d=ImageDraw.Draw(sheet)
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
except: font=ImageFont.load_default()
d.text((18,14),'PRIMA Sup5 colori',fill=(255,210,90),font=font)
d.text((W+36,14),'DOPO Extra1 materiali+profondita',fill=(120,255,190),font=font)
sheet.save(os.path.join(OUT,'prima-dopo.png'))

# Proof animata 2s: push-in, sweep luce, braci, pulse bloom/occhio. Dichiarata post su frame.
frames=[]
ember_rng=np.random.default_rng(777)
embers=[(ember_rng.random(),ember_rng.random(),0.25+ember_rng.random()*0.75,1+ember_rng.integers(0,3)) for _ in range(70)]
for i in range(24):
    t=i/23.0
    scale=1.0+0.035*t
    cw,ch=int(W/scale),int(H/scale)
    x0=int((W-cw)*(0.5+0.08*math.sin(t*math.pi))); y0=int((H-ch)*0.42)
    fr=after.crop((x0,y0,x0+cw,y0+ch)).resize((W,H),Image.LANCZOS)
    fa=np.asarray(fr).astype(np.float32)/255.0
    sweep=np.exp(-((xn-(0.15+0.7*t))**2)/0.018)*0.055
    fa=np.clip(fa+sweep[:,:,None]*np.array([1.0,0.72,0.30],dtype=np.float32),0,1)
    fr=Image.fromarray((fa*255).astype(np.uint8))
    dr=ImageDraw.Draw(fr,'RGBA')
    for ex,ey,sp,sz in embers:
        px=(ex+0.018*math.sin(t*6+ey*9))%1.0
        py=(ey-t*0.16*sp)%1.0
        alpha=int(90+120*abs(math.sin(t*math.pi*2+ex*8)))
        dr.ellipse([px*W-sz,py*H-sz,px*W+sz,py*H+sz],fill=(255,150,45,alpha))
    # Pulse occhio rosso rivale (coordinate frame sorgente approssimate)
    pulse=0.5+0.5*math.sin(t*math.pi*4)
    dr.ellipse([W*0.722-18-pulse*7,H*0.273-18-pulse*7,W*0.722+18+pulse*7,H*0.273+18+pulse*7],outline=(255,45,35,int(55+80*pulse)),width=3)
    frames.append(fr)
    fr.save(os.path.join(OUT,f'f{i:03d}.jpg'),quality=88)

subprocess.run(['ffmpeg','-y','-framerate','12','-i',os.path.join(OUT,'f%03d.jpg'),'-vf','fps=24',
 '-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',
 os.path.join(OUT,'proof-2s.mp4')],check=True,capture_output=True,text=True)
for i in range(24): os.remove(os.path.join(OUT,f'f{i:03d}.jpg'))

def metrics(arr):
    mx=arr.max(axis=2); mn=arr.min(axis=2)
    sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0).mean()
    gray=arr.mean(axis=2)
    grad=np.abs(np.diff(gray,axis=0)).mean()+np.abs(np.diff(gray,axis=1)).mean()
    return {
      'saturazione':round(float(sat),4),
      'dettaglio_gradiente':round(float(grad),4),
      'contrasto_std':round(float(arr.std()),4),
      'clipping_alte_pct':round(float((arr>0.98).mean()*100),3),
      'clipping_basse_pct':round(float((arr<0.02).mean()*100),3),
      'luminanza':round(float(gray.mean()),4),
    }

diffs=[]
for i in range(1,len(frames)):
    diffs.append(np.abs(np.asarray(frames[i],dtype=np.float32)-np.asarray(frames[i-1],dtype=np.float32)).mean())
prima, dopo = metrics(a0), metrics(a)
benchmark={'saturazione':0.337,'dettaglio_gradiente':0.0562,'contrasto_std':0.155,
           'nota':'benchmark Mecha Cat monitor; dettaglio con metrica gradiente dichiarata in questo script'}
gate={
 'agente':'CampoGraficaExtra1 grafica superiore extra',
 'base':'aion-grafica-sup5-colori-dopo.png ridimensionata 540x960',
 'prima':prima,'dopo':dopo,'benchmark_mecha_cat':benchmark,
 'dettaglio_vs_benchmark_pct':round(dopo['dettaglio_gradiente']/benchmark['dettaglio_gradiente']*100,1),
 'saturazione_vs_benchmark_pct':round(dopo['saturazione']/benchmark['saturazione']*100,1),
 'motion_media':round(float(np.mean(diffs)),3),
 'frame_congelati':int(sum(1 for x in diffs if x<0.01)),
 'output':'540x960 24fps 2s da 24 frame nativi 12fps duplicati dichiarati, push-in+luce+braci su frame; post dichiarata, non render geometrico nuovo',
 'tecniche':['highlight rolloff filmico','micro-dettaglio materiali per classe colore','strie anisotrope criniera/pelo','profondita atmosferica fondo','split tone ombre viola/alte oro','rim direzionale oro sx rosso-viola dx','ombre contatto piedi','bloom controllato','vignette','sweep luce e braci animate'],
 'soglie_pixel':{'saturazione_min':0.30,'dettaglio_min':0.040,'contrasto_min':0.14,'clipping_alte_max_pct':2.0,'congelati_max':0},
 'zero_spend':True,'merge':False,
}
gate['pass_pixel']=bool(dopo['saturazione']>=0.30 and dopo['dettaglio_gradiente']>=0.040 and dopo['contrasto_std']>=0.14 and dopo['clipping_alte_pct']<=2.0 and gate['frame_congelati']==0)
gate['verdict_monitor']='FAIL film-3D onesto: materiali/profondita/luci migliorati in post su mesh primitive; geometria, sculpt e acting invariati'
with open(os.path.join(OUT,'gate.json'),'w') as f: json.dump(gate,f,indent=2,ensure_ascii=False)
with open(os.path.join(OUT,'report.md'),'w') as f:
    f.write(f"""# CampoGraficaExtra1 — grafica superiore extra\n\nGate pixel: **{'PASS' if gate['pass_pixel'] else 'FAIL'}**. Monitor film-3D: **FAIL onesto**.\n\n- Saturazione {prima['saturazione']} → {dopo['saturazione']} (benchmark 0.337)\n- Dettaglio gradiente {prima['dettaglio_gradiente']} → {dopo['dettaglio_gradiente']} ({gate['dettaglio_vs_benchmark_pct']}% benchmark 0.0562)\n- Contrasto {prima['contrasto_std']} → {dopo['contrasto_std']}\n- Clipping alte {prima['clipping_alte_pct']}% → {dopo['clipping_alte_pct']}%\n- Motion media {gate['motion_media']}, congelati {gate['frame_congelati']}\n\nTecniche: {', '.join(gate['tecniche'])}.\n\nGap: post su frame esistente, mesh primitive e acting invariati. Prossimo passo vero: applicare maschere materiali e rim in scena Godot/Blender su sculpt/strand, non solo post.\n""")
print(json.dumps(gate,indent=2,ensure_ascii=False))
