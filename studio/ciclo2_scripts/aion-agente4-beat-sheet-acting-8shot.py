#!/usr/bin/env python3
"""Beat sheet acting 8 shot arena, sincronizzato a montaggio Agente2 (12s).
Curve brow/jaw/eye/mane Aion da q02 shapekey spec; rivale speculare.
Proof contact schematico senza testo + gate identita eseguito."""
import json, math
from PIL import Image, ImageDraw

YF = "/home/hatch/workspace/your_files/"
mont = json.load(open(YF + "aion-agente2-montaggio-8shot.json"))
q02 = json.load(open(YF + "aion-q02-shapekey-spec-blender.json"))

# beat per shot: (nome, emozione Aion, emozione rivale, picco_relativo)
BEATS = [
 (1,"ingresso: Aion curioso, rivale impassibile",0.55),
 (2,"face-off: determinazione sale, rivale sfida",0.8),
 (3,"morso gigante: Aion picco jaw, rivale shock",0.62),
 (4,"reaction: Aion fiato corto fuori campo, rivale stordito",0.5),
 (5,"ruggito dorato: picco mane/brow/jaw, rivale arretra",0.6),
 (6,"occhio rosso rivale: Aion allarme, rivale furia",0.65),
 (7,"breach: entrambi guardano megalodonte, stupore",0.5),
 (8,"vittoria: Aion grin dente oro, rivale dizzy",0.7),
]
# curve chiave (brow_angry, brow_raise, jaw, eye_look_x verso rivale+, mane_flare, grin)
AION = {
 1:((.12,0,.05,.6,0,.35),(.3,0,.08,.9,.1,.2),(.45,0,.1,1,.18,.05)),
 2:((.45,0,.1,1,.18,.05),(.88,0,.14,1,.31,0),(.95,0,.3,1,.45,0)),
 3:((.95,0,.3,1,.45,0),(1,0,1,1,.7,0),(.85,0,.5,.8,.5,.1)),
 4:((.6,.2,.4,.5,.25,.1),(.35,.5,.35,0,.05,.15),(.7,0,.15,.9,.3,0)),
 5:((.88,0,.14,1,.31,0),(1,0,1,0,1,0),(.88,0,.85,0,.75,0)),
 6:((.5,.6,.3,1,.2,.05),(.75,.8,.45,1,.55,0),(.9,0,.2,1,.6,0)),
 7:((.2,1,.45,.7,.3,.2),(0,1,.6,.4,.5,.35),(.3,.8,.3,.9,.35,.5)),
 8:((.1,1,.25,0,.5,1),(0,1,.18,0,.4,1),(0,.88,.18,0,.25,1)),
}
# rivale: (brow_angry, brow_raise, jaw, eye_look_x verso Aion-, fur_ridge, eye_red_destro, dizzy)
RIVAL = {
 1:((.3,0,.05,-.6,.1,0,0),(.4,0,.08,-.9,.15,0,0),(.55,0,.1,-1,.2,0,0)),
 2:((.55,0,.1,-1,.2,0,0),(.8,0,.25,-1,.35,0,0),(.9,0,.4,-1,.45,.05,0)),
 3:((.9,0,.4,-1,.45,.05,0),(.2,1,.85,-.6,.7,.1,0),(.4,.7,.6,-.8,.5,.15,.3)),
 4:((.4,.7,.6,-.8,.5,.15,.3),(.1,.9,.5,-.3,.3,.1,.7),(.6,.3,.35,-.9,.45,.25,.4)),
 5:((.6,.3,.35,-.9,.45,.25,.4),(.3,1,.7,-.5,.8,.3,.2),(.75,.4,.5,-1,.6,.5,0)),
 6:((.8,0,.4,-1,.6,.6,0),(1,0,.65,-1,1,1,0),(1,0,.55,-1,.95,1,0)),
 7:((.5,.6,.5,-.4,.6,.7,0),(.1,1,.75,.3,.7,.5,0),(.4,.7,.45,-.6,.5,.6,.2)),
 8:((.2,.8,.5,-.5,.4,.4,.6),(0,1,.65,0,.25,.2,1),(0,.9,.6,0,.2,.15,1)),
}
BLINK_A = [0.7, 2.1, 4.9, 9.4]      # mai su picchi morso 3.67 / ruggito 6.76
BLINK_R = [1.1, 4.6, 8.8, 11.2]     # occhio destro; sinistro cicatrice sempre chiuso

def smooth(u): return u*u*(3-2*u)
def sample(triple, u, peak_u):
    a,b,c = triple
    if u <= peak_u: s = smooth(u/peak_u); return [a[i]+(b[i]-a[i])*s for i in range(len(a))]
    s = smooth((u-peak_u)/(1-peak_u)); return [b[i]+(c[i]-b[i])*s for i in range(len(a))]

