"""Opt-in laboratory batch adapter. Existing clips are never overwritten.
Usage: python studio/batch_25d.py EPISODE_DIR
Each sNN.rig.json must reference local PNG assets.
"""
import json,re,sys,tempfile
from pathlib import Path
from render_25d import main
from qa_25d import inspect

def batch(folder):
    folder=Path(folder).resolve()
    results=[]
    for rig in sorted(folder.glob("s*.rig.json")):
        if not re.fullmatch(r"s\d{2,3}\.rig\.json",rig.name): continue
        target=folder/(rig.name.removesuffix(".rig.json")+".mp4")
        if target.exists():
            results.append({"scene":rig.name,"status":"existing_preserved"})
            continue
        try:
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                candidate=Path(tmp)/"candidate.mp4"
                main(rig,candidate)
                qa=inspect(candidate)
                if qa["technical_pass"]:
                    # Exclusive creation prevents accidental replacement.
                    with target.open("xb") as dst, candidate.open("rb") as src:
                        import shutil
                        shutil.copyfileobj(src,dst)
                results.append({"scene":rig.name,"status":"technical_pass" if qa["technical_pass"] else "rejected","qa":qa})
        except Exception as e:
            results.append({"scene":rig.name,"status":"error","error":str(e)})
    return results

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit(__doc__)
    print(json.dumps(batch(sys.argv[1]),indent=2))
