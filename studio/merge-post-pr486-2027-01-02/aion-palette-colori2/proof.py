import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette_colori2 import PALETTES, IDENTITA, ROLES, genera_varianti, lerp_palette, valida, export_json, export_css

D = os.path.dirname(os.path.abspath(__file__))
W,H = 540,960
rng = np.random.default_rng(20270102)
STARS = rng.uniform(0,1,(140,3)); EMBERS = rng.uniform(0,1,(90,3)); CROWD = rng.uniform(0,1,(260,3)); SPECK = rng.uniform(0,1,(2600,3))

def grad(pal,w,h):
    a=np.array(pal['cielo_alto'],float); b=np.array(pal['cielo_basso'],float)
    t=np.linspace(0,1,h)[:,None,None]
    return np.repeat(a[None,None,:]*(1-t)+b[None,None,:]*t,w,axis=1)

def scena(pal,t=0.0,bob=0):
    img=Image.fromarray(grad(pal,W,H).astype(np.uint8)); d=ImageDraw.Draw(img,'RGBA')
    C=lambda r,a=255: tuple(int(v) for v in pal[r])+(a,)
    I=lambda k,a=255: IDENTITA[k]+(a,)
    # stelle + luna
    for x,y,s in STARS: d.ellipse([x*W,y*420,x*W+2+s*2,y*420+2+s*2],fill=C('luce',170))
    d.ellipse([410,60,490,140],fill=C('luce')); d.ellipse([425,72,478,128],fill=C('cielo_basso',90))
    # aurora bande
    for k in range(3):
        pts=[(x,150+k*26+28*math.sin(x/90+t*2+k)) for x in range(0,W+40,40)]
        d.line(pts,fill=C('acqua',70),width=14)
    # vulcani fondo
    d.polygon([(0,520),(150,250),(300,520)],fill=C('fondo'))
    d.polygon([(240,520),(400,300),(540,520)],fill=C('ombra'))
    for cx,cy in [(150,250),(400,300)]:
        d.polygon([(cx-30,cy+34),(cx-14,cy+8),(cx+14,cy+8),(cx+30,cy+34),(cx+12,cy+52),(cx-12,cy+52)],fill=C('accento'))
        for k in range(5):
            x=cx-40+k*20; d.line([(cx,cy+20),(x,cy+150+((k*37)%60))],fill=C('accento',200),width=4)
    # tribune + pubblico
    d.rectangle([0,500,W,600],fill=C('ombra'))
    for x,y,s in CROWD:
        col=[C('accento'),C('luce'),C('acqua'),C('cielo_basso')][int(s*4)%4]
        yy=515+y*70+3*math.sin(t*6+x*20)
        d.ellipse([x*W,yy,x*W+7,yy+7],fill=col)
    d.rectangle([0,596,W,604],fill=C('luce'))
    # fossato acqua + 1 megalodonte
    d.rectangle([0,604,W,700],fill=C('acqua'))
    for k in range(26):
        y=612+k*3.4; x=(k*67+t*40)%W
        d.line([(x,y),(x+46,y)],fill=C('luce',110),width=2)
    fx=250+60*math.sin(t*1.4)
    d.polygon([(fx,668),(fx+26,624),(fx+52,668)],fill=C('ombra'))
    d.arc([fx-30,650,fx+82,690],0,180,fill=C('luce',160),width=3)
    # piattaforma basalto + crepe lava + anello oro
    d.polygon([(30,960),(90,700),(450,700),(510,960)],fill=C('piattaforma'))
    d.ellipse([70,690,470,770],outline=C('luce'),width=6)
    for k in range(14):
        x=90+k*27; d.line([(x,760),(x-18+((k*29)%36),960)],fill=C('ombra',170),width=3)
        d.line([(x+8,780),(x+2,900)],fill=C('accento',220),width=2)
    # ombre contatto
    d.ellipse([95,862+bob,225,892+bob],fill=(0,0,0,90)); d.ellipse([315,848,475,884],fill=(0,0,0,90))
    # AION sinistra 2.6m: criniera, testa squalo, smoking, cravatta oro, 1 dente oro
    ay=560+bob
    for k in range(16):
        a=k/16*2*math.pi; x=160+62*math.cos(a); y=ay+52+62*math.sin(a)
        d.polygon([(160,ay+52),(x,y),(160+40*math.cos(a+.4),ay+52+40*math.sin(a+.4))],fill=I('aion_criniera' if k%2 else 'aion_criniera_scura'))
    d.polygon([(118,ay+96),(202,ay+96),(216,ay+300),(104,ay+300)],fill=I('aion_smoking'))
    d.polygon([(146,ay+96),(174,ay+96),(160,ay+190)],fill=I('denti'))
    d.polygon([(154,ay+104),(166,ay+104),(164,ay+176),(160,ay+196),(156,ay+176)],fill=I('aion_oro'))
    d.ellipse([116,ay+6,204,ay+104],fill=I('aion_pelle'))
    d.polygon([(196,ay+40),(238,ay+58),(196,ay+76)],fill=I('aion_pelle'))  # muso
    d.ellipse([132,ay+56,196,ay+100],fill=I('aion_pancia'))
    d.ellipse([168,ay+30,184,ay+48],fill=(10,10,20,255)); d.ellipse([173,ay+34,179,ay+41],fill=I('denti'))
    d.arc([150,ay+52,222,ay+96],10,120,fill=(10,10,20,255),width=4)
    for k in range(5): d.polygon([(176+k*9,ay+76),(181+k*9,ay+76),(178+k*9,ay+90)],fill=I('aion_oro' if k==2 else 'denti'))
    d.line([(118,ay+130),(76,ay+210)],fill=I('aion_smoking'),width=24)
    d.line([(202,ay+130),(246,ay+190)],fill=I('aion_smoking'),width=24)
    d.ellipse([62,ay+198,92,ay+228],fill=I('aion_pelle')); d.ellipse([232,ay+178,262,ay+208],fill=I('aion_pelle'))
    # RIVALE destra 4.2m gorilla: pelo, petto, occhio destro rosso, sinistro cicatrice
    ry=430
    d.ellipse([318,ry+90,472,ry+430],fill=I('rivale_pelo'))
    d.ellipse([352,ry+170,438,ry+330],fill=I('rivale_petto'))
    d.ellipse([338,ry,452,ry+150],fill=I('rivale_pelo'))
    d.ellipse([360,ry+62,430,ry+140],fill=I('rivale_petto'))
    d.ellipse([404,ry+52,422,ry+72],fill=I('rivale_occhio'))       # destro rosso
    d.line([(362,ry+52),(380,ry+72)],fill=(20,12,10,255),width=5) # cicatrice sinistra
    d.arc([372,ry+96,424,ry+136],20,160,fill=(20,12,10,255),width=5)
    for k in range(4): d.polygon([(384+k*11,ry+122),(390+k*11,ry+122),(387+k*11,ry+108)],fill=I('denti'))
    d.line([(330,ry+170),(292,ry+330)],fill=I('rivale_pelo'),width=44)
    d.line([(460,ry+170),(498,ry+320)],fill=I('rivale_pelo'),width=44)
    d.ellipse([272,ry+316,316,ry+356],fill=I('rivale_petto')); d.ellipse([478,ry+306,522,ry+346],fill=I('rivale_petto'))
    for k in range(10):
        y=790+k*18; d.line([(60,y),(480,y-14)],fill=C('ombra',140),width=2)
    for k in range(46):
        x=326+(k*37)%140; y=ry+110+(k*53)%300
        d.line([(x,y),(x+6,y+22)],fill=(70,58,50,170),width=2)
    for k in range(30):
        a=k/30*2*math.pi
        d.line([(160+34*math.cos(a),ay+52+34*math.sin(a)),(160+66*math.cos(a),ay+52+66*math.sin(a))],fill=I('aion_criniera_scura',190),width=2)
    for k in range(60):
        x=(k*89)%W; y=606+(k*41)%90
        d.line([(x,y),(x+14,y)],fill=C('luce',150),width=2)
    for x,y,s in SPECK:
        yy=430+y*520; col=[C('ombra',120),C('luce',90),C('accento',110),C('acqua',100)][int(s*4)%4]
        d.rectangle([x*W,yy,x*W+3,yy+3],fill=col)
    # braci
    for x,y,s in EMBERS:
        yy=(y*H - t*60*(0.5+s))%H
        d.ellipse([x*W,yy,x*W+3+s*4,yy+3+s*4],fill=C('accento',200))
    # grana in scena
    arr=np.asarray(img).astype(float)
    arr+=rng.normal(0,4,arr.shape)
    return Image.fromarray(np.clip(arr,0,255).astype(np.uint8))

