"""Optional offline depth-map splitting. Accepts an externally generated grayscale depth map.
This is depth band separation, not semantic segmentation or background inpainting.
"""
from pathlib import Path
from PIL import Image, ImageChops

def split(image, depth, output, bands=4):
    if not 2<=bands<=12: raise ValueError("Invalid band count")
    with Image.open(image) as f: src=f.convert("RGBA")
    with Image.open(depth) as f: d=f.convert("L").resize(src.size,Image.Resampling.BILINEAR)
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    layers=[]
    for i in range(bands):
        lo=i*256//bands; hi=(i+1)*256//bands
        mask=d.point([255 if lo<=x<hi else 0 for x in range(256)])
        layer=src.copy()
        layer.putalpha(ImageChops.multiply(src.getchannel("A"),mask))
        p=out/f"depth_{i:02d}.png";layer.save(p)
        layers.append({"image":p.name,"depth":i/(bands-1),"keys":[[0,src.width/2,src.height/2,0]]})
    return layers
