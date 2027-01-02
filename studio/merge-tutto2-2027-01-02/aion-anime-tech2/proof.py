import json, glob, numpy as np
from PIL import Image, ImageDraw
from anime_tech import anime_frame
ins = sorted(glob.glob('frames_in/*.png'))[:36]
outs=[]; prev=None; frozen=0; motions=[]
for i,p in enumerate(ins):
    img = Image.open(p).convert('RGB')
    # limited animation on twos: riusa posa pari, accent micro-zoom su dispari
    impact = i in (17, 29)  # picchi, 2 flash in 3s < 3/s
    fast = i in (10,11,22,23)
    out = anime_frame(img, t=i/12, impact=impact, fast=fast)
    out.save(f'frames_out/f{i:03d}.png'); outs.append(out)
    a=np.asarray(out,float)
    if prev is not None:
        d=np.abs(a-prev).mean(); motions.append(d)
        if d<0.05: frozen+=1
    prev=a
def metrics(img):
    a=np.asarray(img,float)/255; mx=a.max(2); mn=a.min(2)
    sat=((mx-mn)/np.maximum(mx,1e-6))[mx>0.05].mean()
    lum=a.mean(2); grad=np.abs(np.gradient(lum,axis=1)).mean()+np.abs(np.gradient(lum,axis=0)).mean()
    return dict(saturazione=round(float(sat),4), dettaglio_gradiente=round(float(grad/2),4), contrasto=round(float(lum.std()),4))
before=Image.open(ins[16]).convert('RGB'); after=outs[16]
sheet=Image.new('RGB',(1080,1010),(12,10,28))
sheet.paste(before,(0,50)); sheet.paste(after,(540,50))
d=ImageDraw.Draw(sheet); d.text((20,15),'PRIMA (rig+mani)',fill=(255,220,120)); d.text((560,15),'DOPO AnimeTech2 cel+outline+speedlines',fill=(255,220,120))
sheet.save('prima-dopo.png')
contact=Image.new('RGB',(540,960),(0,0,0))
for k,idx in enumerate([0,8,16,17,24,35]):
    contact.paste(outs[idx].resize((180,320)),((k%3)*180,(k//3)*320+160))
contact.save('contact.png')
gate=dict(frame=len(outs), frozen=frozen, motion_medio=round(float(np.mean(motions)),3),
 prima=metrics(before), dopo=metrics(after),
 benchmark_mechacat=dict(saturazione=0.337,dettaglio=0.0562,contrasto=0.155),
 flash_per_sec=round(2/3,2), invarianti='Aion sx/rivale dx ereditati da proof sorgente, niente testo aggiunto')
gate['gate_pixel']=bool(gate['dopo']['saturazione']>=0.30 and gate['dopo']['contrasto']>=0.14 and frozen==0)
json.dump(gate,open('gate.json','w'),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
