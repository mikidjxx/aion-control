"""CPU multiplane renderer. Usage: python studio/multiplane.py scene.json s01.mp4.
Layers are RGBA PNGs ordered back to front; positions and pivots are pixels.
Keyframes are [seconds, x, y, angle_degrees]. Camera keyframes use x/y offsets.
"""
import json, math, sys, subprocess, tempfile
from pathlib import Path
from PIL import Image

def pose(keys, t):
    for a,b in zip(keys, keys[1:]):
        if t <= b[0]:
            u=max(0,min(1,(t-a[0])/(b[0]-a[0])))
            return [x+(y-x)*u for x,y in zip(a[1:],b[1:])]
    return keys[-1][1:]

def render(manifest, output):
    manifest, output = Path(manifest), Path(output)
    cfg=json.loads(manifest.read_text())
    w,h=cfg.get("size",[576,1024])
    fps=24
    duration=float(cfg["duration"])
    if not (0<duration<=30 and 0<w<=1080 and 0<h<=1920 and w%2==h%2==0):
        raise ValueError("Invalid render bounds")
    def keys(k):
        if not k or any(len(a)!=4 or not all(math.isfinite(v) for v in a) for a in k) or any(b[0]<=a[0] for a,b in zip(k,k[1:])):
            raise ValueError("Invalid keyframes")
        return k
    camera=keys(cfg.get("camera",[[0,0,0,0]]))
    layers=[]
    for l in cfg["layers"]:
        path=(manifest.parent/l["image"]).resolve()
        if not path.is_relative_to(manifest.parent.resolve()):
            raise ValueError("Asset outside scene directory")
        with Image.open(path) as im:
            img=im.convert("RGBA")
        layers.append((img,keys(l["keys"]),float(l.get("depth",1)),tuple(l.get("pivot",[img.width/2,img.height/2]))))
    if not layers: raise ValueError("No layers")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target=Path(tmp)/"clip.mp4"
        cmd=["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(round(duration*fps)):
                t=i/fps
                cx,cy,_=pose(camera,t)
                frame=Image.new("RGBA",(w,h),tuple(cfg.get("background",[12,18,24,255])))
                for img,k,depth,pivot in layers:
                    x,y,a=pose(k,t)
                    # Inverse affine transform rotates around the authored pivot.
                    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
                    x-=cx*depth; y-=cy*depth
                    px,py=pivot
                    layer=img.transform((w,h),Image.Transform.AFFINE,(c,s,px-c*x-s*y,-s,c,py+s*x-c*y),resample=Image.Resampling.BICUBIC)
                    frame.alpha_composite(layer)
                p.stdin.write(frame.convert("RGB").tobytes())
            p.stdin.close()
            if p.wait(): raise RuntimeError("ffmpeg failed")
            target.replace(output)
        finally:
            if p.poll() is None:
                p.kill(); p.wait()

if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    render(sys.argv[1],sys.argv[2])
