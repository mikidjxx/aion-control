#!/usr/bin/env python3
"""Supporto20-20 — finisher AION: chiude le attività prima e meglio.

Ultimo dei 20 agenti di supporto ordinati da Mirko. Angolo distinto dai
planner generici: non aggiunge lavoro, CHIUDE quello aperto.
- Definition of Done (DoD) in 8 punti: una consegna è finita solo se ha
  prima/dopo + gate + report + script + invarianti + gap onesto + merge-pack.
- Audit reale delle cartelle agente: complete / quasi / incomplete, con
  l'azione di chiusura più economica per ognuna (mai redo intero).
- Sblocco: task ferme -> rescue mirato sull'asse debole, scope ridotto,
  retry solo segmento bocciato, max 3 tentativi poi escalation a Mirko.
- Onde anti-contesa: max 1 job pesante, RAM <= 5200 MB, riserva chat.
- Priorità 64 strati (regola Mirko) pesata sul gap verso film-3D.
- Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
Solo stdlib. Nessun sotto-agente. Zero spend.
"""
import hashlib, json, os, re, unicodedata

LIVELLO = 55.1          # barra crescita: 100 = FILM-3D Mecha Cat, 120 assurdo
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,
        "movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,
          "movimenti":6,"suoni_vfx":4,"colori":2}   # somma 64
assert sum(PESI64.values()) == 64
RAM_BUDGET_MB = 5200
VIETATE = ("carta di credito","pagamento","youtube diretto","everx",
           "minimax","hunyuan","kaggle pubblicabile","spesa")
HELPER = {
 "forme":"sculpt topologia pulita + strand veri; MAI subdivision su mesh mergiate (=OOM)",
 "ambienti":"profondità 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615",
 "suoni_vfx":"VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
 "movimenti":"foot IK + easing/spring, penetrazione suolo 0, jerk basso",
 "shader":"32 materiali PBR in scena, dettaglio >=0,040 poi 0,056",
 "colori":"LUT 64 strati via ciano Aion, clipping <=8%",
 "dettaglio":"micro-dettaglio in scena non in post, soglia monitor 0,025",
}
INVARIANTI = ("Aion sx 2,6m 1 dente oro cravatta oro via ciano; rivale dx 4,2m "
              "scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo")
DOD = ("prima_dopo","gate","report","script","invarianti","gap_onesto",
       "merge_pack","zero_spend")

def _norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return re.sub(r"[^a-z0-9]+"," ", "".join(c for c in s if not unicodedata.combining(c))).strip()

def fingerprint(task):
    chiave = _norm(task.get("campo","")) + "|" + _norm(task.get("titolo",""))
    return hashlib.sha256(chiave.encode()).hexdigest()[:16]

def vietata(task):
    testo = _norm(task.get("titolo","") + " " + task.get("note",""))
    return any(_norm(v) in testo for v in VIETATE)

def priorita(task):
    asse = task.get("asse","forme")
    gap = max(0, 85 - ASSI.get(asse, 55))
    peso = PESI64.get(asse, 6)
    costo = max(1, task.get("minuti", 30))
    # chiudere una quasi-finita vale doppio: finire prima = valore subito
    bonus_chiusura = 2.0 if task.get("quasi_finita") else 1.0
    return round(gap * peso / costo * bonus_chiusura, 4)

def help_pack(task):
    asse = task.get("asse","forme")
    return {"task":task.get("titolo"),"asse":asse,
            "aiuto":HELPER.get(asse, HELPER["forme"]),
            "invarianti":INVARIANTI,
            "benchmark":"Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155",
            "dod":list(DOD),
            "rescue":"proxy-gate al 5% del costo; retry solo segmento bocciato; max 3 poi Mirko"}

def audit_cartelle(base):
    """Audit reale leggero: completezza consegne nelle cartelle aion-*."""
    complete = quasi = incomplete = 0
    manca = {"gate":0,"report":0,"script":0,"prima_dopo":0}
    totale = 0
    for e in os.scandir(base):
        if not (e.is_dir() and e.name.startswith("aion-")):
            continue
        totale += 1
        try:
            nomi = [n.lower() for n in os.listdir(e.path)]
        except OSError:
            incomplete += 1; continue
        ha = {"gate":any("gate" in n and n.endswith(".json") for n in nomi),
              "report":any(n.endswith(".md") for n in nomi),
              "script":any(n.endswith((".py",".mjs",".js",".c")) for n in nomi),
              "prima_dopo":any("prima-dopo" in n or "prima_dopo" in n for n in nomi)}
        for k,v in ha.items():
            if not v: manca[k] += 1
        n = sum(ha.values())
        if n == 4: complete += 1
        elif n >= 2: quasi += 1
        else: incomplete += 1
    return {"cartelle":totale,"complete":complete,"quasi":quasi,
            "incomplete":incomplete,"manca":manca}

def pianifica(tasks):
    """Chiude prima: quasi-finite e colli di bottiglia in testa, onde sicure."""
    visti, pianificate, duplicati, bloccate = {}, [], [], []
    for t in tasks:
        if vietata(t):
            bloccate.append(t["titolo"]); continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append(t["titolo"]); continue
        visti[fp] = t
        pianificate.append({**t, "priorita":priorita(t), "help":help_pack(t)})
    pianificate.sort(key=lambda t: -t["priorita"])
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        r, p = t.get("ram_mb",600), 1 if t.get("pesante") else 0
        if onda and (ram + r > RAM_BUDGET_MB or pesanti + p > 1 or len(onda) >= 4):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t["titolo"]); ram += r; pesanti += p
    if onda: onde.append(onda)
    merge = [ [t["titolo"] for t in pianificate[i:i+5]]
              for i in range(0, len(pianificate), 5) ]
    piano = {"livello":LIVELLO,"pianificate":[t["titolo"] for t in pianificate],
             "duplicati_cache":duplicati,"bloccate_regole":bloccate,
             "onde":onde,"merge_gruppi":merge,
             "help_pack":len(pianificate)}
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano

if __name__ == "__main__":
    print(json.dumps({"livello":LIVELLO,"assi":ASSI,"pesi64":PESI64}, indent=1))
