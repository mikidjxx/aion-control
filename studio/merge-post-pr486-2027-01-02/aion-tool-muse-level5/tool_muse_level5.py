#!/usr/bin/env python3
"""
AION ToolMuseLevel5 — strumenti per portare AION a livello Muse, dentro AION.
Codice originale, sola stdlib. Nessun codice/asset proprietario, nessuna carta.

Idea: Muse non e' un singolo tool, e' un sistema: cervello che pianifica,
memoria, routing strumenti, esecuzione sandbox, file/artefatti, connettori,
media, scheduling, QA/gate, sicurezza con approvazioni raggruppate.
Qui quel sistema diventa un registro + planner DAG + gate fail-closed
agganciabile alla coda dell'agente indipendente AION Core / #gestione.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field, asdict

# Regole dure Mirko (fail-closed)
VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile", "password in chat", "spesa")

@dataclass(frozen=True)
class Strumento:
    id: str; nome: str; famiglia: str; livello_muse: int  # 0..100 capacita' target
    livello_aion_ora: int; costo_cpu: float; ram_mb: int; pesante: bool
    dipendenze: tuple = (); aiuto: str = ""

# Registro: famiglie Muse -> strumento equivalente dentro AION (originale/gratis)
REGISTRO = [
 # cervello / orchestrazione
 Strumento("planner-dag","Planner DAG shot/task","cervello",95,72,2,120,False,(),"MotoreMigliore kernel/governor"),
 Strumento("router-tool","Router strumenti per capacita'","cervello",95,55,1,80,False,("planner-dag",),"sceglie tool per asse debole"),
 Strumento("subagent-pool","Pool agenti con admission control","cervello",90,60,3,300,True,("planner-dag",),"max 1 pesante, help-pack"),
 Strumento("memoria","Memoria persistente + ricerca","memoria",92,58,1,150,False,(),"AION Core stato+registro hash"),
 Strumento("contesto-mirato","Contesto mirato/delta per agente","memoria",90,66,1,60,False,("memoria",),"-85% brief"),
 # esecuzione / file
 Strumento("sandbox-exec","Esecuzione sandbox comandi","esecuzione",94,70,4,600,True,(),"timeout+checkpoint/resume"),
 Strumento("file-artefatti","File, artefatti, prima/dopo","esecuzione",90,74,1,100,False,(),"consegna standard gate+report"),
 Strumento("git-merge","Git/PR merge raggruppati","esecuzione",88,76,1,80,False,(),"~5 task = 1 approvazione Mirko"),
 # percezione / web
 Strumento("ricerca-web","Ricerca web + lettura fonti","percezione",90,50,2,120,False,(),"fonti citate, niente scraping vietato"),
 Strumento("browser-task","Browser live delegato","percezione",88,35,3,400,True,(),"solo via agente browser, login Mirko"),
 Strumento("visione-qa","Visione/QA frame contact-sheet","percezione",92,62,3,500,True,(),"gate pixel+semantico monitor"),
 # media / motore cartoon
 Strumento("render-cpu","Render CPU governor+cache+dirty-tile","media",90,68,8,1800,True,("planner-dag",),"GPUReplace/LightVault/TileReuse"),
 Strumento("webgpu-pc","Runner WebGPU/WebCodecs PC Mirko","media",92,45,2,200,False,(),"misurare fps veri sul suo PC"),
 Strumento("hero-quota","Hero quota ZeroGPU/Flow in AION","media",88,64,1,60,False,(),"231/300s + 5 clip Flow/giorno"),
 Strumento("audio-sync","Audio synth/TTS sync -14 LUFS","media",86,70,2,250,False,(),"pyloudnorm gia' integrato"),
 Strumento("sculpt-acting","Sculpt/strand/acting in scena","media",96,45,8,2200,True,("render-cpu",),"collo vero: forme45 acting52"),
 # connettori / pubblicazione
 Strumento("connettori","Connettori API gratis fail-closed","connettori",90,66,1,90,False,(),"quota ledger, niente carta"),
 Strumento("social-pacchetti","Pacchetti social pronti manuali","connettori",85,78,1,60,False,(),"Buffer solo con ok Mirko"),
 # sicurezza / scheduling
 Strumento("gate-sicurezza","Gate sicurezza/approvazioni raggruppate","sicurezza",94,80,1,50,False,(),"regole dure in codice"),
 Strumento("scheduler","Scheduler/cron + barra crescita","sicurezza",86,58,1,70,False,(),"livello 55,1/100 tracciato"),
]

def bloccata(task: str) -> str | None:
    t = task.lower()
    for v in VIETATE:
        if v in t: return v
    return None

def punteggio(registro=REGISTRO) -> dict:
    muse = sum(s.livello_muse for s in registro)/len(registro)
    ora  = sum(s.livello_aion_ora for s in registro)/len(registro)
    per_fam = {}
    for s in registro: per_fam.setdefault(s.famiglia, []).append(s)
    fam = {f: {"ora": round(sum(x.livello_aion_ora for x in v)/len(v),1),
               "muse": round(sum(x.livello_muse for x in v)/len(v),1),
               "gap": round(sum(x.livello_muse-x.livello_aion_ora for x in v)/len(v),1)}
           for f,v in sorted(per_fam.items())}
    deboli = sorted(registro, key=lambda s: s.livello_muse-s.livello_aion_ora, reverse=True)[:5]
    return {"strumenti": len(registro), "livello_muse_medio": round(muse,1),
            "livello_aion_ora": round(ora,1), "gap": round(muse-ora,1),
            "copertura_pct": round(100*ora/muse,1), "per_famiglia": fam,
            "gap_piu_grandi": [{"id":s.id,"gap":s.livello_muse-s.livello_aion_ora,"aiuto":s.aiuto} for s in deboli]}

def pianifica(task: list[str], budget_ram=5200) -> dict:
    """Onde anti-contesa: max 1 pesante/onda, RAM entro budget, dedup, regole dure."""
    visti, onde, bloccate, duplicati = set(), [], [], 0
    by_id = {s.id:s for s in REGISTRO}
    coda = []
    for t in task:
        h = hashlib.sha256(t.strip().lower().encode()).hexdigest()[:12]
        if h in visti: duplicati += 1; continue
        visti.add(h)
        b = bloccata(t)
        if b: bloccate.append({"task":t,"motivo":b}); continue
        # routing: strumento il cui id/famiglia compare nella task, altrimenti planner
        scelto = next((s for s in REGISTRO if s.id.split("-")[0] in t.lower() or s.famiglia in t.lower()), by_id["planner-dag"])
        coda.append((t, scelto))
    while coda:
        onda, ram, pesanti = [], 0, 0
        resti = []
        for t,s in coda:
            if ram+s.ram_mb <= budget_ram and (not s.pesante or pesanti == 0) and len(onda) < 4:
                onda.append({"task":t,"strumento":s.id}); ram += s.ram_mb; pesanti += s.pesante
            else: resti.append((t,s))
        onde.append({"task":onda,"ram_mb":ram,"pesanti":pesanti}); coda = resti
    piano = {"onde":onde,"bloccate":bloccate,"duplicati_rimossi":duplicati,
             "pianificate":sum(len(o["task"]) for o in onde)}
    piano["hash"] = hashlib.sha256(json.dumps(piano,sort_keys=True).encode()).hexdigest()[:16]
    return piano

if __name__ == "__main__":
    print(json.dumps(punteggio(), indent=1, ensure_ascii=False))
