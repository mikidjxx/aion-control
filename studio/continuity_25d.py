import hashlib
from pathlib import Path
def fingerprint(folder,names):
    root=Path(folder).resolve();out={}
    for name in names:
        p=(root/name).resolve()
        if not p.is_relative_to(root): raise ValueError("asset path")
        out[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out
def compare(expected,actual):
    return sorted(k for k in expected if expected[k]!=actual.get(k))
