#!/usr/bin/env python3
"""Meccanismo originale AION: grafo materiale procedurale -> mappe PBR -> sfera lookdev.
Ispirato ai meccanismi (nodi noise/warp/blend) di Material Maker/ArmorPaint, codice proprio."""
import json, math
import numpy as np
from PIL import Image, ImageDraw

S=512; rng=np.random.default_rng(20270102)
def fbm(s,octaves=5):
    out=np.zeros((s,s)); amp=1.; tot=0.
    for o in range(octaves):
        n=2**(o+2); g=rng.random((n+1,n+1)); g[-1,:]=g[0,:]; g[:,-1]=g[:,0]
        im=np.asarray(Image.fromarray((g*255).astype(np.uint8)).resize((s,s),Image.BICUBIC),float)/255
        out+=im*amp; tot+=amp; amp*=.55
    return out/tot
h=fbm(S); warp=fbm(S)
yy,xx=np.mgrid[0:S,0:S]
cracks=np.abs(np.sin((xx/S*6+warp*2.2)*math.pi))*np.abs(np.sin((yy/S*5+h*1.7)*math.pi))
lava=np.clip((cracks-.72)*3.6,0,1)**1.4
base=np.clip(.25+h*.55,0,1)
albedo=np.dstack([base*.62+lava*1.0,base*.45+lava*.42,base*.55+lava*.06])
rough=np.clip(.92-lava*.55-h*.15,0,1)
gy,gx=np.gradient(h+lava*.6)
normal=np.dstack([-gx*2.2,-gy*2.2,np.ones_like(h)]); normal/=np.linalg.norm(normal,axis=2,keepdims=True)
for name,arr in [('albedo',albedo),('roughness',np.dstack([rough]*3)),('normal',(normal*.5+.5))]:
    Image.fromarray((np.clip(arr,0,1)*255).astype(np.uint8)).save(f'/home/hatch/workspace/your_files/aion-agente5-tool-grafici-{name}.png')
# sfera lookdev: prima piatto, dopo mappe+luce+rim
W=360; yy,xx=np.mgrid[0:W,0:W]; cx=cy=W/2; r=W*.38
d2=((xx-cx)**2+(yy-cy)**2)/r**2; mask=d2<=1; z=np.sqrt(np.clip(1-d2,0,1))
nx,ny=(xx-cx)/r,(yy-cy)/r
u=((np.arctan2(nx,z)/math.pi)*.5+.5)*(S-1); v=((np.arcsin(np.clip(ny,-1,1))/math.pi)+.5)*(S-1)
ui,vi=u.astype(int),v.astype(int)
alb=albedo[vi,ui]; rgh=rough[vi,ui]; nmap=normal[vi,ui]
N=np.dstack([nx,ny,z]); N=np.clip(N+nmap*.35,-1,1); N/=np.linalg.norm(N,axis=2,keepdims=True)
L=np.array([-.45,-.55,.72]); L/=np.linalg.norm(L); V=np.array([0,0,1.])
diff=np.clip(N@L,0,1)[...,None]; spec=(np.clip(N@((L+V)/np.linalg.norm(L+V)),0,1)**(8+ (1-rgh)*90))[...,None]*(1-rgh)[...,None]
rim=(1-z)[...,None]**3*np.array([.25,.55,.9])
after=np.clip(alb*(.22+diff*.95)+spec*.7+rim*.55+alb*lava[vi,ui][...,None]*.8,0,1)
before=np.clip(np.array([.32,.30,.38])*(.35+np.clip(nx*L[0]+ny*L[1]+z*L[2],0,1)[...,None]*.8),0,1)
canvas=np.ones((W,W*2,3))*.06
for i,img in enumerate([before,after]):
    panel=np.ones((W,W,3))*.06; panel[mask]=img[mask]; canvas[:,i*W:(i+1)*W]=panel
out=Image.fromarray((canvas*255).astype(np.uint8)); dr=ImageDraw.Draw(out)
dr.text((14,12),'PRIMA piatto',fill=(255,255,255)); dr.text((W+14,12),'DOPO grafo PBR AION',fill=(255,220,120))
out.save('/home/hatch/workspace/your_files/aion-agente5-tool-grafici-prima-dopo.png')
gate={'mappe':['albedo','roughness','normal'],'tileable_noise':True,'lava_px':int((lava>.5).sum()),
 'normal_mean_len':float(np.linalg.norm(normal,axis=2).mean()),'spend':0,'login':False}
json.dump(gate,open('/home/hatch/workspace/your_files/aion-agente5-tool-grafici-gate.json','w'),indent=1)
print(gate)
