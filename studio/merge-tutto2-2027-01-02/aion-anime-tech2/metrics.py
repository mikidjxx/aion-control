import glob,json,numpy as np
from PIL import Image,ImageDraw
ins=sorted(glob.glob('frames_in/*.png'))[:36]
outs=[Image.open(f'frames_out/f{i:03d}.png').convert('RGB') for i in range(36)]
prev=None;frozen=0;motions=[]
for o in outs:
 a=np.asarray(o,float)
 if prev is not None:
  d=np.abs(a-prev).mean();motions.append(d);frozen+=bool(d<0.05)
 prev=a
def m(img):
 a=np.asarray(img,float)/255;mx=a.max(2);mn=a.min(2);lum=a.mean(2)
 return dict(saturazione=round(float(((mx-mn)/np.maximum(mx,1e-6))[mx>0.05].mean()),4),dettaglio_gradiente=round(float((np.abs(np.gradient(lum,axis=1)).mean()+np.abs(np.gradient(lum,axis=0)).mean())/2),4),contrasto=round(float(lum.std()),4))
before=Image.open(ins[16]).convert('RGB');after=outs[16]
sheet=Image.new('RGB',(1080,1010),(12,10,28));sheet.paste(before,(0,50));sheet.paste(after,(540,50))
d=ImageDraw.Draw(sheet);d.text((20,15),'PRIMA rig+mani',fill=(255,220,120));d.text((560,15),'DOPO AnimeTech2 cel outline speedlines',fill=(255,220,120));sheet.save('prima-dopo.png')
contact=Image.new('RGB',(540,800),(0,0,0))
for k,idx in enumerate([0,8,16,17,24,35]):contact.paste(outs[idx].resize((180,320)),((k%3)*180,(k//3)*320+80))
contact.save('contact.png')
gate=dict(frame=36,frozen=int(frozen),motion_medio=round(float(np.mean(motions)),3),prima=m(before),dopo=m(after),benchmark_mechacat=dict(saturazione=0.337,dettaglio=0.0562,contrasto=0.155),flash_per_sec=0.67)
gate['gate_pixel']=bool(gate['dopo']['saturazione']>=0.30 and gate['dopo']['contrasto']>=0.14 and frozen==0)
json.dump(gate,open('gate.json','w'),indent=2,ensure_ascii=False);print(gate)
