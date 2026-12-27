"""Compile hierarchical 2D joints into multiplane keyframes.
Each joint has a unique name, optional parent (listed earlier), local keys
[time,x,y,angle], and optional image/pivot. Render with multiplane.py.
"""
import json, math, sys
from pathlib import Path
from multiplane import pose, render

def compile_rig(cfg):
    fps=24
    duration=float(cfg["duration"])
    if not 0<duration<=30: raise ValueError("Invalid duration")
    joints=cfg["joints"]
    names=set()
    for j in joints:
        if j["name"] in names or (j.get("parent") is not None and j["parent"] not in names):
            raise ValueError("Duplicate joint or parent not listed first")
        names.add(j["name"])
        k=j["keys"]
        if not k or any(len(a)!=4 or not all(math.isfinite(v) for v in a) for a in k) or any(b[0]<=a[0] for a,b in zip(k,k[1:])):
            raise ValueError("Invalid keys")
    tracks={j["name"]:[] for j in joints}
    for i in range(math.ceil(duration*fps)+1):
        t=i/fps
        world={}
        for j in joints:
            x,y,a=pose(j["keys"],t)
            if j.get("parent") is not None:
                px,py,pa=world[j["parent"]]
                c,s=math.cos(math.radians(pa)),math.sin(math.radians(pa))
                x,y,a=px+c*x-s*y,py+s*x+c*y,pa+a
            world[j["name"]]=(x,y,a)
            tracks[j["name"]].append([t,x,y,a])
    layers=list(cfg.get("back_layers",[]))
    for j in sorted(joints,key=lambda j:j.get("order",0)):
        if "image" in j:
            layer={"image":j["image"],"keys":tracks[j["name"]],"depth":j.get("depth",1)}
            if "pivot" in j: layer["pivot"]=j["pivot"]
            layers.append(layer)
    layers.extend(cfg.get("front_layers",[]))
    return {**{k:v for k,v in cfg.items() if k not in ("joints","back_layers","front_layers")},"layers":layers}

if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit("python studio/rig2d.py rig.json scene.json")
    src,dst=map(Path,sys.argv[1:])
    if src.resolve().parent!=dst.resolve().parent: raise ValueError("Keep scene beside rig assets")
    dst.write_text(json.dumps(compile_rig(json.loads(src.read_text())),indent=2))
