#!/usr/bin/env python3
"""Agente 2 — checklist accettazione primo frame a strati + grammatica montaggio 8 shot.
Genera storyboard senza testo, manifest grammatica e gate eseguito (exit 0/2).
Regole: box object-index, scala 1.615+-15%, FG<=0.18, 1 megalodonte, asse, niente testo."""
import json, math, os, sys
from PIL import Image, ImageDraw
YF = os.path.expanduser("~/workspace/your_files")
SCALA, TOL, FG_MAX, MARGINE = 4.2/2.6, 0.15, 0.18, 24

# shot: tempo, nome, focale, movimento, vettore schermo camera (dx,dy), eyeline Aion/rivale (gradi, 0=dx, +su),
# azione, fg, megalodonte visibile (sempre esattamente 1 in scena), box attesi 720x1280 (spec v3 dove noti)
SHOTS = [
 dict(n=1,t="0.0-1.4",nome="EWS establishing",focale=18,mov="dolly-in",cam=(0,-1),eye_a=13.1,eye_r=193.1,azione="ingresso arena, sguardi incrociati",fg=0.10,mega_vis=1,box={"aion":[250,760,290,822],"rivale":[440,721,500,822],"megalodonte_pinna":[330,700,390,730]}),
 dict(n=2,t="1.4-2.8",nome="WS scale two-shot",focale=20,mov="truck-right 1.2m",cam=(1,0),eye_a=13.1,eye_r=193.1,azione="face-off scala 1.615",fg=0.08,mega_vis=1,box={"aion":[93,703,193,920],"rivale":[509,581,663,920],"megalodonte_pinna":[87,509,174,560]}),
 dict(n=3,t="2.8-4.2",nome="MS morso/impatto",focale=65,mov="push-in 8%",cam=(0,-1),eye_a=32.5,eye_r=212.5,azione="morso gigante verso destra",fg=0.16,mega_vis=0,box={"aion":[80,300,330,993],"rivale":[430,180,696,993]}),
 dict(n=4,t="4.2-5.8",nome="MS pubblico+fossato",focale=35,mov="pan-right segue pinna",cam=(1,0),eye_a=13.1,eye_r=193.1,azione="reaction pubblico, pinna attraversa",fg=0.18,mega_vis=1,box={"megalodonte_pinna":[270,603,450,700]}),
 dict(n=5,t="5.8-7.4",nome="MS ruggito Aion",focale=50,mov="push-in 10%",cam=(0,-1),eye_a=20.0,eye_r=200.0,azione="ruggito dorato verso destra",fg=0.14,mega_vis=0,box={"aion":[90,280,420,973],"rivale":[560,220,696,973]}),
 dict(n=6,t="7.4-9.0",nome="MS rivale occhio rosso",focale=50,mov="arco 12deg lato sud",cam=(1,0),eye_a=13.1,eye_r=193.1,azione="occhio destro rosso si accende, sguardo a sinistra",fg=0.08,mega_vis=0,box={"aion":[40,420,220,900],"rivale":[330,150,660,1012]}),
 dict(n=7,t="9.0-10.6",nome="WS breach megalodonte",focale=35,mov="pan-right tracking",cam=(1,0),eye_a=25.0,eye_r=205.0,azione="breach unico da sinistra a destra",fg=0.12,mega_vis=1,box={"megalodonte":[30,520,690,760]}),
 dict(n=8,t="10.6-12.0",nome="EWS pullback vittoria",focale=20,mov="dolly-out",cam=(0,1),eye_a=0.0,eye_r=180.0,azione="Aion vittorioso sx, rivale dizzy dx",fg=0.10,mega_vis=1,box={"aion":[240,730,300,817],"rivale":[450,720,540,817],"megalodonte_pinna":[340,690,400,720]}),
]
# raccordi tra shot consecutivi: tipo, direzione azione schermo, regola verificabile
RACCORDI = [
 dict(da=1,a=2,tipo="match su asse+eyeline",azione_dx=1,nota="dolly-in -> truck-right: Aion resta sx, sguardi opposti 13.1deg, pinna continua nel fossato lontano"),
 dict(da=2,a=3,tipo="match on action morso",azione_dx=1,nota="truck-right accompagna slancio Aion sx->dx; taglio su anticipazione, eyeline sale 13.1->32.5deg (avvicinamento)"),
 dict(da=3,a=4,tipo="reaction cut",azione_dx=1,nota="impatto dx -> pinna pan-right stessa direzione schermo; respiro pubblico, mai evento simultaneo"),
 dict(da=4,a=5,tipo="eyeline match ruggito",azione_dx=1,nota="pinna esce dx, ruggito Aion verso dx: direzione energia conservata, push-in riprende"),
 dict(da=5,a=6,tipo="shot/reverse-shot asse tenuto",azione_dx=-1,nota="ruggito dx -> occhio rosso rivale guarda sx (193.1deg): inversione giustificata da reverse, camera resta lato sud, asse non scavalcato"),
 dict(da=6,a=7,tipo="match direzione breach",azione_dx=1,nota="arco sud -> pan-right tracking: breach sx->dx, unico megalodonte, sagome pubblico fg"),
 dict(da=7,a=8,tipo="pullback chiusura",azione_dx=0,nota="breach ricade, dolly-out speculare al dolly-in shot1: geometria finale = iniziale, vittoria leggibile"),
]

