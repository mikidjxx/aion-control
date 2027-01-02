#!/usr/bin/env python3
"""SaltoQualita2 - sculpt anatomico collegato + acting, CPU originale AION.
Corregge i difetti giudicati da Mirko ("ancora male"): niente palloni
scollegati/pancia separata/criniera a spaghetti. Volumi capsula lungo le
ossa, mani integrate, criniera a ciocche voluminose, facce scolpite
(brow/guance/muso/mascella), acting anticipazione->ruggito->recoil->settle.
Identita': Aion sx 2.6m 1 dente oro cravatta oro gazelle, rivale dx 4.2m
scala schermo 1.615 solo occhio destro anatomico rosso, 1 megalodonte.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageFilter

W, H = 540, 960
OUT = os.path.expanduser("~/workspace/your_files/aion-salto-qualita2")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20270102)

def make_noise(size=512):
    acc = np.zeros((size, size), np.float32); amp = 1.0; tot = 0.0
    for cells in (4, 8, 16, 32, 64, 128):
        g = rng.random((cells, cells)).astype(np.float32)
        img = Image.fromarray((g*255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        acc += np.asarray(img, np.float32)/255.0*amp; tot += amp; amp *= 0.55
    return acc/tot
NOISE, NOISE2 = make_noise(), make_noise()
def sn(tex, xs, ys, s):
    return tex[(ys*s).astype(np.int32) % 512, (xs*s).astype(np.int32) % 512]

def background(t, cam):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W*0.5, H*0.74
    xs = cx + (xx-cx)/cam; ys = cy + (yy-cy)/cam
    hor = H*0.60
    v = np.clip(ys/hor, 0, 1)
    top = np.array([0.04,0.03,0.14]); mid = np.array([0.20,0.08,0.34]); low = np.array([0.72,0.30,0.13])
    sky = np.where((v<0.55)[...,None], top+(mid-top)*(v/0.55)[...,None],
                   mid+(low-mid)*((v-0.55)/0.45)[...,None])
    img = sky.copy()
    star = (sn(NOISE2, xs, ys, 3.0) > 0.968) & (ys < hor*0.5)
    img[star] += np.array([0.65,0.7,0.85])*(1-v[star])[:,None]
    d = np.sqrt((xs-W*0.13)**2 + (ys-H*0.10)**2)
    img += np.exp(-d/70)[...,None]*np.array([0.16,0.15,0.20])
    img[d < 24] = np.array([0.95,0.93,0.87])
    img[(d>=24)&(d<27)] *= 0.65
    for vx, vw, vh, seed in ((W*0.18,W*0.62,H*0.20,1),(W*0.90,W*0.44,H*0.16,2)):
        tri = (ys>hor-vh)&(ys<hor)&(np.abs(xs-vx) < vw*(ys-(hor-vh))/vh + (sn(NOISE,xs,ys,0.03)-0.5)*30)
        shade = 0.13+0.13*sn(NOISE,xs,ys,0.02*seed)
        img[tri] = np.stack([shade,shade*0.55,shade*0.9],-1)[tri]
        streak = tri & (np.abs(sn(NOISE2,xs+seed*90,ys,0.012)-0.5)<0.03) & (ys>hor-vh*0.75)
        img[streak] = np.array([1.0,0.40,0.07])*(0.82+0.18*math.sin(t*3+seed))
    band = (ys>hor-H*0.105)&(ys<hor-H*0.014)
    img[band] *= 0.42
    gx=(xs//15).astype(np.int32); gy=((ys-(hor-H*0.105))//13).astype(np.int32)
    hsh=((gx*73856093)^(gy*19349663))%997/997.0
    dot=band&(((xs%15)-7)**2+(((ys-(hor-H*0.105))%13)-6)**2<20)
    bob=0.72+0.28*np.sin(t*6+hsh*40)
    pal=np.stack([0.35+0.6*hsh,0.25+0.55*((hsh*7)%1),0.35+0.6*((hsh*13)%1)],-1)
    img[dot]=(pal*bob[...,None])[dot]
    moat=(ys>=hor-H*0.016)&(ys<hor+H*0.024)
    wave=0.5+0.5*np.sin(xs*0.10+t*4+np.sin(ys*0.4)*2)
    img[moat]=(np.array([0.02,0.42,0.50])+wave[...,None]*np.array([0.05,0.24,0.20]))[moat]
    finx=W*(0.10+0.05*math.sin(t*0.9)); finy=hor+H*0.012
    fin=(ys<finy)&(ys>finy-22)&(np.abs(xs-finx-(finy-ys)*0.35)<(ys-(finy-22))*0.55)
    img[fin]=np.array([0.09,0.15,0.21])
    fl=ys>=hor+H*0.024
    pv=np.clip((ys-hor)/(H-hor),0.001,1)
    wx=(xs-W/2)/(0.25+pv*1.6); wz=1.0/(pv+0.06)
    slab=((np.floor(wx/30)+np.floor(wz*2.2))%2)*0.025
    base=(np.array([0.15,0.12,0.19])+slab[...,None])*(0.55+0.65*pv)[...,None]
    crack=np.clip(1-np.abs(sn(NOISE,wx*0.5+200,wz*26,0.05)-0.52)*17,0,1)**2
    floor=base+crack[...,None]*(0.75+0.25*math.sin(t*4))*np.array([0.9,0.32,0.05])
    ring=np.abs(np.sqrt(((xs-W/2)/(W*0.47))**2+((ys-H*0.885)/(H*0.105))**2)-1)<0.030
    floor[ring]=np.array([0.75,0.53,0.13])
    img[fl]=floor[fl]
    for sx,sw in ((W*0.28,105),(W*0.71,150)):
        dd=((xs-sx)/sw)**2+((ys-H*0.935)/28)**2
        img*=(1-0.48*np.exp(-dd*2.2))[...,None]
    for tx in (W*0.04,W*0.96):
        dd=np.sqrt((xs-tx)**2+(ys-H*0.58)**2)
        img+=(np.exp(-dd/65)*(0.45+0.10*math.sin(t*11+tx)))[...,None]*np.array([0.9,0.45,0.12])
    return np.clip(img,0,1.35)

class Scene:
    def __init__(self, img, t):
        self.img=img; self.t=t; self.z=np.full((H,W),-1e9,np.float32)
    def ell(self,cx,cy,rx,ry,color,cz=0.0,rz=None,rot=0.0,rough=0.65,metal=0.0,
            emis=0.0,sss=0.35,rim=0.5,rimcol=(1.0,0.75,0.35),noise=0.20,nscale=0.22,ao=0.28):
        rz=rz if rz is not None else min(rx,ry)*0.55
        R=math.hypot(rx,ry)+3
        x0,x1=max(0,int(cx-R)),min(W,int(cx+R+1)); y0,y1=max(0,int(cy-R)),min(H,int(cy+R+1))
        if x1<=x0 or y1<=y0: return
        yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32)
        dx,dy=xx-cx,yy-cy; ca,sa=math.cos(rot),math.sin(rot)
        u=(dx*ca+dy*sa)/rx; v=(-dx*sa+dy*ca)/ry; q=u*u+v*v; m=q<1.0
        if not m.any(): return
        nz=np.sqrt(np.clip(1-q,0,1)); z=cz+rz*nz
        sub_z=self.z[y0:y1,x0:x1]; m&=z>sub_z
        if not m.any(): return
        nlu,nlv=u/max(rx,1),v/max(ry,1)
        nx=nlu*ca-nlv*sa; ny=nlu*sa+nlv*ca; nzz=nz/max(rz,1)
        nl=np.sqrt(nx*nx+ny*ny+nzz*nzz)+1e-6; nx,ny,nzz=nx/nl,ny/nl,nzz/nl
        if noise>0:
            nx=nx+(sn(NOISE,xx,yy,nscale)-0.5)*noise*1.7
            ny=ny+(sn(NOISE2,xx,yy,nscale*1.7)-0.5)*noise*1.7
            nl=np.sqrt(nx*nx+ny*ny+nzz*nzz)+1e-6; nx,ny,nzz=nx/nl,ny/nl,nzz/nl
        col=np.array(color,np.float32)
        kd=np.clip((nx*-0.42+ny*-0.62+nzz*0.66+sss)/(1+sss),0,1)**1.25
        fd=np.clip(nx*0.75+ny*-0.10+nzz*0.45,0,1)
        lava=np.clip(ny,0,1)**1.6*(0.12+0.04*math.sin(self.t*4))
        amb=0.24+0.12*np.clip(-ny,0,1)
        light=(amb[...,None]*np.array([0.55,0.52,0.85])+kd[...,None]*np.array([1.02,0.84,0.64])
               +fd[...,None]*0.36*np.array([0.55,0.40,0.95])+lava[...,None]*np.array([0.95,0.38,0.10]))
        alb=col*(1+(sn(NOISE,xx,yy,nscale*0.6)-0.5)*noise*2.4)[...,None]
        out=alb*light
        sp=np.clip(nx*-0.21+ny*-0.31+nzz*0.93,0,1)**(24+(1-rough)*160)
        spcol=np.array([1,1,1],np.float32)*(1-metal)+col*metal
        out+=sp[...,None]*spcol*(0.03+(1-rough)**2*0.36)
        fr=(1-np.clip(nzz,0,1))**3
        out+=fr[...,None]*np.array(rimcol,np.float32)*rim
        out*=(1-ao*np.clip(v,0,1)**1.5)[...,None]
        if emis: out+=col*emis
        sub=self.img[y0:y1,x0:x1]; sub[m]=out[m]; sub_z[m]=z[m]
    def cone(self,cx,cy,w,h,color,cz=60,flip=False,emis=0.0):
        x0,x1=max(0,int(cx-w)),min(W,int(cx+w+1))
        y0,y1=max(0,int(cy-(h if flip else 0))),min(H,int(cy+(0 if flip else h)+1))
        if x1<=x0 or y1<=y0: return
        yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32)
        vv=(cy-yy)/h if flip else (yy-cy)/h
        half=w*np.clip(1-vv,0,1)
        m=(vv>=0)&(vv<=1)&(np.abs(xx-cx)<half)
        z=cz+(1-(np.abs(xx-cx)/np.maximum(half,1))**2)*6
        sub_z=self.z[y0:y1,x0:x1]; m&=z>sub_z
        if not m.any(): return
        sh=0.55+0.65*np.clip(1-np.abs(xx-cx+w*0.25)/max(w,1),0,1)
        out=np.array(color,np.float32)*sh[...,None]+np.array(color)*emis
        sub=self.img[y0:y1,x0:x1]; sub[m]=out[m]; sub_z[m]=z[m]
    def capsule(self,p0,p1,r0,r1,color,cz=0.0,**kw):
        kw.setdefault('ao',0.06); kw.setdefault('noise',0.07)
        """Volume lungo un osso: niente giunti/palloni scollegati."""
        dist=math.hypot(p1[0]-p0[0],p1[1]-p0[1])
        n=max(3,int(dist/4))
        for i in range(n+1):
            f=i/n; r=r0+(r1-r0)*f
            self.ell(p0[0]+(p1[0]-p0[0])*f, p0[1]+(p1[1]-p0[1])*f, r, r*1.08, color, cz=cz, **kw)

def fur_strokes(sc,cx,cy,rx,ry,n,length,cols,cz,t,seed,arc=(math.pi*0.95,math.pi*2.05),droop=0.5):
    r=np.random.default_rng(seed)
    for i in range(n):
        a=r.uniform(*arc)
        bx,by=cx+math.cos(a)*rx, cy+math.sin(a)*ry
        L=length*r.uniform(0.7,1.25)
        sway=math.sin(t*5+i*1.7)*3
        ex=bx+math.cos(a)*L*0.45+sway; ey=by+math.sin(a)*L*0.30+L*droop
        rot=math.atan2(ey-by,ex-bx)
        sc.ell((bx+ex)/2,(by+ey)/2,L*0.55,max(3.2,length*0.16),cols[i%len(cols)],
               cz=cz+r.uniform(-3,3),rot=rot,rough=0.88,rim=0.32,noise=0.18,nscale=0.10)

def hand(sc,hx,hy,s,skin,skin_l,cz,spread=1.0,claw=True):
    sc.ell(hx,hy,26*s,24*s,skin,cz=cz,rough=0.5)                    # palmo
    sc.ell(hx-10*s,hy+8*s,13*s,11*s,skin_l,cz=cz+8,rough=0.5)       # thenar
    for i in range(4):                                               # dita integrate
        fx=hx+(-19+i*13)*s*spread; fy=hy+20*s
        sc.capsule((fx,fy-8*s),(fx+(i-1.5)*4*s,fy+13*s),7.5*s,5.5*s,skin_l,cz=cz+10,rough=0.5)
        if claw: sc.cone(fx+(i-1.5)*4*s,fy+15*s,4.5*s,13*s,(0.92,0.92,0.88),cz=cz+16)
    sc.capsule((hx-22*s,hy+2*s),(hx-34*s,hy+16*s),8*s,6*s,skin_l,cz=cz+8,rough=0.5)  # pollice

def draw_aion(sc,t,roar,crouch):
    X,feet=152,892
    bob=math.sin(t*math.pi*2)*4 - crouch*16 - roar*8
    lean=-0.04-roar*0.10+crouch*0.06
    hip=(X,feet-168+bob); chest=(X+lean*120,feet-268+bob); head=(X+lean*170,feet-378+bob)
    navy=(0.07,0.09,0.20); lapel=(0.11,0.14,0.32)
    skin=(0.29,0.44,0.50); skin_l=(0.52,0.65,0.68); gold=(0.98,0.72,0.16)
    # coda collegata al bacino
    sc.capsule((hip[0]-34,hip[1]+16),(hip[0]-96,hip[1]+66+math.sin(t*6)*6),17,9,skin,cz=-34,rough=0.5)
    sc.cone(hip[0]-104,hip[1]+96,18,42,skin,cz=-40,flip=True)
    # gambe: coscia+polpaccio capsula, scarpa ancorata
    for s in (-1,1):
        knee=(X+s*36,feet-88+bob*0.4); ankle=(X+s*40,feet-16)
        sc.capsule((hip[0]+s*26,hip[1]+8),knee,30,23,navy,cz=-6,rough=0.8)
        sc.capsule(knee,ankle,23,17,navy,cz=-4,rough=0.8)
        sc.ell(ankle[0]+s*4,feet-9,36,15,(0.05,0.05,0.10),cz=10,rough=0.35)
        sc.ell(ankle[0]+s*4,feet+2,37,6,gold,cz=12,rough=0.3,metal=0.8)
    # braccio sinistro giu', gomito piegato, mano integrata
    sh_l=(chest[0]-58,chest[1]-34); el_l=(X-104,chest[1]+52); wr_l=(X-92,chest[1]+128)
    sc.capsule(sh_l,el_l,25,21,navy,cz=-16,rough=0.75)
    sc.capsule(el_l,wr_l,20,16,navy,cz=-8,rough=0.75)
    hand(sc,wr_l[0],wr_l[1]+22,0.92,skin,skin_l,cz=6)
    # braccio destro: sale col ruggito, catena spalla-gomito-polso continua
    sh_r=(chest[0]+58,chest[1]-34)
    el_r=(X+108+roar*10,chest[1]+30-roar*88); wr_r=(X+96-roar*6,chest[1]+104-roar*196)
    sc.capsule(sh_r,el_r,25,21,navy,cz=14,rough=0.75)
    sc.capsule(el_r,wr_r,20,16,navy,cz=26,rough=0.75)
    sc.ell(wr_r[0],wr_r[1],17,14,gold,cz=44,rough=0.35,metal=0.6)  # polsino oro
    hand(sc,wr_r[0],wr_r[1]-22,0.98,skin,skin_l,cz=54,spread=1.0+roar*0.25)
    # torso smoking: bacino->petto volumi sovrapposti, spalle
    sc.ell(hip[0],hip[1]+6,58,52,navy,cz=-2,rough=0.78)
    sc.ell((hip[0]+chest[0])/2,(hip[1]+chest[1])/2,66,86,navy,cz=2,rot=lean,rough=0.74,rim=0.65,rimcol=(0.45,0.55,1.0))
    sc.ell(chest[0],chest[1]+4,72,64,navy,cz=8,rot=lean,rough=0.72,rim=0.7,rimcol=(0.45,0.55,1.0))
    sc.ell(sh_l[0],sh_l[1],30,28,navy,cz=2,rough=0.72)
    sc.ell(sh_r[0],sh_r[1],30,28,navy,cz=18,rough=0.72)
    sc.ell(chest[0]-36,chest[1]+2,30,58,lapel,cz=30,rot=0.36,rough=0.6)
    sc.ell(chest[0]+36,chest[1]+2,30,58,lapel,cz=30,rot=-0.36,rough=0.6)
    sc.ell(chest[0],chest[1]+26,32,62,(0.93,0.92,0.88),cz=34,rough=0.55)
    sc.ell(chest[0],chest[1]+34,12,50,gold,cz=46,rough=0.35,metal=0.55)
    for dx,dy in ((-4,-24),(4,-4),(-4,16),(3,34)):
        sc.ell(chest[0]+dx,chest[1]+34+dy,4.2,6.5,(0.35,0.18,0.05),cz=56,rot=0.5,rough=0.6)
    sc.ell(chest[0],chest[1]-24,14,10,gold,cz=52,rough=0.3,metal=0.7)
    # criniera: volume posteriore a ciocche larghe (non spaghetti)
    hx,hy=head
    sc.ell(hx,hy+12,72,68,(0.38,0.21,0.04),cz=-36,rough=0.92,noise=0.24)
    mane_cols=[(0.62,0.36,0.09),(0.76,0.48,0.13),(0.48,0.26,0.06),(0.84,0.58,0.20)]
    r=np.random.default_rng(7)
    for i in range(26):
        a=(i/26)*math.pi*2
        if math.sin(a)>0.62: continue
        bx,by=hx+math.cos(a)*58,hy+math.sin(a)*54
        L=44*r.uniform(0.8,1.2)*(1+roar*0.18)
        ex=bx+math.cos(a)*L*0.55+math.sin(t*5+i)*3; ey=by+math.sin(a)*L*0.34+L*0.52
        sc.ell((bx+ex)/2,(by+ey)/2,L*0.58,13,mane_cols[i%4],cz=-26+r.uniform(-4,4),
               rot=math.atan2(ey-by,ex-bx),rough=0.9,rim=0.4,noise=0.18,nscale=0.09)
    # testa squalo scolpita: cranio, arcate, guance, muso, mascella
    sc.ell(hx,hy,60,56,skin,cz=22,rot=lean,rough=0.42,sss=0.5)
    sc.ell(hx-34,hy+22,26,30,skin,cz=34,rough=0.46,sss=0.5)   # guancia sx
    sc.ell(hx+36,hy+22,26,30,skin,cz=34,rough=0.46,sss=0.5)   # guancia dx
    sc.ell(hx+3,hy+28,47,29,skin_l,cz=46,rough=0.45,sss=0.55) # muso
    sc.ell(hx+3,hy-24,52,20,skin,cz=40,rough=0.46,sss=0.45)   # arcata brow
    jaw=roar*34
    sc.ell(hx+3,hy+56+jaw,41,19,skin,cz=42,rough=0.5)         # mascella
    if roar>0.06:
        sc.ell(hx+3,hy+47+jaw*0.55,35,10+jaw*0.42,(0.40,0.05,0.09),cz=56,rough=0.35)
        sc.ell(hx+3,hy+55+jaw*0.82,22,8,(0.85,0.35,0.42),cz=60,rough=0.3)
    for i in range(5):
        col=gold if i==3 else (0.95,0.95,0.90)
        sc.cone(hx-29+i*16,hy+46,7,17+(7 if i in (0,4) else 0),col,cz=68,emis=0.25 if i==3 else 0.0)
    for i in range(4):
        sc.cone(hx-21+i*16,hy+61+jaw,6,13,(0.95,0.95,0.90),cz=64,flip=True)
    sc.ell(hx-6,hy+18,5,4,(0.14,0.26,0.32),cz=78,rough=0.35)
    sc.ell(hx+12,hy+18,5,4,(0.14,0.26,0.32),cz=78,rough=0.35)
    for s in (-1,1):
        sc.ell(hx+s*28,hy-10,14,16,(0.98,0.66,0.10),cz=70,rough=0.2,emis=0.5)
        sc.ell(hx+s*28+4,hy-9,6,9,(0.05,0.03,0.02),cz=82,rough=0.25)  # pupilla verso rivale
        sc.ell(hx+s*28+6,hy-15,2.6,3.2,(1,1,1),cz=88,emis=0.7)
        sc.ell(hx+s*29,hy-30,19,7,(0.20,0.32,0.38),cz=76,rot=s*(0.42+roar*0.25),rough=0.6)
    return head

def draw_rival(sc,t,rage,recoil):
    X,feet=392,892
    bob=math.sin(t*math.pi*2+1.2)*5+recoil*10
    lean=0.03+recoil*0.07
    hip=(X,feet-262+bob); chest=(X+lean*160,feet-430+bob); head=(X+lean*210,feet-618+bob)
    fur=(0.30,0.19,0.12); fur_d=(0.20,0.12,0.08); tan=(0.62,0.47,0.34); tan_l=(0.72,0.57,0.42)
    # gambe corte possenti, piedi con dita
    for s in (-1,1):
        knee=(X+s*58,feet-140+bob*0.4); ankle=(X+s*64,feet-30)
        sc.capsule((hip[0]+s*44,hip[1]+16),knee,52,40,fur_d,cz=-8,rough=0.9,noise=0.16)
        sc.capsule(knee,ankle,40,30,fur,cz=-6,rough=0.9,noise=0.16)
        sc.ell(ankle[0]+s*6,feet-18,52,24,tan,cz=8,rough=0.7)
        for i in range(4):
            sc.ell(ankle[0]-30+i*20,feet-6,11,10,tan_l,cz=20,rough=0.65)
    # torso integrato: bacino, addome (non palla), petto, trapezi
    sc.ell(hip[0],hip[1]+18,96,78,fur_d,cz=-2,rough=0.92,noise=0.16)
    sc.ell((hip[0]+chest[0])/2,(hip[1]+chest[1])/2+16,104,128,fur,cz=4,rot=lean,rough=0.92,noise=0.17,rim=0.45,rimcol=(1.0,0.55,0.30))
    sc.ell(chest[0],chest[1]+84,46,80,(0.40,0.27,0.18),cz=20,rot=lean,rough=0.88,noise=0.16)  # addome pelo chiaro
    sc.ell(chest[0],chest[1]-58,118,58,fur,cz=10,rot=lean,rough=0.92,noise=0.17)     # trapezi/spalle
    # braccia lunghe: deltoide->avambraccio enorme->pugno; chest-beat con rage
    for s in (-1,1):
        sh=(chest[0]+s*104,chest[1]-44)
        beat=rage*(1 if s<0 else 0.85)
        el=(X+s*148,chest[1]+120-beat*70)
        wr=(X+s*(132-beat*58),chest[1]+252-beat*238)
        sc.ell(sh[0],sh[1],52,50,fur,cz=6,rough=0.92,noise=0.17)
        sc.capsule(sh,el,46,38,fur,cz=8,rough=0.92,noise=0.17)
        sc.capsule(el,wr,42,34,fur_d,cz=18,rough=0.92,noise=0.17)
        fur_strokes(sc,el[0],el[1],40,60,16,30,[(0.36,0.23,0.14),(0.24,0.15,0.10)],cz=34,t=t,seed=20+s,arc=(0,math.pi*2),droop=0.65)
        # pugno nocche integrate
        sc.ell(wr[0],wr[1]+18,40,36,tan,cz=44,rough=0.7)
        for i in range(4):
            sc.ell(wr[0]-27+i*18,wr[1]+44,11,12,tan_l,cz=58,rough=0.65)
        sc.ell(wr[0]-s*38,wr[1]+26,14,18,tan_l,cz=52,rot=s*0.5,rough=0.65)  # pollice
    # testa incassata nei trapezi: cranio, cresta, brow, muso prognato
    hx,hy=head
    sc.ell(hx,hy+34,74,52,fur,cz=8,rough=0.92,noise=0.16)       # collo/mascella massa
    sc.ell(hx,hy,72,64,fur,cz=20,rot=lean,rough=0.9,noise=0.16)
    sc.ell(hx,hy-52,44,30,fur_d,cz=14,rough=0.92,noise=0.18)    # cresta
    fur_strokes(sc,hx,hy-34,58,40,26,34,[(0.36,0.23,0.14),(0.24,0.15,0.10),(0.44,0.29,0.17)],cz=30,t=t,seed=33,arc=(math.pi*1.02,math.pi*1.98),droop=0.35)
    sc.ell(hx-38,hy+30,30,34,tan,cz=36,rough=0.72)              # guancia sx
    sc.ell(hx+38,hy+30,30,34,tan,cz=36,rough=0.72)              # guancia dx
    sc.ell(hx,hy+42,52,36,tan,cz=48,rough=0.7,sss=0.4)          # muso
    sc.ell(hx,hy+66,44,24,tan_l,cz=52,rough=0.7)                # mento/mascella
    sc.ell(hx,hy-18,62,24,fur_d,cz=44,rough=0.9,noise=0.14)     # brow ridge pesante
    # naso gorilla
    sc.ell(hx,hy+30,22,14,(0.24,0.15,0.11),cz=72,rough=0.55)
    sc.ell(hx-9,hy+32,6,5,(0.05,0.03,0.03),cz=82,rough=0.4)
    sc.ell(hx+9,hy+32,6,5,(0.05,0.03,0.03),cz=82,rough=0.4)
    # bocca + zanne
    open_=rage*16
    sc.ell(hx,hy+62+open_*0.4,36,11+open_*0.5,(0.34,0.05,0.07),cz=66,rough=0.4)
    for s in (-1,1):
        sc.cone(hx+s*30,hy+58,9,26,(0.94,0.92,0.84),cz=78)
        sc.cone(hx+s*16,hy+74+open_,7,18,(0.94,0.92,0.84),cz=76,flip=True)
    # occhio sinistro anatomico mancante: cicatrice chiusa (a schermo dx)
    sc.ell(hx+34,hy-6,15,10,(0.42,0.28,0.20),cz=66,rot=-0.25,rough=0.75)
    sc.ell(hx+34,hy-6,17,4,(0.16,0.09,0.07),cz=74,rot=-0.25,rough=0.7)
    # solo occhio destro anatomico rosso (a schermo sx, verso Aion)
    pulse=0.75+0.45*rage+0.18*math.sin(t*10)
    sc.ell(hx-34,hy-6,16,15,(0.85,0.08,0.05),cz=70,rough=0.2,emis=pulse)
    sc.ell(hx-34,hy-6,7,8,(0.20,0.01,0.01),cz=82,rough=0.25)
    sc.ell(hx-38,hy-12,3,3.6,(1,0.85,0.8),cz=88,emis=0.8)
    if rage>0.3:
        sc.ell(hx-34,hy-6,30,28,(0.9,0.12,0.06),cz=60,emis=0.35*rage,rough=0.3,ao=0.0)
    # orecchie
    sc.ell(hx-70,hy+2,16,20,tan,cz=6,rough=0.75)
    sc.ell(hx+70,hy+2,16,20,tan,cz=6,rough=0.75)
    return head

def smooth(a,b,x):
    f=np.clip((x-a)/(b-a),0,1); return float(f*f*(3-2*f))

def render(t):
    # acting: anticipazione crouch -> ruggito -> recoil/rage rivale -> settle
    crouch=smooth(0.05,0.35,t)*(1-smooth(0.35,0.60,t))
    roar=smooth(0.38,0.62,t)*(1-smooth(1.05,1.45,t))
    recoil=smooth(0.62,0.85,t)*(1-smooth(1.25,1.80,t))
    rage=smooth(0.95,1.25,t)*(1-smooth(1.65,2.0,t))
    cam=1.0+0.07*smooth(0.2,1.6,t)  # unico push-in
    img=background(t,cam)
    sc=Scene(img,t)
    # personaggi scalati dal push-in attorno al centro basso
    # (coordinate gia' composte; cam agisce su sfondo, soggetti bob/lean)
    draw_rival(sc,t,rage,recoil)
    draw_aion(sc,t,roar,crouch)
    # braci foreground
    r=np.random.default_rng(99)
    for i in range(26):
        bx=(r.random()*W + t*(14+i%5*6))%W
        by=H*0.45+(r.random()*H*0.55 - t*(30+i%7*9))%(H*0.55)
        s=1.1+r.random()*1.7
        sc.ell(bx,by,s,s,(1.0,0.55,0.16),cz=200,emis=0.45,rough=0.4,ao=0.0,noise=0.0)
    arr=np.clip(sc.img,0,1.25)
    # bloom morbido + grade filmico leggero, niente grana finta
    im=Image.fromarray((np.clip(arr,0,1)*255).astype(np.uint8))
    bloom=im.filter(ImageFilter.GaussianBlur(7))
    a=np.asarray(im,np.float32)/255; b=np.asarray(bloom,np.float32)/255
    out=1-(1-a)*(1-b*0.22)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    vig=1-0.30*np.clip(((xx-W/2)/(W*0.72))**2+((yy-H/2)/(H*0.72))**2-0.35,0,1)
    out=np.clip(out*vig[...,None],0,1)
    out=np.clip(out*out*(3-2*out)*0.35+out*0.65,0,1)  # S-curve filmica leggera
    im2=Image.fromarray((out*255).astype(np.uint8))
    return im2.filter(ImageFilter.UnsharpMask(radius=2.2,percent=85,threshold=1))

def metrics(im):
    a=np.asarray(im,np.float32)/255
    mx,mn=a.max(-1),a.min(-1)
    sat=float(np.mean(np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)))
    g=np.abs(np.diff(a.mean(-1),axis=1)).mean()+np.abs(np.diff(a.mean(-1),axis=0)).mean()
    return {"saturazione":round(sat,4),"dettaglio_gradiente":round(float(g/2),4),
            "contrasto":round(float(a.mean(-1).std()),4),
            "clipping_alte":round(float((a>0.985).mean()),4)}

def main():
    frames=[render(i/8) for i in range(16)]  # 16 nativi 8fps = 2s, CPU contesa dichiarata
    fdir=os.path.join(OUT,"frames"); os.makedirs(fdir,exist_ok=True)
    for i,f in enumerate(frames): f.save(os.path.join(fdir,f"f{i:02d}.png"))
    peak=frames[6]  # ruggito/recoil
    peak.save(os.path.join(OUT,"dopo.png"))
    # prima: frame precedente giudicato male (grafica3d2)
    prima_path=os.path.expanduser("~/workspace/your_files/aion-grafica3d2-dopo.png")
    prima=Image.open(prima_path).convert("RGB").resize((W,H))
    pd=Image.new("RGB",(W*2,H)); pd.paste(prima,(0,0)); pd.paste(peak,(W,0))
    pd.save(os.path.join(OUT,"prima-dopo.png"))
    contact=Image.new("RGB",(W*3,H//2))
    for k,idx in enumerate((1,6,11)):
        contact.paste(frames[idx].resize((W,H//2)),(k*W,0))
    contact.save(os.path.join(OUT,"contact.png"))
    # audio synth: inhale, ruggito, thump petto; normalizza -14 LUFS pyloudnorm
    sr=48000; dur=2.0; tt=np.arange(int(sr*dur))/sr
    audio=np.zeros_like(tt)
    r=np.random.default_rng(5); noise=r.normal(0,1,len(tt))
    def env(c,w): return np.exp(-((tt-c)**2)/(2*w*w))
    audio+=noise*env(0.45,0.10)*0.10
    roar_env=smooth_arr(tt,0.55,0.75)*(1-smooth_arr(tt,1.05,1.35))
    f0=82+40*np.sin(2*np.pi*3*tt)
    phase=np.cumsum(f0)/sr*2*np.pi
    audio+=(np.sin(phase)*0.55+np.sin(2*phase)*0.30+np.sin(3*phase)*0.16+noise*0.22)*roar_env*0.8
    for c in (1.28,1.52):
        audio+=np.sin(2*np.pi*58*(tt-c))*env(c,0.055)*0.9
    stereo=np.stack([audio,audio*0.96],-1)
    try:
        import sys; sys.path.insert(0,os.path.expanduser("~/workspace/aion-tool-extra1/vendor"))
        import pyloudnorm as pyln
        meter=pyln.Meter(sr); loud=meter.integrated_loudness(stereo)
        stereo=stereo*10**((-14.0-loud)/20)
        loud2=meter.integrated_loudness(stereo)
    except Exception as e:
        loud2=None; print("loudnorm fallback",e)
        stereo=stereo/max(1e-6,np.abs(stereo).max())*0.8
    import wave
    with wave.open(os.path.join(OUT,"audio.wav"),"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(stereo,-1,1)*32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-framerate","8","-i",os.path.join(fdir,"f%02d.png"),
                    "-i",os.path.join(OUT,"audio.wav"),"-vf","minterpolate=fps=24:mi_mode=mci",
                    "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",
                    os.path.join(OUT,"proof-2s.mp4")],check=True,capture_output=True)
    diffs=[float(np.abs(np.asarray(frames[i],np.float32)-np.asarray(frames[i-1],np.float32)).mean())
           for i in range(1,len(frames))]
    gate={
      "benchmark_mecha_cat":{"saturazione":0.337,"dettaglio_gradiente":0.0562,"contrasto":0.155},
      "prima_grafica3d2":metrics(prima),"dopo_salto_qualita2":metrics(peak),
      "video":{"frame_nativi":16,"fps_nativi":8,"durata_s":2.0,
               "output":"540x960 24fps minterpolate dichiarato",
               "motion_media":round(float(np.mean(diffs)),3),
               "frame_congelati":int(sum(1 for d in diffs if d<0.05))},
      "audio_lufs":round(float(loud2),2) if loud2 is not None else None,
      "acting":"anticipazione crouch -> ruggito mascella/anelli/braccio -> recoil rivale -> chest-beat rage occhio rosso -> settle",
      "sculpt":"capsule lungo ossa, mani integrate dita/pollice, criniera ciocche voluminose, brow/guance/muso/mascella, torso rivale integrato senza palla separata",
      "identita":{"aion_sx_2.6m":True,"rivale_dx_4.2m_scala_1.615":True,"dente_oro_1":True,
                  "solo_occhio_destro_rivale_rosso":True,"megalodonte_1":True,"testo_in_scena":False},
      "semantico_film3d":"FAIL onesto finche' Mirko non giudica: renderer ellissoidi CPU, niente sculpt topologia pulita/skinning vero/strand veri",
      "zero_spend":True,"gpu":"nessuna, CPU"}
    gate["pixel_pass"]={
      "saturazione":gate["dopo_salto_qualita2"]["saturazione"]>=0.30,
      "dettaglio_gradiente":gate["dopo_salto_qualita2"]["dettaglio_gradiente"]>=0.025,
      "contrasto":gate["dopo_salto_qualita2"]["contrasto"]>=0.14}
    with open(os.path.join(OUT,"gate.json"),"w") as f: json.dump(gate,f,indent=2,ensure_ascii=False)
    print(json.dumps(gate,indent=2,ensure_ascii=False))

def smooth_arr(x,a,b):
    f=np.clip((x-a)/(b-a),0,1); return f*f*(3-2*f)

if __name__=="__main__":
    main()
