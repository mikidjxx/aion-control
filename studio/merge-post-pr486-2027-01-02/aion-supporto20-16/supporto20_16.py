"""Supporto20-16: aiuta le attivita AION a finire prima e meglio.
Stdlib pura. Meccanismi: dedup fingerprint, regole dure fail-closed,
help-pack per asse debole, onde anti-contesa (max 1 pesante, RAM<=5200MB),
priorita 64 strati, retry solo segmento bocciato max3, merge raggruppati.
Obiettivo: livello animazione 55.1/100 -> 100 FILM-3D (120 assurdo).
"""
import hashlib, json

ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}
assert sum(PESI64.values())==64
AIUTI = {
 "forme":"sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
 "ambienti":"profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, margini >=24px, camera vicina picchi",
 "suoni_vfx":"audio sync -14 LUFS ogni proof, VFX in scena su sculpt",
 "movimenti":"foot IK + easing/spring, penetrazione suolo 0",
 "shader":"32 materiali PBR in scena, dettaglio >=0.040 poi 0.056",
 "colori":"LUT 64 strati compilata, via ciano Aion, occhio destro rivale rosso",
 "dettaglio":"dettaglio in scena non post cosmetico, >=0.040 poi benchmark 0.0562",
}
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")
RAM_BUDGET=5200

def fingerprint(t): return hashlib.sha256((t["campo"]+"|"+t["titolo"].strip().lower()).encode()).hexdigest()[:12]

def pianifica(task):
    visti=set(); pianificate=[]; dup=0; bloccate=0
    for t in task:
        testo=(t["titolo"]+" "+t.get("note","")).lower()
        if any(v in testo for v in VIETATE): bloccate+=1; continue
        fp=fingerprint(t)
        if fp in visti: dup+=1; continue
        visti.add(fp)
        asse=t.get("asse","forme"); gap=max(0,85-ASSI.get(asse,55))
        prio=PESI64.get(asse,6)*gap/max(1,t.get("minuti",30))
        pianificate.append({**t,"fp":fp,"priorita":round(prio,3),
            "help_pack":{"asse":asse,"aiuto":AIUTI.get(asse,""),"invarianti":"Aion sx 2.6m 1 dente oro; rivale dx 4.2m scala 1.615 solo occhio destro rosso; 1 megalodonte; niente testo",
            "benchmark":"Mecha Cat sat>=0.337 dettaglio>=0.0562 contrasto>=0.155 frozen0 audio-14LUFS"}})
    pianificate.sort(key=lambda x:-x["priorita"])
    onde=[]; corrente=[]; ram=0; pesanti=0
    for t in pianificate:
        pesante=t.get("pesante",False)
        if corrente and (ram+t.get("ram",400)>RAM_BUDGET or (pesante and pesanti>=1) or len(corrente)>=4):
            onde.append(corrente); corrente=[]; ram=0; pesanti=0
        corrente.append(t); ram+=t.get("ram",400); pesanti+=1 if pesante else 0
    if corrente: onde.append(corrente)
    return {"pianificate":pianificate,"onde":[[t["titolo"] for t in o] for o in onde],
            "duplicati":dup,"bloccate":bloccate,
            "ram_max_onda":max((sum(t.get("ram",400) for t in o) for o in onde),default=0),
            "pesanti_max_onda":max((sum(1 for t in o if t.get("pesante")) for o in onde),default=0),
            "gruppi_merge":(len(pianificate)+4)//5}
