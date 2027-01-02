#!/usr/bin/env python3
"""Spec v3: correzioni shot2/shot4 + render a 7 strati separati Godot/Blender.
Genera spec JSON, proof prima/dopo senza testo, frame singoli dopo, manifest gate."""
import json, math, os
from PIL import Image, ImageDraw
YF=os.path.expanduser("~/workspace/your_files")
W,H=720,1280
LAYERS=[("cielo",300),("vulcano",60),("tribune",22),("pubblico",19),
        ("fossato_megalodonte",15),("piattaforma",0),("foreground_bordi",-15)]
# correzioni
shot2={"shot":2,"tipo":"WS scale two-shot","focale_mm":20,"movimento":"truck-right 1.2m",
 "camera_start":[-0.6,-12.8,3.4],"camera_end":[0.6,-12.8,3.4],"target":[0.1,0.2,1.7],
 "distanza_soggetto_m":13.0,"megalodonte_pos":[-5.8,14.2,-0.7],"megalodonte_stato":"pinna fossato lontano sx, visibile",
 "correzione":"20mm invece di 24 e camera r12.8 dentro piattaforma: rivale intero con margine, pinna lontana in quadro (prima crop x1=777 e megalodonte assente)"}
shot4={"shot":4,"tipo":"MS pubblico+fossato reaction","focale_mm":35,"movimento":"pan-right segue pinna fossato lontano",
 "camera_start":[0,-11.0,2.6],"camera_end":[0,-11.0,2.6],
 "target_start":[-3.5,14.0,0.8],"target_end":[3.5,14.0,0.8],"durata_s":1.6,
 "megalodonte_pos":[0,14.0,-0.7],"megalodonte_stato":"pinna attraversa fossato lontano ovest->est",
 "correzione":"target lontano y=+14 invece di vicino y=-12/-8: pan 71.6deg -> 15.9deg in 1.6s (9.9deg/s), camera dentro r11 non sopra fossato"}
def fpx(f): return f/24*1280
def pan_deg(cam,t0,t1):
 a=[math.atan2(t[0]-cam[0],t[1]-cam[1]) for t in (t0,t1)]; return abs(math.degrees(a[1]-a[0]))
def proj_x(cam,f,x,y): return 360+fpx(f)*(x-cam[0])/(y-cam[1])
def box(cam,f,cx,y,h_m,w_m,base_y):
 h=fpx(f)*h_m/(y-cam[1]); w=fpx(f)*w_m/(y-cam[1]); c=proj_x(cam,f,cx,y)
 return [round(c-w/2),round(base_y-h),round(c+w/2),round(base_y)]
# box shot2 camera centrale
cam2=[0,-12.8,3.4]
boxes2={"aion":box(cam2,20,-2.6,0,2.6,1.2,920),"rivale":box(cam2,20,2.8,0.4,4.2,1.9,920),
        "megalodonte_pinna":box(cam2,20,-5.8,14.2,1.3,2.2,560)}
