#!/usr/bin/env python3
"""Pose mani per gli 8 picchi acting arena, spec bone/limiti v003. CPU leggera."""
import json, struct, math
from pathlib import Path
from PIL import Image, ImageDraw

YF = Path(__file__).parent
LIMITS = {"MCP_curl_deg":[0,105],"PIP_curl_deg":[0,115],"DIP_curl_deg":[0,85],
          "thumb_opposition_deg":[0,70],"thumb_curl_deg":[0,90],
          "wrist_pitch_deg":[-45,45],"wrist_yaw_deg":[-30,30],"wrist_roll_deg":[-35,35],
          "spread_deg":[-24,24],"claw_extend":[0,1],"palm_cup":[0,1]}
FINGERS = ["index","middle","ring","pinky"]

def joints(total):
    # distribuzione cartoon: MCP/PIP/DIP, sempre entro limiti per total<=290
    return {"MCP":round(total*.36,1),"PIP":round(total*.38,1),"DIP":round(total*.26,1),"totale":total}

# pose: curl 4 dita, pollice opposizione/curl, polso pitch/yaw/roll, spread, artiglio, cup, contatto
POSES = {
 "open_curious":      ([18,8,16,28], 18,22, (-8, 10, 6), 14,.35,.15,"nessuno, palmo leggibile"),
 "half_claw":         ([86,74,82,98], 34,40, (10,-8,-10),10,.75,.35,"nessuno, minaccia contenuta"),
 "claw_guard":        ([128,112,122,146],42,48,(16,-12,-14),16,1,.45,"nessuno, artigli verso rivale"),
 "knuckle_press":     ([238,248,242,252],55,66,(34,0,0),-6,.25,.75,"nocche/piattaforma, peso scaricato"),
 "fist":              ([282,290,286,288],62,78,(12,0,-8),-10,.12,.9,"nessuno o impatto dichiarato"),
 "claw_rake":         ([150,132,142,164],46,54,(22,-16,-20),18,1,.5,"aria, traiettoria sx-dx senza penetrazione"),
 "pull_fist":         ([268,278,274,280],60,74,(-18,10,14),-8,.18,.85,"presa immaginaria tirata al petto"),
 "recoil_open":       ([34,22,38,52],24,28,(-24,16,18),20,.45,.1,"nessuno, dita allargate stupore"),
 "ground_grip":       ([224,236,232,244],58,70,(30,-6,4),-4,.3,.8,"piattaforma, 5 contatti target, gap 3px@720p"),
 "brace_press":       ([24,14,20,32],30,34,(38,0,0),8,.3,.65,"palmo su piattaforma, squash palmo .9"),
 "balance_open":      ([42,30,44,58],26,30,(-14,-18,-16),18,.4,.12,"nessuno, contrappeso"),
 "dizzy_limp":        ([96,118,88,132],20,36,(28,12,24),6,.2,.25,"nessuno, polso cadente asimmetrico"),
 "roar_claw_open":    ([104,88,98,120],38,44,(-20,-10,-22),20,1,.3,"nessuno, mani a cornice del ruggito"),
 "slam_prep_fist":    ([286,290,288,290],64,80,(26,0,6),-10,.35,.92,"pre-impatto, contatto solo al frame slam"),
 "lava_grip":         ([258,268,264,274],66,82,(18,-8,-6),-6,.45,.88,"masso lava, wrap 5 contatti, penetrazioni 0"),
 "shield_open":       ([58,44,56,72],32,38,(-30,8,10),16,.55,.35,"nessuno, palmo-schermo verso Aion"),
 "victory_fist":      ([276,286,282,284],60,76,(-28,0,-18),-8,.2,.9,"nessuno, pugno alto vittoria"),
 "wave_open":         ([10,4,12,24],16,18,(-12,14,20),15,.35,.1,"nessuno, saluto vittoria"),
 "defeated_press":    ([150,168,158,176],44,58,(40,6,-8),2,.25,.7,"palmo/nocche a terra, peso sconfitto"),
}
# (Aion L,R, Rivale L,R, intenzione)
ASSIGN = [
 (0.77,"open_curious","half_claw","knuckle_press","knuckle_press","ingresso curioso vs impassibile"),
 (2.52,"claw_guard","claw_guard","fist","fist","face-off, guardie asimmetriche in ampiezza"),
 (3.668,"claw_rake","pull_fist","recoil_open","ground_grip","morso gigante: rake+trazione, rivale si aggrappa"),
 (5.0,"brace_press","balance_open","dizzy_limp","dizzy_limp","reaction: Aion si puntella, rivale dizzy"),
 (6.76,"fist","roar_claw_open","claw_guard","claw_guard","ruggito dorato incorniciato, rivale in guardia"),
 (8.44,"claw_guard","fist","lava_grip","slam_prep_fist","occhio rosso: rivale prepara slam"),
 (9.8,"recoil_open","recoil_open","shield_open","recoil_open","breach megalodonte: stupore condiviso"),
 (11.58,"wave_open","victory_fist","defeated_press","dizzy_limp","vittoria Aion, rivale sconfitto"),
]
# asimmetria L/R: delta curl applicato alla mano sinistra (clamp totale<=290)
DELTA_L = [-14,18,-10,12,-16,14,-12,-18]

