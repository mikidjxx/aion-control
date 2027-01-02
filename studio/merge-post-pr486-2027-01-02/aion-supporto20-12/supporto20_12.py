"""Supporto20-12 AION: aiuta le attivita a finire prima e meglio.
Solo stdlib, nessun sotto-agente, zero spend.
Meccanismi: dedup fingerprint, regole dure fail-closed, help-pack asse debole,
priorita 64 strati, onde anti-contesa (max 1 pesante, RAM<=5200MB),
retry solo segmento bocciato, merge raggruppati ~5 task, piano deterministico.
"""
import hashlib, json, math

ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}  # somma 64
assert sum(PESI64.values()) == 64
RAM_BUDGET = 5200
VIETATE = ("carta","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile","spesa")
HELPER = {
 "forme":"sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
 "ambienti":"profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1.615",
 "dettaglio":"dettaglio in scena >=0.040 poi 0.056, non post cosmetico",
 "shader":"32 materiali PBR in scena, loader Godot+Blender",
 "movimenti":"foot IK + easing/spring, penetrazione suolo 0",
 "suoni_vfx":"VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
 "colori":"LUT 64 strati compilata, via ciano Aion, occhio destro rivale rosso",
 "gpu":"GPUReplace + hero ZeroGPU 231/300 + Flow in AION, niente carta",
 "sito":"tasti con feedback immediato, test click, gate prima del merge",
}
INVARIANTI = "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo; benchmark Mecha Cat sat0.337 det0.0562 con0.155; livello 55.1/100 film-3D 100"

def fingerprint(t):
    return hashlib.sha256((t["campo"]+"|"+t["titolo"].strip().lower()).encode()).hexdigest()[:16]

def help_pack(t):
    asse = t.get("asse","dettaglio")
    return {"task":t["titolo"],"campo":t["campo"],"asse_debole":asse,
            "aiuto":HELPER.get(asse,HELPER["dettaglio"]),"invarianti":INVARIANTI,
            "budget_min":t["minuti"],"ram_mb":t["ram"],"gate":"proxy presto, FAIL torna con asse debole, retry solo segmento bocciato max3 poi escalation Mirko"}

def priorita(t):
    asse=t.get("asse","dettaglio"); score=ASSI.get(asse,55)
    gap=max(0,85-score); peso=PESI64.get(asse,6)
    return round((peso*(1+gap/40)*t.get("impatto",1.0))/max(1,t["minuti"]),6)

def pianifica(tasks):
    visti={}; pianificate=[]; duplicati=0; bloccate=[]
    for t in tasks:
        testo=(t["titolo"]+" "+t["campo"]).lower()
        if any(v in testo for v in VIETATE):
            bloccate.append(t["titolo"]); continue
        fp=fingerprint(t)
        if fp in visti:
            duplicati+=1; continue
        visti[fp]=t; pianificate.append({**t,"fp":fp,"priorita":priorita(t),"help":help_pack(t)})
    pianificate.sort(key=lambda x:-x["priorita"])
    onde=[]; corrente=[]; ram=0; pesanti=0
    for t in pianificate:
        pesante = t["ram"]>=1800
        if corrente and (ram+t["ram"]>RAM_BUDGET or (pesante and pesanti>=1) or len(corrente)>=4):
            onde.append(corrente); corrente=[]; ram=0; pesanti=0
        corrente.append(t); ram+=t["ram"]; pesanti+= 1 if pesante else 0
    if corrente: onde.append(corrente)
    merge=[ [t["titolo"] for t in pianificate[i:i+5]] for i in range(0,len(pianificate),5)]
    piano={"onde":[[t["titolo"] for t in o] for o in onde],
           "ram_onde":[sum(t["ram"] for t in o) for o in onde],
           "pianificate":len(pianificate),"duplicati":duplicati,"bloccate":bloccate,
           "help_pack":sum(1 for t in pianificate if t["help"]),"merge_gruppi":len(merge)}
    piano["hash"]=hashlib.sha256(json.dumps(piano,sort_keys=True).encode()).hexdigest()[:16]
    return piano, pianificate

def makespan_modello(tasks, onde_ram, onde_task):
    # Modello dichiarato VM 4vCPU/7.8GiB: naive tutto insieme processor-sharing + thrash se RAM>7800
    naive_min=sum(t["minuti"] for t in tasks)
    ram_naive=sum(t["ram"] for t in tasks)
    thrash=0.35 if ram_naive>7800 else 1.0
    naive_wall=naive_min/4/thrash
    # ottimizzato: onde, dentro onda parallelismo limitato 3 core utili, helper -20% sui deboli
    opt=0.0
    for onda in onde_task:
        lavoro=sum(t["minuti"]*0.8 for t in onda)
        opt+=max(max(t["minuti"]*0.8 for t in onda), lavoro/3)
    return round(naive_wall,1), round(opt,1), ram_naive
