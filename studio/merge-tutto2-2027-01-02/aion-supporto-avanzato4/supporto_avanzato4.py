#!/usr/bin/env python3
"""AION Supporto Avanzato 4 — supporto a TUTTE le task, stdlib pura.

Non fa un altro render scollegato: aiuta ogni agente prima, durante e dopo.
- Triage universale: campo, asse debole, helper, priorita' 64 strati
- Help pack compatto: invarianti + soglie benchmark + budget + output unico
- Rescue: checkpoint, proxy-first, scope ridotto, retry solo segmento bocciato
- Admission control: max 1 pesante, budget CPU/RAM, riserva chat
- Dedup hash, regole dure fail-closed, merge raggruppati
- Barra crescita: livello animazione + agenti al lavoro in ogni piano
"""
import hashlib, json, re
from dataclasses import dataclass, field, asdict

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; "
              "rivale destra 4,2m scala 1,615 solo occhio destro anatomico rosso; "
              "arena vulcano 1 megalodonte; niente testo; flash <=3/s")
SOGLIE = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155,
          "lufs": -14.0, "frozen": 0, "margine_px": 24}
REGOLE_DURE = ["carta", "youtube diretto", "everx", "minimax", "hunyuan",
               "kaggle pubblicabile", "spesa"]
HELPER = {
    "forme": "Sculpt/DisneyReplica3 ZBrush-like: forme rotonde, niente primitive",
    "dettaglio": "DettagliGrafica2: micro-dettaglio in scena, non solo post",
    "acting": "Qualita2: shapekey faccia/mani, peso/contatto, camera vicina",
    "shader": "GraficaSup2 + loader 32 materiali in scena Godot/Blender",
    "ambienti": "RenderProsp3: profondita' 1/Z, pubblico/lava/cielo veri",
    "movimenti": "GruppoA: foot IK, easing/spring, jerk basso, frozen 0",
    "suoni": "pyloudnorm -14 LUFS, cue sync ai beat, limiter -1 dB",
    "colori": "Filtri64 LUT compilata, clipping <=8%, via ciano Aion",
    "vfx": "EffettiSpeciali: anelli/beam/braci sincronizzati, flash <=3/s",
    "camera": "RenderProsp1/4: 1 movimento/shot, margini >=24px, scala 1,615",
    "gpu": "GPUReplace1-5 + governor: cache/dirty-tile/LUT64, hero ZeroGPU/Flow",
    "sito": "Fix sito staging: handler prima guard, feedback click, touch 44px",
    "tool": "Tool batch: licenza commerciale verificata, wrapper+gate, vendor fuori repo",
    "librerie": "LibrerieExp applicate in scena, non solo ricette parametriche",
    "anime": "AnimeTech: cel/ink in shader, x-sheet on-twos, impact ai picchi",
    "disney": "DisneyReplica: meccanismi originali, niente codice/asset proprietari",
    "gestione": "AION Core indipendente: coda, gate, merge raggruppati approvazione Mirko",
}
PESI64 = {"forme": 12, "acting": 12, "dettaglio": 10, "shader": 8, "movimenti": 8,
          "ambienti": 6, "camera": 4, "vfx": 2, "suoni": 1, "colori": 1}  # somma 64

@dataclass
class Task:
    nome: str; campo: str; asse_debole: str; minuti: float; ram_mb: int
    pesante: bool = False; dipendenze: list = field(default_factory=list)
    def hash(self):
        return hashlib.sha256(f"{self.campo}|{self.asse_debole}|{self.nome.lower()}".encode()).hexdigest()[:12]

def help_pack(t: Task) -> dict:
    return {"task": t.nome, "campo": t.campo, "asse_debole": t.asse_debole,
            "helper": HELPER.get(t.asse_debole, HELPER.get(t.campo, "Monitor Qualita': gate pixel+semantico")),
            "invarianti": INVARIANTI, "soglie_benchmark": SOGLIE,
            "budget": {"minuti": t.minuti, "ram_mb": t.ram_mb, "pesante": t.pesante},
            "rescue": ["checkpoint prima render pieno", "proxy gate al 12% costo",
                       "scope ridotto se FAIL", "retry solo segmento bocciato max 3",
                       "escalation Mirko dopo 3 tentativi"],
            "output": "prima-dopo.png + gate.json + report.md + script (binari fuori repo)",
            "regole": "niente carta/spesa, niente YouTube diretto, EverX evitato, merge con approvazione Mirko"}

def supporta(tasks, livello_animazione=55.1, agenti_lavoro=37,
             budget_ram=5200, budget_core=3.2):
    visti, piano, duplicati, bloccate = {}, [], [], []
    for t in tasks:
        testo = f"{t.nome} {t.campo}".lower()
        if any(r in testo for r in REGOLE_DURE):
            bloccate.append(t.nome); continue
        h = t.hash()
        if h in visti:
            duplicati.append(t.nome); continue
        visti[h] = t
        score = PESI64.get(t.asse_debole, 4)
        piano.append({**asdict(t), "hash": h, "score64": score,
                      "valore_minuto": round(score / max(t.minuti, 1), 4),
                      "help_pack": help_pack(t)})
    piano.sort(key=lambda x: -x["valore_minuto"])
    # onde anti-contesa: max 1 pesante, RAM entro budget
    onde, onda, ram, pesanti = [], [], 0, 0
    for p in piano:
        if onda and (ram + p["ram_mb"] > budget_ram or (p["pesante"] and pesanti >= 1)):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(p["nome"]); ram += p["ram_mb"]; pesanti += int(p["pesante"])
    if onda: onde.append(onda)
    return {"livello_animazione": livello_animazione, "obiettivo_film3d": 100,
            "obiettivo_assurdo": 120, "agenti_al_lavoro": agenti_lavoro,
            "pianificate": len(piano), "duplicati_rimossi": duplicati,
            "bloccate_regole": bloccate, "onde": onde,
            "max_pesanti_onda": 1, "budget_ram_mb": budget_ram,
            "merge_gruppi": [ [p["nome"] for p in piano[i:i+5]] for i in range(0, len(piano), 5)],
            "piano": piano}

if __name__ == "__main__":
    print(json.dumps(supporta([Task("demo sculpt","grafica","forme",60,1800,True)]), indent=1, ensure_ascii=False))
