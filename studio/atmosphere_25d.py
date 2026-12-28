from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import random
def fog(folder,size,seed=42):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    w,h=size;r=random.Random(seed)
    im=Image.new("RGBA",size);d=ImageDraw.Draw(im)
    for _ in range(24):
        x=r.randrange(w);y=r.randrange(h)
        d.ellipse((x-100,y-25,x+100,y+25),fill=(160,180,180,35))
    im.filter(ImageFilter.GaussianBlur(24)).save(p/"fog.png")
    return {"image":"fog.png","depth":1,"keys":[[0,w/2,h/2,0]]}
