"""AION Luci Volumetriche 1 - modulo originale CPU (numpy/PIL).
Meccanismi generici reimplementati: raymarching densita' con transmittanza
Beer-Lambert, fase Henyey-Greenstein, coni volumetrici (torce/luna/lava),
height fog, god rays radiali con occlusione proxy, pulviscolo nei fasci.
Riferimenti software gratuiti solo per ruolo/licenza (nessun codice copiato):
Blender volumetrics (GPL, processo esterno), Godot fog/volumetric (MIT),
OpenVDB (MPL-2.0), three.js (MIT). Integrabili come processi/librerie
separate; qui il motore AION resta originale e senza dipendenze nuove.
"""
import numpy as np

def hg_phase(cos_theta, g=0.55):
    """Henyey-Greenstein: scattering in avanti nei fasci verso camera."""
    return (1-g*g) / (4*np.pi*np.power(1+g*g-2*g*cos_theta, 1.5))

def cone_beam(shape, apex, direction, half_angle=0.32, length=0.85, soft=0.10):
    h,w = shape; yy,xx = np.mgrid[0:h,0:w].astype(np.float32)
    x=(xx/w-apex[0]); y=(yy/h-apex[1])* (h/w)
    d=np.array(direction,dtype=np.float32); d/=np.linalg.norm(d)
    along=x*d[0]+y*d[1]; perp=np.abs(-x*d[1]+y*d[0])
    radius=np.tan(half_angle)*np.maximum(along,0)+0.012
    inside=np.clip(1-perp/np.maximum(radius,1e-4),0,1)
    axial=np.clip(1-along/length,0,1)*np.clip(along/0.03,0,1)
    return (inside**0.75)*(axial**1.3)

def height_fog(shape, base=0.62, density=0.55):
    h,w=shape; y=np.linspace(0,1,h,dtype=np.float32)[:,None]
    return np.repeat(np.clip((y-base)/(1-base),0,1)**1.7*density,w,axis=1)

def god_rays(luma, center=(0.5,0.18), samples=14, decay=0.92, weight=0.55):
    """Radial blur verso la sorgente: occlusione proxy dalla luminanza."""
    h,w=luma.shape; yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    cx,cy=center[0]*w,center[1]*h
    acc=np.zeros_like(luma); illum=1.0
    bright=np.clip(luma-0.55,0,1)**2
    for i in range(samples):
        t=i/samples*0.55
        sx=np.clip((xx+(cx-xx)*t).astype(int),0,w-1); sy=np.clip((yy+(cy-yy)*t).astype(int),0,h-1)
        acc+=bright[sy,sx]*illum; illum*=decay
    return acc/samples*weight

def dust(shape, beam, t, n=260, seed=7):
    rng=np.random.default_rng(seed); h,w=shape
    out=np.zeros(shape,np.float32)
    xs=rng.random(n); ys=rng.random(n); sp=rng.uniform(.01,.05,n); ph=rng.random(n)*6.28
    for i in range(n):
        x=(xs[i]+0.01*np.sin(t*1.3+ph[i]))%1; y=(ys[i]-t*sp[i])%1
        px,py=int(x*w),int(y*h); b=beam[py,px]
        if b>0.05:
            r=1+int(2*b); out[max(0,py-r):py+r+1,max(0,px-r):px+r+1]+=b*0.5
    return np.clip(out,0,1)

def volumetric_frame(rgb, t=0.0, steps=10):
    """rgb float32 HxWx3 0..1 -> frame con volumetria. Raymarch su densita'
    proxy: nebbia bassa + coni; transmittanza accumulata per step."""
    h,w,_=rgb.shape
    luma=rgb.mean(2)
    beams=[
        (cone_beam((h,w),(0.50,0.06),(0.06,1.0),0.62,0.95), np.array([0.75,0.82,1.0]), 1.15),   # luna
        (cone_beam((h,w),(0.08,0.52),(0.55+0.10*np.sin(t*2.1),0.75),0.68,0.70), np.array([1.0,0.55,0.18]), 1.5), # torcia sx
        (cone_beam((h,w),(0.92,0.52),(-0.55-0.10*np.sin(t*2.1+1.3),0.75),0.68,0.70), np.array([1.0,0.55,0.18]), 1.5),# torcia dx
        (cone_beam((h,w),(0.50,0.98),(0.0,-1.0),0.95,0.45), np.array([1.0,0.32,0.05]), 1.35),  # lava sotto
    ]
    flicker=0.92+0.08*np.sin(t*11.0)+0.04*np.sin(t*23.7)
    fog=height_fog((h,w))
    density=fog*1.7
    inscatter=np.zeros_like(rgb)
    for i,(beam,color,strength) in enumerate(beams):
        s=strength*(flicker if i in (1,2,3) else 1.0)
        phase=float(hg_phase(0.65))*4*np.pi  # normalizzato ~ forward scatter
        density=density+beam*s*0.55
        inscatter+= (beam*s*phase*0.34)[...,None]*color
    # raymarch: transmittanza Beer-Lambert su step di profondita' proxy
    trans=np.ones((h,w),np.float32); accum=np.zeros_like(rgb)
    depth_proxy=np.clip(1.15-luma,0.25,1.15)
    for k in range(steps):
        frac=(k+0.5)/steps
        sigma=density*(0.55+0.45*np.sin(frac*3.14159))  # densita' nel volume
        step_t=np.exp(-sigma*depth_proxy/steps*1.35)
        accum+=trans[...,None]*(1-step_t)[...,None]*inscatter/max(steps*0.16,1)
        trans*=step_t
    rays=god_rays(luma)
    total_beam=np.clip(sum(b for b,_,_ in beams),0,1)
    motes=dust((h,w),total_beam,t)
    out=rgb*trans[...,None]+accum*5.0
    out+=rays[...,None]*np.array([0.9,0.75,0.5])*1.7
    out+=motes[...,None]*np.array([1.0,0.85,0.6])*0.35
    # nebbia colorata bassa (aria arena viola/blu)
    out=out*(1-fog[...,None]*0.30)+fog[...,None]*np.array([0.16,0.14,0.30])*0.35
    return np.clip(out,0,1), {"transmittanza_media":float(trans.mean()),
        "densita_media":float(density.mean()),"raggi_media":float(rays.mean())}
