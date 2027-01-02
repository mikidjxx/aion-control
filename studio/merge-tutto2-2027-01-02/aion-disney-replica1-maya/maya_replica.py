"""AION Maya-replica: meccanismi originali ispirati a workflow DCC (grafo nodi,
curve di animazione, constraint, skin cluster, blendshape, lattice).
Nessun codice/asset Autodesk: implementazione pulita per il motore AION."""
import math
import numpy as np


class AnimCurve:
    """Curva keyframe con tangenti Hermite (graph editor)."""
    def __init__(self, keys):
        # keys: [(time, value, in_tangent, out_tangent)]
        self.keys = sorted(keys)

    def eval(self, t):
        k = self.keys
        if t <= k[0][0]:
            return k[0][1]
        if t >= k[-1][0]:
            return k[-1][1]
        for (t0, v0, _, m0), (t1, v1, m1, _) in zip(k, k[1:]):
            if t0 <= t <= t1:
                dt = t1 - t0
                u = (t - t0) / dt
                h00, h10 = 2*u**3-3*u**2+1, u**3-2*u**2+u
                h01, h11 = -2*u**3+3*u**2, u**3-u**2
                return h00*v0 + h10*dt*m0 + h01*v1 + h11*dt*m1
        return k[-1][1]


class Node:
    """Nodo DG: attributi, connessioni in/out, valutazione topologica."""
    def __init__(self, name, node_type):
        self.name, self.type = name, node_type
        self.attrs = {}
        self.inputs = {}   # attr -> (node, attr)
        self.compute_fn = None

    def set(self, attr, value):
        self.attrs[attr] = value

    def connect_from(self, attr, src_node, src_attr):
        self.inputs[attr] = (src_node, src_attr)

    def get(self, attr, _seen=None):
        _seen = _seen or set()
        if self.name in _seen:
            raise ValueError(f"ciclo DG su {self.name}")
        _seen.add(self.name)
        for a, (sn, sa) in self.inputs.items():
            self.attrs[a] = sn.get(sa, _seen)
        if self.compute_fn:
            self.compute_fn(self)
        return self.attrs[attr]


class SceneGraph:
    """Outliner + registro nodi (Hypershade semplificato per materiali)."""
    def __init__(self):
        self.nodes = {}

    def create(self, name, node_type):
        n = Node(name, node_type)
        self.nodes[name] = n
        return n

    def list_type(self, node_type):
        return [n.name for n in self.nodes.values() if n.type == node_type]


def rotation_matrix(deg):
    r = math.radians(deg)
    return np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])


class Joint:
    def __init__(self, name, parent, offset):
        self.name, self.parent = name, parent
        self.offset = np.array(offset, float)   # bind offset dal parent
        self.rotate = 0.0                        # gradi, animato da curve
        self.translate = np.zeros(2)             # extra root motion

    def world(self):
        """Ritorna (posizione mondo, rotazione mondo gradi)."""
        if self.parent is None:
            return self.offset + self.translate, self.rotate
        ppos, prot = self.parent.world()
        pos = ppos + rotation_matrix(prot) @ self.offset + self.translate
        return pos, prot + self.rotate


class SkinCluster:
    """Linear blend skinning: vertici bind-pose pesati sui joint."""
    def __init__(self, vertices, weights, joints):
        self.bind = np.array(vertices, float)
        self.weights = np.array(weights, float)
        self.weights /= self.weights.sum(axis=1, keepdims=True)
        self.joints = joints
        self.bind_world = [j.world() for j in joints]

    def deform(self):
        out = np.zeros_like(self.bind)
        for ji, joint in enumerate(self.joints):
            bpos, brot = self.bind_world[ji]
            pos, rot = joint.world()
            # bind inverse poi world: v' = R(rot-brot)(v-bpos)+pos
            local = (rotation_matrix(rot - brot) @ (self.bind - bpos).T).T + pos
            out += local * self.weights[:, ji:ji+1]
        return out


class BlendShape:
    """Target morph con peso 0..1 (shape editor)."""
    def __init__(self, base, targets):
        self.base = np.array(base, float)
        self.targets = {k: np.array(v, float) - self.base for k, v in targets.items()}

    def eval(self, weights):
        out = self.base.copy()
        for name, w in weights.items():
            out += self.targets[name] * float(np.clip(w, 0, 1))
        return out


class Lattice:
    """FFD lattice 3x3: punti di controllo spostano i vertici (Bernstein)."""
    def __init__(self, bounds):
        self.x0, self.y0, self.x1, self.y1 = bounds
        self.control = np.zeros((3, 3, 2))

    def deform(self, verts):
        u = np.clip((verts[:, 0]-self.x0)/(self.x1-self.x0), 0, 1)
        v = np.clip((verts[:, 1]-self.y0)/(self.y1-self.y0), 0, 1)
        bu = np.stack([(1-u)**2, 2*u*(1-u), u**2], 1)
        bv = np.stack([(1-v)**2, 2*v*(1-v), v**2], 1)
        disp = np.einsum('ni,nj,ijc->nc', bu, bv, self.control)
        return verts + disp


def aim_constraint(obj_pos, target_pos):
    """Angolo che punta obj verso target (aim constraint)."""
    d = np.array(target_pos, float) - np.array(obj_pos, float)
    return math.degrees(math.atan2(d[1], d[0]))


def point_constraint(target_pos, offset=(0, 0)):
    return np.array(target_pos, float) + np.array(offset, float)
