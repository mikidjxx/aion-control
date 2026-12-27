"""Reusable timed actions: additive offsets with smooth envelopes.
Produces ordinary Rig2D keys; no GPU or external service.
"""
import math
from multiplane import pose

def actions(keys, events, duration):
    if not 0<duration<=30: raise ValueError("Invalid duration")
    for e in events:
        if e["kind"] not in ("pulse","jump","shake","hold"): raise ValueError("Unknown action")
        if not 0<=e["start"]<e["end"]<=duration: raise ValueError("Invalid event time")
        if len(e["offset"])!=3 or not all(math.isfinite(x) for x in e["offset"]): raise ValueError("Invalid offset")
    out=[]
    for i in range(math.ceil(duration*24)+1):
        t=i/24
        v=list(pose(keys,t))
        for e in events:
            if not e["start"]<=t<=e["end"]: continue
            u=(t-e["start"])/(e["end"]-e["start"])
            k=e["kind"]
            a=math.sin(math.pi*u) if k=="pulse" else 4*u*(1-u) if k=="jump" else math.sin(8*math.pi*u)*math.sin(math.pi*u) if k=="shake" else min(1,u*5,(1-u)*5)
            v=[x+a*y for x,y in zip(v,e["offset"])]
        out.append([t,*v])
    return out

def apply_actions(cfg):
    import copy
    out=copy.deepcopy(cfg)
    for j in out["joints"]:
        events=j.pop("actions",[])
        if events: j["keys"]=actions(j["keys"],events,out["duration"])
    return out
