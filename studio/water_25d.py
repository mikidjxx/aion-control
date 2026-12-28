from PIL import Image,ImageDraw
import math
def surface(size,phase=0):
    w,h=size;im=Image.new("RGBA",size);d=ImageDraw.Draw(im)
    for y in range(0,h,12):
        d.line([(x,y+3*math.sin(x/18+phase+y/20)) for x in range(w)],fill=(100,180,210,90),width=2)
    return im
