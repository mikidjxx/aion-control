"""Technical clip QA, using ffprobe and sampled frame differences."""
import json, subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

def inspect(path):
    path=Path(path)
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_streams","-show_format","-of","json",str(path)]))
    s=info["streams"][0]
    duration=float(info["format"]["duration"])
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-vf","fps=4,scale=96:96","-f","rawvideo","-pix_fmt","rgb24","-"])
    n=96*96*3
    frames=[Image.frombytes("RGB",(96,96),raw[i:i+n]) for i in range(0,len(raw)-n+1,n)]
    changes=[sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3 for a,b in zip(frames,frames[1:])]
    black=sum(max(ImageStat.Stat(f).mean)<8 for f in frames)
    try:
        from quality_motion import inspect as inspect_motion
        motion_diagnostic=inspect_motion(path)
    except (ImportError,ValueError,OSError,subprocess.CalledProcessError):
        motion_diagnostic={"diagnostic":"unavailable","artistic_pass":False}
    return {"motion_diagnostic":motion_diagnostic,"duration":duration,"width":s["width"],"height":s["height"],"fps":s["avg_frame_rate"],"samples":len(frames),"mean_motion":sum(changes)/max(1,len(changes)),"black_fraction":black/max(1,len(frames)),"technical_pass":len(frames)>1 and bool(changes) and max(changes)>0.5 and black==0}

if __name__=="__main__":
    import sys
    print(json.dumps(inspect(sys.argv[1]),indent=2))
