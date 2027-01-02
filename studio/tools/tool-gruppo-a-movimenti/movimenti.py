"""AION Gruppo A Movimenti: MediaPipe adapter + foot IK + easing.
Zero spend, CPU leggera. Licenze: MediaPipe Apache-2.0, OpenCV Apache-2.0.
Il modulo funziona anche senza MediaPipe installato (adapter fail-closed dichiarato).
"""
import math

# ---------- Easing (perfezione movimenti) ----------
def clamp01(x): return max(0.0, min(1.0, x))
def lerp(a,b,t): return a+(b-a)*t
def ease_linear(t): return clamp01(t)
def ease_in_out_cubic(t):
    t=clamp01(t); return 4*t*t*t if t<0.5 else 1-((-2*t+2)**3)/2
def ease_out_cubic(t): t=clamp01(t); return 1-(1-t)**3
def ease_in_cubic(t): t=clamp01(t); return t*t*t
def ease_out_back(t,s=1.70158):
    t=clamp01(t); return 1+(s+1)*((t-1)**3)+s*((t-1)**2)
def ease_out_elastic(t):
    t=clamp01(t)
    if t in (0.0,1.0): return t
    return (2**(-10*t))*math.sin((t*10-0.75)*(2*math.pi/3))+1
def anticipation(t,amount=0.12):
    """0-0.25 wind-up indietro, poi scatto ease-out-back. Ritorna fattore posizione."""
    t=clamp01(t)
    if t<0.25: return -amount*ease_in_out_cubic(t/0.25)
    return lerp(-amount,1.0,ease_out_back((t-0.25)/0.75,1.2))
def squash_stretch(t,amount=0.18):
    """Volume conservato: ritorna (sx,sy) con sx*sy ~= 1."""
    s=1.0-amount*math.sin(clamp01(t)*math.pi)
    return (1.0/s,s)
class Spring:
    """Follow-through molla smorzata per criniera/coda/orecchie."""
    def __init__(self,stiffness=90.0,damping=10.0):
        self.x=0.0; self.v=0.0; self.k=stiffness; self.c=damping
    def step(self,target,dt):
        a=self.k*(target-self.x)-self.c*self.v
        self.v+=a*dt; self.x+=self.v*dt; return self.x
EASINGS={"linear":ease_linear,"in_out_cubic":ease_in_out_cubic,"out_cubic":ease_out_cubic,
         "in_cubic":ease_in_cubic,"out_back":ease_out_back,"out_elastic":ease_out_elastic,
         "anticipation":anticipation}

# ---------- Foot IK due ossa ----------
def two_bone_ik(hip,target,l1,l2,pole_sign=1):
    """IK analitica 2D. Ritorna (knee, ankle_clamped, bend_deg).
    pole_sign=+1 ginocchio avanti (verso +x), -1 indietro."""
    hx,hy=hip; tx,ty=target
    dx,dy=tx-hx,ty-hy; d=math.hypot(dx,dy)
    maxd=(l1+l2)*0.999; mind=abs(l1-l2)*1.001+1e-6
    dc=max(mind,min(maxd,d))
    if d>1e-9: ux,uy=dx/d,dy/d
    else: ux,uy=0.0,1.0
    ax,ay=hx+ux*dc,hy+uy*dc
    a=(l1*l1-l2*l2+dc*dc)/(2*dc); h=math.sqrt(max(0.0,l1*l1-a*a))
    px,py=-uy*pole_sign,ux*pole_sign
    knee=(hx+ux*a+px*h,hy+uy*a+py*h)
    v1=(knee[0]-hx,knee[1]-hy); v2=(ax-knee[0],ay-knee[1])
    cosang=(v1[0]*v2[0]+v1[1]*v2[1])/(l1*l2)
    bend=math.degrees(math.acos(max(-1.0,min(1.0,cosang))))
    return knee,(ax,ay),bend

class FootPlant:
    """Piede piantato: durante contatto posizione bloccata al suolo (zero slide),
    in swing arco con easing e toe-roll all'atterraggio."""
    def __init__(self,ground_y,step_len=70.0,step_h=26.0):
        self.ground_y=ground_y; self.step_len=step_len; self.step_h=step_h
        self.plant_x=None; self.swing_from=None; self.swing_to=None
    def update(self,phase,hip_x,contact):
        """phase 0..1 ciclo passo; contact True = piede a terra."""
        if contact:
            if self.plant_x is None: self.plant_x=hip_x+self.step_len*0.35
            return (self.plant_x,self.ground_y),True
        if self.swing_from is None:
            self.swing_from=self.plant_x if self.plant_x is not None else hip_x-self.step_len*0.35
            self.swing_to=hip_x+self.step_len*0.85
        t=ease_in_out_cubic(phase)
        x=lerp(self.swing_from,self.swing_to,t)
        y=self.ground_y-self.step_h*math.sin(math.pi*clamp01(phase))
        if phase>=0.98:
            self.plant_x=self.swing_to; self.swing_from=None; self.swing_to=None
        return (x,y),False

