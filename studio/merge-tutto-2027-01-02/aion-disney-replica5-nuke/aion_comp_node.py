"""AION Comp Node — replica originale e gratuita dei meccanismi utili di
compositing a nodi (stile Nuke, usato in pipeline Disney/Pixar) dentro AION.
Nessun codice/asset proprietario: grafo DAG, cache per hash, dirty-propagation,
proxy, pipeline float32 lineare, nodi Read/Grade/Blur/Merge/Keyer/Roto/
Transform/Glow/Shuffle/Premult/Write. Solo numpy+Pillow (gia' nel motore)."""
import hashlib, json
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

def srgb_to_lin(a): return np.power(np.clip(a,0,1), 2.2).astype(np.float32)
def lin_to_srgb(a): return np.power(np.clip(a,0,1), 1/2.2).astype(np.float32)

class Node:
    type="Node"
    def __init__(self, name, inputs=(), **params):
        self.name=name; self.inputs=list(inputs); self.params=params
    def key(self, in_keys, proxy):
        raw=json.dumps([self.type,self.params,in_keys,proxy],sort_keys=True,default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
    def compute(self, ins, proxy): raise NotImplementedError

class Read(Node):
    type="Read"
    def compute(self, ins, proxy):
        im=Image.open(self.params["path"]).convert("RGBA")
        if proxy!=1.0: im=im.resize((max(1,int(im.width*proxy)),max(1,int(im.height*proxy))),Image.LANCZOS)
        a=np.asarray(im).astype(np.float32)/255.0
        a[...,:3]=srgb_to_lin(a[...,:3]); return a

class Constant(Node):
    type="Constant"
    def compute(self, ins, proxy):
        h,w=self.params["size"]; c=self.params["color"]
        a=np.zeros((int(h*proxy),int(w*proxy),4),np.float32); a[:]=c; return a

class Grade(Node):
    type="Grade"  # lift/gamma/gain + saturazione, in lineare
    def compute(self, ins, proxy):
        a=ins[0].copy(); rgb=a[...,:3]
        lift=np.array(self.params.get("lift",[0,0,0]),np.float32)
        gain=np.array(self.params.get("gain",[1,1,1]),np.float32)
        gamma=self.params.get("gamma",1.0); sat=self.params.get("saturation",1.0)
        rgb=np.clip(rgb*gain+lift*(1-rgb),0,4)
        rgb=np.power(np.clip(rgb,0,4),1.0/max(gamma,1e-3))
        lum=(0.2126*rgb[...,0]+0.7152*rgb[...,1]+0.0722*rgb[...,2])[...,None]
        a[...,:3]=np.clip(lum+(rgb-lum)*sat,0,4); return a

class Blur(Node):
    type="Blur"
    def compute(self, ins, proxy):
        r=max(0.1,self.params.get("radius",4)*proxy); a=ins[0]
        im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
        return np.asarray(im).astype(np.float32)/255.0

class Sharpen(Node):
    type="Sharpen"
    def compute(self, ins, proxy):
        a=ins[0]; b=Blur("b",radius=self.params.get("radius",2)).compute([a],proxy)
        out=a.copy(); out[...,:3]=np.clip(a[...,:3]+(a[...,:3]-b[...,:3])*self.params.get("amount",0.6),0,4)
        return out

class Keyer(Node):
    type="Keyer"  # luminanza -> alpha morbida (glow/emissivi)
    def compute(self, ins, proxy):
        a=ins[0].copy(); lo,hi=self.params.get("lo",0.35),self.params.get("hi",0.8)
        lum=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
        a[...,3]=np.clip((lum-lo)/max(hi-lo,1e-3),0,1); return a

class Roto(Node):
    type="Roto"  # maschera ellisse con feather, moltiplica alpha
    def compute(self, ins, proxy):
        a=ins[0].copy(); h,w=a.shape[:2]
        cx,cy,rx,ry=[v*proxy for v in self.params["ellipse"]]
        yy,xx=np.mgrid[0:h,0:w]
        d=((xx-cx)/max(rx,1))**2+((yy-cy)/max(ry,1))**2
        feather=self.params.get("feather",0.25)
        m=np.clip((1.0+feather-d)/max(feather,1e-3),0,1)
        if self.params.get("invert"): m=1-m
        a[...,3]*=m.astype(np.float32); return a

class Transform(Node):
    type="Transform"
    def compute(self, ins, proxy):
        a=ins[0]; dx=int(self.params.get("dx",0)*proxy); dy=int(self.params.get("dy",0)*proxy)
        return np.roll(np.roll(a,dy,axis=0),dx,axis=1)

class Shuffle(Node):
    type="Shuffle"  # riordina canali es. "rgba"->"bgra", alpha da luminanza "rgbl"
    def compute(self, ins, proxy):
        a=ins[0]; order=self.params.get("order","rgba"); idx={"r":0,"g":1,"b":2,"a":3}
        out=np.zeros_like(a)
        for i,ch in enumerate(order[:4]):
            if ch=="l": out[...,i]=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
            elif ch=="0": out[...,i]=0
            elif ch=="1": out[...,i]=1
            else: out[...,i]=a[...,idx[ch]]
        return out

class Premult(Node):
    type="Premult"
    def compute(self, ins, proxy):
        a=ins[0].copy(); a[...,:3]*=a[...,3:4]; return a

class Merge(Node):
    type="Merge"  # B sotto, A sopra: over/plus/screen/multiply
    def compute(self, ins, proxy):
        b,a=ins[0],ins[1]; op=self.params.get("op","over"); mix=self.params.get("mix",1.0)
        if a.shape!=b.shape:
            im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).resize((b.shape[1],b.shape[0]))
            a=np.asarray(im).astype(np.float32)/255.0
        alpha=(a[...,3:4]*mix)
        if op=="over": rgb=a[...,:3]*alpha+b[...,:3]*(1-alpha)
        elif op=="plus": rgb=b[...,:3]+a[...,:3]*alpha
        elif op=="screen": rgb=1-(1-b[...,:3])*(1-a[...,:3]*alpha)
        elif op=="multiply": rgb=b[...,:3]*(1-alpha+a[...,:3]*alpha)
        else: raise ValueError(op)
        out=b.copy(); out[...,:3]=np.clip(rgb,0,4)
        out[...,3]=np.clip(b[...,3]+a[...,3]*mix*(1-b[...,3]),0,1); return out

