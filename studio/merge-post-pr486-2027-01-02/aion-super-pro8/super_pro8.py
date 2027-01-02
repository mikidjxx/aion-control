"""SuperPro8 - navigatore obiettivo per gli altri agenti AION.

Non crea un'altra proof scollegata: aiuta ogni agente a spendere il suo
budget solo su lavoro che muove la barra animazione da 55,1 verso 100
(FILM-3D benchmark Mecha Cat, 120 = assurdo automatizzato).

Meccanismi (stdlib pura, deterministico):
- mappa obiettivo: ogni task dichiara asse + guadagno atteso; il valore
  e' guadagno pesato per asse / minuti CPU, con bonus ai colli di
  bottiglia (forme, ambienti, acting: gli assi piu' bassi).
- taglio anti-spreco: duplicati (fingerprint) diventano cache/helper,
  task vietate bloccate fail-closed, task a valore obiettivo quasi
  nullo rinviate (post cosmetico senza sculpt/acting non muove la barra).
- help-pack per asse debole: helper nominato + consiglio concreto +
  invarianti arena + soglie benchmark, una volta sola.
- onde anti-contesa: max 1 job pesante, RAM <= 5200 MB (riserva chat),
  dipendenze rispettate; retry solo segmento bocciato, max 3, poi
  escalation a Mirko.
- merge raggruppati ~5 task = 1 approvazione Mirko.
"""
import hashlib
import re

LIVELLO_ORA = 55.1
OBIETTIVO = 100.0
ASSURDO = 120.0

# score Monitor/Supervisori, pesi obiettivo (somma 64, regola Mirko)
ASSI = {
    "forme":     {"score": 45, "peso": 14},
    "ambienti":  {"score": 48, "peso": 10},
    "acting":    {"score": 52, "peso": 14},
    "suoni_vfx": {"score": 55, "peso": 6},
    "movimenti": {"score": 58, "peso": 8},
    "shader":    {"score": 62, "peso": 8},
    "colori":    {"score": 74, "peso": 4},
}
assert sum(a["peso"] for a in ASSI.values()) == 64

HELPER = {
    "forme":     ("Sculpt/Strand", "sculpt topologia pulita + strand veri in scena; "
                  "mai subdivision su mesh mergiate (OOM), rotondita' da smooth+bump bake"),
    "ambienti":  ("RenderProsp", "profondita' 1/Z vera, pubblico/lava/fossato in scena "
                  "Godot/Blender, parallasse misurata, niente plate piatte"),
    "acting":    ("Qualita2", "shapekey + interno bocca/denti, camera vicina ai picchi, "
                  "margini >=24px, peso/contatto con ombre di contatto"),
    "suoni_vfx": ("EffettiSpeciali", "VFX in scena su sculpt (non compositing 2.5D), "
                  "audio sync -14 LUFS su ogni proof, flash <=3/s"),
    "movimenti": ("GruppoA-Movimenti", "foot IK + foot plant, easing/spring, jerk basso, "
                  "frozen 0, scala rivale/Aion 1,615"),
    "shader":    ("GraficaSup2", "32 materiali in scena, dettaglio >=0,040 poi 0,056, "
                  "cel/ink in shader su sculpt, niente post cosmetico"),
    "colori":    ("Filtri64", "64 micro-strati compilati LUT, Aion via ciano, "
                  "clipping <=8%, saturazione >=0,30"),
}

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra "
              "4,2m scala 1,615 solo occhio destro anatomico rosso; arena O42m; "
              "1 megalodonte; niente testo; 1 movimento camera/shot")
SOGLIE = "benchmark Mecha Cat: saturazione>=0,337 dettaglio>=0,0562 contrasto>=0,155"

VIETATE = [
    (r"carta|pagament|spesa|abbonament", "niente carta/spesa"),
    (r"youtube.*(dirett|upload|api)", "YouTube diretto in pausa"),
    (r"everx", "EverX evitato"),
    (r"minimax|hunyuan", "MiniMax/Hunyuan vietati UE"),
    (r"kaggle.*pubblic", "Kaggle mai pubblicabile"),
]

RAM_BUDGET_MB = 5200
VALORE_MINIMO = 0.004  # guadagno pesato/minuto sotto cui la task non muove la barra


def _fingerprint(task):
    testo = re.sub(r"[^a-z0-9 ]", "", (task["nome"] + " " + task["campo"]).lower())
    return hashlib.sha256(" ".join(sorted(testo.split())).encode()).hexdigest()[:16]