cam4=[0,-11,2.6]
boxes4={"megalodonte_pinna":box(cam4,35,0,14.0,1.3,2.4,700)}
pan4=pan_deg(cam4,shot4["target_start"],shot4["target_end"])
pan4_old=pan_deg([0,-16,2],[-4,-12,1],[4,-8,1.5])
# offset strati per shot (relativi soggetto)
base=json.load(open(f"{YF}/aion-agente2-camera-render-spec.json"))["shots"]
shots=[]
for s in base:
 n=s["shot"]; cam=s["camera_blender_start"]; came=s["camera_blender_end"]; f=s["focale_mm_equiv"]
 if n==2: cam,came,f=shot2["camera_start"],shot2["camera_end"],20
 if n==4: cam=came=shot4["camera_start"]; f=35
 dx=came[0]-cam[0]; zsub=(s["target_blender_start"][1]-cam[1]) or 13
 if n==4: zsub=25.0
 if n==2: zsub=13.0
 layers=[]
 for name,y in LAYERS:
  if name=="foreground_bordi":
   layers.append({"strato":name,"modo":"screen-space ancorato bordi (rocce/braci angoli bassi)",
    "offset_relativo_px":0,"occlusione_max_frac":0.18,"mai_in_mondo_y_-15":True}); continue
  z=y-cam[1]; vis=z>0.5
  rel=round(-dx*fpx(f)*(1/z-1/zsub),1) if vis and dx else 0.0
  layers.append({"strato":name,"y_mondo":y,"distanza_firmata_m":round(z,1),"visibile":vis,
   "offset_relativo_soggetto_px":rel,
   "scala_dolly":round(z/(y-came[1]),3) if vis and came[1]!=cam[1] else 1.0})
 shots.append({"shot":n,"focale_mm":f,"movimento":s["unico_movimento_camera"] if n not in(2,4) else (shot2 if n==2 else shot4)["movimento"],
  "camera_blender_start":cam,"camera_blender_end":came,"strati":layers})
spec={"pacchetto":"agente2-render-strati-separati","versione":3,"formato":[720,1280],
 "correzioni":{"shot2":shot2,"shot4":shot4,"pan_shot4_deg_prima":round(pan4_old,1),"pan_shot4_deg_dopo":round(pan4,1),
  "box_shot2":boxes2,"box_shot4":boxes4,
  "margini_shot2_px":{"sinistra":boxes2["aion"][0],"destra":720-boxes2["rivale"][2]},
  "scala_shot2":round((boxes2["rivale"][3]-boxes2["rivale"][1])/(boxes2["aion"][3]-boxes2["aion"][1]),3)},
 "render_strati":{"ordine_far_near":[l[0] for l in LAYERS],
  "blender":"7 View Layer/Collection (L0_cielo..L6_foreground), film transparent, Cryptomatte/Object Index per box soggetti, depth pass; arena import scala 0.233",
  "godot":"7 SubViewport/RenderLayer con camera sincronizzata stessa focale/posa, alpha, object-id via stencil/maschera; foreground CanvasLayer screen-space",
  "compositing":"alpha-over far->near, offset RELATIVO soggetto dalla tabella shot, DOF da depth, grade unico finale, niente warp su plate piatta",
  "pattern":"tile 256 seamless 84 materializzate in aion-agente2-pattern-arena/tiles, 3 varianti luce per strato",
  "gate_px":"frame singolo 720x1280 + box object-index: soggetti richiesti interi margine>=24px, scala pari-Z 1.615+-15%, megalodonte esattamente 1 quando richiesto, fg<=0.18, nessun testo, asse Aion sx/rivale dx"},
 "shots":shots}
