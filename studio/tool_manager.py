"""Local agent tool catalog. No arbitrary imports, shell commands or paid APIs."""
import importlib,json,sys
TOOLS={
"motion":("procedural_25d","generate","animator"),
"storyboard":("storyboard_25d","storyboard","director"),
"physics":("physics_25d","ballistic","animator"),
"camera":("camera_25d","camera_track","cinematographer"),
"blink":("facial_25d","blink_keys","animator"),
"collision":("collision_25d","contacts","animator"),
"cloth":("cloth_25d","sway","animator"),
"rank":("learning_25d","rank","quality"),
}
def catalog():
    return [{"name":k,"role":v[2],"runtime":"local_cpu","status":"experimental"} for k,v in TOOLS.items()]
def invoke(name,args):
    module,fn,_=TOOLS[name]
    return getattr(importlib.import_module(module),fn)(**args)
if __name__=="__main__":
    if len(sys.argv)==1: print(json.dumps(catalog()))
    else:
        request=json.load(sys.stdin)
        print(json.dumps(invoke(request["tool"],request["args"]),allow_nan=False))
