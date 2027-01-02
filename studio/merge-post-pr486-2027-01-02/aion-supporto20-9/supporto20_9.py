"""Supporto20-9 AION: finire prima e meglio.

Angolo specifico: percorso critico verso la proof unica fusa.
I moduli separati (fisica, IK, PBR, texture, shader, particelle, fog,
SSR, post) non alzano la barra finche' non sono fusi in una animazione
esempio con gate. Questo supporto ordina il lavoro su quel percorso:
fusione prima, aiuto sull'asse debole, dedup, onde anti-contesa,
proxy-gate presto, retry solo segmento bocciato, merge raggruppati.
Solo stdlib, nessun codice copiato, zero spend.
"""
import hashlib, json, re

LIVELLO = 55.1          # barra crescita: obiettivo FILM-3D 100, assurdo 120
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,
        "movimenti":58,"shader":62,"colori":74}
# Pesi somma 64 (regola Mirko: 64 strati di precisione)
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,
          "shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}
RAM_BUDGET_MB = 5200    # VM 4 vCPU / 7,8 GiB, riserva chat
MAX_PESANTI_ONDA = 1

VIETATE = ["carta","spesa","youtube diretto","everx","minimax",
           "hunyuan","kaggle pubblicabile","pagamento"]

HELPER = {
 "fusione":   ("FusioneProofUnica","fondi fisica+IK+PBR+texture+shader+particelle+fog+SSR+post in UNA animazione, aggiorna barra solo a gate reale"),
 "forme":     ("Sculpt/Strand","sculpt topologia pulita + strand veri in scena; mai subdivision su mesh mergiate = OOM"),
 "ambienti":  ("ShaderAmbienti","profondita' 1/Z vera, pubblico/lava/fossato in scena Godot/Blender"),
 "acting":    ("Qualita2/IK","shapekey + interno bocca/denti, margini >=24px, foot-plant IK slide 0"),
 "dettaglio": ("TexturePBR/Post","dettaglio in scena >=0,040 poi 0,056; post solo finishing, niente cosmetica"),
 "shader":    ("MaterialiPBR","32 materiali in scena, loader Godot+Blender, env arena vera"),
 "movimenti": ("FisicaMovimenti","impulsi fisici ai beat, penetrazione suolo 0, catene secondary motion"),
 "suoni_vfx": ("Particelle/Effetti","VFX in scena su sculpt, audio sync -14 LUFS ogni proof"),
 "colori":    ("DettagliGrafica","LUT via ciano Aion grigio-blu, occhio destro anatomico rivale rosso protetto"),
 "gpu":       ("GPUReplace","hero ZeroGPU 231/300s + Flow dentro AION, niente carta"),
 "sito":      ("FixCreaVideo","tasti con feedback immediato, test click, merge raggruppato"),
}
INVARIANTI = ("Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 "
              "solo occhio destro anatomico rosso; 1 megalodonte; niente testo; "
              "benchmark Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155")

def fingerprint(t):
    base = re.sub(r"[^a-z0-9]+"," ",(t["campo"]+" "+t["titolo"]).lower()).strip()
    return hashlib.sha256(base.encode()).hexdigest()[:12]

def vietata(t):
    s = (t["campo"]+" "+t["titolo"]).lower()
    return any(v in s for v in VIETATE)

def priorita(t):
    """Valore obiettivo/minuto: fusione e colli di bottiglia prima."""
    if t["campo"] == "fusione":
        return 1000.0 / max(t["minuti"],1)          # percorso critico
    asse = t.get("asse","dettaglio")
    gap = max(85 - ASSI.get(asse,55), 1)            # distanza da vicino-benchmark
    peso = PESI64.get(asse,4)
    return (gap * peso) / max(t["minuti"],1)

def help_pack(t):
    campo = t["campo"] if t["campo"] in HELPER else t.get("asse","dettaglio")
    nome, consiglio = HELPER.get(campo, HELPER["dettaglio"])
    return {"task":t["titolo"],"helper":nome,"consiglio":consiglio,
            "invarianti":INVARIANTI,"budget_ram_mb":RAM_BUDGET_MB,
            "regole":"niente carta/spesa; YouTube diretto pausa; EverX evitato; "
                     "MiniMax/Hunyuan UE vietati; Kaggle mai pubblicabile",
            "consegna":"prima/dopo+gate+report+script; FAIL torna con asse debole; "
                       "retry solo segmento bocciato max 3 poi escalation Mirko"}

def pianifica(task):
    visti, pianificate, duplicati, bloccate = {}, [], [], []
    for t in task:
        if vietata(t):
            bloccate.append(t["titolo"]); continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append(t["titolo"]); continue   # duplicato = cache/helper
        visti[fp] = t; pianificate.append(t)
    pianificate.sort(key=priorita, reverse=True)
    # Onde anti-contesa: max 1 pesante, RAM onda entro budget
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        p = 1 if t.get("pesante") else 0
        if onda and (ram + t["ram_mb"] > RAM_BUDGET_MB or pesanti + p > MAX_PESANTI_ONDA):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t["titolo"]); ram += t["ram_mb"]; pesanti += p
    if onda: onde.append(onda)
    gruppi_merge = [ [t["titolo"] for t in pianificate[i:i+5]]
                     for i in range(0,len(pianificate),5) ]
    piano = {"livello":LIVELLO,"obiettivo":100,"pianificate":[t["titolo"] for t in pianificate],
             "duplicati_cache":duplicati,"bloccate_regole":bloccate,
             "onde":onde,"gruppi_merge":gruppi_merge,
             "help_pack":[help_pack(t) for t in pianificate]}
    piano["hash"] = hashlib.sha256(json.dumps(piano,sort_keys=True).encode()).hexdigest()[:16]
    return piano
