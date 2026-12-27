"""Local asset registry: content-addressed PNG storage with integrity checks."""
import hashlib, json, shutil
from pathlib import Path
from PIL import Image

def register(root, source, metadata):
    root,source=Path(root),Path(source)
    with Image.open(source) as im:
        if im.format!="PNG": raise ValueError("PNG required")
        im.verify()
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    folder=root/digest
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/"asset.png"
    if not target.exists(): shutil.copyfile(source,target)
    if hashlib.sha256(target.read_bytes()).hexdigest()!=digest: raise ValueError("Integrity failure")
    record={"sha256":digest,"metadata":metadata}
    (folder/"metadata.json").write_text(json.dumps(record,indent=2))
    return digest

def resolve(root,digest):
    if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest): raise ValueError("Invalid asset ID")
    p=Path(root)/digest/"asset.png"
    if hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise ValueError("Integrity failure")
    return p
