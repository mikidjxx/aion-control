"""SuperPro10 - super agente pro che aiuta gli altri agenti AION verso l'obiettivo.
Originale, sola stdlib. Non crea un'altra proof scollegata: aiuta chi lavora.
Obiettivo: livello animazione 55,1/100 -> 100 FILM-3D (120 assurdo automatizzato).
Meccanismi: triage, dedup fingerprint (duplicato=helper), regole dure fail-closed,
help-pack asse debole con helper nominato, proxy-gate presto, onde anti-contesa
max 1 pesante RAM<=5200MB riserva chat, priorita 64 strati, retry solo segmento
bocciato max3 escalation Mirko, merge raggruppati ~5 task=1 approvazione.
"""
import hashlib, json

LIVELLO, OBIETTIVO, ASSURDO = 55.1, 100, 120
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
BENCH = {"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155}  # Mecha Cat
INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
 "scala 1,615 solo occhio destro anatomico rosso sinistro cicatrice; arena vulcano "
 "fossato turchese esattamente 1 megalodonte; niente testo; audio -14 LUFS")
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")
# priorita 64 strati Mirko: dettaglio14 acting12 forme10 shader8 movimenti8 ambienti5 suoni4 colori3
PESO64 = {"dettaglio":14,"acting":12,"forme":10,"shader":8,"movimenti":8,"ambienti":5,"suoni":4,"colori":3}
HELPER = {
 "forme":("SculptStrand","sculpt topologia pulita + strand veri in scena Godot/Blender; MAI subdivision su mesh mergiate=OOM"),
 "acting":("Qualita2","shapekey + interno bocca/denti, camera vicina picchi, margini >=24px, peso/contatto"),
 "ambienti":("RenderProsp","prospettiva 1/Z vera, pubblico/lava/fossato in scena, niente 2.5D piatto"),
 "dettaglio":("DettagliGrafica2+filtri64","dettaglio >=0,040 poi >=0,056 in scena, non solo post cosmetico"),
 "shader":("GraficaSup2","loader 32 materiali in scena, PBR morbido rim fresnel, bake normal/roughness"),
 "movimenti":("GruppoA","foot IK, easing/spring, jerk basso, frozen 0, scala 1,615"),
 "suoni":("pyloudnorm","audio sync -14 LUFS ogni proof, cue sui beat"),
 "colori":("GraficaSup5","LUT AION 64 strati, saturazione >=0,337 clipping <=8%"),
 "vfx":("EffettiSpeciali","VFX in scena su sculpt, flash <=3/s, sincronizzati ai beat"),
 "gpu":("GPUReplace+ZeroGPU/Flow","hero 231/300s + Flow in AION, niente carta, volume locale"),
 "sito":("FixCreaVideo","tasti veri feedback immediato, test click, touch 48px font16"),
 "tool":("ToolInstall","tool solo se applicato in scena, merge ogni 3 tool"),
 "librerie":("LibrerieExp","ricette valide solo applicate Godot/Blender gate monitor PASS"),
 "camera":("RenderProsp","1 movimento camera/shot, soggetti 25-60% quadro"),
}
def fingerprint(t): return hashlib.sha256(f"{t['campo']}|{t['titolo'].strip().lower()}".encode()).hexdigest()[:12]
def vietata(t):
    s=(t["titolo"]+" "+t.get("note","")).lower()
    return next((v for v in VIETATE if v in s), None)
def help_pack(t):
    h,cons = HELPER.get(t["campo"], ("SuperPro10","proxy-gate presto, asse debole nominato"))
    return {"task":t["titolo"],"campo":t["campo"],"helper":h,"consiglio":cons,
            "invarianti":INVARIANTI,"benchmark":BENCH,"livello":LIVELLO,"obiettivo":OBIETTIVO,
            "budget":"max1 pesante RAM<=5200MB","retry":"solo segmento bocciato max3 poi Mirko",
            "regole":"niente carta/YouTube diretto/EverX/MiniMax/Hunyuan/Kaggle pubblicabile"}
def pianifica(task):
    visti, pian, dup, blocc, aiuti = {}, [], [], [], 0
    for t in task:
        v=vietata(t)
        if v: blocc.append({**t,"motivo":v}); continue
        fp=fingerprint(t)
        if fp in visti: dup.append({**t,"diventa_helper_di":visti[fp]}); continue
        visti[fp]=t["titolo"]; pian.append(t); aiuti+=1
    # priorita valore 64 strati / costo, pesanti serializzati in onde
    pian.sort(key=lambda t: -(PESO64.get(t["campo"],4)*t.get("valore",1)/max(t.get("minuti",30),1)))
    onde, onda, ram = [], [], 0
    for t in pian:
        r=t.get("ram",600)
        if onda and (ram+r>5200 or (t.get("pesante") and any(x.get("pesante") for x in onda)) or len(onda)>=4):
            onde.append(onda); onda, ram = [], 0
        onda.append(t); ram+=r
    if onda: onde.append(onda)
    return {"pianificate":pian,"duplicati_helper":dup,"bloccate":blocc,"onde":onde,
            "help_pack":[help_pack(t) for t in pian],
            "gruppi_merge":(len(pian)+4)//5,
            "ram_max_onda":max((sum(x.get("ram",600) for x in o) for o in onde),default=0),
            "max_pesanti_onda":max((sum(1 for x in o if x.get("pesante")) for o in onde),default=0)}
if __name__=="__main__":
    print(json.dumps({"livello":LIVELLO,"obiettivo":OBIETTIVO,"assi":ASSI},ensure_ascii=False))
