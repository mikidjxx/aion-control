"""Supporto20-2 AION: aiuta le attivita a finire prima e meglio.
Modulo originale sola stdlib. Non crea qualita visiva: ordina, deduplica,
soccorre l'asse debole e decongestiona la VM (max 1 job pesante).
"""
import hashlib, json

ASSI = {  # score Monitor/barra crescita 55.1/100, obiettivo film-3D 100
    "forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
PESI64 = {"forme": 14, "acting": 12, "ambienti": 10, "shader": 8,
          "movimenti": 8, "suoni_vfx": 7, "colori": 5}  # somma 64, regola Mirko
assert sum(PESI64.values()) == 64

HELPER = {
    "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)"),
    "ambienti": ("RenderProsp", "profondita 1/Z vera, pubblico/lava/fossato in scena"),
    "acting": ("Qualita2", "shapekey + interno bocca/denti, margini >=24px, camera vicina"),
    "suoni_vfx": ("EffettiSpeciali", "VFX in scena su sculpt, audio -14 LUFS ogni proof"),
    "movimenti": ("Fisica/IK", "foot-plant IK, penetrazione suolo 0, recoil a molla"),
    "shader": ("MaterialiPBR", "32 materiali in scena, dettaglio >=0.040 poi 0.056"),
    "colori": ("DettagliGrafica2", "LUT 64 strati compilata, via ciano Aion, occhio dx rivale rosso"),
}
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
RAM_BUDGET_MB = 5200

def fingerprint(t):
    return hashlib.sha256(f"{t['campo']}|{t['titolo'].strip().lower()}".encode()).hexdigest()[:12]

def help_pack(t):
    h, consiglio = HELPER[t["asse"]]
    return {"task": t["titolo"], "asse": t["asse"], "score_asse": ASSI[t["asse"]],
            "helper": h, "consiglio": consiglio,
            "invarianti": "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio dx rosso; 1 megalodonte; niente testo",
            "benchmark": "Mecha Cat sat 0.337 dettaglio 0.0562 contrasto 0.155; frozen 0; audio -14 LUFS",
            "retry": "solo segmento bocciato, max 3, poi escalation Mirko"}

def pianifica(task):
    """Ritorna piano a onde anti-contesa + statistiche. Deterministico."""
    visti, pianificate, duplicati, bloccate = {}, [], 0, 0
    for t in task:
        if any(v in t["titolo"].lower() for v in VIETATE):
            bloccate += 1; continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati += 1; continue  # duplicato = cache/helper, mai rifatto
        visti[fp] = t; pianificate.append(t)
    # priorita: collo di bottiglia prima (gap asse x peso64 / costo)
    pianificate.sort(key=lambda t: -(100 - ASSI[t["asse"]]) * PESI64[t["asse"]] / t["minuti"])
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        pesante = t["ram_mb"] >= 1500
        if corrente and (ram + t["ram_mb"] > RAM_BUDGET_MB or (pesante and pesanti >= 1) or len(corrente) >= 4):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram_mb"]; pesanti += pesante
    if corrente: onde.append(corrente)
    return {"onde": [[t["titolo"] for t in o] for o in onde],
            "help_pack": [help_pack(t) for t in pianificate],
            "pianificate": len(pianificate), "duplicati_cache": duplicati,
            "bloccate_regole": bloccate, "n_onde": len(onde),
            "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
            "max_pesanti_onda": max((sum(t["ram_mb"] >= 1500 for t in o) for o in onde), default=0),
            "gruppi_merge": (len(pianificate) + 4) // 5}
