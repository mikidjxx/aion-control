"""Reusable procedural motion primitives for Rig2D.
All angles are degrees; tracks are local joint transforms.
No network, GPU or paid services required.
"""
import math

def track(duration, base=(0,0,0), waves=(), drift=(0,0,0), fps=24):
    if not 0<duration<=30 or fps!=24: raise ValueError("Invalid duration or fps")
    if len(base)!=3 or len(drift)!=3: raise ValueError("Invalid transform")
    for axis, amplitude, hz, phase in waves:
        if axis not in (0,1,2) or not all(math.isfinite(v) for v in (amplitude,hz,phase)) or not 0<=hz<=12:
            raise ValueError("Invalid oscillator")
    out=[]
    for i in range(math.ceil(duration*fps)+1):
        t=i/fps
        v=[base[j]+drift[j]*min(t,duration) for j in range(3)]
        for axis,amp,hz,phase in waves:
            v[axis]+=amp*math.sin(2*math.pi*hz*t+phase)
        out.append([t,*v])
    return out

PRESETS={
    "breathing": [(1,2,0.35,0)],
    "idle": [(2,2,0.25,0),(1,1,0.5,0)],
    "walk_leg": [(2,24,1.3,0)],
    "run_leg": [(2,48,2.5,0)],
    "run_body": [(1,7,5,0),(2,4,2.5,0)],
    "tail_sway": [(2,15,1.3,0)],
    "head_scan": [(2,12,0.4,0)],
    "tremble": [(0,2,8,0),(2,2,7,0)],
    "wing_flap": [(2,45,2,0)],
    "floating": [(1,12,0.4,0),(2,4,0.3,0)],
    "foliage": [(2,5,0.65,0)],
    "camera_handheld": [(0,2,1.1,0),(1,2,0.8,0)],
    "recoil": [(2,8,2,0)],
}

def motion(name,duration,base=(0,0,0),phase=0,strength=1,speed=1,drift=(0,0,0),extra=()):
    if not 0<=strength<=4 or not 0<speed<=4: raise ValueError("Invalid motion modifiers")
    waves=[(a,b*strength,c*speed,d+phase) for a,b,c,d in PRESETS[name]]
    return track(duration,base,waves+list(extra),drift)

def apply_motions(cfg):
    """Expand authored joint motion specifications without modifying input."""
    import copy
    out=copy.deepcopy(cfg)
    for joint in out["joints"]:
        spec=joint.pop("motion",None)
        if spec is not None:
            joint["keys"]=motion(duration=out["duration"],**spec)
    return out
