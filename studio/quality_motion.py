"""Camera-compensated motion diagnostic, not artistic approval.
Uses Pillow and NumPy on a bounded CPU sample set. Translation only; cuts,
rotations and zoom can inflate residuals. Use optional subject ROI for shots.
"""
import json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
def compare(a,b,roi=None,max_shift=18):
    a=np.asarray(a,dtype=np.float32);b=np.asarray(b,dtype=np.float32)
    if a.shape!=b.shape or a.ndim!=2: raise ValueError("Equal grayscale frames required")
    h,w=a.shape
    # High-pass + Hann window limits border leakage. Phase correlation estimates global translation.
    win=np.outer(np.hanning(h),np.hanning(w))
    fa=np.fft.fft2((a-a.mean())*win); fb=np.fft.fft2((b-b.mean())*win)
    cross=fb*np.conj(fa);corr=np.abs(np.fft.ifft2(cross/np.maximum(np.abs(cross),1e-8)))
    y,x=np.unravel_index(np.argmax(corr),corr.shape);dy=int(y if y<=h//2 else y-h);dx=int(x if x<=w//2 else x-w)
    peak=float(corr[y,x]);valid=abs(dx)<=max_shift and abs(dy)<=max_shift and peak>.035
    if not valid: return {"reliable":False,"camera_dx":dx,"camera_dy":dy,"peak":round(peak,4),"residual":None}
    xa,xb=max(0,-dx),max(0,dx);ya,yb=max(0,-dy),max(0,dy)
    ww,hh=w-abs(dx),h-abs(dy)
    delta=np.abs(a[ya:ya+hh,xa:xa+ww]-b[yb:yb+hh,xb:xb+ww])
    # Ignore tiny resampling noise; residual fraction is motion unlike a simple pan.
    residual=float(np.mean(delta>15));roi_res=None
    if roi is not None:
        x0,y0,x1,y1=roi
        left,right=max(0,int(x0*w)-xb),min(ww,int(x1*w)-xb)
        top,bottom=max(0,int(y0*h)-yb),min(hh,int(y1*h)-yb)
        if right>left and bottom>top: roi_res=float(np.mean(delta[top:bottom,left:right]>15))
    return {"reliable":True,"camera_dx":dx,"camera_dy":dy,"peak":round(peak,4),"residual":round(residual,4),"subject_roi_residual":None if roi_res is None else round(roi_res,4)}
def inspect(path,roi=None):
    path=Path(path);w,h=96,160;count=4*60
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-t","60","-vf",f"fps=4,scale={w}:{h},format=gray","-frames:v",str(count),"-f","rawvideo","-pix_fmt","gray","-"])
    n=w*h;frames=[np.frombuffer(raw[i:i+n],dtype=np.uint8).reshape(h,w) for i in range(0,len(raw)-n+1,n)]
    rows=[compare(a,b,roi) for a,b in zip(frames,frames[1:])]
    good=[r for r in rows if r["reliable"]]
    median=float(np.median([r["residual"] for r in good])) if good else None
    status="insufficient_evidence" if len(good)<max(2,len(rows)//2) else "review_camera_only" if median<.025 else "independent_or_complex_motion_detected"
    return {"sample_pairs":len(rows),"reliable_pairs":len(good),"median_residual":median,"diagnostic":status,"artistic_pass":False,"method":"translation-compensated differences; cuts/zoom/rotation confound results"}
if __name__=="__main__":
    import sys
    print(json.dumps(inspect(sys.argv[1]),indent=2))
