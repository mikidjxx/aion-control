"""Supporto20-6 AION: aiuta le attivita a finire prima e meglio.
Originale, sola stdlib. Non crea qualita visiva: ordina, decongestiona,
soccorre l'asse debole e blocca sprechi/regole prima del lavoro pieno.
"""
import hashlib, json, math

PESI64 = {"forme":12,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,
          "movimenti":6,"suoni":4,"colori":4}  # somma 64, regola Mirko
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni":55,"movimenti":58,
        "shader":62,"colori":74,"dettaglio":58}
AIUTI = {
 "forme":"sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
 "acting":"shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1.615",
 "ambienti":"profondita 1/Z vera, pubblico/lava/fossato in scena, 1 megalodonte",
 "dettaglio":"dettaglio in scena >=0.040 poi 0.056, non post cosmetico",
 "shader":"materiali PBR in scena (loader 32), normal/roughness bake",
 "movimenti":"IK foot-plant + fisica impulsi, penetrazione suolo 0",
 "suoni":"audio sync -14 LUFS su ogni proof, cue sui beat",
 "colori":"LUT 64 strati, Aion grigio-blu via ciano, occhio destro rivale rosso",
}
VIETATE = ("carta","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile","spesa")

def fingerprint(t):
    return hashlib.sha256((t["campo"]+"|"+t["titolo"].strip().lower()).encode()).hexdigest()[:12]

def help_pack(t):
    asse = t.get("asse","forme")
    return {"task":t["titolo"],"campo":t["campo"],"asse_debole":asse,
            "aiuto":AIUTI.get(asse,AIUTI["forme"]),
            "invarianti":"Aion sx 2.6m 1 dente oro; rivale dx 4.2m scala 1.615 solo occhio dx rosso; 1 megalodonte; niente testo",
            "benchmark":"Mecha Cat sat 0.337 dettaglio 0.0562 contrasto 0.155; frozen 0; audio -14 LUFS",
            "rescue":"proxy-gate al 5% costo; retry solo segmento bocciato max 3 poi escalation Mirko"}

def priorita(t):
    asse=t.get("asse","forme"); gap=max(0,85-ASSI.get(asse,55))
    return round(PESI64.get(asse,6)*gap*float(t.get("impatto",1.0))/max(1.0,float(t.get("minuti",30))),4)

def pianifica(task, ram_budget=5200):
    visti=set(); pianificate=[]; duplicati=[]; bloccate=[]
    for t in task:
        testo=(t["titolo"]+" "+t.get("note","")).lower()
        if any(v in testo for v in VIETATE):
            bloccate.append(t["titolo"]); continue
        fp=fingerprint(t)
        if fp in visti:
            duplicati.append(t["titolo"]); continue
        visti.add(fp); pianificate.append(dict(t,fp=fp,priorita=priorita(t),help=help_pack(t)))
    pianificate.sort(key=lambda x:-x["priorita"])
    onde=[]; corrente=[]; ram=0; pesanti=0
    for t in pianificate:
        r=int(t.get("ram",600)); p=bool(t.get("pesante"))
        if corrente and (ram+r>ram_budget or (p and pesanti>=1) or len(corrente)>=4):
            onde.append(corrente); corrente=[]; ram=0; pesanti=0
        corrente.append(t); ram+=r; pesanti+=1 if p else 0
    if corrente: onde.append(corrente)
    # modello dichiarato: onda = max minuti task (parallelo limitato), naive = tutto insieme con thrash
    tempo_onde=sum(max(t["minuti"] for t in o) for o in onde)
    ram_naive=sum(t.get("ram",600) for t in pianificate)
    thrash=3.0 if ram_naive>7800 else 1.0
    tempo_naive=round(sum(t["minuti"] for t in pianificate)/4*thrash,1)
    return {"pianificate":len(pianificate),"duplicati":duplicati,"bloccate":bloccate,
            "onde":[[t["titolo"] for t in o] for o in onde],
            "ram_max_onda":max((sum(t.get("ram",600) for t in o) for o in onde),default=0),
            "ram_naive":ram_naive,"tempo_modello_min":tempo_onde,"tempo_naive_min":tempo_naive,
            "speedup_modello":round(tempo_naive/max(1,tempo_onde),2),
            "help_pack":sum(1 for t in pianificate if t["help"]),
            "merge_gruppi":math.ceil(len(pianificate)/5),
            "piano_hash":hashlib.sha256(json.dumps([[t["fp"] for t in o] for o in onde]).encode()).hexdigest()[:16]}
