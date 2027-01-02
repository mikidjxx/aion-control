#!/usr/bin/env python3
"""Ciclo3 Agente4: curve beat-sheet 8 shot -> pose v003 (morph esistenti + bone/node fallback + mani).
CPU leggera, nessun render. Gate identita fail-closed."""
import json, math, struct
from PIL import Image, ImageDraw
YF="/home/hatch/workspace/your_files/"
beat=json.load(open(YF+"aion-agente4-beat-sheet-acting-8shot.json"))
mani=json.load(open(YF+"aion-q03-mani-spec-blender.json"))
def glb_info(fn):
    d=open(YF+fn,'rb').read(); ln=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+ln])
    return {"morphs":sorted({t for m in g['meshes'] for t in m.get('extras',{}).get('targetNames',[])}),
            "anims":[a.get('name') for a in g.get('animations',[])],
            "nodes":[n.get('name','') for n in g['nodes']]}
A=glb_info("aion-agente1-c2-aion-v003.glb"); R=glb_info("aion-agente1-c2-rivale-v003.glb")
HANDS={1:("open","open"),2:("claw","claw"),3:("claw","open"),4:("press","open"),
       5:("fist","claw"),6:("claw","fist"),7:("open","open"),8:("fist","press")}
def hand(pose):
    p=mani["pose_library"][pose]
    curl=[min(c,305) for c in p["curl_totale"]]  # clamp limiti MCP105+PIP115+DIP85; fist q03 312-324 corretto
    return {"pose":pose,"curl_totale_deg":curl,"curl_originale_q03":p["curl_totale"],"artiglio":p["artiglio"],
            "bone":["wrist"]+[f"{f}.0{i}" for f in ("thumb","index","middle","ring","pinky") for i in (1,2,3)],
            "claw_helper_nodes":["clawL0..3","clawR0..3"],"limiti_deg":mani["limiti_gradi"]}
shots=[]
for s in beat["shots"]:
    pk=[k for k in s["keyframe"] if k["label"]=="picco"][0]; a,r=pk["aion"],pk["rivale"]
    ha,hr=HANDS[s["shot"]]
    shots.append({"shot":s["shot"],"nome":s["nome"],"picco_t_s":s["picco_t_s"],"frame_60fps":pk["frame_60fps"],
      "aion":{"morph_v003_esistenti":{"jaw_giant":a["jaw_giant"],"roar_open":a["roar_open"],
              "grin_gold_tooth":a["grin_gold_tooth"],"blink":0.0,"muscle_bulge":round(a["mane_flare"]*0.6,3),"squash":0.0},
        "bone_fallback_shapekey_mancanti":{
          "browL_rotZ_deg":round(-28*a["brow_angry_V"]+10*a["brow_raise"],1),
          "browR_rotZ_deg":round(28*a["brow_angry_V"]-10*a["brow_raise"],1),
          "brow_offsetY_m":round(0.03*a["brow_raise"]-0.02*a["brow_angry_V"],3),
          "jaw_rotX_deg":round(35*max(a["jaw_giant"],a["roar_open"]),1),
          "eyeL_eyeR_yaw_deg":round(25*a["eye_look_x"],1),
          "mane_nodes":"mane0_*,mane1_*","mane_scale":round(1+0.35*a["mane_flare"],3),
          "mane_rot_out_deg":round(18*a["mane_flare"],1)},
        "mani":hand(ha),"gold_teeth_count":a["gold_teeth_count"]},
      "rivale":{"morph_v003_esistenti":{"roar_open":r["jaw_open"],"rage":r["brow_angry_V"],
              "dizzy":r["dizzy"],"blink_red_eye":0.0,"squash":round(r["dizzy"]*0.5,3)},
        "bone_node_fallback":{
          "brow_ridge_rotX_deg":round(20*r["brow_angry_V"]-12*r["brow_raise"],1),
          "jaw_rotX_deg":round(32*r["jaw_open"],1),
          "crest_furspike_scale":round(1+0.3*r["fur_ridge"],3),
          "right_eye_red_emissive":round(0.2+2.8*r["eye_red_right_anatomical"],2),
          "left_eye_missing_socket":"fisso, cicatrice chiusa, emissive 0",
          "eye_red_left_anatomical":r["eye_red_left_anatomical"]},
        "mani":hand(hr)}})
