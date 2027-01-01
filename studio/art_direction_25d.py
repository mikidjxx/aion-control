"""Direzione artistica AION Level 2+ : bible personaggi, acting, mani, materiali.

Originale AION, zero IP copiata. Ogni personaggio ha proporzioni/silhouette
proprie, 3 viste, 6 espressioni, 6 pose, mani con dita, materiali leggibili
(pelo/metallo/vetro/tessuto/smalto) e palette armoniche. Retrieve-first:
i record art/* entrano nel manifest asset e vengono cercati prima di generare.

CLI:
  python3 studio/art_direction_25d.py sheets --out-dir DIR
  python3 studio/art_direction_25d.py proof --out video.mp4
  python3 studio/art_direction_25d.py register
  python3 studio/art_direction_25d.py search "criceto espressione wow mani"
"""
from __future__ import annotations
import argparse, json, math, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUTLINE = (43, 34, 74, 255)
CAST = ["astronauta", "criceto", "aion", "alieno", "robotino", "carota", "mostro"]
NAMES = {"astronauta":"Astronauta","criceto":"Criceto","aion":"AION","alieno":"Alieno",
         "robotino":"Robotino","carota":"Carota","mostro":"Mostro Arena"}
VIEWS = ["front", "trequarti", "profilo"]
EXPRESSIONS = ["felice", "wow", "preoccupato", "determinato", "stordito", "innamorato"]
POSES = ["idle", "corsa", "salto", "saluta", "pulsante", "ballo"]
HANDS = ["aperta", "indica", "pugno", "pollice", "pizzico", "saluta"]
MATERIALS = ["pelo", "metallo", "vetro", "tessuto", "smalto", "pietra"]
PALETTES = {
 "orbit-notte": [(35,30,92),(122,82,220),(64,190,255),(255,92,168),(255,205,45),(255,243,214)],
 "candy-city": [(255,180,225),(255,92,168),(84,230,190),(64,190,255),(255,205,45),(255,248,240)],
 "tramonto-eroe": [(72,38,110),(255,120,90),(255,170,80),(255,205,45),(84,180,200),(255,243,214)],
 "menta-fresca": [(24,80,90),(84,230,190),(170,255,220),(255,225,120),(255,140,160),(248,255,250)],
}
# Proporzioni in teste, larghezza silhouette, tratto identitario: anatomy bible.
ANATOMY = {
 "astronauta": {"teste":2.6,"silhouette":"casco enorme, corpo compatto","appeal":"occhi grandi, guance, zaino"},
 "criceto": {"teste":1.4,"silhouette":"goccia tonda, guance larghe","appeal":"dentini, pancia crema, orecchie"},
 "aion": {"teste":2.8,"silhouette":"criniera tonda, spalle smoking","appeal":"muso squalo, dente oro, cravatta gazzella"},
 "alieno": {"teste":2.2,"silhouette":"testa pera, corpo minuto","appeal":"occhi enormi, antenne luminose"},
 "robotino": {"teste":2.4,"silhouette":"cupola metallo, torso scatola morbida","appeal":"occhi LED, orecchie antenna, petto schermo"},
 "carota": {"teste":2.5,"silhouette":"cono arancio, foglie svettanti","appeal":"lentiggini, guanti bianchi, sneakers"},
 "mostro": {"teste":2.0,"silhouette":"massa larga, braccia potenti","appeal":"corna curve, pancia crema, macchie"},
}

def _font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()

def _mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def _dark(c,t=.72): return tuple(int(x*t) for x in c[:3])
def _light(c,t=.35): return _mix(c[:3],(255,255,255),t)