def hand(pose, side, delta):
    curl,opp,tcurl,wrist,spread,claw,cup,contact = POSES[pose]
    d = delta if side=="L" else 0
    fingers = {f:joints(max(0,min(290,c+d))) for f,c in zip(FINGERS,curl)}
    return {"pose":pose,"side_anatomical":side,
      "bone_target":{f"{f}.{i:02d}":None for f in ["thumb"]+FINGERS for i in (1,2,3)},
      "dita_curl_deg":fingers,
      "pollice":{"opposizione_deg":opp,"curl_totale_deg":tcurl,
                 "segmenti_deg":{"MCP":round(tcurl*.45,1),"IP":round(tcurl*.55,1)}},
      "polso_deg":{"pitch":wrist[0],"yaw":wrist[1] if side=="R" else -wrist[1],
                   "roll":wrist[2] if side=="R" else -wrist[2]},
      "spread_deg":spread,"claw_extend":claw,"palm_cup":cup,"contatto":contact,
      "interpolazione":"anticipazione -6f (curl x0.82) -> picco -> settle +8f (curl x0.94), BEZIER auto-clamped 60fps"}

def glb_info(name):
    p=YF/f"aion-agente1-c2-{name}-v003.glb"; d=p.read_bytes()
    ln=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+ln])
    nodes=[n.get('name','') for n in j['nodes']]
    joints=[j['nodes'][i].get('name') for i in j['skins'][0]['joints']]
    return {"file":p.name,"skin_joints":joints,
      "hand_joints":[x for x in joints if x in ("handL","handR")],
      "finger_mesh_nodes":sorted({n for n in nodes if n.startswith('finger')}),
      "claw_nodes":sorted({n for n in nodes if n.startswith('claw')}),
      "thumb_or_segment_bones":[x for x in joints if any(k in x for k in ('thumb','index','middle','ring','pinky','wrist'))]}

beat=json.loads((YF/"aion-agente4-beat-sheet-acting-8shot.json").read_text())
shots=[]
for i,(t,al,ar,rl,rr,intent) in enumerate(ASSIGN,1):
    shots.append({"shot":i,"picco_t_s":t,"frame_60fps":round(t*60)+1,"intenzione":intent,
      "aion":{"L":hand(al,"L",DELTA_L[i-1]),"R":hand(ar,"R",0),
              "identita":"pelle turchese, polsino oro, manica smoking, artigli avorio, 1 dente oro"},
      "rivale":{"L":hand(rl,"L",-DELTA_L[i-1]),"R":hand(rr,"R",0),
              "identita":"pelo charcoal, artigli scuri, placche vulcaniche, occhio sx cicatrice chiusa, solo dx rosso"}})