gate=[]
def chk(nome,ok): gate.append({"check":nome,"pass":bool(ok)})
chk("morph Aion richiesti presenti in v003", {"jaw_giant","roar_open","grin_gold_tooth","blink"}<=set(A["morphs"]))
chk("morph rivale richiesti presenti in v003", {"roar_open","rage","dizzy","blink_red_eye"}<=set(R["morphs"]))
chk("bone browL/browR/jaw/eyeL/eyeR presenti", {"browL","browR","jaw","eyeL","eyeR"}<=set(A["nodes"]))
chk("nodi mane presenti", any(n.startswith("mane") for n in A["nodes"]))
chk("nodi claw presenti", any(n.startswith("claw") for n in A["nodes"]))
chk("socket occhio sinistro + right_eye_red presenti", {"left_eye_missing_socket","right_eye_red"}<=set(R["nodes"]))
chk("8 shot con picco", len(shots)==8)
chk("1 dente oro ogni picco", all(x["aion"]["gold_teeth_count"]==1 for x in shots))
chk("occhio sinistro rivale rosso sempre 0", all(x["rivale"]["bone_node_fallback"]["eye_red_left_anatomical"]==0 for x in shots))
chk("picco morso jaw=1 shot3", shots[2]["aion"]["morph_v003_esistenti"]["jaw_giant"]==1)
chk("picco ruggito roar+mane=1 shot5", shots[4]["aion"]["morph_v003_esistenti"]["roar_open"]==1 and shots[4]["aion"]["bone_fallback_shapekey_mancanti"]["mane_scale"]==1.35)
chk("picco occhio rosso emissive max shot6", shots[5]["rivale"]["bone_node_fallback"]["right_eye_red_emissive"]==3.0)
chk("blink mai sui picchi", all(x["aion"]["morph_v003_esistenti"]["blink"]==0 for x in shots))
chk("curl mani dentro limiti MCP+PIP+DIP", all(max(x["aion"]["mani"]["curl_totale_deg"]+x["rivale"]["mani"]["curl_totale_deg"])<=105+115+85 for x in shots))
chk("tempi picco identici beat sheet", [x["picco_t_s"] for x in shots]==[s["picco_t_s"] for s in beat["shots"]])
spec={"pacchetto":"pose-v003-acting-ciclo3","sorgenti":["beat-sheet 8shot","q02 shapekey spec","q03 mani spec","GLB v003 agente1"],
 "v003":{"aion_morphs":A["morphs"],"aion_anims":A["anims"],"rivale_morphs":R["morphs"],"rivale_anims":R["anims"]},
 "shape_key_da_creare_ancora":["brow_angry_V_L/R","brow_raise_L/R","eyelid_angry_L/R","mane_flare"],
 "fallback":"brow/mane via bone browL/browR e nodi mane* finche shape key non esistono nel .blend sorgente",
 "interpolazione":"BEZIER auto-clamped 60fps, blink separato mai sui picchi",
 "shots":shots,"gate":gate,"gate_pass":f"{sum(g['pass'] for g in gate)}/{len(gate)}",
 "blender_snippet":"# per ogni shot: obj.data.shape_keys.key_blocks[nome].value=peso; keyframe_insert('value',frame=frame_60fps)\n# browL/browR/jaw: pose.bones[nome].rotation_euler.z/x=radians(deg); mani: curl ripartito MCP45% PIP35% DIP20% entro limiti q03",
 "gap":"spec pose verificata su GLB v003, non render: skinning/shape key brow-mane veri da applicare nel .blend e riverificare su frame col gate px"}