class Glow(Node):
    type="Glow"  # Keyer luminanza -> Blur -> Merge screen (ricetta nodo composto)
    def compute(self, ins, proxy):
        base=ins[0]
        keyed=Keyer("k",lo=self.params.get("lo",0.3),hi=self.params.get("hi",0.75)).compute([base],proxy)
        blurred=Blur("b",radius=self.params.get("radius",10)).compute([keyed],proxy)
        return Merge("m",op="screen",mix=self.params.get("mix",0.7)).compute([base,blurred],proxy)

NODE_TYPES={c.type:c for c in [Read,Constant,Grade,Blur,Sharpen,Keyer,Roto,Transform,Shuffle,Premult,Merge,Glow]}

class Graph:
    """DAG con cache per hash: cambiare un parametro ricalcola solo a valle
    (dirty-propagation), come un compositor a nodi professionale."""
    def __init__(self): self.nodes={}; self.cache={}; self.stats={"computed":0,"cache_hits":0}
    def add(self,node): self.nodes[node.name]=node; return node
    def _eval(self,name,proxy,seen):
        if name in seen: raise ValueError("ciclo nel grafo")
        node=self.nodes[name]
        ins=[]; keys=[]
        for i in node.inputs:
            arr,k=self._eval(i,proxy,seen|{name}); ins.append(arr); keys.append(k)
        k=node.key(keys,proxy)
        if k in self.cache:
            self.stats["cache_hits"]+=1; return self.cache[k],k
        out=node.compute(ins,proxy); self.cache[k]=out; self.stats["computed"]+=1
        return out,k
    def render(self,output,proxy=1.0):
        self.stats={"computed":0,"cache_hits":0}
        arr,_=self._eval(output,proxy,set()); return arr
    def to_json(self):
        return json.dumps({"format":"aioncomp/1","nodes":[
            {"name":n.name,"type":n.type,"inputs":n.inputs,"params":n.params}
            for n in self.nodes.values()]},indent=1)
    @classmethod
    def from_json(cls,text):
        data=json.loads(text); g=cls()
        for nd in data["nodes"]:
            g.add(NODE_TYPES[nd["type"]](nd["name"],nd["inputs"],**nd["params"]))
        return g

def write_png(arr,path):
    a=arr.copy(); a[...,:3]=lin_to_srgb(a[...,:3])
    Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(path)