def metriche(img):
    a=np.asarray(img).astype(float)/255
    mx=a.max(2); mn=a.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0).mean()
    lum=a@np.array([.2126,.7152,.0722])
    det=(np.abs(np.diff(lum,axis=0)).mean()+np.abs(np.diff(lum,axis=1)).mean())/2
    return float(sat),float(det),float(lum.std())

names=list(PALETTES)
# PRIMA: una sola palette piatta desaturata
base=scena(PALETTES['arena-notte'],0.3)
g=np.asarray(base.convert('L'))
prima=Image.fromarray(np.stack([g]*3,2)).filter(ImageFilter.GaussianBlur(2))
# DOPO: griglia 6 palette
sel=['arena-notte','aurora-boreale','tramonto-oro','citta-neon','ghiaccio-artico','caramella-pop']
tiles=[scena(PALETTES[n],0.3+i*0.4).resize((270,480)) for i,n in enumerate(sel)]
grid=Image.new('RGB',(810,960))
for i,tl in enumerate(tiles): grid.paste(tl,((i%3)*270,(i//3)*480))
pd=Image.new('RGB',(1350,960)); pd.paste(prima,(0,0)); pd.paste(grid,(540,0))
pd.save(f'{D}/prima-dopo.png')
grid.save(f'{D}/contact.png')
# swatch sheet tutte le curate
sheet=Image.new('RGB',(8*90,24*36),(16,16,24)); sd=ImageDraw.Draw(sheet)
for i,(n,p) in enumerate(PALETTES.items()):
    for j,r in enumerate(ROLES):
        sd.rectangle([j*90,i*36,(j+1)*90,(i+1)*36],fill=tuple(int(v) for v in p[r]))
sheet.save(f'{D}/palette-sheet.png')
export_json(f'{D}/palette.json'); export_css(f'{D}/palette.css')

# video 2s: morph tra 4 palette, 48 frame nativi 24fps
seq=[PALETTES[n] for n in ['arena-notte','aurora-boreale','tramonto-oro','citta-neon','arena-notte']]
frames=[]
for f in range(48):
    u=f/48*4; k=min(3,int(u)); pal=lerp_palette(seq[k],seq[k+1],u-k)
    frames.append(scena(pal,f/24,bob=int(6*math.sin(f/48*2*math.pi))))
proc=subprocess.run(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-',
  '-f','lavfi','-i','sine=frequency=110:duration=2','-shortest','-c:v','libx264','-pix_fmt','yuv420p',
  '-c:a','aac','-af','loudnorm=I=-14:TP=-1','-movflags','+faststart',f'{D}/proof-2s.mp4'],
  input=b''.join(np.asarray(fr).tobytes() for fr in frames),capture_output=True)
assert proc.returncode==0, proc.stderr.decode()[-2000:]

var=genera_varianti()
valide={n:valida(p) for n,p in PALETTES.items()}
m_prima=metriche(prima); m_dopo=metriche(frames[12])
motion=float(np.mean([np.abs(np.asarray(frames[i],float)-np.asarray(frames[i-1],float)).mean() for i in range(1,48)]))
frozen=sum(1 for i in range(1,48) if np.array_equal(np.asarray(frames[i]),np.asarray(frames[i-1])))
bench={'saturazione':0.337,'dettaglio':0.0562,'contrasto':0.155}
gate={
 'palette_curate':len(PALETTES),'varianti_armoniche':len(var),'totale':len(PALETTES)+len(var),
 'ruoli_per_palette':len(ROLES),'palette_valide':sum(all(v.values()) for v in valide.values()),
 'prima':dict(zip(bench,map(lambda x:round(x,4),m_prima))),
 'dopo':dict(zip(bench,map(lambda x:round(x,4),m_dopo))),'benchmark_mecha_cat':bench,
 'soglie_monitor':{'saturazione':0.30,'dettaglio':0.025,'contrasto':0.14},
 'gate_pixel_pass':bool(m_dopo[0]>=0.30 and m_dopo[1]>=0.025 and m_dopo[2]>=0.14),
 'motion':round(motion,3),'frozen':int(frozen),'frame_nativi':48,'fps':24,'durata_s':2.0,
 'identita_fissa':True,'monitor_film3d':'FAIL (palette su proof stilizzata, niente sculpt/strand)'}
json.dump(gate,open(f'{D}/gate.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(gate,indent=1,ensure_ascii=False))
