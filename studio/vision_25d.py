"""Offline vision adapters. Supply pre-downloaded model directories.
No remote inference, downloads or paid fallback.
"""
import os
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["TRANSFORMERS_OFFLINE"]="1"
from pathlib import Path
from PIL import Image, ImageChops

def engine(task, model_dir, device=-1):
    from transformers import pipeline
    p=Path(model_dir).resolve()
    if not (p/"config.json").is_file(): raise ValueError("Local model missing")
    return pipeline(task,model=str(p),device=device,trust_remote_code=False)

def depth(image, model_dir, output, device=-1):
    with Image.open(image) as f: src=f.convert("RGB")
    result=engine("depth-estimation",model_dir,device)(src)
    result["depth"].convert("L").resize(src.size).save(output)
    return Path(output)

def segment(image, model_dir, output, device=-1, limit=24):
    import numpy as np
    if not 1<=limit<=64: raise ValueError("Invalid mask limit")
    with Image.open(image) as f: src=f.convert("RGBA")
    result=engine("mask-generation",model_dir,device)(src.convert("RGB"),points_per_batch=16,pred_iou_thresh=0.88)
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    paths=[]
    for i,mask in enumerate(result["masks"][:limit]):
        if hasattr(mask,"detach"): mask=mask.detach().cpu().numpy()
        a=np.asarray(mask).squeeze()
        if a.ndim!=2: raise ValueError("Unexpected mask shape")
        alpha=Image.fromarray((a>0).astype("uint8")*255).resize(src.size,Image.Resampling.NEAREST)
        layer=src.copy()
        layer.putalpha(ImageChops.multiply(src.getchannel("A"),alpha))
        p=out/f"mask_{i:02d}.png";layer.save(p);paths.append(p)
    return paths