spec={"pacchetto":"mani-picchi-acting-v003","fps":60,"limiti":LIMITS,
 "v003_reale":{"aion":glb_info("aion"),"rivale":glb_info("rivale")},
 "errore_trovato":"v003 skin ha solo handL/handR: 4 mesh finger*/mano, nessun bone pollice/segmento dito. Le pose q03 a 5 dita NON sono eseguibili dito-per-dito sui v003 attuali.",
 "eseguibile_ora_v003":"rotazione handL/handR (polso), scala/rotazione clawL0..3/clawR0..3 Aion, pose intere via animazioni esistenti",
 "rig_da_aggiungere_nel_blend":["thumb.01/.02/.03","index.01/.02/.03","middle.01/.02/.03","ring.01/.02/.03","pinky.01/.02/.03 per mano (30 bone)","shape key knuckle_bulge/palm_cup/thenar_bulge/claw_extend/finger_web_stretch","marker contatto 5 dita + grip IK"],
 "shots":shots,
 "blender_snippet":"# per mano: pose.bones[f'{finger}.01'].rotation_euler.x=radians(MCP) ecc.; clamp ai limiti; keyframe a frame_60fps-6/picco/+8",
 "gap":"spec+contact schematico dai valori, non render: skinning dita, collisione mesh e acting film-3D da dimostrare su frame renderizzati"}

# gate
checks=[]
def chk(name,ok): checks.append({"check":name,"pass":bool(ok)})
allhands=[h for s in shots for c in ("aion","rivale") for h in (s[c]["L"],s[c]["R"])]
chk("32 mani (8 picchi x 2 personaggi x L/R)",len(allhands)==32)
chk("tempi picco identici beat-sheet",[s["picco_t_s"] for s in shots]==[s["picco_t_s"] for s in beat["shots"]])
chk("MCP<=105 PIP<=115 DIP<=85 ogni dito",all(v["MCP"]<=105 and v["PIP"]<=115 and v["DIP"]<=85 for h in allhands for v in h["dita_curl_deg"].values()))
chk("curl totale dito <=290 (sotto max articolare 305)",all(v["totale"]<=290 for h in allhands for v in h["dita_curl_deg"].values()))
chk("pollice opposizione<=70 curl<=90",all(h["pollice"]["opposizione_deg"]<=70 and h["pollice"]["curl_totale_deg"]<=90 for h in allhands))
chk("polso/spread entro limiti",all(abs(h["polso_deg"]["pitch"])<=45 and abs(h["polso_deg"]["yaw"])<=30 and abs(h["polso_deg"]["roll"])<=35 and abs(h["spread_deg"])<=24 for h in allhands))
chk("claw_extend/palm_cup in [0,1]",all(0<=h["claw_extend"]<=1 and 0<=h["palm_cup"]<=1 for h in allhands))
chk("asimmetria L/R ogni picco",all(s[c]["L"]["pose"]!=s[c]["R"]["pose"] or s[c]["L"]["dita_curl_deg"]!=s[c]["R"]["dita_curl_deg"] for s in shots for c in ("aion","rivale")))
chk("v003 handL/handR presenti entrambi",all(spec["v003_reale"][k]["hand_joints"]==["handL","handR"] for k in ("aion","rivale")))
chk("errore v003 dichiarato: 0 bone segmento/pollice",all(spec["v003_reale"][k]["thumb_or_segment_bones"]==[] for k in ("aion","rivale")))
chk("Aion claw nodes 8, rivale 0 (da creare)",len(spec["v003_reale"]["aion"]["claw_nodes"])==8 and spec["v003_reale"]["rivale"]["claw_nodes"]==[])
chk("1 dente oro Aion ogni picco (beat-sheet)",all(k["aion"]["gold_teeth_count"]==1 for s in beat["shots"] for k in s["keyframe"]))
chk("occhio sx rivale rosso sempre 0 (beat-sheet)",all(k["rivale"]["eye_red_left_anatomical"]==0 for s in beat["shots"] for k in s["keyframe"]))
chk("contatto dichiarato ogni mano",all(h["contatto"] for h in allhands))
spec["gate"]=checks; spec["gate_pass"]=all(c["pass"] for c in checks)
(YF/"aion-agente4-mani-picchi-v003.json").write_text(json.dumps(spec,ensure_ascii=False,indent=1))