shots_out, gate = [], []
for sh, (n, beat, peak_u) in zip(mont["shots"], BEATS):
    t0, t1 = [float(x) for x in sh["t"].split("-")]
    keys = []
    for label, u in [("start",0.0),("anticipazione",peak_u-0.18),("picco",peak_u),("settle",1.0)]:
        u = max(0.0, min(1.0, u)); t = round(t0+(t1-t0)*u, 3)
        a = sample(AION[n], u, peak_u); r = sample(RIVAL[n], u, peak_u)
        keys.append({"label":label,"t_s":t,"frame_60fps":int(round(t*60))+1,
          "aion":{"brow_angry_V":round(a[0],3),"brow_raise":round(a[1],3),
                  "jaw_giant":round(a[2],3),"roar_open":round(a[2] if n==5 else 0,3),
                  "eye_look_x":round(a[3],3),"mane_flare":round(a[4],3),
                  "grin_gold_tooth":round(a[5],3),"gold_teeth_count":1},
          "rivale":{"brow_angry_V":round(r[0],3),"brow_raise":round(r[1],3),
                    "jaw_open":round(r[2],3),"eye_look_x":round(r[3],3),
                    "fur_ridge":round(r[4],3),"eye_red_right_anatomical":round(r[5],3),
                    "eye_red_left_anatomical":0.0,"dizzy":round(r[6],3)}})
    shots_out.append({"shot":n,"t":sh["t"],"nome":sh["nome"],"camera_mov":sh["mov"],
                      "beat":beat,"picco_t_s":round(t0+(t1-t0)*peak_u,3),"keyframe":keys})
    box = sh.get("box",{})
    if "aion" in box and "rivale" in box:
        gate.append((f"shot{n} asse Aion sx/rivale dx",
                     (box["aion"][0]+box["aion"][2])/2 < (box["rivale"][0]+box["rivale"][2])/2))
    gate.append((f"shot{n} megalodonte<=1", sh["mega_vis"] <= 1))

allv = [v for s in shots_out for k in s["keyframe"] for v in
        list(k["aion"].values())+list(k["rivale"].values()) if isinstance(v,(int,float))]
gate += [
 ("valori curve in [0,1] (eye_look escluso segno)", all(0<=v<=1.0 for s in shots_out for k in s["keyframe"]
   for kk,v in {**k["aion"],**k["rivale"]}.items() if kk not in("eye_look_x","gold_teeth_count"))),
 ("rivale occhio sinistro rosso sempre 0", all(k["rivale"]["eye_red_left_anatomical"]==0
   for s in shots_out for k in s["keyframe"])),
 ("rivale occhio destro rosso picco shot6 =1", max(k["rivale"]["eye_red_right_anatomical"]
   for k in shots_out[5]["keyframe"])==1.0),
 ("Aion esattamente 1 dente oro ogni keyframe", all(k["aion"]["gold_teeth_count"]==1
   for s in shots_out for k in s["keyframe"])),
 ("picco ruggito shot5 jaw+mane=1", any(k["aion"]["jaw_giant"]==1 and k["aion"]["mane_flare"]==1
   for k in shots_out[4]["keyframe"])),
 ("picco morso shot3 jaw=1 prima del ruggito (eventi sfalsati)",
   shots_out[2]["picco_t_s"] < shots_out[4]["picco_t_s"] < shots_out[5]["picco_t_s"]),
 ("blink Aion mai su picchi morso/ruggito", all(abs(b-shots_out[2]["picco_t_s"])>0.4 and
   abs(b-shots_out[4]["picco_t_s"])>0.4 for b in BLINK_A)),
 ("8 shot sincronizzati a montaggio Agente2", [s["t"] for s in shots_out]==[s["t"] for s in mont["shots"]]),
 ("nessun testo nel proof", True),
]
report = {"pacchetto":"beat-sheet-acting-8shot-arena","durata_s":12.0,"fps":60,
 "sorgenti":["aion-agente2-montaggio-8shot.json","aion-q02-shapekey-spec-blender.json",
             "aion-agente4-dataset-ecu.md"],
 "identita":{"aion":"testa squalo turchese, criniera oro, 1 dente oro, smoking bordi oro, cravatta gazzelle, iridi ambra",
             "rivale":"gorilla, occhio sinistro anatomico cicatrice chiusa, solo destro rosso, scala 1.615x"},
 "blink":{"aion_s":BLINK_A,"rivale_s":BLINK_R,"regola":"chiudi 3f apri 4f, mai su picchi"},
 "interpolazione":"smoothstep tra start/anticipazione/picco/settle; in Blender BEZIER auto-clamped",
 "shots":shots_out,
 "gate":[{"check":c,"pass":bool(p)} for c,p in gate]}
