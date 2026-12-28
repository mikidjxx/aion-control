from PIL import Image,ImageDraw
from pathlib import Path
def character(folder,color="#71934e"):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    for name,size in [("body",(180,100)),("head",(100,70)),("leg",(35,100))]:
        im=Image.new("RGBA",size);ImageDraw.Draw(im).ellipse((0,0,size[0]-1,size[1]-1),fill=color);im.save(p/(name+".png"))
    return ["body.png","head.png","leg.png"]
