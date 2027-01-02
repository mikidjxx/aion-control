"""Supporto20-13 AION: supporta le attivita' per finire prima e meglio.

Modulo originale sola stdlib. Non crea un'altra proof scollegata: aiuta gli
agenti esistenti con triage, dedup, regole dure fail-closed, help-pack per
asse debole, gate proxy presto e onde anti-contesa (max 1 job pesante,
RAM <= 5200 MB con riserva chat). Obiettivo: livello animazione 55,1/100
-> 100 FILM-3D (benchmark Mecha Cat), 120 assurdo automatizzato.
"""
import hashlib
import re

LIVELLO_ORA = 55.1
LIVELLO_FILM3D = 100.0
RAM_BUDGET_MB = 5200
MAX_TASK_ONDA = 4

# Pesi 64 strati (regola Mirko): somma 64.
PESI64 = {"forme": 12, "acting": 12, "ambienti": 10, "dettaglio": 10,
          "shader": 6, "movimenti": 6, "suoni_vfx": 4, "colori": 4}
ASSI = {"forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
        "movimenti": 58, "shader": 62, "colori": 74, "dettaglio": 60}

AIUTI = {
    "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri in scena; "
              "mai subdivision su mesh mergiate (=OOM)"),
    "acting": ("Qualita2/Agente4", "shapekey + interno bocca/denti, camera vicina, "
               "margini >=24px, scala 1,615"),
    "ambienti": ("RenderProsp/ShaderAmbienti", "profondita' 1/Z vera, pubblico/lava/"
                 "fossato in scena, 1 megalodonte"),
    "dettaglio": ("DettagliGrafica2+Filtri64", "dettaglio in scena >=0,040 poi 0,056, "
                  "64 micro-strati compilati LUT, niente post cosmetico"),
    "shader": ("MaterialiPBR", "32 materiali in scena Godot/Blender, loader bake, "
               "Aion grigio-blu via ciano"),
    "movimenti": ("Fisica/IK", "foot-plant penetrazione 0, easing/spring, jerk basso, "
                  "frozen 0"),
    "suoni_vfx": ("EffettiSpeciali+Audio", "VFX in scena su sculpt, audio sync -14 LUFS "
                  "ogni proof"),
    "colori": ("Colori/Filtri64", "LUT via ciano, oro protetto, clipping <=8%"),
}

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro; rivale destra 4,2m "
              "scala 1,615 solo occhio destro anatomico rosso, sinistro cicatrice; "
              "arena vulcano fossato turchese esattamente 1 megalodonte; niente testo; "
              "benchmark Mecha Cat sat>=0,337 dettaglio>=0,0562 contrasto>=0,155; "
              "audio -14 LUFS; frozen 0")

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile")


def fingerprint(titolo):
    norm = re.sub(r"[^a-z0-9]+", " ", titolo.lower()).strip()
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def vietata(task):
    testo = (task["titolo"] + " " + task.get("note", "")).lower()
    return any(v in testo for v in VIETATE)


def help_pack(task):
    asse = task["asse"]
    helper, consiglio = AIUTI[asse]
    return {
        "task": task["titolo"], "asse_debole": asse, "score_asse": ASSI[asse],
        "helper": helper, "consiglio": consiglio, "invarianti": INVARIANTI,
        "gate_proxy": "proxy al 5% del costo prima del render pieno; FAIL torna "
                      "con asse debole nominato, retry solo segmento bocciato max 3 "
                      "poi escalation Mirko",
        "consegna": "prima/dopo + gate.json + report.md + script; merge raggruppato "
                    "~5 task con approvazione Mirko",
    }


def priorita(task):
    gap = max(0, 85 - ASSI[task["asse"]])
    return PESI64[task["asse"]] * gap / max(1.0, task["costo_min"])


def pianifica(tasks):
    """Triage + dedup + regole dure + onde anti-contesa. Deterministico."""
    visti, valide, duplicati, bloccate = {}, [], [], []
    for t in tasks:
        if vietata(t):
            bloccate.append(t["titolo"])
            continue
        fp = fingerprint(t["titolo"])
        if fp in visti:
            duplicati.append(t["titolo"])  # duplicato = cache/helper, mai rifatto
            continue
        visti[fp] = t
        valide.append(t)
    valide.sort(key=lambda t: (-priorita(t), t["titolo"]))

    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in valide:
        pesante = 1 if t["pesante"] else 0
        if corrente and (len(corrente) >= MAX_TASK_ONDA
                         or pesanti + pesante > 1
                         or ram + t["ram_mb"] > RAM_BUDGET_MB):
            onde.append(corrente)
            corrente, ram, pesanti = [], 0, 0
        corrente.append(t)
        ram += t["ram_mb"]
        pesanti += pesante
    if corrente:
        onde.append(corrente)

    return {
        "pianificate": [t["titolo"] for t in valide],
        "duplicati_cache": duplicati,
        "bloccate_regole": bloccate,
        "onde": [[t["titolo"] for t in onda] for onda in onde],
        "ram_max_onda_mb": max((sum(t["ram_mb"] for t in onda) for onda in onde),
                               default=0),
        "pesanti_max_onda": max((sum(1 for t in onda if t["pesante"])
                                 for onda in onde), default=0),
        "help_pack": [help_pack(t) for t in valide],
        "gruppi_merge": (len(valide) + 4) // 5,
        "_valide": valide, "_onde_task": onde,
    }


def tempo_modello(piano):
    """Modello dichiarato VM 4 vCPU/7,8 GiB: naive tutto-insieme con thrash
    swap vs onde con max 1 pesante. Da rimisurare su coda reale."""
    valide = piano["_valide"]
    cpu_tot = sum(t["costo_min"] for t in valide)
    ram_naive = sum(t["ram_mb"] for t in valide)
    thrash = 2.8 if ram_naive > 7800 else 1.0
    naive = cpu_tot / 4.0 * thrash
    ottimizzato = 0.0
    for onda in piano["_onde_task"]:
        # Scheduler work-conserving: 3,2 core utili (0,8 riserva chat), il
        # pesante ne usa al massimo 2,4; durata onda = max(lavoro totale /
        # core utili, pesante piu' lungo / 2,4). Niente core idle sprecati.
        lavoro = sum(t["costo_min"] for t in onda)
        pesante_max = max((t["costo_min"] for t in onda if t["pesante"]),
                          default=0.0)
        ottimizzato += max(lavoro / 3.2, pesante_max / 2.4)
    return {"naive_min": round(naive, 1), "ottimizzato_min": round(ottimizzato, 1),
            "speedup_modello": round(naive / ottimizzato, 2) if ottimizzato else 0,
            "ram_naive_mb": ram_naive}
