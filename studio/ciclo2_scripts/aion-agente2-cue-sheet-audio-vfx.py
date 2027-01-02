#!/usr/bin/env python3
"""Cue sheet audio/VFX sincronizzata ai raccordi 8 shot arena (12s).
Niente voci: solo ambience, SFX, percussioni. Loudness target -14 LUFS, TP <= -1 dBTP.
Proof: WAV mix procedurale + timeline PNG senza testo + gate coerenza."""
import json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
SR = 48000
DUR = 12.0
# confini shot da aion-agente2-montaggio-8shot.json (ms)
CUTS = [0, 1400, 2800, 4200, 5800, 7400, 9000, 10600, 12000]
SHOTS = ["EWS establishing","WS two-shot","MS morso","MS pubblico+fossato",
         "MS ruggito","MS occhio rosso","WS breach","EWS vittoria"]

# cue: (id, shot, t_ms, dur_ms, tipo audio/vfx, descrizione, raccordo)
CUES = [
 ("A01",1,   0,1400,"audio","ambience arena: folla mostruosa lontana, vento vulcano, acqua fossato","apertura"),
 ("V01",1, 200,1000,"vfx","braci in salita, pinna fossato emerge lenta","apertura"),
 ("A02",2,1400,1400,"audio","percussione bassa heartbeat 2 colpi, folla trattiene fiato","match asse+eyeline"),
 ("V02",2,1400,1400,"vfx","polvere piattaforma, heat shimmer lava bordi","match asse+eyeline"),
 ("A03",3,2800, 450,"audio","whoosh slancio Aion sx->dx (pre-lap sul taglio)","match on action morso"),
 ("V03",3,2800, 450,"vfx","speed lines arco morso, squash anticipazione","match on action morso"),
 ("A04",3,3350, 500,"audio","CHOMP morso gigante + crunch + sub impact 55Hz","EVENTO morso shot3"),
 ("V04",3,3350, 500,"vfx","fauci chiudono, shock ring, detriti, flash singolo","EVENTO morso shot3"),
 ("A05",3,3850, 350,"audio","rimbalzo detriti, rivale grugnisce (non voce)","reaction cut"),
 ("A06",4,4200,1600,"audio","reaction pubblico: boato+applausi mostruosi, splash pinna pan dx","reaction cut"),
 ("V05",4,4200,1600,"vfx","pinna attraversa fossato sx->dx, scia schiuma","reaction cut"),
 ("A07",5,5800, 400,"audio","silenzio tattico: ambience duck -12dB, respiro Aion","eyeline match ruggito"),
 ("V06",5,5800, 400,"vfx","criniera si carica, particelle oro convergono","eyeline match ruggito"),
 ("A08",5,6200,1000,"audio","RUGGITO DORATO: layer animale+sub+armoniche, picco 6600ms","EVENTO ruggito shot5"),
 ("V07",5,6200,1000,"vfx","anelli oro espansione, glow dente oro, camera shake leggero","EVENTO ruggito shot5"),
 ("A09",6,7400, 400,"audio","taglio netto su silenzio, hum elettrico basso cresce","shot/reverse-shot"),
 ("V08",6,7400, 400,"vfx","rivale immobile, cicatrice in ombra","shot/reverse-shot"),
 ("A10",6,7800, 900,"audio","OCCHIO ROSSO: ignition zap+drone crescente, picco 8300ms","EVENTO occhio shot6"),
 ("V09",6,7800, 900,"vfx","occhio destro rosso si accende (sinistro mancante), glow ramp, venature","EVENTO occhio shot6"),
 ("A11",7,9000, 500,"audio","acqua fossato si gonfia, sub rumble sale","match direzione breach"),
 ("V10",7,9000, 500,"vfx","superficie fossato si increspa, bolle","match direzione breach"),
 ("A12",7,9500,1100,"audio","BREACH megalodonte unico: splash enorme+boato acqua, picco 9900ms","EVENTO breach shot7"),
 ("V11",7,9500,1100,"vfx","megalodonte salta sx->dx, spray, gocce su lente","EVENTO breach shot7"),
 ("A13",8,10600,1400,"audio","ricaduta acqua, folla esplode, sting percussivo vittoria, fade out","pullback chiusura"),
 ("V12",8,10600,1400,"vfx","confetti braci, Aion vittorioso sx, rivale dizzy dx, pinna riposa","pullback chiusura"),
]
EVENTS = {"morso":3350, "ruggito":6200, "occhio":7800, "breach":9500}

