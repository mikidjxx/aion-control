"""Compile procedural motions and hierarchical rig, then render a scene.
Usage: python studio/render_25d.py rig.json s01.mp4
"""
import json, sys, tempfile
from pathlib import Path
from motion_library import apply_motions
from action_timeline import apply_actions
from rig2d import compile_rig
from multiplane import render

def main(source,output):
    source=Path(source).resolve()
    cfg=compile_rig(apply_actions(apply_motions(json.loads(source.read_text()))))
    with tempfile.NamedTemporaryFile(mode="w",suffix=".json",dir=source.parent,delete=False) as f:
        manifest=Path(f.name)
        json.dump(cfg,f)
    try:
        render(manifest,output)
    finally:
        manifest.unlink(missing_ok=True)

if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    main(*sys.argv[1:])
