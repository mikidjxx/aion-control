"""SuperPro3 - super agente pro che aiuta gli altri agenti AION.
Originale, sola stdlib, zero spend. Non crea render: porta gli altri
all'obiettivo film-3D 100 (ora 55,1) aiutandoli sull'asse debole.
"""
import hashlib, json

LIVELLO, OBIETTIVO, ASSURDO = 55.1, 100, 120
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
# Priorita 64 strati Mirko: peso per asse (somma 64)
PESI64 = {"forme":14,"acting":12,"ambienti":10,"shader":8,"movimenti":8,"suoni_vfx":7,"colori":5}
AIUTI = {
 "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri in scena; MAI subdivision su mesh mergiate (OOM); dettaglio >=0,040 poi 0,056"),
 "ambienti": ("RenderProsp", "profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender, niente plate piatte"),
 "acting": ("Qualita2", "shapekey + interno bocca/denti, margini >=24px, camera vicina ai picchi, frozen 0"),
 "suoni_vfx": ("EffettiSpeciali", "audio sync -14 LUFS ogni proof, VFX in scena su sculpt, flash <=3/s"),
 "movimenti": ("GruppoA", "foot IK, easing/spring, jerk basso, scala rivale/Aion 1,615"),
 "shader": ("GraficaSup2", "32 materiali in scena, dettaglio >=0,040, saturazione >=0,30, contrasto >=0,14"),
 "colori": ("DettagliGrafica2", "filtri 64 strati LUT compilata, clipping <=8%, Aion via ciano, 1 dente oro"),
}
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")
RAM_BUDGET, MAX_PESANTI = 5200, 1

def fingerprint(t): return hashlib.sha256(f"{t['campo']}|{t['titolo'].strip().lower()}".encode()).hexdigest()[:12]

def help_pack(t):
    helper, consiglio = AIUTI[t["asse"]]
    return {"task":t["titolo"],"campo":t["campo"],"asse_debole":t["asse"],
            "score_asse":ASSI[t["asse"]],"helper":helper,"consiglio":consiglio,
            "invarianti":"Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 solo occhio dx rosso; 1 megalodonte; niente testo",
            "soglie":"sat>=0,30 dettaglio>=0,025->0,056 contrasto>=0,14 frozen 0 audio -14 LUFS",
            "budget":{"ram_mb":t["ram"],"pesante":t["pesante"]},
            "rescue":"proxy gate al 5% costo; retry solo segmento bocciato max 3 poi escalation Mirko",
            "output":"prima/dopo+gate.json+report.md+script per merge raggruppato"}

def pianifica(tasks):
    visti, pianificate, duplicati, bloccate = {}, [], 0, 0
    for t in tasks:
        if any(v in t["titolo"].lower() for v in VIETATE): bloccate += 1; continue
        fp = fingerprint(t)
        if fp in visti: duplicati += 1; continue  # duplicato diventa helper, non lavoro rifatto
        visti[fp] = t; pianificate.append(t)
    # valore obiettivo: gap asse x peso64 / costo
    for t in pianificate:
        t["valore"] = (OBIETTIVO-ASSI[t["asse"]]) * PESI64[t["asse"]] / max(t["minuti"],1)
    pianificate.sort(key=lambda t: -t["valore"])
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        if onda and (ram+t["ram"]>RAM_BUDGET or (t["pesante"] and pesanti>=MAX_PESANTI) or len(onda)>=4):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t); ram += t["ram"]; pesanti += t["pesante"]
    if onda: onde.append(onda)
    return pianificate, onde, duplicati, bloccate