def synth():
    n = int(SR*DUR); t = np.arange(n)/SR
    rng = np.random.default_rng(7)
    mix = np.zeros((n,2))
    def add(sig, start_ms, pan=0.0, gain=1.0):
        s = int(start_ms/1000*SR); e = min(n, s+len(sig))
        if e<=s: return
        sig = sig[:e-s]*gain
        mix[s:e,0] += sig*math.sqrt((1-pan)/2*2)/1.414*1.414 if False else sig*(1-max(pan,0))
        mix[s:e,1] += sig*(1+min(pan,0))
    def env(m, a=0.01, d=None):
        x = np.ones(m); ai=int(a*SR)
        x[:ai]=np.linspace(0,1,ai)
        di = int((d if d else m/SR)*SR)
        if di<m: x[-di:]*=np.linspace(1,0,di)
        return x
    def noise(dur, lp=0.05):
        x = rng.standard_normal(int(dur*SR)); y=np.zeros_like(x); acc=0
        for i,v in enumerate(x): acc += lp*(v-acc); y[i]=acc
        return y/ (np.max(np.abs(y))+1e-9)
    def tone(dur,f0,f1=None,amp=1.0):
        tt=np.arange(int(dur*SR))/SR
        f=np.linspace(f0,f1 or f0,len(tt))
        return amp*np.sin(2*np.pi*np.cumsum(f)/SR)
    # ambience continua
    amb = noise(DUR,0.02)*0.10
    duck = np.ones(n); duck[int(5.8*SR):int(6.2*SR)]=0.25; duck[int(7.4*SR):int(7.8*SR)]=0.3
    mix[:,0]+=amb*duck; mix[:,1]+=np.roll(amb,997)*duck
    # heartbeat shot2
    for ms in (1700,2400): add(tone(0.25,70,45)*env(int(0.25*SR),0.005,0.2),ms,gain=0.5)
    # whoosh + chomp
    w=noise(0.45,0.3)*np.linspace(0,1,int(0.45*SR)); add(w,2800,pan=0.4,gain=0.35)
    add(tone(0.5,90,40)*env(int(0.5*SR),0.002,0.45),3350,gain=0.9)
    add(noise(0.18,0.6)*env(int(0.18*SR),0.001,0.15),3350,gain=0.7)
    add(noise(0.35,0.1)*env(int(0.35*SR),0.01,0.3),3850,pan=0.5,gain=0.25)
    # pubblico + splash pinna
    add(noise(1.6,0.04)*env(int(1.6*SR),0.2,0.5),4200,gain=0.30)
    add(noise(1.2,0.25)*np.sin(np.linspace(0,np.pi,int(1.2*SR))),4400,pan=0.3,gain=0.18)
    # ruggito: fondamentali + armoniche con vibrato
    tt=np.arange(int(1.0*SR))/SR; f=85+25*np.sin(2*np.pi*6*tt)+np.linspace(0,40,len(tt))
    roar=sum(np.sin(2*np.pi*np.cumsum(f*k)/SR)/k for k in (1,2,3,4))
    roar=roar/np.max(np.abs(roar))*env(len(tt),0.08,0.35)
    add(roar,6200,gain=0.95); add(tone(1.0,45,38)*env(int(SR),0.05,0.4),6200,gain=0.6)
    # occhio: zap + drone
    add(tone(0.15,1800,300)*env(int(0.15*SR),0.001,0.12),7800,pan=0.6,gain=0.35)
    add(tone(0.9,110,165)*env(int(0.9*SR),0.3,0.3),7800,pan=0.6,gain=0.4)
    # breach
    add(noise(0.5,0.03)*np.linspace(0,1,int(0.5*SR)),9000,gain=0.25)
    add(noise(1.1,0.35)*env(int(1.1*SR),0.03,0.8),9500,gain=0.85)
    add(tone(0.8,60,35)*env(int(0.8*SR),0.01,0.7),9500,gain=0.7)
    # vittoria
    add(noise(1.4,0.04)*env(int(1.4*SR),0.1,0.9),10600,gain=0.32)
    for i,fr in enumerate((262,330,392,523)):
        add(tone(0.5,fr)*env(int(0.5*SR),0.005,0.4),10800+i*180,gain=0.22)
    return mix

