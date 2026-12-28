from PIL import Image,ImageDraw
import random
def landscape(size,seed=42):
    w,h=size;r=random.Random(seed);im=Image.new("RGBA",size,"#7896a0");d=ImageDraw.Draw(im)
    for color,base in [("#526e70",h*.55),("#344f49",h*.75),("#253a30",h*.9)]:
        pts=[(x,int(base-r.uniform(0,h*.2))) for x in range(0,w+32,32)]
        d.polygon([(0,h),*pts,(w,h)],fill=color)
    return im