def gait_foot(hip,phase,l1,l2,ground_y,step_len=70.0,step_h=26.0,plant=None):
    """Un piede del ciclo camminata: contatto 0-0.55 piantato, swing 0.55-1."""
    phase=phase%1.0
    if phase<0.55:
        # piantato: x fissa rispetto al mondo simulato da hip che avanza
        fx=hip[0]+step_len*(0.35-0.7*(phase/0.55)) if plant is None else plant[0]
        foot=(fx,ground_y); contact=True
    else:
        sp=(phase-0.55)/0.45
        # Hermite con velocita' agli estremi = velocita' contatto (toe-off/heel-strike senza strappi)
        p0,p1=-step_len*0.35,step_len*0.35
        m=-step_len*0.7/0.55*0.45
        h00=2*sp**3-3*sp**2+1; h10=sp**3-2*sp**2+sp; h01=-2*sp**3+3*sp**2; h11=sp**3-sp**2
        fx=hip[0]+h00*p0+h10*m+h01*p1+h11*m
        foot=(fx,ground_y-step_h*(math.sin(math.pi*sp)**1.5)); contact=False
    knee,ankle,bend=two_bone_ik(hip,foot,l1,l2,pole_sign=1)
    return {"knee":knee,"ankle":ankle,"foot":foot,"contact":contact,"bend_deg":bend}

# ---------- MediaPipe adapter ----------
# Indici Pose 33 landmark (BlazePose): 11/12 spalle,13/14 gomiti,15/16 polsi,
# 23/24 anche,25/26 ginocchia,27/28 caviglie,29/30 talloni,31/32 punte piedi.
POSE_MAP={"shoulder_l":11,"shoulder_r":12,"elbow_l":13,"elbow_r":14,"wrist_l":15,"wrist_r":16,
          "hip_l":23,"hip_r":24,"knee_l":25,"knee_r":26,"ankle_l":27,"ankle_r":28,
          "heel_l":29,"heel_r":30,"toe_l":31,"toe_r":32,"nose":0}
class OneEuro:
    def __init__(self,min_cutoff=1.2,beta=0.02):
        self.min_cutoff=min_cutoff; self.beta=beta; self.x=None; self.dx=0.0; self.t=None
    def __call__(self,x,t):
        if self.x is None: self.x=x; self.t=t; return x
        dt=max(1e-3,t-self.t); self.t=t
        dx=(x-self.x)/dt
        a_d=1.0/(1.0+1.0/(2*math.pi*1.0*dt)); self.dx=lerp(self.dx,dx,a_d)
        cutoff=self.min_cutoff+self.beta*abs(self.dx)
        a=1.0/(1.0+1.0/(2*math.pi*cutoff*dt))
        self.x=lerp(self.x,x,a); return self.x
class MediaPipePose:
    """Adapter fail-closed: Tasks PoseLandmarker (build nuove) o solutions.pose (vecchie)."""
    def __init__(self,model_path=None):
        import os
        self.available=False; self.error=None; self.version=None; self._pose=None; self._mp=None
        self.model_path=model_path or os.environ.get("AION_POSE_MODEL") or os.path.expanduser(
            "~/workspace/aion-tool-gruppo-a-movimenti/models/pose_landmarker_lite.task")
        try:
            import mediapipe as mp
            self._mp=mp; self.version=getattr(mp,"__version__","?")
            if hasattr(mp,"solutions") and hasattr(mp.solutions,"pose"):
                self._pose=mp.solutions.pose.Pose(static_image_mode=False,model_complexity=1,
                    smooth_landmarks=True,min_detection_confidence=0.5,min_tracking_confidence=0.5)
                self.available=True; self.backend="solutions.pose"
            elif os.path.exists(self.model_path):
                from mediapipe.tasks import python as mp_python
                from mediapipe.tasks.python import vision
                opts=vision.PoseLandmarkerOptions(
                    base_options=mp_python.BaseOptions(model_asset_path=self.model_path),
                    running_mode=vision.RunningMode.IMAGE,num_poses=2,
                    min_pose_detection_confidence=0.5,min_pose_presence_confidence=0.5,
                    min_tracking_confidence=0.5)
                self._pose=vision.PoseLandmarker.create_from_options(opts)
                self.available=True; self.backend="tasks.PoseLandmarker"
            else:
                self.error=f"modello .task assente: {self.model_path}"; self.backend="tasks-model-missing"
        except Exception as e:
            self.error=f"{type(e).__name__}: {e}"; self.backend="unavailable"
        self.filters={k:(OneEuro(),OneEuro()) for k in POSE_MAP}
    def process_rgb(self,rgb,t=0.0):
        if not self.available: return None
        if self.backend=="tasks.PoseLandmarker":
            import numpy as np
            img=self._mp.Image(image_format=self._mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb))
            res=self._pose.detect(img)
            if not res.pose_landmarks: return None
            lm=res.pose_landmarks[0]
        else:
            res=self._pose.process(rgb)
            if not res.pose_landmarks: return None
            lm=res.pose_landmarks.landmark
        out={}
        for name,idx in POSE_MAP.items():
            p=lm[idx]; fx,fy=self.filters[name]
            out[name]=(fx(p.x,t),fy(p.y,t),getattr(p,"visibility",1.0))
        return out
def foot_contact_from_landmarks(prev,cur,dt,vel_thresh=0.08,h_thresh=0.92):
    """Contatto piede da landmark: caviglia bassa e quasi ferma."""
    if prev is None or cur is None: return False
    vx=(cur[0]-prev[0])/max(dt,1e-3); vy=(cur[1]-prev[1])/max(dt,1e-3)
    return cur[1]>=h_thresh and math.hypot(vx,vy)<vel_thresh
