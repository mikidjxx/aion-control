"""AION Houdini-like procedural node engine (original replica, no Houdini code/assets).
Replicates useful mechanisms: node DAG, scatter, noise displacement, attribute
wrangle expressions, particle sim, pyro volume blobs, fracture, cache by hash.
"""
import hashlib, json, math
import numpy as np

class Node:
    def __init__(self, name, kind, params=None, inputs=None):
        self.name, self.kind = name, kind
        self.params, self.inputs = params or {}, inputs or []
    def key(self, frame):
        raw = json.dumps([self.name, self.kind, self.params, frame], sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

class Network:
    def __init__(self):
        self.nodes, self.cache, self.executed, self.hits = {}, {}, 0, 0
    def add(self, node):
        self.nodes[node.name] = node; return node
    def cook(self, name, frame=0):
        node = self.nodes[name]
        k = node.key(frame) + "".join(self.nodes[i].key(frame) for i in node.inputs)
        if k in self.cache:
            self.hits += 1; return self.cache[k]
        ins = [self.cook(i, frame) for i in node.inputs]
        out = OPS[node.kind](node.params, ins, frame)
        self.cache[k] = out; self.executed += 1
        return out

def rng(seed): return np.random.default_rng(seed)

def op_cone(p, ins, f):
    n, r, h = p.get("points", 900), p.get("radius", 1.0), p.get("height", 1.6)
    g = rng(p.get("seed", 7)); t = g.random(n); a = g.random(n) * 2 * math.pi
    rad = r * (1 - t)
    pts = np.stack([rad*np.cos(a), t*h, rad*np.sin(a)*0.45], 1)
    return {"pts": pts, "cd": np.tile([0.32,0.20,0.38], (n,1)), "pscale": np.full(n, .03)}

def op_scatter(p, ins, f):
    src = ins[0]; g = rng(p.get("seed", 11)); n = p.get("count", 500)
    idx = g.integers(0, len(src["pts"]), n)
    pts = src["pts"][idx] + g.normal(0, .015, (n,3))
    return {"pts": pts, "cd": np.tile(p.get("color",[1,.45,.1]),(n,1)),
            "pscale": g.uniform(.008,.035,n)}

def op_noise(p, ins, f):
    d = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k,v in ins[0].items()}
    pts = d["pts"]; amp, fr = p.get("amp",.06), p.get("freq",5.0)
    n = (np.sin(pts[:,0]*fr+f*.15)+np.cos(pts[:,1]*fr*1.3)+np.sin(pts[:,2]*fr*2))/3
    d["pts"][:,0] += n*amp; d["pts"][:,1] += np.abs(n)*amp*.5
    d["noise"] = n; return d

def op_wrangle(p, ins, f):
    """VEX-like attribute wrangle: @Cd ramp by @P.y, @pscale by noise. Original."""
    d = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k,v in ins[0].items()}
    y = np.clip(d["pts"][:,1]/max(d["pts"][:,1].max(),1e-6),0,1)
    lo, hi = np.array(p.get("lo",[.25,.12,.45])), np.array(p.get("hi",[1,.55,.12]))
    d["cd"] = lo[None,:]*(1-y[:,None]) + hi[None,:]*y[:,None]
    if "noise" in d: d["pscale"] = d["pscale"]*(1+np.abs(d["noise"]))
    return d

def op_particles(p, ins, f):
    """POP-like sim: embers, gravity, drag, curl-ish swirl. Deterministic per frame."""
    g = rng(p.get("seed",3)); n = p.get("count",420); dt = 1/24
    pos = np.stack([g.normal(0,.35,n), np.full(n,.05), g.normal(0,.12,n)],1)
    vel = np.stack([g.normal(0,.25,n), g.uniform(.7,1.7,n), g.normal(0,.1,n)],1)
    life = g.uniform(.6,2.2,n)
    for step in range(f+1):
        age = step*dt
        vel[:,1] -= 1.15*dt; vel *= (1-.55*dt)
        vel[:,0] += np.sin(pos[:,1]*6+step*.4)*.35*dt  # curl swirl
        pos += vel*dt
        dead = age > life
        pos[dead,1] = .05; vel[dead,1] = g.uniform(.7,1.7,dead.sum())
    heat = np.clip(vel[:,1]/1.7,0,1)
    cd = np.stack([np.ones(n), .25+.65*heat, .08+.25*heat],1)
    return {"pts":pos, "cd":cd, "pscale":g.uniform(.006,.02,n)}

def op_pyro(p, ins, f):
    """Pyro-like volume: advected density blobs (smoke above crater)."""
    g = rng(p.get("seed",5)); n = p.get("blobs",90); t = f/24
    base = g.random(n)
    y = 1.55 + ((base + t*.16) % 1)*1.15
    x = np.sin(y*2.6+f*.12)*.16*(y-1.4) + g.normal(0,.05,n)
    pts = np.stack([x,y,g.normal(0,.05,n)],1)
    dens = 1-((base+t*.16)%1)
    cd = np.tile([.55,.48,.72],(n,1))* (0.5+0.5*dens[:,None])
    return {"pts":pts,"cd":cd,"pscale":.10+.22*(1-dens)}

def op_fracture(p, ins, f):
    """Voronoi-ish fracture shards falling from crater rim (RBD-lite)."""
    g = rng(p.get("seed",9)); n = p.get("shards",64); t = f/24
    a = g.random(n)*2*math.pi; sp = g.uniform(.25,.8,n)
    x = np.cos(a)*sp*t; y = 1.6 + g.uniform(.4,1.1,n)*t - 1.5*t*t
    pts = np.stack([x, np.maximum(y,.04), np.sin(a)*sp*t*.4],1)
    return {"pts":pts,"cd":np.tile([.95,.5,.15],(n,1)),"pscale":g.uniform(.015,.045,n)}

def op_merge(p, ins, f):
    return {"pts":np.vstack([d["pts"] for d in ins]),
            "cd":np.vstack([d["cd"] for d in ins]),
            "pscale":np.concatenate([d["pscale"] for d in ins])}

OPS = {"cone":op_cone,"scatter":op_scatter,"noise":op_noise,"wrangle":op_wrangle,
       "particles":op_particles,"pyro":op_pyro,"fracture":op_fracture,"merge":op_merge}

def build_arena_fx():
    net = Network()
    net.add(Node("volcano","cone",{"points":1400,"radius":1.15,"height":1.6}))
    net.add(Node("displace","noise",{"amp":.07,"freq":5.0},["volcano"]))
    net.add(Node("lava_ramp","wrangle",{"lo":[.30,.16,.48],"hi":[1,.58,.14]},["displace"]))
    net.add(Node("lava_scatter","scatter",{"count":650,"color":[1,.42,.08]},["displace"]))
    net.add(Node("embers","particles",{"count":460}))
    net.add(Node("smoke","pyro",{"blobs":100}))
    net.add(Node("shards","fracture",{"shards":72}))
    net.add(Node("OUT","merge",{},["lava_ramp","lava_scatter","embers","smoke","shards"]))
    return net
