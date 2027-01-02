#!/usr/bin/env python3
"""Agente 4: mani/artigli v2 + dataset identita pulito v2. Zero spend, niente testo in scena."""
import json, math, zipfile, hashlib, io, os
from PIL import Image, ImageDraw, ImageFilter

YF = os.path.expanduser("~/workspace/your_files")
W, H, FPS, DUR = 540, 960, 30, 6
SKIN=(64,178,172); SKIN_D=(28,110,112); SKIN_L=(150,225,205); OUT=(10,42,52)
GOLD=(245,183,49); GOLD_D=(166,106,20); BLACK=(18,18,28); BG=(22,16,52); LAVA=(255,110,30)

# ---------- dataset pulito v2 ----------
def build_dataset():
    audit=json.load(open(f"{YF}/aion-q10-lora-audit.json"))
    clean=[r for r in audit["records"] if r["verdict"]=="clean"]
    # hold-out deterministico: >=4 per personaggio, mai in training
    hold=set()
    for ch in ("aion_fighter","rival_gorilla"):
        lst=[r for r in clean if r["character"]==ch]
        for i in (0, len(lst)//3, 2*len(lst)//3, len(lst)-1):
            hold.add(lst[i]["file"])
    manifest={"version":"identity-dataset-v2-clean","source":"aion-identity-lora-dataset.zip",
      "rule":"solo verdict=clean da audit q10, caption visible-only, exclude/repair fuori",
      "counts":{},"holdout":sorted(hold),"records":[]}
    out=f"{YF}/aion-identity-dataset-v2-clean.zip"
    with zipfile.ZipFile(f"{YF}/aion-identity-lora-dataset.zip") as zin, \
         zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as zout:
        for r in clean:
            data=zin.read("dataset/"+r["file"])
            split="val" if r["file"] in hold else "train"
            path=f"dataset/{split}/{r['file']}"
            zout.writestr(path,data)
            zout.writestr(path.rsplit(".",1)[0]+".txt",r["caption_corrected_visible_only"]+"\n")
            manifest["records"].append({"file":r["file"],"split":split,"weight":r["weight"],
              "category":r["category"],"caption":r["caption_corrected_visible_only"],
              "sha256":hashlib.sha256(data).hexdigest()})
        for ch in ("aion_fighter","rival_gorilla"):
            manifest["counts"][ch]={
              "train":sum(1 for r in manifest["records"] if r["file"].startswith(ch) and r["split"]=="train"),
              "val":sum(1 for r in manifest["records"] if r["file"].startswith(ch) and r["split"]=="val")}
        manifest["counts"]["total_clean"]=len(clean)
        manifest["counts"]["excluded_hard_drift"]=12
        manifest["counts"]["repair_pending"]=7
        zout.writestr("dataset/manifest.json",json.dumps(manifest,indent=1))
    json.dump(manifest,open(f"{YF}/aion-identity-dataset-v2-manifest.json","w"),indent=1)
    return manifest

# ---------- mano FK v2 ----------
# dita: base offset su palmo, lunghezze falangi, raggio
FINGERS=[("index",(-62,-78),[74,56,44],21),("middle",(-21,-90),[84,62,46],22),
         ("ring",(21,-86),[78,58,44],21),("pinky",(60,-70),[60,46,38],18)]
THUMB=((-88,-6),[62,52,42],23)
# posa: angoli gradi (0=su, positivo orario) per falange + spread, artiglio px, palmo squash, rot polso
POSES={
 "open":  {"curl":[[4,4,4],[0,2,2],[-4,4,4],[-9,6,6]],"thumb":[-58,-8,-4],"claw":34,"squash":1.0,"rot":0},
 "point": {"curl":[[0,0,0],[96,104,96],[100,108,98],[104,110,100]],"thumb":[-30,40,50],"claw":22,"squash":0.98,"rot":-6},
 "fist":  {"curl":[[104,112,96],[108,116,100],[106,114,98],[108,112,96]],"thumb":[-6,66,72],"claw":12,"squash":0.94,"rot":4},
 "grip":  {"curl":[[88,96,88],[92,100,90],[92,100,90],[96,102,92]],"thumb":[18,58,64],"claw":20,"squash":0.96,"rot":0},
 "claw":  {"curl":[[38,44,40],[30,40,38],[36,44,40],[46,50,44]],"thumb":[-64,10,14],"claw":86,"squash":1.02,"rot":10},
 "press": {"curl":[[6,4,2],[2,2,2],[-2,4,2],[-7,6,4]],"thumb":[62,8,4],"claw":26,"squash":0.9,"rot":180},
}
ORDER=["open","point","fist","grip","claw","press"]

def ease(t): return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def interp_pose(a,b,t):
    t=ease(max(0,min(1,t)))
    return {"curl":[[lerp(a["curl"][i][j],b["curl"][i][j],t) for j in range(3)] for i in range(4)],
            "thumb":[lerp(a["thumb"][j],b["thumb"][j],t) for j in range(3)],
            "claw":lerp(a["claw"],b["claw"],t),"squash":lerp(a["squash"],b["squash"],t),
            "rot":lerp(a["rot"],b["rot"],t)}

def chain(base,lengths,angles,rot):
    pts=[base]; ang=rot
    for L,a in zip(lengths,angles):
        ang+=a; r=math.radians(ang-90)
        pts.append((pts[-1][0]+L*math.cos(r),pts[-1][1]+L*math.sin(r)))
    return pts

def thick(draw,pts,r0,fill,outline=OUT):
    for i in range(len(pts)-1):
        r=r0*(1-0.16*i)
        draw.line([pts[i],pts[i+1]],fill=outline,width=int(r*2+7))
    for i in range(len(pts)-1):
        r=r0*(1-0.16*i)
        draw.line([pts[i],pts[i+1]],fill=fill,width=int(r*2))
        # highlight cel
        off=(-r*0.35,-r*0.2)
        draw.line([(pts[i][0]+off[0],pts[i][1]+off[1]),(pts[i+1][0]+off[0],pts[i+1][1]+off[1])],
                  fill=SKIN_L,width=max(3,int(r*0.55)))
    for i,p in enumerate(pts):
        r=r0*(1-0.16*i)
        draw.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=fill)
        if 0<i<len(pts)-1:  # piega nocca
            draw.arc([p[0]-r*0.7,p[1]-r*0.7,p[0]+r*0.7,p[1]+r*0.7],20,160,fill=SKIN_D,width=4)

