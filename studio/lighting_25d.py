from PIL import Image
from pathlib import Path
import math
def light_layer(folder,size,center,radius,color=(255,190,90),strength=.3):
    w,h=size
    if radius<=0 or not 0<=strength<=1: raise ValueError("Invalid light")
    im=Image.new("RGBA",size)
    im.putdata([(*color,round(255*strength*max(0,1-math.hypot(x-center[0],y-center[1])/radius)**2)) for y in range(h) for x in range(w)])
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    im.save(p/"light.png")
    return {"image":"light.png","depth":0,"keys":[[0,w/2,h/2,0]]}
