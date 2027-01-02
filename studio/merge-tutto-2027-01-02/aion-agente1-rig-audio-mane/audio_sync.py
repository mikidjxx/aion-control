#!/usr/bin/env python3
"""Audio procedurale originale sync timeline 3.0s (cue = pose Godot):
0.90 inhale, 1.35-2.00 ruggito picco 1.65, 2.08+2.34 chest-beat, 2.58 stomp.
Output wav stereo 48k; loudnorm -14 LUFS applicato in ffmpeg nel gate/build."""
import numpy as np, wave, pathlib
SR=48000; DUR=3.0; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(20270102)
def env(t0,t1,a=0.05,r=0.2):
    e=np.zeros(N); m=(t>=t0)&(t<=t1); x=(t[m]-t0)/(t1-t0)
    e[m]=np.minimum(1,x/(a/(t1-t0)))*np.minimum(1,(1-x)/(r/(t1-t0)))
    return np.clip(e,0,1)
def bp(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(N,1/SR)
    g=np.exp(-0.5*((np.log(np.maximum(f,1))-np.log(np.sqrt(lo*hi)))/np.log(hi/lo))**2)
    return np.fft.irfft(X*g,N)
noise=rng.standard_normal(N)
# fondo arena: rumble lava + folla lontana
mix=0.10*bp(noise,40,160)*(0.7+0.3*np.sin(2*np.pi*0.7*t))
mix+=0.05*bp(rng.standard_normal(N),300,1200)*env(0,3,0.4,0.4)
# inhale 0.90-1.30
inh=bp(rng.standard_normal(N),700,2600)*env(0.90,1.32,0.25,0.08)
mix+=0.35*inh
# RUGGITO 1.35-2.05 picco 1.65: armoniche saw pitch sweep + growl AM + rumore
seg=(t>=1.35)&(t<=2.05); ts=t[seg]-1.35
pitch=95+85*np.sin(np.pi*np.clip(ts/0.7,0,1))**1.5-25*ts
phase=2*np.pi*np.cumsum(pitch)/SR
roar=np.zeros(N)
for h,a in [(1,1.0),(2,0.55),(3,0.38),(4,0.22),(5,0.13),(7,0.07)]:
    roar[seg]+=a*np.sin(h*phase+0.3*h)
roar[seg]*=(0.72+0.28*np.sin(2*np.pi*27*ts))          # growl
roar+=0.55*bp(rng.standard_normal(N),250,1800)*env(1.35,2.05,0.12,0.30)
roar*=env(1.35,2.05,0.10,0.32)
# picco esattamente ~1.65
roar*=0.75+0.45*np.exp(-((t-1.65)**2)/(2*0.16**2))
mix+=0.85*roar
# whoosh anello oro 1.50
mix+=0.18*bp(rng.standard_normal(N),900,4200)*env(1.48,1.95,0.15,0.25)
# chest-beat thump 2.08 / 2.34 + stomp 2.58
for t0,amp,f0 in [(2.08,0.8,125),(2.34,0.9,115),(2.58,1.0,80)]:
    m=t>=t0; dt=t[m]-t0
    th=np.zeros(N); th[m]=np.sin(2*np.pi*(f0*np.exp(-dt*7)+38)*dt)*np.exp(-dt*11)
    mix+=amp*th
    mix+=amp*0.35*bp(rng.standard_normal(N),120,900)*env(t0,t0+0.16,0.01,0.10)
# stereo: lieve ritardo dx sul ruggito, resto centro
left=mix+0.12*np.roll(roar,240); right=mix+0.12*np.roll(roar,-240)
st=np.stack([left,right],1); st*=0.89/np.max(np.abs(st))
out=pathlib.Path(__file__).with_name("audio_sync.wav")
with wave.open(str(out),"wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype(np.int16).tobytes())
print(out, "peak", float(np.max(np.abs(st))))