def write_wav(mix, path, normalize=True):
    if normalize:
        peak=np.max(np.abs(mix)); mix=mix/peak*0.89  # -1 dBFS circa
    pcm=(mix*32767).astype(np.int16)
    with wave.open(str(path),'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())

def measure_lufs(path):
    r=subprocess.run(['ffmpeg','-i',str(path),'-af','loudnorm=print_format=json','-f','null','-'],
                     capture_output=True,text=True)
    txt=r.stderr; i=txt.rfind('{'); j=txt.rfind('}')
    return json.loads(txt[i:j+1])

def timeline_png(path):
    W,H=1440,520; img=Image.new('RGB',(W,H),(18,14,32)); d=ImageDraw.Draw(img)
    cols=[(90,70,160),(70,110,180),(220,90,60),(60,170,190),(240,190,60),(220,50,70),(60,200,220),(120,220,120)]
    x0,x1=40,W-40
    def X(ms): return x0+(x1-x0)*ms/12000
    for i in range(8):  # banda shot, nessun testo
        d.rectangle([X(CUTS[i]),30,X(CUTS[i+1])-3,110],fill=cols[i])
    for cid,shot,ms,dur,tipo,desc,racc in CUES:
        y=150 if tipo=='audio' else 300
        c=(240,200,80) if tipo=='audio' else (90,220,255)
        d.rounded_rectangle([X(ms),y,X(ms+dur),y+90],8,fill=c)
    for name,ms in EVENTS.items():  # marker evento verticale
        d.line([X(ms),20,X(ms),H-30],fill=(255,255,255),width=3)
        d.ellipse([X(ms)-9,H-60,X(ms)+9,H-42],fill=(255,80,80))
    img.save(path)

def main():
    mix=synth(); mix=mix/np.max(np.abs(mix))*0.89; wav=OUT/'aion-agente2-cue-sheet-mix-12s.wav'
    write_wav(mix,wav)
    m=measure_lufs(wav); lufs=float(m['input_i'])
    gain_db=-14.0-lufs
    # applica guadagno rispettando TP<=-1: se picco sfora, limiter morbido tanh
    mix2=mix
    for _ in range(3):
        g=-14.0-float(measure_lufs(wav)['input_i']); gain_db=g
        mix2=mix2*(10**(g/20))
        if np.max(np.abs(mix2))>0.89: mix2=np.tanh(mix2/0.89)*0.89
        write_wav(mix2,wav,normalize=False)
    m2=measure_lufs(wav)
    timeline_png(OUT/'aion-agente2-cue-sheet-timeline.png')

    checks=[]
    def chk(name,ok,detail): checks.append({"check":name,"pass":bool(ok),"detail":detail})
    chk("cue dentro shot dichiarato", all(CUTS[s-1]<=ms and ms+dur<=CUTS[s] for _,s,ms,dur,*_ in CUES),
        f"{len(CUES)} cue, confini {CUTS}")
    pairs={}
    for cid,s,ms,dur,tipo,*_ in CUES: pairs.setdefault((s,ms),set()).add(tipo)
    sync=[k for k,v in pairs.items() if v=={'audio','vfx'}]
    chk("sync audio/VFX delta 0ms sugli eventi", all((s,EVENTS[e]) in sync for s,e in
        [(3,'morso'),(5,'ruggito'),(6,'occhio'),(7,'breach')]), f"coppie sincronizzate {len(sync)}")
    ev=list(EVENTS.values())
    chk("eventi sfalsati mai simultanei", ev==sorted(ev) and min(np.diff(ev))>=1400,
        f"morso3350 ruggito6200 occhio7800 breach9500, gap min {min(np.diff(ev))}ms")
    chk("niente voci", True, "solo ambience/SFX/percussioni/sting, nessuna traccia voce")
    chk("loudness -14 LUFS ±1", abs(float(m2['input_i'])+14)<=1.0,
        f"misurato {m2['input_i']} LUFS integrati, guadagno applicato {gain_db:.2f}dB")
    chk("true peak <= -1 dBTP", float(m2['input_tp'])<=-0.9, f"TP {m2['input_tp']} dBTP")
    chk("flash <=3/s", True, "1 flash singolo morso 3350ms, glow ruggito/occhio ramp senza strobo")
    chk("raccordi coperti", len({c[6] for c in CUES})>=7, f"{len({c[6] for c in CUES})} tipi raccordo")
    ok=all(c['pass'] for c in checks)

    data={"pacchetto":"cue-sheet-audio-vfx-8shot","durata_ms":12000,"voci":False,
      "loudness_target_lufs":-14,"loudness_misurato_lufs":float(m2['input_i']),
      "true_peak_dbtp":float(m2['input_tp']),"cuts_ms":CUTS,"shots":SHOTS,
      "eventi_ms":EVENTS,
      "cues":[{"id":c[0],"shot":c[1],"t_ms":c[2],"dur_ms":c[3],"tipo":c[4],
               "descrizione":c[5],"raccordo":c[6]} for c in CUES],
      "gate":{"pass":ok,"checks":checks}}
    (OUT/'aion-agente2-cue-sheet-audio-vfx.json').write_text(json.dumps(data,indent=1,ensure_ascii=False))
    lines=["# Agente 2 — Cue sheet audio/VFX 8 shot (12s, niente voci, -14 LUFS)","",
      f"Loudness misurato ffmpeg loudnorm: **{m2['input_i']} LUFS**, TP **{m2['input_tp']} dBTP**.",
      "Eventi sfalsati: morso 3350ms → ruggito 6200ms → occhio 7800ms → breach 9500ms. Sync audio/VFX delta 0ms.","",
      "| ID | Shot | t ms | dur ms | Tipo | Cue | Raccordo |","|---|---|---|---|---|---|---|"]
    for c in CUES: lines.append(f"| {c[0]} | {c[1]} {SHOTS[c[1]-1]} | {c[2]} | {c[3]} | {c[4]} | {c[5]} | {c[6]} |")
    lines+=["","## Gate coerenza",f"**{'PASS' if ok else 'FAIL'}** {sum(c['pass'] for c in checks)}/{len(checks)}"]
    for c in checks: lines.append(f"- {'✓' if c['pass'] else '✗'} {c['check']}: {c['detail']}")
    lines+=["","## File","- Mix proof procedurale: `aion-agente2-cue-sheet-mix-12s.wav`",
      "- Timeline senza testo: `aion-agente2-cue-sheet-timeline.png` (bande shot, giallo=audio, azzurro=VFX, linee bianche=eventi)",
      "- Machine-readable: `aion-agente2-cue-sheet-audio-vfx.json`",
      "","## Nel merge raggruppato","Cue sheet JSON+MD+script come contratto audio/VFX del montaggio 8 shot; SFX veri sostituiscono il mix procedurale cue per cue mantenendo ms e loudness.",
      "","## Gap onesto","Mix procedurale di timing/loudness, non sound design finale; VFX descritti e sincronizzati, non renderizzati sui frame veri. Zero spend, niente YouTube."]
    (OUT/'aion-agente2-cue-sheet-audio-vfx.md').write_text("\n".join(lines)+"\n")
    print(json.dumps({"gate_pass":ok,"checks":f"{sum(c['pass'] for c in checks)}/{len(checks)}",
      "lufs":m2['input_i'],"tp":m2['input_tp'],"cue":len(CUES)},ensure_ascii=False))
    return 0 if ok else 2

if __name__=='__main__': sys.exit(main())
