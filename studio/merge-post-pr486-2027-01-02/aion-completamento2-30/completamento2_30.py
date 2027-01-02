"""Completamento2-30 AION: ottimizzatore completamento verso qualita' >=64.

Modulo originale sola stdlib. Non dichiara una misura film-3D: calcola il
percorso minimo credibile dai moduli gia' consegnati alla proof unica fusa,
con rendimenti decrescenti, dipendenze, onde anti-contesa e regole dure.
La barra reale sale solo quando la proof fusa passa il gate Monitor.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

BASE = {"forme":45,"acting":52,"movimenti":58,"shader":62,"ambienti":48,"colori":74,"suoni_vfx":55}
PESI = {"forme":0.17,"acting":0.17,"movimenti":0.14,"shader":0.12,"ambienti":0.14,"colori":0.11,"suoni_vfx":0.15}
TARGET = 64.0
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")

@dataclass(frozen=True)
class Task:
    id:str; titolo:str; guadagni:dict; minuti:int; ram_mb:int; pesante:bool=False
    dipende:tuple=(); obbligatoria:bool=False

CATALOGO = [
 Task("fusione-proof","Fusione proof unica moduli separati",{"forme":4,"acting":4,"movimenti":3,"shader":3,"ambienti":4,"suoni_vfx":3},90,4200,True,(),True),
 Task("sculpt-teste-mani","Sculpt teste/mani/mascella su rig",{"forme":14,"acting":6},120,4800,True,("fusione-proof",)),
 Task("strand-criniera-pelo","Shell/strand criniera e pelo rivale",{"forme":10,"shader":4},90,4600,True,("sculpt-teste-mani",)),
 Task("acting-shapekey","Shapekey acting + interno bocca + margini 24px",{"acting":14,"forme":4},80,2600,False,("sculpt-teste-mani",)),
 Task("ik-fisica-rig","IK + fisica su rig GLB (foot plant, recoil)",{"movimenti":12,"acting":4},70,2400,False,("fusione-proof",)),
 Task("ambienti-godot","Ambienti shader/PBR in scena Godot, profondita' 1/Z",{"ambienti":16,"shader":5},100,4400,True,("fusione-proof",)),
 Task("pbr-texture-corpi","Texture PBR 512 su corpi veri + emissive beat",{"shader":10,"forme":4,"colori":3},60,2200,False,("sculpt-teste-mani",)),
 Task("particelle-fog-ssr","Particelle/fog/SSR con depth reale",{"suoni_vfx":8,"ambienti":5,"shader":4},70,3000,False,("ambienti-godot",)),
 Task("camera-inquadrature","Angolazioni/inquadrature/prospettive sui picchi",{"acting":5,"ambienti":5,"movimenti":4},45,1200),
 Task("palette-colori","Palette colori + LUT 64 strati dosata gate",{"colori":8,"shader":3},30,800),
 Task("audio-sync","Audio sync beat -14 LUFS su proof fusa",{"suoni_vfx":12},35,900,False,("fusione-proof",)),
 Task("cloth-secondari","Cloth cravatta/criniera secondari",{"movimenti":6,"forme":3},55,2000,False,("ik-fisica-rig",)),
 Task("procedural-arena","Procedural geometry arena LOD in scena",{"ambienti":8,"forme":3},65,2800,False,("ambienti-godot",)),
 Task("post-dosato","Post 64 micro-strati dosato, dettaglio pre-grana",{"shader":5,"colori":4},25,700,False,("fusione-proof",)),
 Task("gate-monitor","Gate Monitor pixel+semantico e barra aggiornata",{"forme":2,"acting":2,"ambienti":2},20,600,False,("fusione-proof",),True),
]

def punteggio(assi): return round(sum(assi[k]*PESI[k] for k in PESI),2)

def applica(assi, task):
    """Rendimenti decrescenti: guadagno effettivo cala avvicinandosi a 100."""
    out=dict(assi)
    for k,g in task.guadagni.items():
        out[k]=round(min(100.0, out[k] + g*(100.0-out[k])/100.0),2)
    return out

def ottimizza(target=TARGET, catalogo=CATALOGO):
    assi={k:float(v) for k,v in BASE.items()}; fatte=[]
    restanti=[t for t in catalogo if t.id!="gate-monitor"]  # gate sempre in coda
    # obbligatorie prima, poi greedy efficienza guadagno/minuto con dipendenze
    while punteggio(assi) < target and restanti:
        pronte=[t for t in restanti if all(d in fatte for d in t.dipende)]
        if not pronte: break
        def eff(t):
            guad=punteggio(applica(assi,t))-punteggio(assi)
            bonus=10.0 if t.obbligatoria else 0.0
            return (guad+bonus)/max(t.minuti,1)
        scelta=max(pronte, key=lambda t:(eff(t), -t.minuti, t.id))
        assi=applica(assi,scelta); fatte.append(scelta.id); restanti.remove(scelta)
    gate=[t for t in catalogo if t.id=="gate-monitor"]
    if gate and all(d in fatte for d in gate[0].dipende):
        assi=applica(assi,gate[0]); fatte.append(gate[0].id)
    return assi, fatte

def onde(fatte, catalogo=CATALOGO):
    per_id={t.id:t for t in catalogo}; waves=[]; corrente=[]; ram=0; pesanti=0
    for tid in fatte:
        t=per_id[tid]
        if corrente and (ram+t.ram_mb>5200 or (t.pesante and pesanti>=1) or len(corrente)>=4):
            waves.append(corrente); corrente=[]; ram=0; pesanti=0
        corrente.append(tid); ram+=t.ram_mb; pesanti+=int(t.pesante)
    if corrente: waves.append(corrente)
    return waves

def piano(target=TARGET):
    assi,fatte=ottimizza(target); w=onde(fatte); per_id={t.id:t for t in CATALOGO}
    return {
      "baseline":BASE,"punteggio_baseline":punteggio(BASE),"target":target,
      "assi_proiettati":assi,"punteggio_proiettato":punteggio(assi),
      "task_scelte":fatte,"minuti_totali":sum(per_id[t].minuti for t in fatte),
      "onde":w,"ram_max_onda_mb":max(sum(per_id[t].ram_mb for t in wave) for wave in w),
      "pesanti_max_onda":max(sum(per_id[t].pesante for t in wave) for wave in w),
      "natura":"PROIEZIONE da modello rendimenti decrescenti, NON misura film-3D",
      "monitor_film3d":"FAIL finche' proof fusa reale non passa gate pixel+semantico e forme/acting misurati",
      "regole_dure_fail_closed":list(VIETATE),
    }

if __name__=="__main__":
    p=piano(); print(json.dumps(p,indent=2,ensure_ascii=False))
    print("hash",hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()[:16])
