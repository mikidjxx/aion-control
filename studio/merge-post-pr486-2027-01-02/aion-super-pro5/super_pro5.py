"""SuperPro5 - super agente pro che aiuta gli altri agenti AION verso l'obiettivo.
Obiettivo: livello animazione 100 FILM-3D (120 assurdo automatizzato), ora 55.1.
Stdlib pura, zero spend, niente carta/YouTube diretto/EverX/MiniMax-Hunyuan UE/Kaggle pubblicabile.
"""
import hashlib, json, re

LIVELLO, OBIETTIVO, ASSURDO = 55.1, 100, 120
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
# helper pro per asse debole: (helper, consiglio concreto, guadagno atteso punti asse)
HELPER = {
 "forme":("Sculpt/Strand in scena","sculpt topologia pulita + strand veri Godot/Blender, mai subdivision mesh mergiate (OOM), dettaglio>=0.040 poi 0.056",15),
 "ambienti":("RenderProsp 1/Z","profondita 1/Z vera, pubblico/lava/fossato in scena, 1 megalodonte, arena O42m",15),
 "acting":("Qualita2 acting","shapekey + interno bocca/denti, margini>=24px, camera vicina picchi, scala 1.615",15),
 "suoni_vfx":("VFX+audio sync","VFX in scena su sculpt, audio -14 LUFS ogni proof, flash<=3/s",15),
 "movimenti":("GruppoA movimenti","foot IK, easing/spring, frozen 0, jerk basso",12),
 "shader":("Loader32 materiali","32 materiali in scena, cel Level2+, Aion via ciano 1 dente oro",12),
 "colori":("Filtri64/LUT","64 micro-strati compilati LUT, clipping<=8%",8),
 "gpu":("GPUReplace+hero","TileReuse/LightVault/SAFR + ZeroGPU 231/300 + Flow in AION, niente carta",10),
 "sito":("FixCreaVideo","tasti veri feedback immediato, test click, touch>=44px",10),
 "tool":("Tool applicati","tool solo se applicati in scena, merge ogni 3 tool",8),
}
VIETATE = ["carta","pagamento","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile","spesa"]
PESI64 = {"forme":12,"acting":12,"ambienti":10,"shader":8,"movimenti":8,"suoni_vfx":6,"colori":4,"gpu":4}  # somma 64

def _fp(t): return hashlib.sha256(re.sub(r"\s+"," ",t.lower().strip()).encode()).hexdigest()[:16]

def aiuta(task):
    """Help-pack pro: asse debole, helper, consiglio, soglia, budget."""
    campo = task.get("campo","forme"); asse = campo if campo in ASSI else ("forme" if campo in ("grafica","dettagli") else campo)
    helper, consiglio, guad = HELPER.get(asse, HELPER["forme"])
    return {"id":task["id"],"campo":campo,"asse":asse,"score_asse":ASSI.get(asse),
            "helper":helper,"consiglio":consiglio,"guadagno_atteso":guad,
            "soglia":"forme/acting>=85 per monitor PASS; dettaglio>=0.040 poi 0.056; frozen 0; scala 1.615",
            "invarianti":"Aion sinistra 2.6m 1 dente oro cravatta oro via ciano; rivale destra 4.2m solo occhio destro rosso; 1 megalodonte; niente testo",
            "budget":{"ram_mb":5200,"pesanti_max":1,"retry_max":3}}

def pianifica(tasks):
    """Dedup, regole dure, priorita collo di bottiglia (asse piu debole prima), onde anti-contesa, merge pack."""
    visti, pian, dup, bloccate = {}, [], 0, 0
    for t in tasks:
        if any(v in t["titolo"].lower() for v in VIETATE): bloccate += 1; continue
        fp = _fp(t["titolo"])
        if fp in visti: dup += 1; continue
        visti[fp] = t["id"]; pian.append({**t, "help": aiuta(t)})
    # priorita: asse debole + peso64 / costo
    def prio(t):
        asse = t["help"]["asse"]; debole = 100 - ASSI.get(asse, 60)
        return -(debole * PESI64.get(asse,4) / max(t.get("minuti",30),1))
    pian.sort(key=prio)
    onde, onda, ram = [], [], 0
    for t in pian:
        pesante = t.get("pesante", False); r = t.get("ram_mb", 800)
        if onda and (ram + r > 5200 or len(onda) >= 4 or (pesante and any(x.get("pesante") for x in onda))):
            onde.append(onda); onda, ram = [], 0
        onda.append(t); ram += r
    if onda: onde.append(onda)
    # modello tempo: naive tutto insieme thrash; ottimizzato onde work-conserving (max task onda)
    naive = sum(t.get("minuti",30) for t in pian) * 2.2  # thrash dichiarato
    ott = sum(max(t.get("minuti",30) for t in o) for o in onde)
    # proiezione livello se helper applicati sugli assi deboli (modello, da confermare gate reale)
    assi2 = {k: min(100, v + HELPER[k][2]) for k,v in ASSI.items()}
    livello2 = round(sum(assi2.values())/len(assi2),1)
    return {"pianificate":len(pian),"duplicati":dup,"bloccate":bloccate,"onde":len(onde),
            "help_pack":len(pian),"ram_max_onda_mb":max((sum(t.get("ram_mb",800) for t in o) for o in onde), default=0),
            "tempo_naive_min":round(naive,1),"tempo_ott_min":round(ott,1),
            "speedup_modello":round(naive/max(ott,1),2),
            "livello_ora":LIVELLO,"livello_proiettato":livello2,"obiettivo":OBIETTIVO,
            "assi_ora":ASSI,"assi_proiettati":assi2,
            "merge_pack":(len(pian)+4)//5,
            "critici":[t["id"] for t in pian[:5]],
            "hash":hashlib.sha256(json.dumps([t["id"] for t in pian]).encode()).hexdigest()[:16]}
