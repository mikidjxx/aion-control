"""SuperPro11 — super agente pro che aiuta gli altri agenti AION verso l'obiettivo.

Obiettivo: livello animazione 55,1/100 -> 100 film-3D (120 assurdo automatizzato).
Non crea un'altra proof scollegata: triage, helper sull'asse debole, dedup,
regole dure fail-closed, onde anti-contesa, merge raggruppati.
Solo stdlib, originale, zero spend, niente carta.
"""
import hashlib
import json
import re
import unicodedata

LIVELLO_ORA = 55.1
LIVELLO_OBIETTIVO = 100.0
LIVELLO_ASSURDO = 120.0
RAM_BUDGET_MB = 5200
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4
TASK_PER_MERGE = 5

# Priorita' 64 strati (regola Mirko): colli di bottiglia pesati di piu'.
PESI_64 = {
    "forme": 12, "acting": 12, "ambienti": 10, "dettaglio": 10,
    "shader": 6, "movimenti": 6, "suoni": 4, "colori": 4,
}
assert sum(PESI_64.values()) == 64

# Score Monitor noti: forme/ambienti/acting sono i blocchi veri.
SCORE_ASSI = {
    "forme": 45, "ambienti": 48, "acting": 52, "movimenti": 58,
    "suoni": 55, "shader": 62, "colori": 74, "dettaglio": 70,
}

HELPERS = {
    "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri in scena; "
              "mai subdivision su mesh mergiate (OOM); dettaglio >=0,040 poi 0,056"),
    "acting": ("Qualita2+Camera", "shapekey faccia/mascella, interno bocca/denti, "
               "camera vicina ai picchi, margini >=24px, scala 1,615"),
    "ambienti": ("RenderProsp", "prospettiva 1/Z vera, pubblico/lava/fossato in scena, "
                 "1 megalodonte, profondita' reale non plate piatte"),
    "dettaglio": ("DettagliGrafica2+Filtri64", "64 micro-strati compilati LUT, "
                  "clipping <=8%, dettaglio benchmark 0,0562"),
    "shader": ("GraficaSup2", "materiali in scena Godot/Blender, non solo post; "
               "saturazione >=0,30 contrasto >=0,14"),
    "movimenti": ("GruppoA-Movimenti", "foot IK, easing/spring, jerk basso, frozen 0, "
                  "un movimento camera per shot"),
    "suoni": ("pyloudnorm", "audio sync -14 LUFS su ogni proof, cue sui beat"),
    "colori": ("GraficaSup5", "LUT AION, Aion via ciano, 1 dente oro, occhio "
               "destro anatomico rivale rosso, sinistro cicatrice"),
}

VIETATE = [
    ("carta", "niente carta/spesa"),
    ("pagamento", "niente carta/spesa"),
    ("youtube diretto", "YouTube diretto in pausa"),
    ("everx", "EverX evitato"),
    ("minimax", "MiniMax vietato UE"),
    ("hunyuan", "Hunyuan vietato UE"),
    ("kaggle pubblicabile", "Kaggle solo interno/non commerciale"),
]

INVARIANTI = (
    "Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
    "scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo; "
    "benchmark Mecha Cat sat>=0,337 det>=0,0562 con>=0,155; frozen 0; -14 LUFS"
)


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def fingerprint(task):
    base = _norm(task["titolo"]) + "|" + _norm(task["asse"])
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def regola_violata(task):
    testo = _norm(task["titolo"] + " " + task.get("note", ""))
    for chiave, motivo in VIETATE:
        if _norm(chiave) in testo:
            return motivo
    return None


def priorita(task):
    """Valore/minuto verso l'obiettivo: peso 64 x gap asse x impatto / costo."""
    asse = task["asse"]
    gap = max(0.0, 85.0 - SCORE_ASSI.get(asse, 55)) / 40.0  # 0..1 verso 85
    return round(PESI_64.get(asse, 4) * (0.5 + gap) * task["impatto"]
                 / max(1.0, task["costo_min"]), 6)


def brief(task):
    helper, consiglio = HELPERS[task["asse"]]
    return (f"[{task['asse']}] {task['titolo']} | helper {helper}: {consiglio} | "
            f"{INVARIANTI} | output prima/dopo+gate+report+script")


def pianifica(tasks):
    """Triage completo. Ritorna piano deterministico con onde e gruppi merge."""
    visti, pianificate, duplicati, bloccate = {}, [], [], []
    for t in tasks:
        motivo = regola_violata(t)
        if motivo:
            bloccate.append({**t, "motivo": motivo})
            continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append({**t, "cache_di": visti[fp]})
            continue
        visti[fp] = t["titolo"]
        helper, consiglio = HELPERS[t["asse"]]
        pianificate.append({
            **t, "fingerprint": fp, "priorita": priorita(t),
            "helper": helper, "consiglio": consiglio,
            # helper soccorre: -20% costo, mai redo intero
            "costo_aiutato_min": round(t["costo_min"] * 0.8, 2),
            "brief": brief(t),
        })
    pianificate.sort(key=lambda x: (-x["priorita"], x["fingerprint"]))

    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        pieno = (len(corrente) >= MAX_TASK_ONDA
                 or ram + t["ram_mb"] > RAM_BUDGET_MB
                 or (t["pesante"] and pesanti >= MAX_PESANTI_ONDA))
        if pieno and corrente:
            onde.append(corrente)
            corrente, ram, pesanti = [], 0, 0
        corrente.append(t["titolo"])
        ram += t["ram_mb"]
        pesanti += 1 if t["pesante"] else 0
        t["onda"] = len(onde)
    if corrente:
        onde.append(corrente)

    gruppi = [ [t["titolo"] for t in pianificate[i:i + TASK_PER_MERGE]]
               for i in range(0, len(pianificate), TASK_PER_MERGE) ]
    piano = {
        "livello_ora": LIVELLO_ORA, "obiettivo": LIVELLO_OBIETTIVO,
        "pianificate": pianificate, "duplicati_cache": duplicati,
        "bloccate_regole": bloccate, "onde": onde, "gruppi_merge": gruppi,
    }
    piano["hash"] = hashlib.sha256(json.dumps(
        {k: piano[k] for k in ("onde", "gruppi_merge")},
        sort_keys=True).encode()).hexdigest()[:16]
    return piano
