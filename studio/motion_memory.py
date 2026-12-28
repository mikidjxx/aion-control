import json,hashlib
from pathlib import Path
def save(root,recipe):
    raw=json.dumps(recipe,sort_keys=True,allow_nan=False).encode()
    key=hashlib.sha256(raw).hexdigest()
    p=Path(root);p.mkdir(parents=True,exist_ok=True)
    (p/(key+".json")).write_bytes(raw)
    return key
def load(root,key):
    if len(key)!=64 or any(c not in "0123456789abcdef" for c in key): raise ValueError("Invalid key")
    raw=(Path(root)/(key+".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=key: raise ValueError("Integrity failure")
    return json.loads(raw)