# contact senza testo: 8 pannelli, Aion sx turchese/oro, rivale dx charcoal, mani schematiche dal curl
W,H=1440,720; img=Image.new("RGB",(W,H),(24,18,48)); dr=ImageDraw.Draw(img)
def draw_hand(cx,cy,scale,h,skin,cuff,clawc,flip):
    curl=[h["dita_curl_deg"][f]["totale"] for f in FINGERS]
    dr.rounded_rectangle([cx-34*scale,cy-10*scale,cx+34*scale,cy+42*scale],10*scale,fill=skin)
    dr.rectangle([cx-34*scale,cy+42*scale,cx+34*scale,cy+54*scale],fill=cuff)
    for i,c in enumerate(curl):
        x=cx+flip*(i-1.5)*17*scale; bend=c/290*1.9
        x2=x+flip*math.sin(bend)*30*scale; y2=cy-52*scale+ (1-math.cos(bend))*34*scale
        dr.line([x,cy-8*scale,x2,y2],fill=skin,width=max(3,int(11*scale)))
        cl=h["claw_extend"]*20*scale
        dr.line([x2,y2,x2+flip*math.sin(bend+.5)*cl,y2-math.cos(bend+.5)*cl],fill=clawc,width=max(2,int(4*scale)))
    # pollice
    dr.line([cx-flip*32*scale,cy+24*scale,cx-flip*58*scale,cy-6*scale],fill=skin,width=max(3,int(11*scale)))
for i,s in enumerate(shots):
    x=(i%4)*360; y=(i//4)*360
    dr.rectangle([x+6,y+6,x+354,y+354],fill=(38,28,74),outline=(120,90,200),width=2)
    # Aion sx: testa turchese, criniera oro, 1 dente oro
    dr.ellipse([x+38,y+28,x+122,y+112],fill=(245,180,40)); dr.ellipse([x+52,y+42,x+108,y+108],fill=(40,190,190))
    dr.rectangle([x+74,y+92,x+84,y+104],fill=(255,205,0))
    # rivale dx: testa charcoal, solo occhio dx schermo? anatomico dx = sx schermo del rivale rivolto a sx
    dr.ellipse([x+248,y+18,x+338,y+118],fill=(52,50,58))
    dr.ellipse([x+266,y+58,x+280,y+72],fill=(230,30,30))  # occhio destro anatomico
    dr.line([x+306,y+58,x+322,y+72],fill=(150,130,120),width=4)  # cicatrice sx
    draw_hand(x+58,y+215,0.85,s["aion"]["L"],(40,190,190),(245,180,40),(245,240,220),1)
    draw_hand(x+140,y+215,0.85,s["aion"]["R"],(40,190,190),(245,180,40),(245,240,220),-1)
    draw_hand(x+228,y+222,0.95,s["rivale"]["L"],(62,60,68),(90,60,50),(40,36,34),1)
    draw_hand(x+316,y+222,0.95,s["rivale"]["R"],(62,60,68),(90,60,50),(40,36,34),-1)
    dr.ellipse([x+168,y+318,x+192,y+342],fill=(255,205,0))  # marker picco, niente testo
img.save(YF/"aion-agente4-mani-picchi-v003-contact.png")
print("gate",sum(c['pass'] for c in checks),"/",len(checks),"PASS" if spec["gate_pass"] else "FAIL")
for c in checks: print(" ",c["pass"],c["check"])