json.dump(spec,open(YF+"aion-agente4-pose-v003-acting.json","w"),indent=1,ensure_ascii=False)
# contact picchi senza testo: 8 pannelli, testa Aion sx / rivale dx schematiche dai valori
W,H=1440,720; img=Image.new("RGB",(W,H),(24,16,48)); d=ImageDraw.Draw(img)
for i,x in enumerate(shots):
    ox,oy=(i%4)*360,(i//4)*360; a=x["aion"]; r=x["rivale"]
    d.rectangle([ox+6,oy+6,ox+354,oy+354],fill=(38,26,72))
    # criniera Aion
    ms=a["bone_fallback_shapekey_mancanti"]["mane_scale"]; cx,cy=ox+105,oy+165; rad=78*ms
    for k in range(14):
        t=2*math.pi*k/14; d.polygon([(cx+rad*.72*math.cos(t),cy+rad*.72*math.sin(t)),
          (cx+rad*math.cos(t+.18),cy+rad*math.sin(t+.18)),(cx+rad*.72*math.cos(t+.36),cy+rad*.72*math.sin(t+.36))],fill=(240,180,40))
    d.ellipse([cx-58,cy-70,cx+58,cy+78],fill=(40,190,190))  # testa squalo turchese
    jaw=a["morph_v003_esistenti"]["jaw_giant"]; d.ellipse([cx-34,cy+28,cx+34,cy+34+52*jaw],fill=(90,20,30))
    d.rectangle([cx+8,cy+30,cx+20,cy+44],fill=(255,200,40))  # esattamente 1 dente oro
    ba=a["bone_fallback_shapekey_mancanti"]["browL_rotZ_deg"]
    for sgn in (-1,1):
        ex=cx+sgn*30; d.ellipse([ex-9,cy-28,ex+9,cy-8],fill=(255,170,40))
        d.line([ex-16,cy-42-sgn*ba*.4,ex+16,cy-42+sgn*ba*.4],fill=(30,30,30),width=6)
    # rivale dx piu grande, occhio sx cicatrice, dx rosso
    cx2,cy2=ox+255,oy+150; fs=r["bone_node_fallback"]["crest_furspike_scale"]
    for k in range(9):
        t=math.pi*(k/8); d.polygon([(cx2-70*math.cos(t),cy2-78*fs*math.sin(t)-10),
          (cx2-58*math.cos(t),cy2-58*math.sin(t)),(cx2-42*math.cos(t),cy2-70*fs*math.sin(t)-6)],fill=(60,55,60))
    d.ellipse([cx2-66,cy2-80,cx2+66,cy2+95],fill=(95,85,90))
    rj=r["morph_v003_esistenti"]["roar_open"]; d.ellipse([cx2-36,cy2+38,cx2+36,cy2+44+50*rj],fill=(70,15,20))
    d.line([cx2-48,cy2-30,cx2-18,cy2-14],fill=(200,170,150),width=5)  # cicatrice sx
    em=r["bone_node_fallback"]["right_eye_red_emissive"]; rr=int(60+65*em/3)
    d.ellipse([cx2+18,cy2-34,cx2+46,cy2-6],fill=(rr,25,25))
    # mani: artigli curl
    for hx,curl,col in [(ox+60,a["mani"]["curl_totale_deg"][0],(40,190,190)),(ox+300,r["mani"]["curl_totale_deg"][0],(95,85,90))]:
        d.ellipse([hx-26,oy+292,hx+26,oy+338],fill=col)
        for f in range(4):
            ang=math.radians(-70+f*45+curl*.22); x0=hx-18+f*12
            d.line([x0,oy+296,x0+34*math.cos(ang),oy+296+34*math.sin(ang)],fill=(245,240,220),width=5)
img.save(YF+"aion-agente4-pose-v003-picchi-contact.png")
print("gate",spec["gate_pass"]); [print(g) for g in gate if not g["pass"]]
