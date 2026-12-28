"""Generate transparent eye sprites for articulated cartoon characters."""
from pathlib import Path
from PIL import Image,ImageDraw

def eye_assets(folder,size=(160,100),iris="#d9a342",skin="#526b39"):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    w,h=size
    if not 16<=w<=1024 or not 16<=h<=1024: raise ValueError("Invalid eye size")
    eye=Image.new("RGBA",size)
    d=ImageDraw.Draw(eye)
    d.ellipse((2,2,w-3,h-3),fill="#f1dfaa",outline="#18201a",width=3)
    eye.save(p/"eye.png")
    pupil=Image.new("RGBA",(w//3,h*3//4))
    d=ImageDraw.Draw(pupil);a,b=pupil.size
    d.ellipse((0,0,a-1,b-1),fill=iris)
    d.ellipse((a//3,3,2*a//3,b-4),fill="#101512")
    d.ellipse((a//4,b//5,a//3,b//3),fill="white")
    pupil.save(p/"pupil.png")
    lid=Image.new("RGBA",size)
    ImageDraw.Draw(lid).ellipse((2,2,w-3,h-3),fill=skin,outline="#18201a",width=3)
    lid.save(p/"lid.png")
    return ["eye.png","pupil.png","lid.png"]

def blink_keys(x,y,height,start,duration=0.25):
    if start<=0 or duration<=0: raise ValueError("Invalid blink timing")
    return [[0,x,y-height,0],[start,x,y-height,0],[start+duration/2,x,y,0],[start+duration,x,y-height,0]]
