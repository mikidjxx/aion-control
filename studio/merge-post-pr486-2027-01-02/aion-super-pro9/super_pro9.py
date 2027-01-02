"""SuperPro9 - super agente pro che aiuta gli altri agenti AION verso l'obiettivo.
Originale, sola stdlib. Obiettivo: film-3D (100), assurdo automatizzato (120), ora 55.1.
Aiuta: triage, dedup, regole dure, help-pack asse debole, onde anti-contesa,
proxy-gate presto, rescue segmento bocciato, merge raggruppati.
"""
import hashlib, json

LIVELLO, OBIETTIVO, ASSURDO = 55.1, 100, 120
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
# priorita' 64 strati Mirko
PESI = {"dettaglio":14,"acting":12,"forme":10,"shader":8,"movimenti":8,"ambienti":5,"suoni":4,"colori":3}
AIUTI = {
 "forme":"sculpt topologia pulita + strand veri; MAI subdivision mesh mergiate (OOM)",
 "ambienti":"profondita' 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, margini >=24px, camera vicina picchi",
 "suoni_vfx":"audio -14 LUFS ogni proof, VFX in scena su sculpt non post",
 "movimenti":"foot IK, easing/spring, jerk basso, frozen 0",
 "shader":"materiali in scena, dettaglio >=0.040 poi 0.056, niente post cosmetico",
 "colori":"LUT 64 strati, saturazione >=0.30, Aion via ciano",
 "dettaglio":"micro-dettaglio in scena + filtri64, clipping <=8%",
 "sito":"tasti veri feedback immediato, test click, touch 44px",
 "gpu":"GPUReplace + hero ZeroGPU 231/300 + Flow in AION, niente carta",
}
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")
RAM_BUDGET_MB, MAX_PESANTI = 5200, 1

def fingerprint(t): return hashlib.sha256((t["campo"]+"|"+t["titolo"].strip().lower()).encode()).hexdigest()[:16]

def help_pack(t):
    asse = t.get("asse_debole", t["campo"])
    return {"task":t["titolo"],"campo":t["campo"],"asse_debole":asse,
            "aiuto":AIUTI.get(asse, AIUTI.get(t["campo"],"gate proxy presto, asse debole nominato")),
            "invarianti":"Aion sx 2.6m 1 dente oro; rivale dx 4.2m scala 1.615 solo occhio dx rosso; 1 megalodonte; niente testo",
            "soglie":"sat>=0.30 dettaglio>=0.025->0.056 contrasto>=0.14 frozen=0 audio -14 LUFS",
            "regole":"niente carta/spesa, YouTube diretto pausa, EverX evitato, merge con ok Mirko"}

def pianifica(tasks):
    visti, pianificate, dup, bloccate = {}, [], 0, 0
    for t in tasks:
        if any(v in (t["titolo"]+" "+t["campo"]).lower() for v in VIETATE):
            bloccate += 1; continue
        fp = fingerprint(t)
        if fp in visti: dup += 1; continue
        visti[fp] = t; pianificate.append(t)
    pianificate.sort(key=lambda t: -(PESI.get(t.get("asse_debole",t["campo"]),3)/max(t["minuti"],1)))
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        if onda and (ram+t["ram_mb"]>RAM_BUDGET_MB or (t["pesante"] and pesanti>=MAX_PESANTI) or len(onda)>=4):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t); ram += t["ram_mb"]; pesanti += bool(t["pesante"])
    if onda: onde.append(onda)
    return {"pianificate":len(pianificate),"duplicati":dup,"bloccate":bloccate,
            "onde":len(onde),"max_pesanti_onda":max((sum(bool(x["pesante"]) for x in o) for o in onde),default=0),
            "ram_max_onda":max((sum(x["ram_mb"] for x in o) for o in onde),default=0),
            "help_pack":[help_pack(t) for t in pianificate],
            "gruppi_merge":(len(pianificate)+4)//5,
            "livello":LIVELLO,"obiettivo":OBIETTIVO,
            "assi_deboli":sorted(ASSI, key=ASSI.get)[:3]}
