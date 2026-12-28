"""Local JSON agent tool bridge. Only bounded data operations; not a shell or filesystem API."""
import argparse
import importlib
import json
import math
import sys
from pathlib import Path
from motion_library import PRESETS

TOOLS = {
    "motion":("procedural_25d","generate","animator",("name","duration","base"),("phase","strength","speed","drift","extra")),
    "storyboard":("storyboard_25d","storyboard","director",("scenes",),()),
    "physics":("physics_25d","ballistic","animator",("duration","origin","velocity"),("gravity","floor","bounce")),
    "camera":("camera_25d","camera_track","cinematographer",("duration","start","end"),()),
    "blink":("facial_25d","blink_keys","animator",("x","y","height","start"),("duration",)),
    "collision":("collision_25d","contacts","animator",("boxes",),()),
    "cloth":("cloth_25d","sway","animator",("duration","base"),("amplitude","frequency","phase")),
    "rank":("learning_25d","rank","quality",("records",),()),
    "actions":("action_timeline","actions","animator",("keys","events","duration"),()),
}
MAX_JSON = 262144

def validate_tree(obj, depth=0):
    if depth > 12: raise ValueError("Nested input too deep")
    if type(obj) in (int,float):
        if not math.isfinite(obj) or abs(obj)>1e8: raise ValueError("Invalid numeric value")
    elif isinstance(obj,str):
        if len(obj)>4000: raise ValueError("Text too long")
    elif isinstance(obj,list):
        if len(obj)>800: raise ValueError("List too long")
        for value in obj: validate_tree(value,depth+1)
    elif isinstance(obj,dict):
        if len(obj)>128: raise ValueError("Object too large")
        for key,value in obj.items():
            validate_tree(key,depth+1); validate_tree(value,depth+1)
    elif obj is not None and not isinstance(obj,bool):
        raise ValueError("Unsupported input")

def number(value, lower, upper):
    if type(value) not in (int,float) or not math.isfinite(value) or not lower<=value<=upper:
        raise ValueError("Number outside permitted range")

def vec(value,n):
    if not isinstance(value,list) or len(value)!=n: raise ValueError("Unexpected vector")
    for x in value: number(x,-10000,10000)

def check_args(name,args):
    if not isinstance(args,dict): raise ValueError("Arguments must be an object")
    validate_tree(args)
    _,_,_,required,optional=TOOLS[name]
    if not set(required)<=args.keys() or args.keys()-set(required+optional):
        raise ValueError("Missing or unsupported arguments")
    if "duration" in args: number(args["duration"],1/24,30)
    for k in ("base","drift"): 
        if k in args: vec(args[k],3)
    for k in ("origin","velocity"): 
        if k in args: vec(args[k],2)
    if name=="motion":
        if args["name"] not in PRESETS: raise ValueError("Unknown motion")
        for wave in args.get("extra",[]):
            vec(wave,4); number(wave[0],0,2); number(wave[2],0,12)
            if type(wave[0]) is not int: raise ValueError("Incorrect axis")
        if len(args.get("extra",[]))>16: raise ValueError("Too many waves")
    elif name=="storyboard":
        if not 1<=len(args["scenes"])<=60: raise ValueError("Scene count")
        for scene in args["scenes"]: number(scene["duration"],1/24,30)
    elif name=="camera":
        vec(args["start"],2); vec(args["end"],2)
    elif name=="blink":
        number(args["start"],0.01,30); number(args["height"],1,2048)
        number(args.get("duration",.25),.05,2)
    elif name=="collision":
        if not isinstance(args["boxes"],dict) or len(args["boxes"])>64: raise ValueError("Box count")
        for box in args["boxes"].values():
            vec(box,4)
            if box[0]>=box[2] or box[1]>=box[3]: raise ValueError("Invalid box")
    elif name=="cloth":
        number(args.get("frequency",1),0,12)
        number(args.get("amplitude",12),0,180)
    elif name=="rank":
        if len(args["records"])>100: raise ValueError("Record count")
        for rec in args["records"]:
            number(rec.get("artistic_score",0),0,10)
            number(rec.get("render_seconds",1e8),0,1e8)
    elif name=="actions":
        keys=args["keys"]
        if not keys or len(args["events"])>24: raise ValueError("Invalid action count")
        for key in keys: vec(key,4)
        if any(b[0]<=a[0] for a,b in zip(keys,keys[1:])): raise ValueError("Key order")

def catalog():
    local=[{"name":k,"role":v[2],"runtime":"local_cpu","status":"experimental",
             "required":list(v[3]),"optional":list(v[4])} for k,v in TOOLS.items()]
    return local + [
        {"name":"motion_presets","role":"animator","required":[],"optional":[],"runtime":"local_cpu","status":"experimental"},
        {"name":"ai_plan","role":"director","required":["task"],"optional":[],"runtime":"operator_registry","status":"planning_only"},
        {"name":"ai_candidates","role":"director","required":[],"optional":[],"runtime":"catalog","status":"research_only"},
        {"name":"api_candidates","role":"director","required":[],"optional":[],"runtime":"catalog","status":"research_only"},
    ]

def invoke(name,args,runtimes=()):
    if not isinstance(args,dict): raise ValueError("Arguments must be an object")
    if name=="motion_presets" and not args: return sorted(PRESETS)
    if name=="api_candidates" and not args:
        from api_candidates import list_apis
        return list_apis()
    if name=="ai_candidates" and not args:
        from ai_candidates import list_candidates
        return list_candidates()
    if name=="ai_plan" and set(args)=={"task"} and isinstance(args["task"],str):
        from ai_router import plan
        return plan(args["task"],runtimes)
    if name not in TOOLS: raise ValueError("Tool not permitted")
    check_args(name,args)
    module,fn,*_=TOOLS[name]
    return getattr(importlib.import_module(module),fn)(**args)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",nargs="?",choices=("catalog","invoke"),default="catalog")
    parser.add_argument("--runtime-registry",type=Path,help="Trusted operator-owned JSON, not provided by the agent")
    args=parser.parse_args()
    if args.command=="catalog":
        print(json.dumps(catalog())); return
    try:
        raw=sys.stdin.read(MAX_JSON+1)
        if len(raw)>MAX_JSON: raise ValueError("Request too large")
        request=json.loads(raw)
        if set(request)!={"tool","args"}: raise ValueError("Expected tool and args")
        runtimes=[]
        if args.runtime_registry:
            if args.runtime_registry.stat().st_size>MAX_JSON: raise ValueError("Registry too large")
            runtimes=json.loads(args.runtime_registry.read_text())
            if not isinstance(runtimes,list): raise ValueError("Registry must be an array")
        print(json.dumps({"ok":True,"result":invoke(request["tool"],request["args"],runtimes)},allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        print(json.dumps({"ok":False,"error":type(exc).__name__}))
        raise SystemExit(2)
if __name__=="__main__": main()