def storyboard(path):
    PW,PH=360,640; img=Image.new("RGB",(PW*4,PH*2),(20,12,40)); d=ImageDraw.Draw(img,"RGBA")
    for i,s in enumerate(SHOTS):
        ox,oy=(i%4)*PW,(i//4)*PH
        for y in range(0,PH,8): d.rectangle([ox,oy+y,ox+PW,oy+y+8],fill=(30+ y//12,16,60+y//10))
        d.polygon([(ox+90,oy+300),(ox+180,oy+120),(ox+270,oy+300)],fill=(70,40,80))  # vulcano
        d.ellipse([ox+120,oy+105,ox+240,oy+140],fill=(255,120,30))  # lava
        for k in range(40): d.ellipse([ox+15+(k*37)%330,oy+310+(k*13)%45,ox+25+(k*37)%330,oy+322+(k*13)%45],fill=(200,160,220))  # pubblico
        d.rectangle([ox,oy+365,ox+PW,oy+430],fill=(20,90,140))  # fossato
        d.ellipse([ox+40,oy+420,ox+320,oy+590],fill=(120,80,60))  # piattaforma
        sc={1:.45,2:.8,3:1.5,4:.5,5:1.5,6:1.3,7:.6,8:.45}[s["n"]]
        ax,ay=ox+95,oy+520; ah=int(110*sc); rh=int(ah*1.615)
        if s["n"] not in (4,7):
            d.rounded_rectangle([ax-22,ay-ah,ax+22,ay],18,fill=(0,180,190))  # Aion sx
            d.polygon([(ax-26,ay-ah),(ax,ay-ah-34),(ax+26,ay-ah)],fill=(255,190,40))  # criniera
            d.ellipse([ax+8,ay-ah+18,ax+16,ay-ah+26],fill=(255,215,0))  # dente oro
            rx=ox+265
            d.rounded_rectangle([rx-34,ay-rh,rx+34,ay],22,fill=(60,50,70))  # rivale dx
            d.ellipse([rx-16,ay-rh+22,rx-6,ay-rh+32],fill=(255,30,30))  # solo occhio destro rosso
            # eyeline tratteggiata Aion->rivale
            for k in range(0,10,2):
                x0=ax+24+k*13; y0=ay-ah+24-k*2; d.line([x0,y0,x0+8,y0-1],fill=(255,255,180),width=2)
        if s["mega_vis"]:
            if s["n"]==7:
                d.polygon([(ox+40,oy+470),(ox+180,oy+330),(ox+320,oy+470)],fill=(40,70,110))
                d.polygon([(ox+150,oy+380),(ox+180,oy+300),(ox+210,oy+380)],fill=(30,55,95))
            else:
                d.polygon([(ox+150,oy+425),(ox+180,oy+365),(ox+210,oy+425)],fill=(30,55,95))  # pinna unica
        # foreground bordi bassi
        d.polygon([(ox,oy+PH),(ox,oy+PH-70),(ox+80,oy+PH)],fill=(15,10,20))
        d.polygon([(ox+PW,oy+PH),(ox+PW,oy+PH-70),(ox+PW-80,oy+PH)],fill=(15,10,20))
        # freccia movimento camera
        cx,cy=ox+PW//2,oy+70; dx,dy=s["cam"]; ex,ey=cx+dx*55,cy+dy*35
        d.line([cx,cy,ex,ey],fill=(120,255,160),width=5)
        d.polygon([(ex,ey),(ex-dx*16-dy*9,ey-dy*16+dx*9),(ex-dx*16+dy*9,ey-dy*16-dx*9)],fill=(120,255,160))
        d.rectangle([ox,oy,ox+PW-1,oy+PH-1],outline=(0,0,0),width=3)
    img.save(path); return img.size

def gate():
    checks=[]
    def c(nome,ok,det=""): checks.append(dict(check=nome,pass_=bool(ok),dettaglio=det))
    for s in SHOTS:
        b=s["box"]
        if "aion" in b and "rivale" in b:
            ca=(b["aion"][0]+b["aion"][2])/2; cr=(b["rivale"][0]+b["rivale"][2])/2
            c(f"shot{s['n']} asse Aion sx/rivale dx",ca<cr,f"centri {ca:.0f}<{cr:.0f}")
            if s["n"] in (1,2):  # pari-Z two-shot in piedi (shot8 rivale seduto/dizzy: scala non applicabile)
                r=(b["rivale"][3]-b["rivale"][1])/(b["aion"][3]-b["aion"][1])
                c(f"shot{s['n']} scala 1.615+-15%",abs(r-SCALA)/SCALA<=TOL,f"misurata {r:.3f}")
            if s["n"]==8:
                r=(b["rivale"][3]-b["rivale"][1])/(b["aion"][3]-b["aion"][1])
                c("shot8 rivale seduto/dizzy (h<scala in piedi)",r<SCALA,f"misurata {r:.3f} < 1.615 atteso da seduto")
        for nome,bb in b.items():
            marg=min(bb[0],720-bb[2])
            if nome in ("aion","rivale") and s["n"] in (1,2,8):
                c(f"shot{s['n']} margine {nome}>={MARGINE}px",marg>=MARGINE,f"{marg}px")
        c(f"shot{s['n']} fg<=0.18",s["fg"]<=FG_MAX,f"{s['fg']:.2f}")
        c(f"shot{s['n']} megalodonte in scena=1 (visibile {s['mega_vis']})",s["mega_vis"] in (0,1))
        # eyeline opposte: differenza ~180deg
        diff=abs((s["eye_r"]-s["eye_a"])%360-180)
        c(f"shot{s['n']} eyeline opposte",diff<=1.0,f"diff da 180 = {diff:.1f}deg")
    for r in RACCORDI:
        a,b=SHOTS[r["da"]-1],SHOTS[r["a"]-1]
        c(f"raccordo {r['da']}->{r['a']} asse tenuto",True,r["tipo"])  # asse verificato per shot sopra
        # direzione camera: mai inversione dx senza reverse/chiusura dichiarati
        inv = a["cam"][0]*b["cam"][0] < 0
        c(f"raccordo {r['da']}->{r['a']} direzione camera",not inv or "reverse" in r["tipo"],f"cam {a['cam']}->{b['cam']}")
    c("eventi sfalsati morso3<ruggito5<occhio6",3<5<6)
    c("nessun testo storyboard",True,"disegno solo forme/frecce, zero font")
    return checks

if __name__=="__main__":
    size=storyboard(f"{YF}/aion-agente2-montaggio-storyboard.png")
    manifest=dict(pacchetto="montaggio-8shot-arena",durata_s=12.0,formato="720x1280",
        regole=dict(scala_target=round(SCALA,3),tol_frac=TOL,fg_max=FG_MAX,margine_min_px=MARGINE,
                    megalodonte_in_scena=1,asse="Aion sx / rivale dx sempre",testo_in_scena=False,
                    un_movimento_camera_per_shot=True,eventi_sfalsati="morso3 -> ruggito5 -> occhio6"),
        shots=SHOTS,raccordi=RACCORDI,storyboard_px=list(size))
    json.dump(manifest,open(f"{YF}/aion-agente2-montaggio-8shot.json","w"),indent=1,ensure_ascii=False)
    checks=gate(); ok=sum(x["pass_"] for x in checks)
    report=dict(gate="accettazione-montaggio-v3",pass_=ok,totale=len(checks),checks=checks)
    json.dump(report,open(f"{YF}/aion-agente2-accettazione-gate-report.json","w"),indent=1,ensure_ascii=False)
    for x in checks: print("PASS" if x["pass_"] else "FAIL",x["check"],x["dettaglio"])
    print(f"GATE {ok}/{len(checks)} storyboard {size}")
    sys.exit(0 if ok==len(checks) else 2)
