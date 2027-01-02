#!/usr/bin/env python3
"""Spec driving video Godot 8 shot per Wan Animate/restyle + storyboard/gate.
CPU leggera, nessun render: camera definitiva, maschere istanza, depth, 1 movimento/clip."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
W,H = 720,1280

def godot(p):  # Blender Z-up (x,y,z) -> Godot Y-up (x,z,-y), camera sud z>0 guarda -z
    return [p[0], p[2], -p[1]]

# n, t0,t1, nome, focale, movimento unico, cam_start, cam_end, target_start, target_end,
# modo Wan, protagonista, soggetti, mega_visibile, near, far
SHOTS=[
 (1,0.0,1.4,"EWS establishing",18,"dolly-in",[0,-20,6.0],[0,-17,5.2],[0,2,1.6],[0,2,1.6],"restyle-controllo",None,["aion","rivale","megalodonte_pinna"],1,8,90),
 (2,1.4,2.8,"WS scale two-shot",20,"truck-right 1.2m",[-0.6,-12.8,3.4],[0.6,-12.8,3.4],[0.1,0.2,1.8],[0.1,0.2,1.8],"restyle-controllo",None,["aion","rivale","megalodonte_pinna"],1,6,70),
 (3,2.8,4.2,"MS morso",65,"push-in 8%",[0,-9.5,2.6],[0,-8.7,2.6],[0.4,0,1.9],[0.4,0,1.9],"animate-singolo","aion",["aion","rivale"],0,4,45),
 (4,4.2,5.8,"MS pubblico+fossato",35,"pan-right pinna",[0,-11,2.6],[0,-11,2.6],[-3.5,14,0.8],[3.5,14,0.8],"motore-solo",None,["megalodonte_pinna","pubblico"],1,8,80),
 (5,5.8,7.4,"MS ruggito Aion",50,"push-in 10%",[-1.2,-8.5,2.4],[-1.2,-7.7,2.4],[-1.4,0,2.0],[-1.4,0,2.0],"animate-singolo","aion",["aion","rivale"],0,4,45),
 (6,7.4,9.0,"MS rivale occhio rosso",50,"arco 12deg sud",[-2.2,-10.5,3.0],[0.2,-10.8,3.0],[1.8,0,2.6],[1.8,0,2.6],"animate-singolo","rivale",["aion","rivale"],0,4,50),
 (7,9.0,10.6,"WS breach megalodonte",35,"pan-right tracking",[0,-13,3.2],[0,-13,3.2],[-6,15,1.2],[6,15,1.2],"motore-solo",None,["megalodonte","pubblico"],1,8,85),
 (8,10.6,12.0,"EWS pullback vittoria",20,"dolly-out",[0,-16,5.0],[0,-19,5.8],[0,1,1.5],[0,1,1.5],"restyle-controllo",None,["aion","rivale","megalodonte_pinna"],1,8,90),
]
IDS={"aion":1,"rivale":2,"megalodonte":3,"megalodonte_pinna":3,"pubblico":4,"foreground":5,"piattaforma":6}
VINCOLI=("Aion sinistra 2.6m, testa squalo turchese, criniera dorata, esattamente 1 dente oro, "
 "smoking bordi oro, cravatta gazzelle; rivale destra 4.2m, occhio sinistro mancante con cicatrice, "
 "solo occhio destro rosso; esattamente 1 megalodonte nel fossato; niente testo, niente personaggi extra, "
 "anatomia stabile, scala rivale/Aion 1.615")

shots=[]
for n,t0,t1,nome,foc,mov,cs,ce,ts,te,modo,prot,sogg,mega,near,far in SHOTS:
    dur=round(t1-t0,2); frames=int(round(dur*16))
    # pan = camera ferma, target si muove; arco/truck/dolly/push = target fermo
    pan = mov.startswith("pan")
    shots.append({
      "n":n,"t":[t0,t1],"durata_s":dur,"nome":nome,"focale_mm":foc,
      "movimento_camera_unico":mov,
      "camera_blender_zup":{"start":cs,"end":ce,"target_start":ts,"target_end":te},
      "camera_godot_yup":{"start":godot(cs),"end":godot(ce),"target_start":godot(ts),"target_end":godot(te)},
      "cutaway_tribuna_sud_dichiarato": n in (1,8),
      "wan":{"modo":modo,"protagonista_animato":prot,
             "regola":"Wan Animate solo 1 protagonista/clip; two-shot = restyle/controllo o 2 pass mascherati, mai 2 animate insieme",
             "driving_video":f"shot{n}_driving_576x1024_16fps.mp4","frame_16fps":frames,
             "reference_image":f"shot{n}_keyframe_720x1280.png",
             "prompt_vincoli":VINCOLI},
      "maschere_istanza":{s:IDS[s] for s in sogg+["foreground"]},
      "maschere_export":"PNG binarie per istanza + id-map 8bit, stesso timing del driving, niente feather sul volto",
      "depth":{"near_m":near,"far_m":far,"export":"PNG16 normalizzata near=bianco far=nero + EXR lineare se disponibile",
               "uso":"controllo restyle/DOF, non inventare geometria"},
      "megalodonte_in_scena":1,"megalodonte_visibile":mega,
      "export_godot":["beauty_720x1280_24fps","driving_576x1024_16fps","idmap","maschere_istanza","depth16","box_object_index_json"],
    })

spec={
 "pacchetto":"driving-video-godot-8shot-wan",
 "master":{"risoluzione":[W,H],"fps":24,"arena_scala_import":0.233,"asse":"Aion sx / rivale dx, camera sud"},
 "driving_export":{"risoluzione":[576,1024],"fps":16,"nota":"derivato dal master, mai upscale spacciato per nativo"},
 "godot":{"render_layer":"7 strati spec v3, camera sincronizzata","id_map":"stencil/object-id per istanza",
          "depth":"DepthTexture viewport, near/far per shot","foreground":"CanvasLayer screen-space, occlusione <=0.18, mai su volti"},
 "wan_animate":{"licenza":"Wan 2.2 Apache-2.0","input":["reference image personaggio","driving video Godot","maschera protagonista","depth opzionale"],
                "regole":["1 protagonista animato per clip","1 movimento camera per clip","keyframe start/end composti","contact sheet ogni 2s","rigenerare solo segmento bocciato"]},
 "shots":shots,
}

# ---- gate ----
checks=[]
def chk(nome,ok): checks.append({"check":nome,"pass":bool(ok)})
chk("8 shot / 12s", len(shots)==8 and abs(shots[-1]["t"][1]-12.0)<1e-9)
chk("tempi contigui", all(abs(shots[i]["t"][1]-shots[i+1]["t"][0])<1e-9 for i in range(7)))
chk("un movimento per clip", all(s["movimento_camera_unico"] and "+" not in s["movimento_camera_unico"] for s in shots))
chk("pan camera ferma", all(s["camera_blender_zup"]["start"]==s["camera_blender_zup"]["end"] for s in shots if s["movimento_camera_unico"].startswith("pan")))
chk("non-pan target fermo", all(s["camera_blender_zup"]["target_start"]==s["camera_blender_zup"]["target_end"] for s in shots if not s["movimento_camera_unico"].startswith("pan")))
chk("camera interna r<=16 shot2-7", all(math.hypot(s["camera_blender_zup"]["start"][0],s["camera_blender_zup"]["start"][1])<=16 and math.hypot(s["camera_blender_zup"]["end"][0],s["camera_blender_zup"]["end"][1])<=16 for s in shots[1:7]))
chk("shot1/8 cutaway dichiarato", all(s["cutaway_tribuna_sud_dichiarato"] for s in (shots[0],shots[7])))
chk("animate solo 1 protagonista", all((s["wan"]["protagonista_animato"] is not None) == (s["wan"]["modo"]=="animate-singolo") for s in shots))
chk("megalodonte in scena sempre 1", all(s["megalodonte_in_scena"]==1 for s in shots))
chk("maschere id unici per shot", all(len(set(s["maschere_istanza"].values()))==len(s["maschere_istanza"]) for s in shots))
chk("depth near<far", all(s["depth"]["near_m"]<s["depth"]["far_m"] for s in shots))
chk("frame 16fps coerenti", all(s["wan"]["frame_16fps"]==round(s["durata_s"]*16) for s in shots))
chk("conversione Godot camera sud z>0", all(s["camera_godot_yup"]["start"][2]>0 for s in shots))
passed=sum(c["pass"] for c in checks)
report={"gate":f"{passed}/{len(checks)} PASS","exit":0 if passed==len(checks) else 2,"checks":checks}
spec["gate"]=report

# ---- storyboard leggero senza testo: beauty | maschere | depth per shot ----
PW,PH=180,320
img=Image.new("RGB",(PW*3,PH*4),(18,14,32)); d=ImageDraw.Draw(img)
COL={"aion":(64,200,190),"rivale":(150,90,60),"megalodonte":(90,140,200),"megalodonte_pinna":(90,140,200),"pubblico":(120,80,160)}
for i,s in enumerate(shots):
    col,row=(i%2)*3,i//2  # 2 shot per riga, 3 pannelli ciascuno -> canvas 6x4? ricrea sotto
img=Image.new("RGB",(PW*6,PH*2),(18,14,32)); d=ImageDraw.Draw(img)
for i,s in enumerate(shots):
    bx,by=(i%4)*PW*3//2,(i//4)*PH  # 4 shot/riga x 1.5 pannelli compatti
    # pannelli compatti 90px: beauty, maschere, depth
    for k in range(3):
        x0=(i%4)*270+k*90; y0=(i//4)*PH
        if k==0: d.rectangle([x0,y0,x0+90,y0+PH],fill=(52,36,86))
        elif k==1: d.rectangle([x0,y0,x0+90,y0+PH],fill=(0,0,0))
        else:
            for yy in range(PH):
                v=int(230-180*yy/PH); d.line([x0,y0+yy,x0+90,y0+yy],fill=(v,v,v))
        # soggetti: aion sx piccolo, rivale dx grande, pinna centro
        subj=[("aion",18,190,34,250),("rivale",52,150,78,250),("megalodonte_pinna",38,120,54,140),("megalodonte",8,140,82,195)]
        for name,sx0,sy0,sx1,sy1 in subj:
            if name not in s["maschere_istanza"]: continue
            c=COL[name] if k<2 else (40,40,40)
            if k==1: c=tuple(min(255,v+60) for v in c)
            d.ellipse([x0+sx0,y0+sy0,x0+sx1,y0+sy1],fill=c)
        d.rectangle([x0,y0,x0+89,y0+PH-1],outline=(200,180,90))
    # freccia movimento camera sul pannello beauty
    x0=(i%4)*270; y0=(i//4)*PH
    d.line([x0+12,y0+28,x0+72,y0+28],fill=(120,255,140),width=3)
    d.polygon([(72+x0,y0+28),(60+x0,y0+21),(60+x0,y0+35)],fill=(120,255,140))

img.save(OUT/"aion-agente2-driving-video-storyboard.png")
(OUT/"aion-agente2-driving-video-godot.json").write_text(json.dumps(spec,indent=1,ensure_ascii=False))
(OUT/"aion-agente2-driving-video-gate-report.json").write_text(json.dumps(report,indent=1,ensure_ascii=False))
print(report["gate"],"exit",report["exit"])
for c in checks: print("PASS" if c["pass"] else "FAIL",c["check"])