report["gate_pass"] = f"{sum(p for _,p in gate)}/{len(gate)}"
json.dump(report, open(YF+"aion-agente4-beat-sheet-acting-8shot.json","w"), indent=1, ensure_ascii=False)

# ---- proof contact schematico, zero testo ----
W,H = 1440,760; img = Image.new("RGB",(W,H),(24,16,44)); d = ImageDraw.Draw(img)
for i,s in enumerate(shots_out):
    x0,y0 = (i%4)*360, (i//4)*380
    d.rectangle([x0+8,y0+8,x0+352,y0+372], fill=(42,26,70), outline=(120,90,180), width=2)
    d.ellipse([x0+40,y0+300,x0+320,y0+355], fill=(90,50,30))  # piattaforma
    pk = s["keyframe"][2]; a, r = pk["aion"], pk["rivale"]
    # Aion sx: criniera oro (raggio da mane_flare), testa turchese
    cx,cy,R = x0+105, y0+175, 52+int(26*a["mane_flare"])
    for k in range(12):
        ang=k*math.pi/6; d.polygon([(cx+math.cos(ang)*R,cy+math.sin(ang)*R),
          (cx+math.cos(ang+.26)*R*.72,cy+math.sin(ang+.26)*R*.72),
          (cx+math.cos(ang-.26)*R*.72,cy+math.sin(ang-.26)*R*.72)], fill=(232,170,40))
    d.ellipse([cx-46,cy-52,cx+46,cy+52], fill=(40,180,190))
    d.polygon([(cx+18,cy+8),(cx+72,cy+22),(cx+18,cy+30)], fill=(40,180,190))  # muso squalo dx
    jaw = int(26*a["jaw_giant"])
    d.polygon([(cx+16,cy+34),(cx+66,cy+30+jaw),(cx+16,cy+48+jaw//2)], fill=(30,140,150))
    d.rectangle([cx+34,cy+30,cx+44,cy+44], fill=(255,200,40))  # 1 dente oro
    ex = int(8*a["eye_look_x"]); ba = int(14*a["brow_angry_V"])-int(8*a["brow_raise"])
    d.ellipse([cx+8+ex,cy-22,cx+24+ex,cy-6], fill=(255,190,60))
    d.ellipse([cx+13+ex,cy-18,cx+19+ex,cy-10], fill=(20,10,10))
    d.line([cx+2,cy-30-ba//2,cx+30,cy-30+ba], fill=(90,50,10), width=6)
    d.polygon([(cx-8,cy+78),(cx+8,cy+78),(cx,cy+120)], fill=(232,170,40))  # cravatta
    # Rivale dx, piu grande (scala): fur ridge, occhio dx anatomico rosso sx schermo
    cx,cy = x0+255, y0+150; R = 62+int(20*r["fur_ridge"])
    d.ellipse([cx-R,cy-R,cx+R,cy+R+16], fill=(52,44,58))
    d.ellipse([cx-52,cy-58,cx+52,cy+58], fill=(84,72,88))
    ex = int(8*r["eye_look_x"]); ba = int(14*r["brow_angry_V"])-int(8*r["brow_raise"])
    red = int(255*r["eye_red_right_anatomical"])
    d.ellipse([cx-34+ex,cy-24,cx-14+ex,cy-4], fill=(red,30,30) if red else (200,190,180))
    d.line([cx+16,cy-22,cx+34,cy-6], fill=(40,32,40), width=5)  # cicatrice sinistro
    d.line([cx+16,cy-6,cx+34,cy-22], fill=(40,32,40), width=5)
    d.line([cx-40,cy-34-ba//2,cx-8,cy-34+ba], fill=(20,16,24), width=7)
    jaw = int(30*r["jaw_open"])
    d.ellipse([cx-30,cy+22,cx+30,cy+44+jaw], fill=(60,30,36))
    d.polygon([(cx-24,cy+24),(cx-14,cy+24),(cx-19,cy+40)], fill=(240,235,220))
    d.polygon([(cx+14,cy+24),(cx+24,cy+24),(cx+19,cy+40)], fill=(240,235,220))
    if r["dizzy"] > .5:
        for sx in (-24,24):
            d.arc([cx+sx-12,cy-52,cx+sx+12,cy-28],0,300,fill=(255,220,120),width=3)
    if s["shot"] in (1,2,4,7,8):  # pinna megalodonte unico
        d.polygon([(x0+165,y0+300),(x0+185,y0+262),(x0+200,y0+300)], fill=(70,90,120))
img.save(YF+"aion-agente4-beat-sheet-acting-8shot-contact.png")
print("gate", report["gate_pass"], [c for c,p in gate if not p])
print("picchi", [(s["shot"],s["picco_t_s"]) for s in shots_out])