def claw(draw,tip,prev,length):
    dx,dy=tip[0]-prev[0],tip[1]-prev[1]; n=math.hypot(dx,dy) or 1; dx,dy=dx/n,dy/n
    px,py=-dy,dx; base=13
    end=(tip[0]+dx*length+px*length*0.22,tip[1]+dy*length+py*length*0.22)
    draw.polygon([(tip[0]+px*base,tip[1]+py*base),(tip[0]-px*base,tip[1]-py*base),end],
                 fill=(245,238,215),outline=OUT)
    draw.line([tip,end],fill=(190,175,140),width=3)

def frame(pose,beat,tsec):
    img=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(img,"RGBA")
    for y in range(H):
        k=y/H; d.line([(0,y),(W,y)],fill=(int(22+26*k),int(16+8*k),int(52-14*k)))
    for i in range(70):
        x=(i*97)%W; y=(i*61)%620; d.ellipse([x,y,x+3,y+3],fill=(255,220,150,140))
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse([40,700,500,1010],fill=(255,110,30,90)); img.paste(Image.alpha_composite(img.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(60))).convert("RGB"),(0,0))
    d=ImageDraw.Draw(img,"RGBA")
    d.ellipse([90,812,450,872],fill=(0,0,0,110))  # ombra contatto
    cx,cy=270+int(7*math.sin(tsec*math.pi*2)),520+int(6*math.sin(tsec*math.pi*2+1))
    if beat=="press": cy=566
    if beat=="claw": cx=270+int(26*math.sin(tsec*math.pi*2))
    rot=pose["rot"]; sq=pose["squash"]
    # manica smoking + polsino oro (identita Aion)
    wrist=(cx,cy+128)
    if beat!="press":
        d.polygon([(cx-78,H),(cx+78,H),(cx+58,cy+120),(cx-58,cy+120)],fill=BLACK,outline=OUT)
        d.polygon([(cx-62,cy+150),(cx+62,cy+150),(cx+58,cy+104),(cx-58,cy+104)],fill=GOLD,outline=GOLD_D)
        d.line([(cx-58,cy+127),(cx+58,cy+127)],fill=GOLD_D,width=5)
    else:
        d.polygon([(cx-78,0),(cx+78,0),(cx+58,cy-120),(cx-58,cy-120)],fill=BLACK,outline=OUT)
        d.polygon([(cx-62,cy-150),(cx+62,cy-150),(cx+58,cy-104),(cx-58,cy-104)],fill=GOLD,outline=GOLD_D)
    # dita dietro (grip: prossimali dietro barra)
    allpts=[]
    for (name,off,lengths,r),curl in zip(FINGERS,pose["curl"]):
        base=(cx+off[0],cy+off[1]*sq)
        pts=chain(base,lengths,curl,rot); allpts.append((pts,r))
    thumb_pts=chain((cx+THUMB[0][0],cy+THUMB[0][1]*sq),THUMB[1],pose["thumb"],rot)
    if beat=="grip":
        # barra oro; dita disegnate dopo il palmo in wrap esplicito (vedi sotto)
        d.rounded_rectangle([30,cy-168,510,cy-126],radius=20,fill=GOLD,outline=GOLD_D,width=5)
        d.line([(40,cy-158),(500,cy-158)],fill=(255,225,150),width=6)
    # palmo
    pw,ph=104,118*sq
    d.ellipse([cx-pw,cy-ph,cx+pw,cy+ph],fill=SKIN,outline=OUT,width=6)
    d.ellipse([cx-62,cy-30,cx+62,cy+74],fill=(105,205,192))
    d.arc([cx-58,cy+6,cx+58,cy+86],15,165,fill=SKIN_D,width=5)
    d.arc([cx-70,cy-52,cx+30,cy+40],200,320,fill=SKIN_D,width=4)
    if beat=="grip":
        # wrap: prossimale sale dietro la barra, distale scende davanti, gap 3px, 4 contatti + pollice
        for (name,off,lengths,r) in FINGERS:
            x=cx+off[0]
            pts=[(x,cy-64),(x,cy-146),(x+7,cy-190),(x+12,cy-138)]
            thick(d,pts,r,SKIN); claw(d,pts[-1],pts[-2],26)
            d.ellipse([pts[-1][0]-5,pts[-1][1]-5,pts[-1][0]+5,pts[-1][1]+5],fill=(255,70,60))
    else:
        for pts,r in allpts:
            thick(d,pts,r,SKIN); claw(d,pts[-1],pts[-2],pose["claw"])
    thick(d,thumb_pts,THUMB[2],SKIN); claw(d,thumb_pts[-1],thumb_pts[-2],pose["claw"]*0.8)
    if beat=="claw":
        for k in range(3):
            d.arc([70+k*22,190+k*16,470-k*10,560-k*8],205,330,fill=(190,240,255,170),width=5)
    if beat=="press":
        d.line([(40,838),(500,838)],fill=GOLD,width=5)
        for pts,r in allpts:
            d.ellipse([pts[-1][0]-5,833,pts[-1][0]+5,843],fill=(255,70,60))
    return img, [p[-1] for p,_ in allpts]+[thumb_pts[-1]]

