"""Supporto20-1 AION: aiuta le attivita a finire prima e meglio.
Modulo originale sola stdlib. Non crea qualita visiva: ordina, soccorre,
decongestiona. Obiettivo barra: livello animazione 55.1/100 -> 100 FILM-3D.
"""
import hashlib, json

ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}
assert sum(PESI64.values()) == 64
HELPER = {
 "forme":"sculpt topologia pulita + strand veri, mai subdivision su mesh mergiate (OOM)",
 "ambienti":"profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, margini >=24px, camera vicina sui picchi",
 "dettaglio":"dettaglio in scena >=0.040 poi 0.056, niente post cosmetico",
 "shader":"32 materiali PBR in scena, loader Godot+Blender",
 "movimenti":"foot IK + easing/spring, penetrazione suolo 0",
 "suoni_vfx":"VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
 "colori":"LUT 64 strati via ciano Aion, occhio destro anatomico rivale rosso",
 "gpu":"GPUReplace + hero ZeroGPU 231/300 + Flow dentro AION, niente carta",
 "sito":"tasti con feedback immediato, gate click reali, merge raggruppato",
}
VIETATE = ("carta","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile","spesa")
INVARIANTI = "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo"

def fingerprint(t):
    return hashlib.sha256(f"{t['campo']}|{t['titolo'].strip().lower()}".encode()).hexdigest()[:12]

def help_pack(t):
    asse = t.get("asse","dettaglio")
    return {"task":t["titolo"],"campo":t["campo"],"asse":asse,
            "helper":HELPER.get(asse,HELPER["dettaglio"]),
            "invarianti":INVARIANTI,"benchmark":"Mecha Cat sat>=0.337 dettaglio>=0.0562 contrasto>=0.155",
            "regola":"proxy-gate presto, retry solo segmento bocciato max3, poi escalation Mirko"}

def pianifica(task, budget_ram=5200):
    visti, pianificate, duplicati, bloccate = {}, [], 0, 0
    for t in task:
        testo = (t["titolo"]+" "+t.get("note","")).lower()
        if any(v in testo for v in VIETATE):
            bloccate += 1; continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati += 1; continue
        visti[fp] = t
        gap = max(0, 85 - ASSI.get(t.get("asse",""), 60))
        valore = PESI64.get(t.get("asse","dettaglio"),6) * (1+gap/40) / max(1,t["minuti"])
        pianificate.append({**t,"fp":fp,"valore":round(valore,4),"help":help_pack(t)})
    pianificate.sort(key=lambda x:-x["valore"])
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        pesante = t["ram"] >= 1800
        if corrente and (ram+t["ram"]>budget_ram or (pesante and pesanti>=1) or len(corrente)>=4):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram"]; pesanti += int(pesante)
    if corrente: onde.append(corrente)
    return {"pianificate":pianificate,"onde":onde,"duplicati":duplicati,"bloccate":bloccate,
            "gruppi_merge":(len(pianificate)+4)//5,
            "ram_max_onda":max((sum(x["ram"] for x in o) for o in onde),default=0),
            "pesanti_max_onda":max((sum(1 for x in o if x["ram"]>=1800) for o in onde),default=0)}
