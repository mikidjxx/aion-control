import numpy as np, json, os, subprocess
from PIL import Image, ImageFilter, ImageDraw
SRC=os.path.expanduser("~/workspace/your_files/aion-qualita1-shapekey-dettaglio-v009-frames")
OUT=os.path.expanduser("~/workspace/your_files/aion-dettagli-grafica1")
rng=np.random.default_rng(20270102)
def metrics(a):
    f=a.astype(np.float32)/255; mx=f.max(2); mn=f.min(2)
    sat=np.mean(np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0))
    g=f.mean(2); grad=np.mean(np.abs(np.diff(g,axis=1)))+np.mean(np.abs(np.diff(g,axis=0)))
    return dict(saturazione=round(float(sat),4),dettaglio_gradiente=round(float(grad),4),
      contrasto=round(float(g.std()),4),clipping_alte=round(float(np.mean(mx>0.98)),4))
def blur(a,r): return np.asarray(Image.fromarray(a).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
def detail(img,t):
    a=img.astype(np.float32); h,w,_=a.shape
    # multi-scale luminance detail (3 octaves), hue preserved multiplicative
    lum=a.mean(2,keepdims=True)
    det=np.zeros_like(lum)
    for r,amp in [(1.2,0.55),(3,0.35),(7,0.22)]:
        det+=(lum-blur(lum[:,:,0].astype(np.uint8),r)[:,:,None])*amp
    a*=np.clip(1+det/55,-0.45,0.65)+0.55  # gentle
    a=np.clip(a,0,255)
    # anisotropic streaks on warm classes (mane gold / fur brown): vertical-ish strands
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    warm=((r>90)&(r>g*1.25)&(g>b*1.15)&(np.arange(h)[:,None]<h*0.62)).astype(np.float32)
    yy,xx=np.mgrid[0:h,0:w]
    strand=np.sin((xx*1.7+np.sin(yy*0.05)*6+t*2))*0.5+np.sin(xx*0.43-yy*0.11)*0.5
    a*= (1+ (strand*warm*0.09)[:,:,None])
    micro=(rng.random((h,w))-0.5)*10*np.clip(1-np.abs(lum[:,:,0]-128)/128,0,1)
    a+=micro[:,:,None]
    # specular sparkle on highlights
    hi=np.clip((lum[:,:,0]-170)/85,0,1)
    spark=(rng.random((h,w))>0.997).astype(np.float32)*hi
    a+=spark[:,:,None]*np.array([60,50,30],np.float32)
    # rim light: edge glow gold left / red-violet right
    edge=np.abs(np.diff(lum[:,:,0],axis=1,prepend=lum[:,:1,0]))
    edge=np.clip(edge/40,0,1)
    left=np.linspace(1,0,w)[None,:]; right=1-left
    a[:,:,0]+=edge*(left*38+right*34); a[:,:,1]+=edge*left*24; a[:,:,2]+=edge*right*30
    # filmic rolloff + split tone viola ombre / oro alte
    f=np.clip(a/255,0,1); f=f*f*(3-2*f)*0.25+f*0.75
    sh=np.clip(1-f.mean(2,keepdims=True)*2,0,1); hi2=np.clip(f.mean(2,keepdims=True)*2-1,0,1)
    f+=sh*np.array([0.02,0.0,0.05])+hi2*np.array([0.05,0.03,-0.02])
    # vibrance selettiva, frena ciano
    mx=f.max(2,keepdims=True); mn=f.min(2,keepdims=True)
    cyan=((f[:,:,2]>f[:,:,0]*1.2)&(f[:,:,1]>f[:,:,0]*1.1))[:,:,None]
    vib=np.where(cyan,0.92,1.14)
    f=np.clip(f.mean(2,keepdims=True)+(f-f.mean(2,keepdims=True))*vib,0,1)
    out=(f*255).astype(np.uint8)
    # braci animate + vignetta
    im=Image.fromarray(out); d=ImageDraw.Draw(im,'RGBA')
    for i in range(70):
        x=(i*97+int(t*30*(1+i%5)))%w; y=h-((i*61+int(t*90*(1+i%3)))%h)
        s=1+i%3; d.ellipse([x-s,y-s,x+s,y+s],fill=(255,170,60,150))
    vig=np.asarray(Image.radial if False else Image.new('L',(w,h),0))
    yy2,xx2=np.mgrid[0:h,0:w]; dist=np.sqrt(((xx2-w/2)/(w/2))**2+((yy2-h/2)/(h/2))**2)
    out=np.clip(np.asarray(im).astype(np.float32)*(1-0.28*np.clip(dist-0.55,0,1)**2)[:,:,None],0,255)
    return out.astype(np.uint8)
frames=sorted(f for f in os.listdir(SRC) if f.endswith('.png'))[:12]
before=np.asarray(Image.open(os.path.join(SRC,frames[5])).convert('RGB').resize((540,960)))
outs=[]
for i,fn in enumerate(frames):
    im=np.asarray(Image.open(os.path.join(SRC,fn)).convert('RGB').resize((540,960)))
    outs.append(detail(im,i/12))
after=outs[5]
mb,ma=metrics(before),metrics(after)
diffs=[float(np.mean(np.abs(outs[i].astype(int)-outs[i-1].astype(int)))) for i in range(1,len(outs))]
gate=dict(benchmark_mechacat=dict(saturazione=0.337,dettaglio=0.0562,contrasto=0.155),
 prima=mb,dopo=ma,motion_media=round(float(np.mean(diffs)),3),congelati=int(sum(d<0.05 for d in diffs)),
 dettaglio_pct_benchmark=round(ma['dettaglio_gradiente']/0.0562*100,1),
 gate_pixel=bool(ma['saturazione']>=0.30 and ma['dettaglio_gradiente']>=0.025 and ma['contrasto']>=0.14),
 monitor_film3d=False,nota="dettagli amplificati in post su mesh primitive; semantico FAIL")
# prima/dopo + zoom crop dettaglio
pd=Image.new('RGB',(1080,1020),(18,14,34)); pd.paste(Image.fromarray(before),(0,60)); pd.paste(Image.fromarray(after),(540,60))
d=ImageDraw.Draw(pd); d.text((20,20),"PRIMA v009",fill=(255,220,120)); d.text((560,20),"DOPO dettagli amplificati",fill=(255,220,120))
pd.save(os.path.join(OUT,'prima-dopo.png'))
# video 24fps duplicazione dichiarata
tmp=os.path.join(OUT,'_f'); os.makedirs(tmp,exist_ok=True)
for i,o in enumerate(outs*2): Image.fromarray(o).save(os.path.join(tmp,f'{i:03d}.png'))
subprocess.run(['ffmpeg','-y','-framerate','24','-i',os.path.join(tmp,'%03d.png'),'-c:v','libx264','-pix_fmt','yuv420p',
 os.path.join(OUT,'proof-1s.mp4')],capture_output=True)
json.dump(gate,open(os.path.join(OUT,'gate.json'),'w'),indent=1,ensure_ascii=False)
print(json.dumps(gate,ensure_ascii=False))