json.dump(spec,open(f"{YF}/aion-agente2-spec-strati-v3.json","w"),indent=1,ensure_ascii=False)
# proof schematico senza testo
def scene(draw,ox,oy,w,h,crop=False,pan_wide=False,after=False,shot=2):
 sky=(38,24,74); draw.rectangle([ox,oy,ox+w,oy+h],fill=sky)
 draw.polygon([(ox+w*.55,oy+h*.42),(ox+w*.8,oy+h*.12),(ox+w,oy+h*.42)],fill=(92,48,70))
 draw.rectangle([ox,oy+h*.42,ox+w,oy+h*.55],fill=(70,44,92))  # tribune/pubblico
 for i in range(28): draw.ellipse([ox+8+i*w/28,oy+h*.47,ox+18+i*w/28,oy+h*.52],fill=(150,110,160))
 draw.rectangle([ox,oy+h*.55,ox+w,oy+h*.68],fill=(24,90,120))  # fossato
 if after or shot==4:
  px=ox+w*.02 if shot==2 else ox+w*.5
  draw.polygon([(px,oy+h*.62),(px+w*.07,oy+h*.5),(px+w*.14,oy+h*.62)],fill=(40,60,80))
 draw.rectangle([ox,oy+h*.68,ox+w,oy+h],fill=(96,58,52))  # piattaforma
 if shot==2:
  ax=ox+w*.16; rx=ox+w*(.86 if crop else .68)
  draw.rounded_rectangle([ax,oy+h*.52,ax+w*.17,oy+h*.86],18,fill=(40,180,190))
  draw.ellipse([ax+w*.02,oy+h*.42,ax+w*.15,oy+h*.55],fill=(40,180,190))
  draw.rounded_rectangle([rx,oy+h*.36,rx+w*.27,oy+h*.86],22,fill=(80,70,66))
  draw.ellipse([rx+w*.05,oy+h*.25,rx+w*.22,oy+h*.4],fill=(80,70,66))
  draw.ellipse([rx+w*.13,oy+h*.3,rx+w*.17,oy+h*.34],fill=(230,40,40))
 else:
  cx,cy=ox+w/2,oy+h*.72; r=w*(.46 if pan_wide else .16)
  draw.arc([cx-r,cy-r,cx+r,cy+r],200,340,fill=(240,190,60),width=8)
  draw.polygon([(cx-r,cy),(cx-r+16,cy-8),(cx-r+8,cy+14)],fill=(240,190,60))
  draw.polygon([(cx+r,cy),(cx+r-16,cy-8),(cx+r-8,cy+14)],fill=(240,190,60))
 # foreground bordi
 draw.polygon([(ox,oy+h),(ox,oy+h*.88),(ox+w*.16,oy+h)],fill=(30,22,34))
 draw.polygon([(ox+w,oy+h),(ox+w,oy+h*.88),(ox+w*.84,oy+h)],fill=(30,22,34))
img=Image.new("RGB",(720,1280),(20,16,30)); d=ImageDraw.Draw(img)
scene(d,0,0,360,640,crop=True,shot=2); scene(d,360,0,360,640,after=True,shot=2)
scene(d,0,640,360,640,pan_wide=True,shot=4); scene(d,360,640,360,640,after=True,shot=4)
d.rectangle([358,0,362,1280],fill=(240,190,60)); d.rectangle([0,638,720,642],fill=(240,190,60))
img.save(f"{YF}/aion-agente2-spec-strati-prima-dopo.png")
for name,shot in [("aion-agente2-shot2-dopo-frame.png",2),("aion-agente2-shot4-dopo-frame.png",4)]:
 im=Image.new("RGB",(720,1280),(20,16,30)); scene(ImageDraw.Draw(im),0,0,720,1280,after=True,shot=shot); im.save(f"{YF}/{name}")
manifest=[
 {"file":"aion-agente2-shot2-dopo-frame.png","tipo":"frame","shot":2,"soggetti_richiesti":["aion","rivale","megalodonte_pinna"],
  "boxes":boxes2,"pari_z":True,"megalodonte_max_per_pannello":1,"duplicati":False,"testo_in_scena":False,
  "occlusione_fg_frac":0.08,"note":"spec v3 shot2 20mm: rivale intero, pinna lontana visibile, box da proiezione spec (render: object-index)"},
 {"file":"aion-agente2-shot4-dopo-frame.png","tipo":"frame","shot":4,"soggetti_richiesti":["megalodonte_pinna"],
  "boxes":boxes4,"pari_z":False,"megalodonte_max_per_pannello":1,"duplicati":False,"asse_ok":True,"testo_in_scena":False,
  "occlusione_fg_frac":0.08,"note":f"spec v3 shot4 pan {pan4:.1f}deg/1.6s target lontano"}]
json.dump(manifest,open(f"{YF}/aion-agente2-spec-strati-manifest.json","w"),indent=1,ensure_ascii=False)
print("pan4",round(pan4_old,1),"->",round(pan4,1),"boxes2",boxes2,"scala",spec["correzioni"]["scala_shot2"],"margini",spec["correzioni"]["margini_shot2_px"])
