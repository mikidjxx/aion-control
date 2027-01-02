"""SuperPro2 - super agente pro che aiuta gli altri agenti AION a raggiungere l'obiettivo.

Obiettivo: livello animazione 55,1/100 -> 100 FILM-3D (benchmark Mecha Cat) -> 120 assurdo.
Non crea un'altra proof scollegata: fa da bussola dell'obiettivo per ogni agente.
- Gap-to-goal per asse: quanto manca, in che ordine attaccarlo (percorso critico).
- Trio pro per task debole: mentore (helper asse) + esecutore + QA gate proxy presto.
- Dedup fingerprint, regole dure fail-closed, onde anti-contesa max 1 pesante.
- Retry solo segmento bocciato max 3, poi escalation Mirko. Merge raggruppati.
Solo stdlib. Zero spend, niente carta.
"""
import hashlib, json

LIVELLO_ORA = 55.1
OBIETTIVO = 100.0   # FILM-3D Mecha Cat
ASSURDO = 120.0

# score Monitor/Supervisori registrati 2027-01-02
ASSI = {
    "forme_sculpt": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
# peso 64 strati (regola Mirko): somma 64
PESI64 = {"forme_sculpt": 14, "acting": 12, "ambienti": 10, "shader": 8,
          "movimenti": 8, "suoni_vfx": 7, "colori": 5}
assert sum(PESI64.values()) == 64

HELPER = {
    "forme_sculpt": ("Sculpt/DisneyReplica3+Grafica3D1",
                     "sculpt topologia pulita + strand veri in scena; MAI subdivision su mesh mergiate (OOM)"),
    "ambienti": ("RenderProsp+GraficaSup4",
                 "profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender, niente 2.5D piatto"),
    "acting": ("Qualita2+Agente4 mani",
               "shapekey + interno bocca/denti, margini >=24px, camera vicina ai picchi"),
    "suoni_vfx": ("GraficaSup6+EffettiSpeciali",
                   "audio sync -14 LUFS ogni proof, VFX in scena su sculpt non compositing"),
    "movimenti": ("GruppoA movimenti+GPUReplace",
                  "foot IK, jerk basso, frozen 0, scala rivale/Aion 1,615"),
    "shader": ("GraficaSup2+DisneyReplica4",
               "32 materiali in scena, dettaglio >=0,040 poi 0,056 benchmark"),
    "colori": ("GraficaSup5+filtri64",
               "LUT 64 strati compilata, Aion via ciano, clipping <=8%"),
    "gpu": ("GPUReplace+RisorseGPU",
            "hero ZeroGPU 231/300s + Flow in AION; niente carta, Kaggle mai pubblicabile"),
    "sito": ("FixCreaVideo+RevisioneSito",
             "tasti con feedback immediato, test click, touch 48px"),
    "tool": ("Tool-Check/Search/Install",
             "tool valido solo applicato in scena con gate; merge ogni 3 tool"),
}

VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "spesa")

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
              "scala 1,615 solo occhio destro anatomico rosso; arena O42m 1 megalodonte; "
              "niente testo; flash <=3/s; audio -14 LUFS; frozen 0")


def gap_assi():
    """Quanto manca per asse, ordinato per percorso critico (gap x peso64)."""
    righe = []
    for asse, score in ASSI.items():
        gap = OBIETTIVO - score
        righe.append({"asse": asse, "score": score, "gap": gap,
                      "priorita": round(gap * PESI64[asse] / 64, 2),
                      "helper": HELPER[asse][0], "consiglio": HELPER[asse][1]})
    return sorted(righe, key=lambda r: -r["priorita"])


def fingerprint(task):
    base = f"{task['campo']}|{task['titolo'].strip().lower()}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def brief_pro(task):
    """Brief compatto: invarianti una volta + delta mirato + trio pro."""
    campo = task["campo"]
    helper, consiglio = HELPER.get(campo, ("SupportoAvanzato", "gate proxy presto, asse debole nominato"))
    return (f"OBIETTIVO {LIVELLO_ORA}->{OBIETTIVO:.0f} FILM-3D | campo={campo} | "
            f"mentore={helper} | consiglio={consiglio} | QA=gate proxy 5% costo poi hero | "
            f"invarianti: {INVARIANTI} | output: prima/dopo+gate.json+report+script")


def pianifica(tasks, ram_budget_mb=5200):
    """Aiuta gli agenti: dedup, regole, trio pro, onde max 1 pesante, merge pack."""
    visti, pianificate, duplicati, bloccate = {}, [], 0, 0
    for t in tasks:
        testo = (t["titolo"] + " " + t["campo"]).lower()
        if any(v in testo for v in VIETATE):
            bloccate += 1
            continue
        fp = fingerprint(t)
        if fp in visti:  # duplicato diventa helper, non lavoro rifatto
            duplicati += 1
            visti[fp]["helper_extra"] = visti[fp].get("helper_extra", 0) + 1
            continue
        t = dict(t, fp=fp, brief=brief_pro(t),
                 trio={"mentore": HELPER.get(t["campo"], ("Supporto", ""))[0],
                       "esecutore": t["campo"], "qa": "Monitor gate proxy"})
        visti[fp] = t
        pianificate.append(t)
    # priorita: valore obiettivo per minuto (gap asse pesato / costo)
    gap = {r["asse"]: r["priorita"] for r in gap_assi()}
    for t in pianificate:
        t["valore_min"] = round((gap.get(t["campo"], 5) + t.get("helper_extra", 0) * 2)
                                / max(t["minuti"], 1), 4)
    pianificate.sort(key=lambda t: -t["valore_min"])
    # onde anti-contesa: max 1 pesante, RAM entro budget, max 4 task/onda
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        if onda and (len(onda) >= 4 or ram + t["ram_mb"] > ram_budget_mb
                     or (t["pesante"] and pesanti >= 1)):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t); ram += t["ram_mb"]; pesanti += 1 if t["pesante"] else 0
    if onda:
        onde.append(onda)
    merge_pack = [len(onde[i:i + 5]) for i in range(0, len(onde), 5)]
    piano = {"livello_ora": LIVELLO_ORA, "obiettivo": OBIETTIVO,
             "gap_assi": gap_assi(), "pianificate": len(pianificate),
             "duplicati_helper": duplicati, "bloccate_regole": bloccate,
             "onde": [[t["titolo"] for t in o] for o in onde],
             "merge_pack_onde": merge_pack,
             "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
             "brief_esempio": pianificate[0]["brief"] if pianificate else ""}
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano
