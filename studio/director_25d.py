"""Explicit local scene orchestration, not an autonomous AI director."""
import json,sys
from pathlib import Path
from batch_25d import batch
from motion_memory import save
def direct(folder):
    p=Path(folder)
    results=batch(p)
    for result in results:
        if result["status"]=="technical_pass":
            recipe=json.loads((p/result["scene"]).read_text())
            result["recipe_id"]=save(p/"motion_memory",recipe)
    return results
if __name__=="__main__": print(json.dumps(direct(sys.argv[1]),indent=2))