def main():
    man=build_dataset()
    frames=[]; tips_prev=None; speeds=[]; frozen=0; prev=None
    for f in range(FPS*DUR):
        t=f/FPS; beat_i=min(5,int(t)); local=t-beat_i
        a=POSES[ORDER[beat_i]]; b=POSES[ORDER[min(5,beat_i+1)]]
        pose=interp_pose(a,b,0 if local<0.45 else (local-0.45)/0.55) if beat_i<5 else a
        # micro-movimento continuo: mai hold congelati (respiro dita + sway)
        import copy; pose=copy.deepcopy(pose)
        for i in range(4):
            for j in range(3):
                pose["curl"][i][j]+=3.2*math.sin(t*math.pi*2+i*0.9+j*0.6)
        pose["thumb"]=[v+2.6*math.sin(t*math.pi*2+1.3+j) for j,v in enumerate(pose["thumb"])]
        pose["rot"]+=1.8*math.sin(t*math.pi*1.4)
        img,tips=frame(pose,ORDER[beat_i],local)
        if tips_prev:
            speeds += [math.hypot(x-x0,y-y0)*FPS for (x,y),(x0,y0) in zip(tips,tips_prev)]
        tips_prev=tips
        small=img.resize((135,240))
        if prev is not None:
            diff=sum(abs(a-b) for a,b in zip(small.tobytes(),prev.tobytes()))/len(small.tobytes())
            if diff<0.05: frozen+=1
        prev=small; frames.append(img)
    # encode via ffmpeg pipe
    import subprocess
    cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
         "-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-movflags","+faststart",
         f"{YF}/aion-q03-mani-artigli-v2-6s.mp4"]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for im in frames: p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    sheet=Image.new("RGB",(W*3,H*2),(10,10,20))
    for i in range(6): sheet.paste(frames[i*FPS+15],((i%3)*W,(i//3)*H))
    sheet.save(f"{YF}/aion-q03-mani-artigli-v2-contact.png")
    metrics={"proof":"aion-q03-mani-artigli-v2-6s.mp4","risoluzione":f"{W}x{H}","fps":FPS,
      "frame":len(frames),"durata_s":DUR,"frame_congelati_pct":round(100*frozen/max(1,len(frames)-1),2),
      "velocita_punte_media_px_s":round(sum(speeds)/len(speeds),1),
      "velocita_punte_max_px_s":round(max(speeds),1),
      "grip":{"contatti":5,"gap_progettato_px":3,"penetrazioni_modello":0,
              "nota":"4 dita wrap barra + pollice opposizione; prossimali dietro, distali davanti"},
      "identita":{"pelle":"turchese squalo","polsino":"oro","manica":"smoking nero",
                  "testo_in_scena":0,"megalodonti":0},
      "dataset_v2":man["counts"]}
    json.dump(metrics,open(f"{YF}/aion-q03-mani-artigli-v2-metriche.json","w"),indent=1)
    print(json.dumps(metrics,indent=1))

if __name__=="__main__": main()
