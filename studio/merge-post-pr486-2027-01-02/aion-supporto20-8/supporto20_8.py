#!/usr/bin/env python3
"""Supporto20-8 AION: finire prima e meglio.

Angolo specifico (lezione Mirko 2027-01-02: "sono gli stessi di prima"):
il collo non e' produrre moduli, e' FONDERLI in una proof unica visibile.
Regola madre: se il backlog di moduli non fusi supera la soglia, i nuovi
moduli sono BLOCCATI e tutta la capacita' va a fusione/integrazione/QA.
WIP limit, percorso critico verso la barra (55,1 -> 70 -> 100 film-3D),
definition-of-done standard, dedup, regole dure fail-closed, onde
anti-contesa max 1 pesante, RAM <= 5200 MB, merge raggruppati ~5 task.
Solo stdlib. Nessun sotto-agente.
"""
import hashlib, json

LIVELLO, OBIETTIVO, ASSURDO = 55.1, 100.0, 120.0
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,
        "movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,
          "shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}  # somma 64
SOGLIA_NON_FUSI = 6          # oltre: stop nuovi moduli, solo fusione
RAM_BUDGET_MB = 5200
VIETATE = ("carta","spesa","youtube diretto","everx","minimax",
           "hunyuan","kaggle pubblicabile")
TIPI = ("fusione","integrazione","qa","modulo","supporto")
DOD = ("prima/dopo","gate.json","report.md","script","invarianti arena",
       "audio -14 LUFS se video","gap onesto dichiarato")

def fingerprint(t):
    return hashlib.sha256(f"{t['campo']}|{t['titolo'].lower()}".encode()).hexdigest()[:12]

def valore(t):
    """Valore barra/minuto: fusione e colli di bottiglia valgono di piu'."""
    gap = max(0.0, 85 - ASSI.get(t["asse"], 60))
    peso = PESI64.get(t["asse"], PESI64.get("dettaglio", 10))
    mult = {"fusione":3.0,"integrazione":2.2,"qa":1.6,"supporto":1.0,"modulo":0.55}[t["tipo"]]
    return round(mult * (1 + gap/40) * peso / max(1, t["minuti"]), 4)

def pianifica(task):
    visti, dup, bloccate, ammesse = {}, [], [], []
    for t in task:
        if any(v in t["titolo"].lower() for v in VIETATE):
            bloccate.append(t); continue
        fp = fingerprint(t)
        if fp in visti:
            dup.append(t); continue
        visti[fp] = t; ammesse.append(t)
    non_fusi = sum(1 for t in ammesse if t["tipo"] == "modulo")
    stop_moduli = non_fusi > SOGLIA_NON_FUSI
    rinviati = []
    if stop_moduli:  # capacita' tutta a fusione finche' backlog scende
        rinviati = [t for t in ammesse if t["tipo"] == "modulo"][SOGLIA_NON_FUSI:]
        ammesse = [t for t in ammesse if t not in rinviati]
    ammesse.sort(key=lambda t: -valore(t))
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in ammesse:
        if corrente and (ram + t["ram_mb"] > RAM_BUDGET_MB or
                         (t["pesante"] and pesanti >= 1) or len(corrente) >= 4):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram_mb"]; pesanti += bool(t["pesante"])
    if corrente: onde.append(corrente)
    return {"onde":[[t["titolo"] for t in o] for o in onde],
            "pianificate":len(ammesse),"duplicati":len(dup),
            "bloccate":len(bloccate),"rinviati_moduli":len(rinviati),
            "stop_moduli":stop_moduli,"non_fusi":non_fusi,
            "ram_max_onda":max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
            "pesanti_max_onda":max((sum(bool(t["pesante"]) for t in o) for o in onde), default=0),
            "prime_5":[t["titolo"] for t in ammesse[:5]],
            "merge_gruppi":-(-len(ammesse)//5),
            "dod":list(DOD),
            "hash":hashlib.sha256(json.dumps([t["titolo"] for t in ammesse]).encode()).hexdigest()[:16]}

def backlog():
    campi = [("fisica","movimenti"),("ik","movimenti"),("cloth","movimenti"),
             ("pbr","shader"),("texture","shader"),("shader-ambienti","ambienti"),
             ("particelle","suoni_vfx"),("fog","ambienti"),("ssr","shader"),
             ("post","colori"),("emissive","shader"),("procedural","forme"),
             ("sculpt","forme"),("acting","acting"),("sito","ambienti")]
    task = []
    for i,(campo,asse) in enumerate(campi):
        task.append({"campo":campo,"asse":asse,"tipo":"modulo",
                     "titolo":f"modulo {campo} v{i%3+2}","minuti":35+i*3,
                     "ram_mb":900+(i%5)*500,"pesante":i%4==0})
    for titolo,asse in [("fusione proof unica moduli nuovi","forme"),
                        ("barra crescita aggiornata da proof fusa","acting"),
                        ("integrazione fisica+ik su rig","movimenti"),
                        ("integrazione pbr+texture su GLB","shader"),
                        ("integrazione fog+ssr+post su plate","ambienti"),
                        ("qa gate monitor proof fusa","acting"),
                        ("merge raggruppato moduli fusi","forme")]:
        task.append({"campo":"fusione","asse":asse,
                     "tipo":"fusione" if "fusione" in titolo or "barra" in titolo else
                            ("qa" if titolo.startswith("qa") else "integrazione"),
                     "titolo":titolo,"minuti":45,"ram_mb":1600,"pesante":True})
    task += [dict(task[0]), dict(task[3])]  # duplicati
    for v in ("pagamento con carta gpu","youtube diretto upload","everx candidatura",
              "minimax hero","kaggle pubblicabile episodio"):
        task.append({"campo":"trappola","asse":"forme","tipo":"modulo","titolo":v,
                     "minuti":10,"ram_mb":300,"pesante":False})
    return task

if __name__ == "__main__":
    print(json.dumps(pianifica(backlog()), indent=2, ensure_ascii=False))
