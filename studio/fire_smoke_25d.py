from PIL import Image,ImageDraw,ImageFilter
import random
def sprite(size,kind="fire",seed=42):
    if kind not in ("fire","smoke"): raise ValueError("kind")
    w,h=size;r=random.Random(seed);im=Image.new("RGBA",size);d=ImageDraw.Draw(im)
    for i in range(20):
        x=r.randrange(w);y=r.randrange(h);a=r.randint(10,30)
        d.ellipse((x-a,y-a,x+a,y+a),fill=(255,120,30,120) if kind=="fire" else (110,110,110,60))
    return im.filter(ImageFilter.GaussianBlur(6))
