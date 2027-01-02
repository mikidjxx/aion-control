"""AION ClothSimulation3 — cloth Verlet/XPBD originale, zero dipendenze oltre numpy.
Meccanismi generici (Verlet, vincoli distanza strutturali/shear/bend, pin, vento,
collisione sfera/piano) ricostruiti originalmente; nessun codice copiato.
Riferimenti solo per ruolo/licenza: Blender cloth GPL (esterno), Godot SoftBody MIT,
Bullet btSoftBody zlib, Rapier Apache-2.0, three.js cloth example MIT.
"""
import numpy as np

class Cloth:
    def __init__(self, cols, rows, origin, size, pin_top=True):
        self.cols, self.rows = cols, rows
        xs = np.linspace(0, size[0], cols); ys = np.linspace(0, size[1], rows)
        gx, gy = np.meshgrid(xs, ys)
        self.pos = np.stack([gx.ravel()+origin[0], gy.ravel()+origin[1],
                             np.zeros(cols*rows)], axis=1).astype(float)
        self.prev = self.pos.copy(); self.home = self.pos.copy()
        self.pinned = np.zeros(cols*rows, bool)
        if pin_top: self.pinned[:cols] = True
        self.cons = []  # (i,j,rest,stiffness)
        def idx(c,r): return r*cols+c
        for r in range(rows):
            for c in range(cols):
                if c+1<cols: self._add(idx(c,r),idx(c+1,r),1.0)
                if r+1<rows: self._add(idx(c,r),idx(c,r+1),1.0)
                if c+1<cols and r+1<rows:
                    self._add(idx(c,r),idx(c+1,r+1),0.7); self._add(idx(c+1,r),idx(c,r+1),0.7)
                if c+2<cols: self._add(idx(c,r),idx(c+2,r),0.25)   # bend
                if r+2<rows: self._add(idx(c,r),idx(c,r+2),0.25)
        self.cons_i = np.array([c[0] for c in self.cons]); self.cons_j = np.array([c[1] for c in self.cons])
        self.cons_rest = np.array([c[2] for c in self.cons]); self.cons_k = np.array([c[3] for c in self.cons])
    def _add(self,i,j,k):
        self.cons.append((i,j,float(np.linalg.norm(self.pos[i]-self.pos[j])),k))
    def step(self, dt, wind, gravity=340.0, anchor_shift=(0,0), spheres=(), floor_y=1e9, iters=24):
        vel = (self.pos-self.prev)*0.985
        self.prev = self.pos.copy()
        # vento con turbolenza per-particella (deterministica)
        ph = np.sin(self.home[:,0]*0.045+self.home[:,1]*0.03)
        acc = np.stack([wind[0]*(1+0.35*ph), np.full(len(self.pos),gravity)+wind[1],
                        wind[2]*(1+0.5*ph)],axis=1)
        free = ~self.pinned
        self.pos[free] += vel[free] + acc[free]*dt*dt
        # pin seguono l'ancora (personaggio che si muove)
        self.pos[self.pinned] = self.home[self.pinned] + np.array([anchor_shift[0],anchor_shift[1],0])
        for _ in range(iters):
            d = self.pos[self.cons_j]-self.pos[self.cons_i]
            dist = np.linalg.norm(d,axis=1)+1e-9
            # rilassamento Jacobi 0.16: senza, le correzioni simultanee esplodono
            diff = ((dist-self.cons_rest)/dist*self.cons_k*0.30)[:,None]*d
            wi = np.where(self.pinned[self.cons_i],0.0,1.0); wj = np.where(self.pinned[self.cons_j],0.0,1.0)
            tot = wi+wj; tot[tot==0]=1
            np.add.at(self.pos,self.cons_i, diff*(wi/tot)[:,None])
            np.add.at(self.pos,self.cons_j,-diff*(wj/tot)[:,None])
            self.pos[self.pinned] = self.home[self.pinned] + np.array([anchor_shift[0],anchor_shift[1],0])
            for (cx,cy,cz,rad) in spheres:  # collisione dentro il loop: niente stretch finale
                d = self.pos-np.array([cx,cy,cz]); dist=np.linalg.norm(d,axis=1)+1e-9
                inside = (dist<rad)&free
                self.pos[inside] = np.array([cx,cy,cz]) + d[inside]/dist[inside,None]*rad
        self.pos[:,1] = np.minimum(self.pos[:,1], floor_y)
    def residual(self):
        d = self.pos[self.cons_j]-self.pos[self.cons_i]
        dist = np.linalg.norm(d,axis=1)
        ratio=dist/self.cons_rest
        return float(np.mean(np.abs(ratio-1))), float(np.percentile(ratio,99))
    def grid(self): return self.pos.reshape(self.rows,self.cols,3)
