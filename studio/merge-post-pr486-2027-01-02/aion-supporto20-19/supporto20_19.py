"""Supporto20-19 AION: finisher che aiuta le attivita' a finire prima e meglio.

Angolo specifico (diverso dai supporti generici): non aggiunge lavoro, lo CHIUDE.
- WIP limit: max 1 job pesante + 3 leggeri per onda (VM 4 vCPU/7,8 GiB).
- Percorso critico: priorita' = peso64 x gap asse debole / minuti.
- Kill criteria: proxy-gate al 5% del costo; debole cronico fermato presto,
  mai scoperto a render finito. Retry solo segmento bocciato, max 3.
- Salvage: risultato parziale valido salvato con checkpoint hash, mai redo intero.
- Definition of Done: prima/dopo + gate + report + script, altrimenti non e' finito.
- Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
Solo stdlib, deterministico, zero spend.
"""
import hashlib, json

ASSI = {  # score Monitor, obiettivo film-3D 100 (barra 55,1/100)
    "forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74, "motore": 60,
}
PESI64 = {"forme": 12, "acting": 12, "ambienti": 10, "shader": 8,
          "movimenti": 8, "suoni_vfx": 6, "motore": 5, "colori": 3}  # somma 64
assert sum(PESI64.values()) == 64

HELPER = {
    "forme": "sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
    "ambienti": "profondita' 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
    "acting": "shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615",
    "suoni_vfx": "VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
    "movimenti": "IK foot-plant + fisica impulsi, penetrazione suolo 0",
    "shader": "materiali PBR in scena, dettaglio >=0,040 poi 0,056 (benchmark Mecha Cat)",
    "colori": "LUT 64 strati compilata, via ciano Aion, occhio destro rivale rosso",
    "motore": "governor unico + hero ZeroGPU 231/300 + Flow dentro AION, niente carta",
}
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro; rivale destra 4,2m scala 1,615 "
              "solo occhio destro anatomico rosso; esattamente 1 megalodonte; niente testo in scena")


def fingerprint(task):
    base = f"{task['campo']}|{task['titolo'].strip().lower()}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def help_pack(task):
    asse = task["asse"]
    return {"task": task["titolo"], "asse_debole": asse, "score_asse": ASSI[asse],
            "helper": HELPER[asse], "invarianti": INVARIANTI,
            "benchmark": "Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155",
            "done": "prima/dopo + gate.json + report.md + script; merge raggruppato ok Mirko",
            "kill": "proxy-gate al 5% costo; retry solo segmento bocciato max 3 poi escalation Mirko"}


def pianifica(tasks, ram_budget_mb=5200, max_pesanti=1, max_task_onda=4):
    visti, pianificate, duplicati, bloccate, fermate_proxy = {}, [], [], [], []
    for t in tasks:
        testo = (t["titolo"] + " " + t.get("note", "")).lower()
        if any(v in testo for v in VIETATE):
            bloccate.append(t["titolo"]); continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append(t["titolo"]); continue  # duplicato = cache/helper, mai rifatto
        visti[fp] = t
        if t.get("tentativi", 0) >= 3 and t.get("proxy_score", 1.0) < 0.5:
            fermate_proxy.append(t["titolo"]); continue  # debole cronico: stop presto
        gap = max(1, 85 - ASSI[t["asse"]])
        t = dict(t, priorita=round(PESI64[t["asse"]] * gap / max(1, t["minuti"]), 4),
                 help_pack=help_pack(t))
        pianificate.append(t)
    pianificate.sort(key=lambda t: (-t["priorita"], t["titolo"]))
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        pieno = (len(corrente) >= max_task_onda or ram + t["ram_mb"] > ram_budget_mb
                 or (t["pesante"] and pesanti >= max_pesanti))
        if pieno and corrente:
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram_mb"]; pesanti += int(t["pesante"])
    if corrente:
        onde.append(corrente)
    return {"onde": [[t["titolo"] for t in o] for o in onde],
            "pianificate": len(pianificate), "duplicati_cache": len(duplicati),
            "bloccate_regole": len(bloccate), "fermate_proxy": len(fermate_proxy),
            "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
            "pesanti_max_onda": max((sum(t["pesante"] for t in o) for o in onde), default=0),
            "help_pack": sum(1 for o in onde for t in o if t["help_pack"]),
            "merge_gruppi": -(-len(pianificate) // 5)}