class C:
    """Canvas con coordinate logiche, supersampling per linee pulite."""
    def __init__(self,w,h,ss=2,bg=(0,0,0,0)):
        self.ss=ss; self.img=Image.new("RGBA",(w*ss,h*ss),bg); self.d=ImageDraw.Draw(self.img,"RGBA")
    def p(self,x,y): return (x*self.ss,y*self.ss)
    def box(self,b): return [v*self.ss for v in b]
    def ell(self,b,fill,outline=OUTLINE,w=3):
        self.d.ellipse(self.box(b),fill=fill,outline=outline,width=max(1,int(w*self.ss)))
    def rrect(self,b,r,fill,outline=OUTLINE,w=3):
        self.d.rounded_rectangle(self.box(b),radius=r*self.ss,fill=fill,outline=outline,width=max(1,int(w*self.ss)))
    def poly(self,pts,fill,outline=OUTLINE,w=3):
        pp=[self.p(x,y) for x,y in pts]; self.d.polygon(pp,fill=fill)
        if outline: self.d.line(pp+[pp[0]],fill=outline,width=max(1,int(w*self.ss)),joint="curve")
    def line(self,pts,fill,w=5):
        pp=[self.p(x,y) for x,y in pts]
        self.d.line(pp,fill=fill,width=max(1,int(w*self.ss)),joint="curve")
        for x,y in pp: self.d.ellipse([x-w*self.ss/2,y-w*self.ss/2,x+w*self.ss/2,y+w*self.ss/2],fill=fill)
    def capsule(self,a,b,color,w=16,outline=True):
        if outline: self.line([a,b],OUTLINE,w+5)
        self.line([a,b],color,w)
        # luce cel sul lato superiore
        self.line([(a[0],a[1]-w*.22),(b[0],b[1]-w*.22)],_light(color,.45)+(150,),max(2,w*.28))
    def arc(self,b,s,e,fill,w=3):
        self.d.arc(self.box(b),s,e,fill=fill,width=max(1,int(w*self.ss)))
    def text(self,xy,s,size=18,fill=(43,34,74,255),anchor="mm"):
        self.d.text(self.p(*xy),s,font=_font(size*self.ss),fill=fill,anchor=anchor)
    def shade_ell(self,b,base,outline=OUTLINE,w=3,rim=(255,255,255)):
        """Ellisse con gradiente verticale, ombra cel e rim light: volume vero."""
        x0,y0,x1,y1=[int(v*self.ss) for v in b]; ww,hh=max(2,x1-x0),max(2,y1-y0)
        top,mid,bot=_light(base,.42),base[:3],_dark(base,.68)
        col_img=Image.new("RGBA",(1,hh))
        for yy in range(hh):
            t=yy/max(1,hh-1); col=_mix(top,mid,t*2) if t<.5 else _mix(mid,bot,(t-.5)*2)
            col_img.putpixel((0,yy),col+(255,))
        grad=col_img.resize((ww,hh))
        mask=Image.new("L",(ww,hh),0); ImageDraw.Draw(mask).ellipse([0,0,ww-1,hh-1],fill=255)
        self.img.paste(grad,(x0,y0),mask); self.d=ImageDraw.Draw(self.img,"RGBA")
        # ombra cel a mezzaluna in basso-destra, luce in alto-sinistra
        self.arc([b[0]+4,b[1]+4,b[2]-4,b[3]-4],25,125,_dark(base,.55)+(170,),max(3,(b[2]-b[0])*.045))
        self.arc([b[0]+5,b[1]+5,b[2]-5,b[3]-5],150,285,rim+(190,),max(2,(b[2]-b[0])*.03))
        self.d.ellipse(self.box(b),outline=outline,width=max(1,int(w*self.ss)))
    def finish(self,size=None):
        if size: return self.img.resize(size,Image.LANCZOS)
        return self.img.resize((self.img.width//self.ss,self.img.height//self.ss),Image.LANCZOS)

def _face(c,cx,cy,expr,scale=1.0,dx=0,skin=(255,205,170),eye=(52,40,92),single=False):
    """Acting: occhi con iride/highlight, sopracciglia, bocca, guance."""
    s=scale; cx+=dx
    for side in ([1] if single else [-1,1]):
        ex=cx+side*26*s; ey=cy
        if expr=="stordito":
            c.line([(ex-11*s,ey-10*s),(ex+11*s,ey+10*s)],OUTLINE,4*s)
            c.line([(ex-11*s,ey+10*s),(ex+11*s,ey-10*s)],OUTLINE,4*s)
        elif expr=="innamorato":
            pts=[]
            for a in range(0,360,12):
                t=math.radians(a); r=13*s*(1-.35*math.sin(t))
                pts.append((ex+r*math.cos(t)*.95,ey-r*math.sin(t)*.9+3*s))
            c.poly(pts,(255,80,140,255),OUTLINE,2.5*s)
        else:
            eh=30*s if expr=="wow" else 25*s
            c.ell([ex-13*s,ey-eh/2,ex+13*s,ey+eh/2],(255,255,255,255),OUTLINE,2.5*s)
            look=3*s if expr=="determinato" else 0
            c.ell([ex-7*s+look,ey-8*s,ex+7*s+look,ey+10*s],eye+(255,),None,1)
            c.ell([ex-3*s+look,ey-6*s,ex+2*s+look,ey-1*s],(255,255,255,255),None,1)
            if expr=="felice": c.arc([ex-13*s,ey-15*s,ex+13*s,ey+13*s],180,360,OUTLINE,3.5*s)
        brow_y=ey-24*s
        if expr=="preoccupato": c.line([(ex-12*s,brow_y+4*s),(ex+12*s,brow_y-4*s if side<0 else brow_y+4*s)],OUTLINE,4*s)
        elif expr=="determinato": c.line([(ex-12*s,brow_y-4*s if side<0 else brow_y+4*s),(ex+12*s,brow_y+4*s)],OUTLINE,4*s)
        elif expr=="wow": c.arc([ex-12*s,brow_y-8*s,ex+12*s,brow_y+8*s],180,360,OUTLINE,4*s)
        else: c.arc([ex-12*s,brow_y-6*s,ex+12*s,brow_y+10*s],200,340,OUTLINE,3.5*s)
    for side in (-1,1):
        c.ell([cx+side*48*s-13*s,cy+16*s,cx+side*48*s+13*s,cy+30*s],(255,130,150,110),None,1)
    my=cy+34*s
    if expr in ("felice","innamorato"):
        c.poly([(cx-18*s,my-4*s),(cx+18*s,my-4*s),(cx+10*s,my+16*s),(cx-10*s,my+16*s)],(120,40,60,255),OUTLINE,2.5*s)
        c.ell([cx-9*s,my+7*s,cx+9*s,my+16*s],(255,120,150,255),None,1)
        c.rrect([cx-16*s,my-5*s,cx+16*s,my+3*s],3*s,(255,255,255,255),OUTLINE,2*s)
    elif expr=="wow": c.ell([cx-11*s,my-8*s,cx+11*s,my+18*s],(120,40,60,255),OUTLINE,2.5*s)
    elif expr=="preoccupato": c.arc([cx-16*s,my,cx+16*s,my+24*s],200,340,OUTLINE,4*s)
    elif expr=="determinato":
        c.rrect([cx-18*s,my-4*s,cx+18*s,my+10*s],5*s,(255,255,255,255),OUTLINE,2.5*s)
        for i in (-9,0,9): c.line([(cx+i*s,my-3*s),(cx+i*s,my+9*s)],OUTLINE,1.8*s)
    elif expr=="stordito": c.arc([cx-18*s,my-6*s,cx+18*s,my+14*s],0,300,OUTLINE,3.5*s)
    else: c.arc([cx-16*s,my-8*s,cx+16*s,my+14*s],15,165,OUTLINE,4*s)

def _hand(c,x,y,kind="aperta",color=(255,240,220),s=1.0,flip=1):
    """Mani con dita articolate: aperta/indica/pugno/pollice/pizzico/saluta."""
    col=color[:3]+(255,)
    if kind=="pugno":
        c.shade_ell([x-17*s,y-15*s,x+17*s,y+17*s],col,w=2.5*s)
        for i in range(4): c.arc([x-15*s+i*8*s,y-16*s,x-3*s+i*8*s,y+2*s],180,360,OUTLINE,2*s)
        return
    if kind=="pollice":
        c.shade_ell([x-16*s,y-8*s,x+16*s,y+18*s],col,w=2.5*s)
        c.capsule((x+flip*8*s,y-4*s),(x+flip*12*s,y-30*s),col,13*s)
        for i in range(3): c.line([(x-12*s,y+2*s+i*6*s),(x+12*s,y+2*s+i*6*s)],_dark(col,.7)+(255,),2*s)
        return
    fingers={"aperta":[(-15,-24),(-5,-30),(5,-30),(14,-23)],
             "saluta":[(-15,-27),(-5,-33),(5,-33),(14,-26)],
             "indica":[(flip*34,-8),(-4,-24),(6,-20),(14,-12)],
             "pizzico":[(flip*20,-18),(flip*22,-2),(-8,-24),(4,-26)]}[kind]
    for fx,fy in fingers:
        c.capsule((x,y-4*s),(x+fx*s,y+fy*s),col,10*s)
    c.capsule((x,y+2*s),(x-flip*24*s,y-8*s),col,10*s)  # pollice
    c.shade_ell([x-17*s,y-14*s,x+17*s,y+18*s],col,w=2.5*s)
    c.arc([x-11*s,y-2*s,x+11*s,y+14*s],20,160,_dark(col,.72)+(160,),2*s)

def _limbs(c,cx,ground,pose,arm,leg,hand_color,shoe,hand_kind="aperta",s=1.0):
    hip=ground-105*s; sh=ground-205*s
    if pose=="corsa":
        legs=[(cx-18*s,hip,cx-58*s,ground-45*s,cx-30*s,ground-6*s),(cx+18*s,hip,cx+52*s,ground-70*s,cx+78*s,ground-28*s)]
        arms=[(cx-52*s,sh,cx-88*s,sh+48*s,cx-62*s,sh+88*s),(cx+52*s,sh,cx+90*s,sh+34*s,cx+70*s,sh+78*s)]
    elif pose=="salto":
        legs=[(cx-18*s,hip,cx-48*s,ground-52*s,cx-66*s,ground-14*s),(cx+18*s,hip,cx+46*s,ground-58*s,cx+70*s,ground-20*s)]
        arms=[(cx-52*s,sh,cx-92*s,sh-42*s,cx-104*s,sh-92*s),(cx+52*s,sh,cx+92*s,sh-42*s,cx+104*s,sh-92*s)]
    elif pose=="saluta":
        legs=[(cx-18*s,hip,cx-24*s,ground-50*s,cx-26*s,ground-6*s),(cx+18*s,hip,cx+24*s,ground-50*s,cx+26*s,ground-6*s)]
        arms=[(cx-52*s,sh,cx-80*s,sh+52*s,cx-72*s,sh+96*s),(cx+52*s,sh,cx+88*s,sh-38*s,cx+96*s,sh-96*s)]
    elif pose=="pulsante":
        legs=[(cx-18*s,hip,cx-34*s,ground-50*s,cx-40*s,ground-6*s),(cx+18*s,hip,cx+30*s,ground-50*s,cx+44*s,ground-6*s)]
        arms=[(cx-52*s,sh,cx-84*s,sh+44*s,cx-66*s,sh+84*s),(cx+52*s,sh,cx+96*s,sh+52*s,cx+122*s,sh+96*s)]
    elif pose=="ballo":
        legs=[(cx-18*s,hip,cx-62*s,ground-54*s,cx-84*s,ground-8*s),(cx+18*s,hip,cx+38*s,ground-66*s,cx+30*s,ground-6*s)]
        arms=[(cx-52*s,sh,cx-96*s,sh-30*s,cx-118*s,sh-70*s),(cx+52*s,sh,cx+92*s,sh+20*s,cx+122*s,sh-16*s)]
    else:
        legs=[(cx-18*s,hip,cx-24*s,ground-50*s,cx-26*s,ground-6*s),(cx+18*s,hip,cx+24*s,ground-50*s,cx+26*s,ground-6*s)]
        arms=[(cx-52*s,sh,cx-78*s,sh+54*s,cx-68*s,sh+98*s),(cx+52*s,sh,cx+78*s,sh+54*s,cx+68*s,sh+98*s)]
    for x0,y0,x1,y1,x2,y2 in legs:
        c.capsule((x0,y0),(x1,y1),leg,30*s); c.capsule((x1,y1),(x2,y2),leg,25*s)
        c.shade_ell([x2-24*s,y2-13*s,x2+28*s,y2+10*s],shoe,w=2.5*s)
        c.line([(x2-20*s,y2+4*s),(x2+24*s,y2+4*s)],(255,255,255,220),4*s)
    return arms

def _arms(c,arms,arm,hand_color,pose,s=1.0):
    kinds=["aperta","saluta" if pose=="saluta" else "pulsante" if pose=="pulsante" else "aperta"]
    kinds=["aperta","aperta" if pose!="saluta" else "saluta"]
    if pose=="pulsante": kinds=["aperta","aperta"]
    for i,(x0,y0,x1,y1,x2,y2) in enumerate(arms):
        c.capsule((x0,y0),(x1,y1),arm,28*s); c.capsule((x1,y1),(x2,y2),arm,23*s)
        _hand(c,x2,y2,kinds[i],hand_color,.78*s,flip=1 if i else -1)

def draw_character(name,expr="felice",pose="idle",view="front",size=(360,460),blink=0.0):
    W,H=size; ss=2; c=C(W,H,ss); cx=W/2; ground=H-24
    dx={"front":0,"trequarti":16,"profilo":42}[view]
    narrow=.8 if view=="profilo" else .94 if view=="trequarti" else 1.0
    s=min(W/360,H/460)
    # ombra contatto
    c.ell([cx-95*s,ground-12*s,cx+95*s,ground+12*s],(30,20,70,90),None,1)
    if name=="astronauta":
        arms=_limbs(c,cx,ground,pose,(238,244,255),(226,234,248),(255,244,230),(255,120,90),s=s)
        c.rrect([cx-92*s,ground-268*s,cx-58*s,ground-150*s],18*s,(120,200,230,255))  # zaino
        c.rrect([cx+58*s,ground-268*s,cx+92*s,ground-150*s],18*s,(120,200,230,255))
        c.shade_ell([cx-72*narrow*s,ground-272*s,cx+72*narrow*s,ground-92*s],(245,248,255))
        c.rrect([cx-38*s,ground-218*s,cx+38*s,ground-158*s],14*s,(52,64,120,255))  # pannello
        for i,col in enumerate([(255,80,80),(84,230,190),(255,205,45)]):
            c.ell([cx-26*s+i*22*s,ground-204*s,cx-12*s+i*22*s,ground-190*s],col+(255,),OUTLINE,2*s)
        c.rrect([cx-26*s,ground-182*s,cx+26*s,ground-168*s],6*s,(140,230,255,255),OUTLINE,2*s)
        c.line([(cx-60*s,ground-140*s),(cx+60*s,ground-140*s)],(255,120,90,255),10*s)
        _arms(c,arms,(238,244,255),(255,244,230),pose,s)
        # testa + casco vetro
        c.shade_ell([cx-58*narrow*s+dx*.4,ground-392*s,cx+58*narrow*s+dx*.4,ground-262*s],(255,205,170))
        c.poly([(cx-58*s+dx*.4,ground-352*s),(cx-30*s+dx*.4,ground-398*s),(cx+8*s+dx*.4,ground-382*s),
                (cx+42*s+dx*.4,ground-404*s),(cx+58*s+dx*.4,ground-348*s),(cx+20*s+dx*.4,ground-366*s),
                (cx-20*s+dx*.4,ground-362*s)],(92,58,40,255))
        _face(c,cx+dx*.4,ground-322*s,expr,s,dx=dx*.5,single=(view=="profilo"))
        c.ell([cx-82*narrow*s,ground-414*s,cx+82*narrow*s,ground-248*s],None,OUTLINE,4*s)
        c.arc([cx-66*s,ground-398*s,cx+20*s,ground-300*s],150,255,(255,255,255,230),9*s)
        c.ell([cx+52*s,ground-386*s,cx+68*s,ground-356*s],(255,255,255,170),None,1)
        c.rrect([cx-46*s,ground-262*s,cx+46*s,ground-240*s],10*s,(255,120,90,255))
    elif name=="criceto":
        arms=_limbs(c,cx,ground-58*s,pose,(255,170,90),(255,170,90),(255,220,190),(64,190,255),s=s)
        c.line([(cx+78*s,ground-120*s),(cx+122*s,ground-92*s)],(255,205,170,255),13*s)  # coda
        for side in (-1,1):
            c.shade_ell([cx+side*72*s-34*s,ground-386*s,cx+side*72*s+34*s,ground-316*s],(255,170,90))
            c.ell([cx+side*72*s-19*s,ground-372*s,cx+side*72*s+19*s,ground-330*s],(255,170,190,255),OUTLINE,2.5*s)
        c.shade_ell([cx-108*narrow*s,ground-372*s,cx+108*narrow*s,ground-72*s],(255,176,96))
        # pelo: ciuffi e tratti
        for i in range(26):
            a=math.radians(200+i*5.4); x=cx+math.cos(a)*104*narrow*s; y=ground-222*s+math.sin(a)*146*s
            c.line([(x,y),(x+math.cos(a)*14*s,y+math.sin(a)*14*s)],_dark((255,176,96),.78)+(200,),3.5*s)
        c.poly([(cx-24*s,ground-368*s),(cx-8*s,ground-404*s),(cx+4*s,ground-372*s),(cx+20*s,ground-400*s),(cx+30*s,ground-364*s)],(255,150,80,255))
        c.shade_ell([cx-58*s,ground-218*s,cx+58*s,ground-84*s],(255,240,214))
        _arms(c,[(x,y+34*s,x1,y1+34*s,x2,y2+34*s) for x,y,x1,y1,x2,y2 in arms],(255,170,90),(255,220,190),pose,s)
        _face(c,cx,ground-292*s,expr,1.12*s,dx=dx,single=(view=="profilo"))
        c.ell([cx-10*s+dx,ground-262*s,cx+10*s+dx,ground-248*s],(255,110,140,255),OUTLINE,2*s)
        c.rrect([cx-13*s+dx,ground-240*s,cx+13*s+dx,ground-214*s],4*s,(255,255,255,255),OUTLINE,2.5*s)
        c.line([(cx+dx,ground-240*s),(cx+dx,ground-214*s)],OUTLINE,2*s)
        for side in (-1,1):
            for i in range(3):
                c.line([(cx+side*58*s+dx,ground-(258-i*10)*s),(cx+side*104*s+dx,ground-(266-i*14)*s)],(120,80,60,180),2.2*s)
    elif name=="aion":
        arms=_limbs(c,cx,ground,pose,(38,38,58),(38,38,58),(190,205,220),(30,28,48),s=s)
        # criniera
        for i in range(18):
            a=math.radians(i*20); x=cx+math.cos(a)*86*narrow*s; y=ground-318*s+math.sin(a)*86*s
            c.shade_ell([x-34*s,y-34*s,x+34*s,y+34*s],(255,170,60) if i%2 else (240,140,45),w=2.5*s)
        c.shade_ell([cx-70*narrow*s,ground-258*s,cx+70*narrow*s,ground-88*s],(38,38,58))  # smoking
        c.poly([(cx-34*s,ground-252*s),(cx+34*s,ground-252*s),(cx,ground-150*s)],(255,248,240,255))
        c.poly([(cx-10*s,ground-250*s),(cx+10*s,ground-250*s),(cx+16*s,ground-176*s),(cx,ground-158*s),(cx-16*s,ground-176*s)],(255,205,120,255))
        for px,py in [(-6,-232),(7,-214),(-4,-196),(6,-180)]:
            c.ell([cx+(px-5)*s,ground+(py-5)*s,cx+(px+5)*s,ground+(py+5)*s],(150,95,50,255),None,1)
        c.ell([cx-52*s,ground-226*s,cx-34*s,ground-208*s],(255,92,168,255),OUTLINE,2*s)
        _arms(c,arms,(38,38,58),(190,205,220),pose,s)
        # testa squalo
        c.shade_ell([cx-66*narrow*s+dx*.4,ground-402*s,cx+66*narrow*s+dx*.4,ground-252*s],(168,190,208))
        c.poly([(cx-20*s+dx,ground-404*s),(cx+16*s+dx,ground-452*s),(cx+34*s+dx,ground-398*s)],(140,168,192,255))  # pinna
        c.shade_ell([cx-48*s+dx,ground-322*s,cx+62*s+dx,ground-258*s],(225,238,248))
        _face(c,cx,ground-348*s,expr,.95*s,dx=dx,single=(view=="profilo"))
        # denti + dente oro
        for i in range(6):
            x=cx-38*s+i*15*s+dx
            c.poly([(x,ground-282*s),(x+13*s,ground-282*s),(x+6*s,ground-262*s)],
                   (255,205,45,255) if i==4 else (255,255,255,255))
        c.ell([cx+38*s+dx,ground-330*s,cx+46*s+dx,ground-322*s],OUTLINE,None,1)
    elif name=="alieno":
        arms=_limbs(c,cx,ground,pose,(110,230,170),(90,200,160),(170,255,205),(122,82,220),s=s)
        c.shade_ell([cx-56*narrow*s,ground-262*s,cx+56*narrow*s,ground-92*s],(122,82,220))
        c.ell([cx-24*s,ground-216*s,cx+24*s,ground-168*s],(255,205,45,255),OUTLINE,2.5*s)
        c.text((cx,ground-192*s),"★",26*s,(122,82,220,255))
        _arms(c,arms,(110,230,170),(170,255,205),pose,s)
        for side in (-1,1):
            c.line([(cx+side*34*s,ground-392*s),(cx+side*62*s,ground-448*s)],(90,200,140,255),7*s)
            c.ell([cx+side*62*s-13*s,ground-464*s,cx+side*62*s+13*s,ground-438*s],(255,205,45,255),OUTLINE,2.5*s)
            c.ell([cx+side*58*s-5*s,ground-458*s,cx+side*58*s+3*s,ground-450*s],(255,255,255,255),None,1)
        c.shade_ell([cx-78*narrow*s+dx*.4,ground-414*s,cx+78*narrow*s+dx*.4,ground-238*s],(130,235,160))
        _face(c,cx,ground-330*s,expr,1.25*s,dx=dx,single=(view=="profilo"))
        for px,py in [(-52,-286),(54,-300),(-40,-262)]:
            c.ell([cx+(px-7)*s+dx,ground+(py-7)*s,cx+(px+7)*s+dx,ground+(py+7)*s],(90,200,140,160),None,1)
    elif name=="robotino":
        arms=_limbs(c,cx,ground,pose,(170,200,230),(150,180,215),(210,228,245),(255,120,90),s=s)
        c.rrect([cx-74*narrow*s,ground-268*s,cx+74*narrow*s,ground-94*s],30*s,(190,212,238,255))
        c.rrect([cx-74*narrow*s,ground-268*s,cx+74*narrow*s,ground-94*s],30*s,None,OUTLINE,3.5*s)
        for px,py in [(-58,-248),(58,-248),(-58,-116),(58,-116)]:
            c.ell([cx+(px-6)*s,ground+(py-6)*s,cx+(px+6)*s,ground+(py+6)*s],(120,150,190,255),OUTLINE,2*s)
            c.line([(cx+(px-4)*s,ground+py*s),(cx+(px+4)*s,ground+py*s)],OUTLINE,2*s)
        c.rrect([cx-44*s,ground-232*s,cx+44*s,ground-158*s],16*s,(30,40,84,255))
        c.line([(cx-30*s,ground-196*s),(cx-12*s,ground-196*s),(cx-4*s,ground-214*s),(cx+8*s,ground-178*s),(cx+18*s,ground-196*s),(cx+32*s,ground-196*s)],(84,230,190,255),5*s)
        c.line([(cx-60*s,ground-138*s),(cx+60*s,ground-138*s)],(255,205,45,255),9*s)
        _arms(c,arms,(170,200,230),(210,228,245),pose,s)
        for side in (-1,1):  # orecchie antenna
            c.capsule((cx+side*72*s,ground-338*s),(cx+side*104*s,ground-386*s),(150,180,215),13*s)
            c.ell([cx+side*104*s-14*s,ground-402*s,cx+side*104*s+14*s,ground-374*s],(255,205,45,255),OUTLINE,2.5*s)
        c.shade_ell([cx-84*narrow*s+dx*.4,ground-420*s,cx+84*narrow*s+dx*.4,ground-258*s],(205,225,245))
        c.rrect([cx-62*s+dx,ground-386*s,cx+62*s+dx,ground-292*s],30*s,(34,44,92,255))
        _face(c,cx,ground-344*s,expr,1.05*s,dx=dx,eye=(84,230,255),single=(view=="profilo"))
        c.arc([cx-70*s,ground-408*s,cx+10*s,ground-320*s],155,250,(255,255,255,220),8*s)
    elif name=="carota":
        arms=_limbs(c,cx,ground,pose,(255,130,45),(255,130,45),(255,248,240),(64,190,255),s=s)
        for i,ang in enumerate([-42,-18,0,18,42]):  # foglie capelli
            x=cx+math.sin(math.radians(ang))*58*s; y=ground-452*s+abs(ang)*.5*s
            c.poly([(cx-14*s,ground-382*s),(x,y),(cx+16*s,ground-380*s)],(70,200,110,255) if i%2 else (46,170,90,255))
            c.line([(cx,ground-384*s),(x,y+16*s)],(30,130,70,255),3*s)
        c.poly([(cx-72*narrow*s,ground-388*s),(cx+72*narrow*s,ground-388*s),(cx+34*s,ground-150*s),
                (cx,ground-82*s),(cx-34*s,ground-150*s)],(255,138,52,255))
        c.arc([cx-72*s,ground-388*s,cx+72*s,ground-300*s],0,180,_light((255,138,52),.4)+(255,),10*s)
        for yy,ww in [(-330,58),(-282,48),(-234,38),(-190,28)]:
            c.arc([cx-ww*s,ground+(yy-16)*s,cx+ww*s,ground+(yy+22)*s],15,165,_dark((255,138,52),.72)+(220,),5*s)
        _arms(c,arms,(255,130,45),(255,248,240),pose,s)
        _face(c,cx,ground-322*s,expr,1.05*s,dx=dx,single=(view=="profilo"))
        for px,py in [(-46,-292),(-36,-284),(44,-292),(36,-282)]:
            c.ell([cx+(px-3)*s+dx,ground+(py-3)*s,cx+(px+3)*s+dx,ground+(py+3)*s],(190,90,40,255),None,1)
    elif name=="mostro":
        arms=_limbs(c,cx,ground,pose,(64,205,190),(56,185,175),(170,240,225),(255,243,214),s=s)
        c.line([(cx+84*s,ground-130*s),(cx+140*s,ground-84*s)],(56,185,175,255),20*s)
        c.poly([(cx+132*s,ground-104*s),(cx+162*s,ground-72*s),(cx+124*s,ground-66*s)],(255,205,45,255))
        for side in (-1,1):  # corna
            c.poly([(cx+side*52*s,ground-392*s),(cx+side*104*s,ground-452*s),(cx+side*112*s,ground-392*s),(cx+side*76*s,ground-366*s)],(255,243,214,255))
            c.line([(cx+side*78*s,ground-408*s),(cx+side*100*s,ground-424*s)],(210,190,150,255),4*s)
        c.shade_ell([cx-102*narrow*s,ground-410*s,cx+102*narrow*s,ground-76*s],(74,214,198))
        for i in range(20):
            a=math.radians(190+i*8); x=cx+math.cos(a)*98*narrow*s; y=ground-243*s+math.sin(a)*162*s
            c.line([(x,y),(x+math.cos(a)*13*s,y+math.sin(a)*13*s)],_dark((74,214,198),.75)+(190,),4*s)
        c.shade_ell([cx-58*s,ground-226*s,cx+58*s,ground-88*s],(255,243,214))
        for px,py,r in [(-72,-300,13),(76,-322,10),(-80,-210,9),(70,-180,12)]:
            c.ell([cx+(px-r)*s,ground+(py-r)*s,cx+(px+r)*s,ground+(py+r)*s],(46,170,160,170),None,1)
        _arms(c,arms,(64,205,190),(170,240,225),pose,s)
        _face(c,cx,ground-330*s,expr,1.15*s,dx=dx,single=(view=="profilo"))
        for i in range(5):
            x=cx-36*s+i*18*s+dx
            c.poly([(x,ground-286*s),(x+15*s,ground-286*s),(x+7*s,ground-260*s)],(255,255,255,255))
    else:
        raise ValueError(name)
    img=c.finish()
    if pose=="salto": img=img.transform(img.size,Image.AFFINE,(1,0,0,0,1,-18*s),resample=Image.BICUBIC)
    if pose=="ballo": img=img.rotate(4,resample=Image.BICUBIC,center=(cx,ground))
    if pose=="corsa": img=img.rotate(-5,resample=Image.BICUBIC,center=(cx,ground))
    return img

_ENV_CACHE={}
def environment(size=(720,1280),palette="orbit-notte",t=0.0,seed=7):
    _key=(size,palette,seed)
    if _key in _ENV_CACHE: return _ENV_CACHE[_key].copy()
    W,H=size; c=C(W,H,1); pal=PALETTES[palette]; rng=random.Random(seed)
    # cielo gradiente
    grad=Image.new("RGBA",(1,H))
    for y in range(H):
        tt=y/H; col=_mix(pal[0],pal[1],tt) if tt<.55 else _mix(pal[1],_dark(pal[3],.75),(tt-.55)/.45)
        grad.putpixel((0,y),col+(255,))
    c.img.paste(grad.resize((W,H)),(0,0)); c.d=ImageDraw.Draw(c.img,"RGBA")
    for i in range(9):  # nebulose
        x,y=rng.uniform(0,W),rng.uniform(0,H*.55); r=rng.uniform(90,240)
        blob=Image.new("RGBA",(int(r*2),int(r*2)),(0,0,0,0))
        ImageDraw.Draw(blob).ellipse([0,0,r*2,r*2],fill=pal[2+i%3]+(24,))
        c.img.alpha_composite(blob.filter(ImageFilter.GaussianBlur(64)),(int(x-r),int(y-r)))
    c.d=ImageDraw.Draw(c.img,"RGBA")
    for i in range(170):
        x,y=rng.uniform(0,W),rng.uniform(0,H*.72); r=rng.uniform(.8,2.8)*(1+.5*math.sin(t*3+i))
        c.ell([x-r,y-r,x+r,y+r],(255,255,255,int(rng.uniform(120,255))),None,1)
    # pianeta con anello
    px,py,pr=W*.78,H*.17,86
    c.shade_ell([px-pr,py-pr,px+pr,py+pr],pal[3],w=3)
    c.arc([px-pr*1.7,py-pr*.42,px+pr*1.7,py+pr*.42],8,172,pal[4]+(235,),13)
    c.arc([px-pr*.7,py-pr*.8,px+pr*.5,py+pr*.2],150,280,(255,255,255,170),9)
    # montagne 3 piani (parallasse / profondita)
    for layer,(base,amp,col) in enumerate([(H*.58,120,_dark(pal[1],.62)),(H*.66,95,_dark(pal[1],.78)),(H*.74,70,pal[1])]):
        pts=[(0,H)]
        for i in range(9):
            x=W*i/8; y=base-amp*abs(math.sin(i*1.7+layer*2+seed))-(30 if i%2 else 0)
            pts.append((x,y))
            if layer==2: c.poly([(x-16,y+26),(x,y-8),(x+18,y+28)],(255,255,255,190),None,1)
        pts.append((W,H)); c.poly(pts,col+(255,),None,1)
    # suolo con percorso e texture
    c.ell([-W*.25,H*.76,W*1.25,H*1.12],_mix(pal[1],pal[5],.28)+(255,),None,1)
    c.poly([(W*.38,H),(W*.47,H*.79),(W*.56,H*.79),(W*.72,H)],pal[5]+(210,),None,1)
    for i in range(90):
        x,y=rng.uniform(0,W),rng.uniform(H*.8,H); r=rng.uniform(2,7)
        c.ell([x-r,y-r*.4,x+r,y+r*.4],_dark(pal[1],.7)+(120,),None,1)
    # cristalli e piante con rim light
    for x,y,s,col in [(70,H*.8,1,pal[2]),(W-90,H*.82,1.2,pal[3]),(130,H*.9,.8,pal[4]),(W-150,H*.93,.9,pal[2])]:
        for k,dx in enumerate([-26,0,26]):
            h=(86-abs(dx))*s
            c.poly([(x+dx*s-15*s,y),(x+dx*s,y-h),(x+dx*s+15*s,y)],col+(235,))
            c.line([(x+dx*s,y-h),(x+dx*s-8*s,y-8*s)],(255,255,255,190),3)
    for x in range(30,W,74):
        y=H*.965+((x*37)%29)
        for dx in (-12,0,12): c.line([(x,y),(x+dx,y-34-abs(dx))],(52,190,130,230),5)
        c.ell([x-8,y-48,x+8,y-32],pal[3]+(255,),OUTLINE,2)
    # nebbia + vignetta
    fog=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fog)
    fd.ellipse([-W*.2,H*.68,W*1.2,H*.9],fill=(255,255,255,42))
    c.img.alpha_composite(fog.filter(ImageFilter.GaussianBlur(45)))
    vig=Image.new("L",(W,H),0); ImageDraw.Draw(vig).ellipse([-W*.35,-H*.22,W*1.35,H*1.18],fill=255)
    dark=Image.new("RGBA",(W,H),(12,8,38,165)); dark.putalpha(vig.filter(ImageFilter.GaussianBlur(90)).point(lambda v:165-v*165//255))
    c.img.alpha_composite(dark)
    _ENV_CACHE[_key]=c.img.copy()
    return c.img

def _sheet_bg(w,h,title,sub):
    c=C(w,h,1,bg=(248,246,255,255))
    c.rrect([24,20,w-24,104],24,(43,34,94,255),None,1)
    c.text((w/2,52),title,34,(255,255,255,255)); c.text((w/2,86),sub,17,(205,200,255,255))
    return c

def make_sheets(out_dir):
    out=Path(out_dir); out.mkdir(parents=True,exist_ok=True); paths=[]
    # 1 bible: 7 personaggi x 3 viste
    W,H=1500,1960; c=_sheet_bg(W,H,"AION — Bible personaggi Level 2+","3 viste · silhouette e proporzioni proprie · acting coerente")
    cw,ch=470,245
    for r,name in enumerate(CAST):
        y=126+r*258
        c.rrect([24,y,W-24,y+244],22,(255,255,255,255),(220,214,245,255),2)
        c.text((42,y+34),NAMES[name],24,(43,34,94,255),anchor="lm")
        c.text((42,y+66),f"{ANATOMY[name]['teste']} teste",15,(120,112,160,255),anchor="lm")
        for i,view in enumerate(VIEWS):
            img=draw_character(name,"felice","idle",view,(300,380)).resize((178,225),Image.LANCZOS)
            c.img.alpha_composite(img,(244+i*400,y+8)); c.d=ImageDraw.Draw(c.img,"RGBA")
            c.text((332+i*400,y+228),view,15,(120,112,160,255))
    p=out/"aion-bible-personaggi-3viste.png"; c.img.save(p); paths.append(p)
    # 2 espressioni / mani / pose
    W,H=1500,1780; c=_sheet_bg(W,H,"Acting · Mani · Pose","6 espressioni · dita articolate · pose leggibili in silhouette")
    heroes=["astronauta","criceto","aion"]
    for r,name in enumerate(heroes):
        y=126+r*300; c.text((70,y+26),NAMES[name],22,(43,34,94,255),anchor="lm")
        for i,expr in enumerate(EXPRESSIONS):
            img=draw_character(name,expr,"idle","front",(300,380)).resize((190,241),Image.LANCZOS)
            c.img.alpha_composite(img,(180+i*215,y+8)); c.d=ImageDraw.Draw(c.img,"RGBA")
            c.text((275+i*215,y+268),expr,15,(120,112,160,255))
    y=1046; c.text((70,y+24),"Mani",24,(43,34,94,255),anchor="lm")
    for i,kind in enumerate(HANDS):
        hc=C(220,190,2); _hand(hc,110,105,kind,(255,240,220),1.55)
        c.img.alpha_composite(hc.finish(),(150+i*218,y+44)); c.d=ImageDraw.Draw(c.img,"RGBA")
        c.text((260+i*218,y+252),kind,16,(120,112,160,255))
    y=1340; c.text((70,y+24),"Pose criceto",24,(43,34,94,255),anchor="lm")
    for i,pose in enumerate(POSES):
        img=draw_character("criceto","determinato" if pose=="pulsante" else "felice",pose,"front",(300,380)).resize((190,241),Image.LANCZOS)
        c.img.alpha_composite(img,(180+i*215,y+36)); c.d=ImageDraw.Draw(c.img,"RGBA")
        c.text((275+i*215,y+296),pose,15,(120,112,160,255))
    p=out/"aion-acting-mani-pose.png"; c.img.save(p); paths.append(p)
    # 3 art direction ambiente/materiali/palette/luci
    W,H=1500,1500; c=_sheet_bg(W,H,"Art direction ambiente","composizione · materiali · palette armoniche · luci")
    env=environment((660,880),"orbit-notte").resize((495,660),Image.LANCZOS)
    c.img.alpha_composite(env,(36,130)); c.d=ImageDraw.Draw(c.img,"RGBA")
    for gx in (1,2): c.line([(36+495*gx/3,130),(36+495*gx/3,790)],(255,255,255,150),2)
    for gy in (1,2): c.line([(36,130+660*gy/3),(531,130+660*gy/3)],(255,255,255,150),2)
    c.text((283,822),"terzi · 3 piani · rim light · nebbia",16,(120,112,160,255))
    mats={"pelo":(255,176,96),"metallo":(190,212,238),"vetro":(170,225,255),
          "tessuto":(122,82,220),"smalto":(255,248,240),"pietra":(150,140,175)}
    for i,(m,col) in enumerate(mats.items()):
        x=580+(i%3)*300; y=150+(i//3)*300
        mc=C(270,230,2); mc.shade_ell([25,20,245,190],col)
        rng=random.Random(i)
        if m=="pelo":
            for _ in range(70):
                x0,y0=rng.uniform(55,215),rng.uniform(45,170); mc.line([(x0,y0),(x0+rng.uniform(-16,16),y0+18)],_dark(col,.72)+(170,),2.5)
        elif m=="metallo":
            for yy in (70,105,140): mc.line([(45,yy),(225,yy)],(255,255,255,150),5)
            for px,py in [(60,55),(210,55),(60,160),(210,160)]: mc.ell([px-7,py-7,px+7,py+7],(120,150,190,255),OUTLINE,2)
        elif m=="vetro":
            mc.poly([(80,180),(150,30),(190,30),(120,180)],(255,255,255,120),None,1)
        elif m=="tessuto":
            for xx in range(50,230,16): mc.line([(xx,35),(xx,180)],_dark(col,.75)+(120,),2)
            for yy in range(45,185,16): mc.line([(40,yy),(230,yy)],_light(col,.3)+(110,),2)
        elif m=="smalto": mc.arc([55,40,170,150],150,285,(255,255,255,235),13)
        else:
            for _ in range(26):
                x0,y0=rng.uniform(55,215),rng.uniform(45,170); mc.ell([x0-5,y0-3,x0+5,y0+3],_dark(col,.7)+(140,),None,1)
        c.img.alpha_composite(mc.finish(),(x,y)); c.d=ImageDraw.Draw(c.img,"RGBA")
        c.text((x+135,y+252),m,18,(43,34,94,255))
    y=880
    for name,pal in PALETTES.items():
        c.text((60,y+24),name,18,(43,34,94,255),anchor="lm")
        for i,col in enumerate(pal):
            c.rrect([330+i*185,y,490+i*185,y+52],14,col+(255,),OUTLINE,2)
        y+=76
    for i,(label,tint) in enumerate([("giorno",(255,240,200,0)),("tramonto",(255,140,80,54)),("notte neon",(90,80,255,64))]):
        img=draw_character("astronauta","felice","saluta","front",(300,380)).resize((210,266),Image.LANCZOS)
        bg=Image.new("RGBA",(240,290),[(190,230,255,255),(255,190,150,255),(52,44,120,255)][i])
        bg.alpha_composite(img,(15,12))
        if tint[3]: bg.alpha_composite(Image.new("RGBA",bg.size,tint))
        c.img.alpha_composite(bg,(820+i*220,1190)); c.d=ImageDraw.Draw(c.img,"RGBA")
        c.text((940+i*220,1490-14),label,16,(43,34,94,255))
    c.text((300,1330),"stesso personaggio,\n3 rig luci",20,(43,34,94,255))
    p=out/"aion-art-direction-ambiente.png"; c.img.save(p); paths.append(p)
    return paths

def _audio(path,dur=8.0):
    import numpy as np
    sr=48000; t=np.arange(int(sr*dur))/sr; y=np.zeros_like(t)
    notes=[523.25,587.33,659.25,783.99,659.25,783.99,880,1046.5]
    for i,f in enumerate(notes*2):
        st=i*.5; m=(t>=st)&(t<st+.46)
        y[m]+=np.sin(2*np.pi*f*t[m])*np.exp(-(t[m]-st)*5)*.20
        y[m]+=np.sin(2*np.pi*f/2*t[m])*np.exp(-(t[m]-st)*4)*.12
    for st,f in [(4.0,180),(4.08,900),(5.0,1320),(6.0,1560)]:
        m=(t>=st)&(t<st+.35); y[m]+=np.sin(2*np.pi*f*(t[m]-st))*np.exp(-(t[m]-st)*9)*.25
    y=np.clip(y,-.92,.92); pcm=(y*32767).astype("<i2")
    stereo=np.repeat(pcm[:,None],2,axis=1)
    import wave
    with wave.open(str(path),"wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(stereo.tobytes())

def proof_frame(t,dur=8.0):
    W,H=720,1280
    zoom=1+.10*min(1,t/6)
    bg=environment((int(W*zoom)+8,int(H*zoom)+8),"orbit-notte",t)
    x=int((bg.width-W)*(.5+.18*math.sin(t*.7))); y=int((bg.height-H)*.72)
    frame=bg.crop((x,y,x+W,y+H)).convert("RGBA"); d=ImageDraw.Draw(frame,"RGBA")
    ground=1060
    # piedistallo pulsante
    pc=C(300,300,2); pc.shade_ell([55,190,245,272],(90,80,150))
    pc.rrect([112,150,188,212],16,(150,140,190,255))
    glow=18+10*math.sin(t*7)
    pc.ell([92-glow,86-glow,208+glow,196+glow],(255,80,90,70),None,1)
    pc.shade_ell([96,92,204,196],(255,70,90))
    pc.arc([112,104,176,164],150,285,(255,255,255,220),10)
    frame.alpha_composite(pc.finish(),(390,760)); d=ImageDraw.Draw(frame,"RGBA")
    # astronauta: arrivo, saluto, wow, ballo
    expr="wow" if 4<t<5.4 else "felice"; pose="saluta" if t<2 else "ballo" if t>5.4 else "idle"
    ay=ground-430-abs(math.sin(t*5))*14 if t<2 else ground-430
    astro=draw_character("astronauta",expr,pose,"trequarti",(330,430))
    frame.alpha_composite(astro,(28,int(ay)))
    # criceto protagonista: corsa, salto sul pulsante, ballo
    if t<2.4: hx=300+70*t; hy=ground-470-abs(math.sin(t*9))*26; hpose="corsa"; hexpr="determinato"
    elif t<4.0:
        k=(t-2.4)/1.6; hx=468+40*k; hy=ground-470-math.sin(k*math.pi)*210; hpose="salto"; hexpr="wow"
    elif t<5.2: hx=508; hy=ground-548+18*math.sin((t-4)*12); hpose="pulsante"; hexpr="determinato"
    else: hx=470; hy=ground-500-abs(math.sin(t*7))*42; hpose="ballo"; hexpr="innamorato"
    ham=draw_character("criceto",hexpr,hpose,"front",(380,500))
    frame.alpha_composite(ham,(int(hx-190),int(hy)))
    d=ImageDraw.Draw(frame,"RGBA")
    # coriandoli/particelle dopo pulsante + portale
    if t>4.05:
        rng=random.Random(42)
        for i in range(130):
            a=rng.uniform(0,6.28); sp=rng.uniform(40,330); age=(t-4.05)%2.2
            x=540+math.cos(a)*sp*age; y=900+math.sin(a)*sp*age+150*age*age
            col=PALETTES["orbit-notte"][2+i%4]
            d.rectangle([x,y,x+9,y+5],fill=col+(235,))
        for r in range(40,150,26):
            d.ellipse([540-r,900-r*.72,540+r,900+r*.72],outline=(140,230,255,120),width=4)
    for i in range(36):  # scintille ambiente
        x=(i*197+t*46*(1+i%3))%W; y=180+((i*131)%760)+math.sin(t*2+i)*12
        d.ellipse([x-3,y-3,x+3,y+3],fill=(255,255,255,170))
    return frame.convert("RGB")

def make_proof(out,dur=8.0,fps=60):
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    wav=out.with_suffix(".wav"); _audio(wav,dur)
    cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r",str(fps),
         "-i","-","-i",str(wav),"-c:v","libx264","-pix_fmt","yuv420p","-crf","18",
         "-preset","medium","-c:a","aac","-af","loudnorm=I=-14:TP=-1.5:LRA=11",
         "-shortest",str(out)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    prev=None; diffs=[]
    import numpy as np
    for i in range(int(dur*fps)):
        fr=proof_frame(i/fps,dur); proc.stdin.write(fr.tobytes())
        if i%6==0:
            a=np.asarray(fr.resize((90,160)),dtype=float)
            if prev is not None: diffs.append(float(abs(a-prev).mean()))
            prev=a
    proc.stdin.close(); proc.wait()
    if proc.returncode: raise RuntimeError("ffmpeg proof fallito")
    return {"file":str(out),"durata":dur,"fps":fps,"risoluzione":"720x1280 nativa",
            "dinamismo_diff_medio":round(sum(diffs)/max(1,len(diffs)),2)}

def art_records():
    recs=[]
    for name in CAST:
        recs.append({"id":f"art/{name}/bible","kind":"character_bible","name":f"{NAMES[name]} bible Level2+",
                     "style":"livello2-cel+dipinto","tags":f"{name} bible 3 viste anatomia silhouette acting mani materiali",
                     "anatomy":ANATOMY[name],"views":VIEWS,"expressions":EXPRESSIONS,"poses":POSES,
                     "recipe":"art_direction_25d.draw_character retrieve-first"})
        for v in VIEWS: recs.append({"id":f"art/{name}/vista/{v}","kind":"character_view","name":f"{NAMES[name]} {v}","tags":f"{name} vista {v} personaggio","parent":f"art/{name}/bible"})
        for e in EXPRESSIONS: recs.append({"id":f"art/{name}/espressione/{e}","kind":"expression","name":f"{NAMES[name]} {e}","tags":f"{name} espressione {e} occhi bocca acting","parent":f"art/{name}/bible"})
        for p in POSES: recs.append({"id":f"art/{name}/posa/{p}","kind":"pose","name":f"{NAMES[name]} {p}","tags":f"{name} posa {p} silhouette","parent":f"art/{name}/bible"})
    for h in HANDS: recs.append({"id":f"art/mani/{h}","kind":"hands","name":f"Mano {h}","tags":f"mani dita {h} acting"})
    for m in MATERIALS: recs.append({"id":f"art/materiale/{m}","kind":"material","name":f"Materiale {m}","tags":f"materiale {m} superficie finitura"})
    for p,pal in PALETTES.items(): recs.append({"id":f"art/palette/{p}","kind":"palette","name":f"Palette {p}","tags":f"palette colori armonia {p}","colors":pal})
    for rig in ["giorno","tramonto","notte-neon"]:
        recs.append({"id":f"art/luci/{rig}","kind":"light_rig","name":f"Rig luci {rig}","tags":f"luci rig {rig} rim key fill"})
    recs.append({"id":"art/ambiente/orbit-notte","kind":"environment_art","name":"Ambiente Orbit notte",
                 "tags":"ambiente composizione terzi parallasse rim light nebbia pianeta cristalli",
                 "recipe":"art_direction_25d.environment"})
    return recs

def register(manifest_path=None):
    path=Path(manifest_path) if manifest_path else Path(__file__).parent/"asset_library"/"manifest.json"
    data=json.loads(path.read_text()); ids={a["id"] for a in data["assets"]}; added=0
    for r in art_records():
        if r["id"] not in ids: data["assets"].append(r); added+=1
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1))
    return {"aggiunti":added,"totale":len(data["assets"])}

def search(query,limit=8):
    words=set(query.lower().split()); scored=[]
    for r in art_records():
        score=len(words & set((r["id"]+" "+r.get("tags","")).lower().replace("/"," ").split()))
        if score: scored.append((score,r))
    return [r for _,r in sorted(scored,key=lambda x:-x[0])[:limit]]

def main(argv=None):
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("sheets"); s.add_argument("--out-dir",required=True)
    p=sub.add_parser("proof"); p.add_argument("--out",required=True)
    sub.add_parser("register"); q=sub.add_parser("search"); q.add_argument("query")
    a=ap.parse_args(argv)
    if a.cmd=="sheets": print(json.dumps([str(x) for x in make_sheets(a.out_dir)],ensure_ascii=False))
    elif a.cmd=="proof": print(json.dumps(make_proof(a.out),ensure_ascii=False))
    elif a.cmd=="register": print(json.dumps(register(),ensure_ascii=False))
    else: print(json.dumps(search(a.query),ensure_ascii=False,indent=1))

if __name__=="__main__": main()
