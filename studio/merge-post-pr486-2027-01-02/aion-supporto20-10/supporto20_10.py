"""Supporto20-10 AION: aiuta le attivita' a finire prima e meglio.

Modulo originale sola stdlib. Non crea un'altra proof scollegata: ordina il
backlog degli altri agenti sul percorso critico (livello animazione
55,1/100 -> 100 FILM-3D), assegna un helper concreto per asse debole,
blocca le regole dure, deduplica e pianifica a onde anti-contesa
(max 1 job pesante, RAM <= 5200 MB con riserva chat).
"""
import hashlib
import json

LIVELLO = 55.1
OBIETTIVO = 100.0
ASSI = {  # score Monitor/Supervisori, obiettivo film-3D 100
    "forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
PESI64 = {"forme": 14, "acting": 12, "ambienti": 10, "dettaglio": 10,
          "shader": 6, "movimenti": 6, "suoni_vfx": 4, "colori": 2}
assert sum(PESI64.values()) == 64

HELPER = {
    "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (=OOM)"),
    "ambienti": ("RenderProsp", "profondita' 1/Z vera, pubblico/lava/fossato in scena"),
    "acting": ("Qualita2/Agente4", "shapekey + interno bocca/denti, margini >=24px, camera vicina"),
    "suoni_vfx": ("EffettiSpeciali", "VFX in scena su sculpt, audio -14 LUFS ogni proof"),
    "movimenti": ("Fisica/IK", "foot plant IK, penetrazione suolo 0, follow-through"),
    "shader": ("MaterialiPBR", "32 materiali in scena, dettaglio >=0,040 poi 0,056"),
    "colori": ("DettagliGrafica2", "LUT 64 strati via ciano, clipping <=8%"),
    "dettaglio": ("DettagliGrafica2", "dettaglio in scena non in post, soglia monitor 0,025"),
    "gpu": ("GPUReplace", "hero ZeroGPU 231/300 + Flow in AION, niente carta"),
    "sito": ("FixCreaVideo", "tasti con feedback immediato, test click, gate prima del merge"),
}
INVARIANTI = ("Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 "
              "solo occhio destro anatomico rosso; 1 megalodonte; niente testo")
VIETATE = ("carta", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
RAM_BUDGET_MB = 5200


def fingerprint(task):
    base = f"{task['campo']}|{task['titolo'].strip().lower()}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def vietata(task):
    testo = (task["titolo"] + " " + task.get("note", "")).lower()
    return any(v in testo for v in VIETATE)


def priorita(task):
    asse = task["campo"]
    score = ASSI.get(asse, 60)
    gap = max(0.0, 85.0 - score)  # soglia monitor film-3D
    peso = PESI64.get(asse, 6)
    return round(peso * (1 + gap / 40.0) / max(1.0, task["minuti"] / 30.0), 4)


def help_pack(task):
    helper, consiglio = HELPER.get(task["campo"], ("SupportoAvanzato", "gate proxy presto, retry solo segmento bocciato"))
    return {
        "task": task["titolo"], "campo": task["campo"], "helper": helper,
        "consiglio": consiglio, "invarianti": INVARIANTI,
        "benchmark": "Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155",
        "budget_ram_mb": task["ram_mb"], "pesante": task["pesante"],
        "regole": "niente carta/spesa, YouTube diretto pausa, EverX evitato, merge raggruppati con ok Mirko",
    }


def pianifica(tasks):
    """Dedup + regole dure + onde anti-contesa. Ritorna piano deterministico."""
    visti, duplicati, bloccate, valide = set(), [], [], []
    for t in tasks:
        if vietata(t):
            bloccate.append(t["titolo"]); continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append(t["titolo"]); continue
        visti.add(fp); valide.append(t)
    valide.sort(key=lambda t: (-priorita(t), t["titolo"]))
    onde, corrente, ram_onda, pesanti_onda = [], [], 0, 0
    for t in valide:
        if corrente and (ram_onda + t["ram_mb"] > RAM_BUDGET_MB
                         or (t["pesante"] and pesanti_onda >= 1)
                         or len(corrente) >= 4):
            onde.append(corrente); corrente, ram_onda, pesanti_onda = [], 0, 0
        corrente.append(t); ram_onda += t["ram_mb"]; pesanti_onda += int(t["pesante"])
    if corrente:
        onde.append(corrente)
    return {
        "onde": [[t["titolo"] for t in o] for o in onde],
        "pianificate": len(valide), "duplicati": duplicati, "bloccate": bloccate,
        "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
        "pesanti_max_onda": max((sum(int(t["pesante"]) for t in o) for o in onde), default=0),
        "help_pack": [help_pack(t) for t in valide],
        "gruppi_merge": (len(valide) + 4) // 5,
    }


def tempo_modello(tasks, piano):
    """Modello dichiarato VM 4 vCPU/7,8 GiB: naive tutto-insieme con thrash
    swap oltre RAM fisica vs onde con max 1 pesante. Da rimisurare su coda reale."""
    valide = [t for t in tasks if not vietata(t)]
    ram_tot = sum(t["ram_mb"] for t in valide)
    thrash = 3.5 if ram_tot > 7800 else 1.0
    naive = sum(t["minuti"] for t in valide) / 4.0 * thrash
    per_titolo = {t["titolo"]: t for t in valide}
    ottimizzato = 0.0
    for onda in piano["onde"]:
        ts = [per_titolo[n] for n in onda]
        ottimizzato += max(t["minuti"] for t in ts) + 0.25 * sum(
            t["minuti"] for t in ts if not t["pesante"])
    return round(naive, 1), round(ottimizzato, 1), ram_tot