def _vietata(task):
    testo = (task["nome"] + " " + task.get("note", "")).lower()
    for pattern, motivo in VIETATE:
        if re.search(pattern, testo):
            return motivo
    return None


def valore_obiettivo(task):
    """Guadagno barra per minuto CPU, pesato sull'asse e sul collo di bottiglia."""
    asse = ASSI[task["asse"]]
    gap = max(0.0, OBIETTIVO - asse["score"]) / OBIETTIVO
    bonus_collo = 1.0 + gap  # forme (45) vale ~1,55x colori (74) a pari guadagno
    return task["guadagno"] * asse["peso"] / 64.0 * bonus_collo / max(1.0, task["minuti"])


def help_pack(task):
    helper, consiglio = HELPER[task["asse"]]
    return {
        "task": task["nome"], "asse": task["asse"],
        "score_asse_ora": ASSI[task["asse"]]["score"],
        "helper": helper, "consiglio": consiglio,
        "invarianti": INVARIANTI, "soglie": SOGLIE,
        "retry": "solo segmento bocciato, max 3 tentativi, poi escalation Mirko",
        "consegna": "prima/dopo + gate.json + report.md + script",
    }


def pianifica(tasks):
    """Ordina il backlog per valore obiettivo in onde anti-contesa."""
    bloccate, duplicati, rinviate, candidate = [], [], [], []
    visti = {}
    for t in tasks:
        motivo = _vietata(t)
        if motivo:
            bloccate.append({"nome": t["nome"], "motivo": motivo})
            continue
        fp = _fingerprint(t)
        if fp in visti:
            duplicati.append({"nome": t["nome"], "cache_di": visti[fp]})
            continue
        visti[fp] = t["nome"]
        t = dict(t, valore=round(valore_obiettivo(t), 6))
        if t["valore"] < VALORE_MINIMO:
            rinviate.append({"nome": t["nome"], "valore": t["valore"],
                             "motivo": "non muove la barra obiettivo"})
            continue
        candidate.append(t)

    candidate.sort(key=lambda t: (-t["valore"], t["nome"]))
    onde, fatte = [], set()
    restanti = list(candidate)
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if any(d not in fatte for d in t.get("dipendenze", [])):
                continue
            if t.get("pesante") and pesanti >= 1:
                continue
            if ram + t["ram"] > RAM_BUDGET_MB or len(onda) >= 4:
                continue
            onda.append(t)
            ram += t["ram"]
            pesanti += 1 if t.get("pesante") else 0
            restanti.remove(t)
        if not onda:  # dipendenza fantasma: sblocca la prima per non stallare
            onda = [restanti.pop(0)]
            ram = onda[0]["ram"]
        for t in onda:
            fatte.add(t["nome"])
        onde.append({"task": [t["nome"] for t in onda], "ram_mb": ram,
                     "pesanti": sum(1 for t in onda if t.get("pesante"))})

    pianificate = [t for onda in onde for t in candidate if t["nome"] in onda["task"]]
    # livello proiettato: guadagni con rendimenti decrescenti per asse
    score = {k: float(v["score"]) for k, v in ASSI.items()}
    for t in pianificate:
        resto = max(0.0, OBIETTIVO - score[t["asse"]]) / OBIETTIVO
        score[t["asse"]] = min(OBIETTIVO, score[t["asse"]] + t["guadagno"] * resto)
    livello = sum(score[k] * ASSI[k]["peso"] for k in ASSI) / 64.0
    # normalizza sulla barra reale 55,1 (gli score asse danno ~55,3)
    base = sum(ASSI[k]["score"] * ASSI[k]["peso"] for k in ASSI) / 64.0
    livello_proiettato = LIVELLO_ORA + (livello - base)

    return {
        "onde": onde,
        "pianificate": [t["nome"] for t in pianificate],
        "help_pack": [help_pack(t) for t in pianificate],
        "duplicati_cache": duplicati,
        "bloccate_regole": bloccate,
        "rinviate_basso_valore": rinviate,
        "livello_ora": LIVELLO_ORA,
        "livello_proiettato": round(livello_proiettato, 2),
        "score_assi_proiettati": {k: round(v, 1) for k, v in score.items()},
        "pacchetti_merge": (len(pianificate) + 4) // 5,
        "hash_piano": hashlib.sha256(
            "|".join(t["nome"] for t in pianificate).encode()).hexdigest()[:16],
    }
