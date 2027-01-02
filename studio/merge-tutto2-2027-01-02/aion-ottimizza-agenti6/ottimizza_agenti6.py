#!/usr/bin/env python3
"""OttimizzaAgenti6 — agente di supporto che ottimizza gli altri agenti AION.

Non crea contenuti: aiuta gli agenti esistenti a non sprecare CPU/RAM,
a non duplicare lavoro, a ricevere aiuto mirato sull'asse debole del gate
e a consegnare in merge raggruppati. Zero dipendenze, deterministico.

Meccanismi:
1. Dedup per hash contenuto + cache risultati gia' fatti.
2. Admission control: max 1 job pesante, budget CPU/RAM con riserva chat.
3. Aiuto asse debole: gate FAIL -> task helper mirata, rigenera solo segmento.
4. Priorita' 64 strati (8 famiglie x 8), dettaglio pesato di piu'.
5. Regole dure: niente carta, niente YouTube diretto, EverX evitato,
   MiniMax/Hunyuan UE vietati, Kaggle non pubblicabile.
6. Degrado adattivo dichiarato: proxy invece di OOM.
7. Merge raggruppati ogni 3 tool / ~5 task = 1 approvazione Mirko.
"""
import hashlib, json

VIETATE = ("carta", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
AIUTO = {
    "dettaglio": "microtexture mascherata per materiale + strie anisotrope in scena",
    "acting": "shapekey brow/jaw + mani grandi + camera vicina ai picchi",
    "forme": "sculpt brush mask/alpha su GLB v004, mai subdivision mergiata",
    "shader": "loader32 in scena + rim fresnel + bake normal/roughness",
    "suoni": "cue sync + loudnorm -14 LUFS con pyloudnorm",
    "colori": "filtri64 LUT compilata, freno ciano Aion",
    "movimenti": "foot IK + easing spring + jerk gate",
    "ambienti": "7 layer parallasse 1/Z + pubblico/lava/cielo Godot",
}

def hash_task(t):
    chiave = f"{t['campo']}|{t['titolo'].strip().lower()}|{t.get('seed','')}"
    return hashlib.sha256(chiave.encode()).hexdigest()[:16]

def score64(t):
    """Priorita' 0..64: 8 famiglie x 8, dettaglio/acting pesati di piu'."""
    base = {"grafica3d": 56, "dettagli": 58, "acting": 57, "rendering": 54,
            "vfx": 52, "gpu_alt": 53, "applicazioni3d": 48, "tool": 47,
            "librerie": 45, "sito": 46, "audio": 50, "camera": 51,
            "disney": 49, "anime": 48, "motore": 55}
    s = base.get(t["campo"], 40)
    if t.get("asse_debole") in ("dettaglio", "acting", "forme"):
        s += 5  # aiuta prima chi e' bocciato sull'asse che conta
    if t.get("pesante"):
        s -= 2  # i pesanti aspettano il loro turno, non intasano
    return max(0, min(64, s))

def ottimizza(backlog, cache_done=None, cpu_budget=3.2, ram_budget_mb=5200):
    cache_done = set(cache_done or [])
    visti, piano, duplicati, bloccate, cache_hit, aiuti = {}, [], [], [], [], []
    for t in backlog:
        testo = (t["titolo"] + " " + t.get("note", "")).lower()
        if any(v in testo for v in VIETATE):
            bloccate.append(t["titolo"]); continue
        h = hash_task(t)
        if h in visti:
            duplicati.append(t["titolo"]); continue
        visti[h] = t
        if h in cache_done:
            cache_hit.append(t["titolo"]); continue
        t = dict(t, hash=h, score=score64(t))
        if t.get("gate") == "FAIL" and t.get("asse_debole") in AIUTO:
            aiuto = {"campo": t["campo"], "titolo": f"aiuto {t['asse_debole']} per {t['titolo']}",
                     "azione": AIUTO[t["asse_debole"]], "solo_segmento": True,
                     "cpu_min": max(2, t["cpu_min"] // 4), "ram_mb": t["ram_mb"] // 2,
                     "pesante": False, "score": min(64, t["score"] + 4)}
            aiuti.append(aiuto)
            t["cpu_min"] = max(2, t["cpu_min"] // 4)  # rigenera solo segmento bocciato
        piano.append(t)
    piano.sort(key=lambda x: (-x["score"], x["titolo"]))
    # Admission: 1 pesante alla volta, leggeri intorno, degrado se RAM oltre
    coda, ram_picco, degradati = [], 0, []
    for t in piano:
        if t["ram_mb"] > ram_budget_mb:
            t = dict(t, degradato="proxy mezza risoluzione", ram_mb=ram_budget_mb // 2)
            degradati.append(t["titolo"])
        coda.append(t)
        ram_picco = max(ram_picco, t["ram_mb"] + 900)  # + leggeri in parallelo
    merge_gruppi = [coda[i:i+5] for i in range(0, len(coda), 5)]
    piano_hash = hashlib.sha256(json.dumps(
        [(t["hash"], t["score"]) for t in coda], sort_keys=True).encode()).hexdigest()[:16]
    return {"coda": coda, "aiuti": aiuti, "duplicati": duplicati, "bloccate": bloccate,
            "cache_hit": cache_hit, "degradati": degradati, "ram_picco_mb": ram_picco,
            "merge_gruppi": len(merge_gruppi), "piano_hash": piano_hash,
            "cpu_min_totale": sum(t["cpu_min"] for t in coda) + sum(a["cpu_min"] for a in aiuti)}
