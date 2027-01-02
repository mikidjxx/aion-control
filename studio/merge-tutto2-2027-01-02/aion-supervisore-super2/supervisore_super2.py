"""Supervisore Super 2 AION: audit consegne, score campi, spinte mirate.
Regole dure: niente carta/spesa, niente YouTube diretto, EverX evitato,
MiniMax/Hunyuan UE vietati, merge solo raggruppati con ok Mirko."""
import os, re, json, glob
from collections import Counter, defaultdict

CAMPI = {
 "grafica": ["grafica","dettagli","qualita","salto","disney","anime"],
 "motore/gpu": ["motore","gpu","risorse","render","applicazione"],
 "agenti": ["ottimizza","supporto","supervisore","agente"],
 "sito/crea": ["sito","fix-crea","crea-video","flow"],
 "tool/librerie": ["tool","librerie","programmi","applicazioni","software"],
 "vfx/audio": ["effetti","vfx","suoni","filtri"],
}
SPINTE = {
 "grafica": "sculpt teste/mani + strand in scena Godot/Blender, dettaglio>=0.040 poi 0.056, niente post cosmetico",
 "motore/gpu": "un solo governor/kernel in produzione, hero ZeroGPU 231/300 + Flow, volume locale cache/LUT64",
 "agenti": "help-pack + dedup + max1 pesante, aiuto asse debole prima del render pieno",
 "sito/crea": "tasti crea-video funzionanti con feedback immediato, grafica bella, test click reali",
 "tool/librerie": "tool solo se applicati in scena con gate monitor, merge ogni 3 tool",
 "vfx/audio": "VFX in scena su sculpt, audio sync -14 LUFS su ogni proof, flash<=3/s",
}
def campo(nome):
    for c,ks in CAMPI.items():
        if any(k in nome for k in ks): return c
    return "altro"

def audit(base):
    dirs=[d for d in glob.glob(os.path.join(base,"aion-*")) if os.path.isdir(d)]
    righe=[]
    for d in dirs:
        files=os.listdir(d)
        gate=any("gate" in f and f.endswith(".json") for f in files)
        report=any(f.endswith(".md") for f in files)
        script=any(f.endswith((".py",".mjs",".js",".c")) for f in files)
        pd=any("prima-dopo" in f for f in files)
        completezza=sum([gate,report,script,pd])/4
        righe.append({"nome":os.path.basename(d),"campo":campo(os.path.basename(d)),
                      "gate":gate,"report":report,"script":script,"prima_dopo":pd,
                      "completezza":round(completezza,2)})
    return righe

def score_campi(righe):
    per=defaultdict(list)
    for r in righe: per[r["campo"]].append(r["completezza"])
    return {c:{"n":len(v),"completezza_media":round(sum(v)/len(v),3),
               "incomplete":sum(1 for x in v if x<1.0),
               "spinta":SPINTE.get(c,"gate monitor pixel+semantico prima di Mirko")}
            for c,v in sorted(per.items())}

def piano(righe, load):
    incomplete=[r for r in righe if r["completezza"]<1.0]
    stems=Counter(re.sub(r"\d+$","",r["nome"]) for r in righe)
    dup={k:v for k,v in stems.items() if v>2}
    return {"cartelle":len(righe),"complete":sum(1 for r in righe if r["completezza"]==1.0),
            "incomplete":len(incomplete),"gruppi_duplicati":len(dup),
            "load":load,"max_pesanti":1 if load>4 else 2,
            "regola":"FAIL torna all'agente con asse debole nominato; PASS solo gate pixel+semantico; merge raggruppato ok Mirko"}
