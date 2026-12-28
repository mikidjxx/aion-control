"""Generate reusable particle sprites and animated multiplane layers."""
import random, math
from pathlib import Path
from PIL import Image,ImageDraw

def particles(folder,duration,size=(576,1024),kind="dust",count=24,seed=42):
    if not 0<duration<=30 or not 1<=count<=64: raise ValueError("Invalid bounds")
    if kind not in ("dust","rain","embers"): raise ValueError("Unknown particle type")
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    rng=random.Random(seed)
    w,h=size
    im=Image.new("RGBA",(16,24))
    d=ImageDraw.Draw(im)
    if kind=="rain": d.line((10,0,4,23),fill=(160,200,230,150),width=2)
    elif kind=="embers": d.ellipse((5,8,11,14),fill=(255,160,40,210))
    else: d.ellipse((3,7,13,17),fill=(180,150,100,100))
    name=f"particle_{kind}.png";im.save(p/name)
    layers=[]
    for i in range(count):
        x,y=rng.uniform(0,w),rng.uniform(0,h)
        vx=rng.uniform(-15,15)
        vy=rng.uniform(80,140) if kind=="rain" else rng.uniform(-25,-8)
        keys=[[0,x,y,0],[duration,x+vx*duration,y+vy*duration,0]]
        layers.append({"image":name,"depth":rng.uniform(.8,1.3),"keys":keys})
    return layers
