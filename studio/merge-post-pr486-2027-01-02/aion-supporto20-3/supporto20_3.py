"""Supporto20-3 AION: finire prima e meglio.

Modulo originale sola stdlib. Non crea un'altra proof scollegata: aiuta le
attivita' esistenti a chiudersi prima (percorso critico, WIP limit, onde
anti-contesa) e meglio (definition-of-done, gate proxy presto, rescue
sull'asse debole, retry solo segmento bocciato).

Obiettivo barra: livello animazione 55,1/100 -> 70 cartoon 3D credibile
-> 100 FILM-3D (benchmark Mecha Cat) -> 120 assurdo automatizzato.
Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
"""
import hashlib, json

LIVELLO_ORA = 55.1
ASSI = {  # score Monitor/Supervisori, obiettivo film-3D 100
    "forme_sculpt": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
PESI64 = {  # regola Mirko 64 strati, somma 64
    "forme_sculpt": 14, "acting": 12, "ambienti": 10, "dettaglio": 10,
    "shader": 6, "movimenti": 6, "suoni_vfx": 4, "colori": 2,
}
AIUTI = {
    "forme_sculpt": "sculpt topologia pulita + strand veri in scena; mai subdivision su mesh mergiate (OOM)",
    "ambienti": "profondita' 1/Z vera, pubblico/lava/fossato in scena, shader ambienti GLSL/WGSL",
    "acting": "shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615",
    "dettaglio": "dettaglio in scena >=0,040 poi 0,056, filtri64 compilati LUT, niente post cosmetico",
    "shader": "32 materiali PBR in scena, texture tileable, emissive lava/occhio",
    "movimenti": "fisica Pymunk + IK foot-plant, jerk basso, frozen 0",
    "suoni_vfx": "particelle sincronizzate ai beat, audio -14 LUFS ogni proof",
    "colori": "LUT via ciano Aion grigio-blu, oro e occhio destro rivale protetti",
    "fusione": "fondi fisica/IK/PBR/shader/particelle/fog/SSR/post in UNA animazione, aggiorna barra",
    "sito": "tasti con feedback immediato, test click, merge raggruppato con ok Mirko",
    "gpu": "GPUReplace + hero ZeroGPU 231/300 + Flow dentro AION, niente carta",
}
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
INVARIANTI = ("Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 "
              "solo occhio destro anatomico rosso; 1 megalodonte; niente testo in scena")
RAM_BUDGET_MB = 5200
WIP_MAX = 4          # attivita' in volo per onda: finire, non iniziare tutto
PESANTI_MAX = 1      # render/sculpt pesanti mai in parallelo su VM 4 vCPU

def fingerprint(task):
    base = f"{task['campo']}|{task['titolo'].strip().lower()}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]

def vietata(task):
    testo = (task["campo"] + " " + task["titolo"]).lower()
    return any(v in testo for v in VIETATE)

def valore(task):
    """Valore obiettivo/minuto: collo di bottiglia prima, fusione in testa."""
    asse = task.get("asse", "dettaglio")
    gap = max(0, 85 - ASSI.get(asse, 55))
    peso = PESI64.get(asse, 6)
    bonus = 3.0 if task["campo"] == "fusione" else 1.0
    return round(bonus * peso * (gap + 10) / max(1, task["minuti"]), 4)

def help_pack(task):
    asse = task.get("asse", "dettaglio")
    return {
        "task": task["titolo"], "campo": task["campo"], "asse_debole": asse,
        "aiuto": AIUTI.get(task["campo"], AIUTI.get(asse, AIUTI["dettaglio"])),
        "invarianti": INVARIANTI,
        "soglie_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "definition_of_done": ["prima/dopo", "gate.json", "report.md", "script/modulo",
                               "gap onesto dichiarato", "merge raggruppato con ok Mirko"],
        "rescue": "gate proxy al 5% del costo; FAIL -> retry solo segmento bocciato, max 3, poi escalation Mirko",
        "budget": {"ram_mb": task["ram_mb"], "pesante": task["pesante"]},
    }

def pianifica(tasks):
    """Triage + onde pull: si tira lavoro solo quando un posto si libera."""
    visti, duplicati, bloccate, valide = {}, 0, 0, []
    for t in tasks:
        if vietata(t):
            bloccate += 1; continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati += 1; continue  # duplicato = cache/helper, mai rifatto
        visti[fp] = t; valide.append(t)
    valide.sort(key=lambda t: -valore(t))
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in valide:
        if (len(corrente) >= WIP_MAX or ram + t["ram_mb"] > RAM_BUDGET_MB
                or (t["pesante"] and pesanti >= PESANTI_MAX)):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram_mb"]; pesanti += int(t["pesante"])
    if corrente:
        onde.append(corrente)
    return {
        "pianificate": len(valide), "duplicati_cache": duplicati,
        "bloccate_regole": bloccate, "onde": len(onde),
        "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
        "pesanti_max_onda": max((sum(int(t["pesante"]) for t in o) for o in onde), default=0),
        "help_pack": [help_pack(t) for t in valide],
        "ordine": [t["titolo"] for o in onde for t in o],
        "tempo_modello_min": round(sum(max(t["minuti"] for t in o) for o in onde), 1),
        "ram_naive_mb": sum(t["ram_mb"] for t in tasks),
        "tempo_naive_min": round(sum(t["minuti"] for t in tasks) * 2.6, 1),  # thrash contesa
        "pacchetti_merge": -(-len(valide) // 5),
        "livello_ora": LIVELLO_ORA,
    }

if __name__ == "__main__":
    print(json.dumps({"assi": ASSI, "pesi64_somma": sum(PESI64.values())}, indent=2))
