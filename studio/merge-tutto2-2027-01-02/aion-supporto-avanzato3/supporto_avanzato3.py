"""SupportoAvanzato3 — supporto avanzato a TUTTE le task AION.

Originale, solo stdlib, zero spend, niente carta.
Non fa un altro render: aiuta ogni agente PRIMA, DURANTE e DOPO la task.

- PRIMA: help-pack mirato per asse debole, dedup hash, blocco regole dure,
  gate proxy economico (boccia il debole al 5% del costo, non a render finito).
- DURANTE: admission control (max 1 pesante, budget CPU/RAM VM 4 vCPU/7,8 GiB,
  riserva chat), checkpoint: se una task cade si riparte dal checkpoint,
  non da zero.
- DOPO: rescue mirato solo sul segmento bocciato (helper + scope ridotto),
  max 3 tentativi poi escalation a Mirko, merge raggruppati ~5 task = 1 ok.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field, asdict

BUDGET_RAM_MB = 5200          # riserva ~2,6 GB per chat/sistema
BUDGET_CORE = 3.2             # riserva 0,8 core chat reattiva
PROXY_COST = 0.05             # gate proxy = 5% del costo pieno
CHECKPOINT_SAVE = 0.70        # resume dal checkpoint risparmia il 70% del retry
MAX_TENTATIVI = 3

# Aiuto concreto per asse debole: chi aiuta + cosa applicare prima del pieno.
HELPER = {
    "forme":     ("Sculpt/DisneyReplica3-ZBrush", "sculpt teste/mani, niente subdiv su mesh mergiate (OOM)"),
    "acting":    ("Qualita2-acting", "beat tenuti leggibili, margini >=24px, camera vicina ai picchi"),
    "dettaglio": ("DettagliGrafica2", "micro-dettaglio in scena, target gradiente >=0.040 poi 0.056"),
    "shader":    ("GraficaSup2/loader32", "32 materiali in scena Godot/Blender, non solo post"),
    "ambienti":  ("RenderProsp3-videogame", "profondita 1/Z, pubblico/lava/cielo, niente 2.5D piatto"),
    "movimenti": ("ToolGruppoA-MediaPipe", "foot IK, easing/spring, jerk basso, frozen 0"),
    "colori":    ("GraficaSup5-LUT64", "LUT 64 strati compilata, Aion via ciano, clipping <=8%"),
    "suoni":     ("pyloudnorm", "sync cue, -14 LUFS, true peak <=-1 dBTP"),
    "vfx":       ("EffettiSpeciali1", "anelli/braci/godrays solo ai picchi, flash <=3/s"),
    "camera":    ("RenderProsp1", "1 movimento/shot, scala rivale/Aion 1.615, margini >=24px"),
    "rendering": ("GPUReplace1-5/MotoreMigliore", "plate cache+dirty tile+LUT64, hero ZeroGPU/Flow a quota"),
    "sito":      ("FixCreaVideo/RevisioneSito", "handler prima del guard, feedback click, touch >=44px"),
    "tool":      ("ToolCheck/Search/Install", "licenza commerciale Italia, merge ogni 3 tool"),
    "librerie":  ("LibrerieExp", "ricette valide solo applicate in scena con gate monitor PASS"),
    "gpu":       ("RisorseGPU1-3", "ZeroGPU 231/300s + Flow 5x8s, niente carta/EverX"),
    "gestione":  ("AION-Core/OttimizzaAgenti", "dedup, onde anti-contesa, merge raggruppati"),
}
VIETATE = ("carta", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
INVARIANTI = ("Aion sinistra 2.6m 1 dente oro cravatta oro via ciano; rivale destra 4.2m "
              "scala 1.615 solo occhio destro anatomico rosso; arena O42m 1 megalodonte; "
              "niente testo; audio -14 LUFS; frozen 0")

@dataclass
class Task:
    nome: str
    campo: str
    costo_min: float
    ram_mb: int
    valore: float = 1.0
    asse_debole: str = "dettaglio"
    pesante: bool = False
    debole: bool = False        # bocciata al gate proxy
    recuperabile: bool = True   # rescue possibile con helper+scope ridotto
    vietata: str = ""           # motivo regola dura, se presente
    chiave: str = ""            # hash contenuto per dedup (default: nome+campo)

    def hash(self) -> str:
        return hashlib.sha256((self.chiave or f"{self.campo}:{self.nome}").encode()).hexdigest()[:16]

def help_pack(t: Task) -> dict:
    helper, consiglio = HELPER.get(t.asse_debole, HELPER["gestione"])
    return {"task": t.nome, "campo": t.campo, "asse_debole": t.asse_debole,
            "helper": helper, "consiglio": consiglio, "invarianti": INVARIANTI,
            "budget": {"core_max": BUDGET_CORE, "ram_mb_max": BUDGET_RAM_MB, "pesanti_max": 1},
            "checkpoint": "salva stato a ogni beat; resume, mai redo intero",
            "consegna": "prima/dopo + gate.json + report.md + script; binari fuori repo"}

def supporta(tasks: list[Task]) -> dict:
    """Piano di supporto deterministico per tutte le task."""
    visti, pianificate, duplicati, bloccate, fermate_proxy, soccorse = {}, [], [], [], [], []
    costo = 0.0
    for t in tasks:
        motivo = t.vietata or next((v for v in VIETATE if v in t.nome.lower()), "")
        if motivo:
            bloccate.append({"nome": t.nome, "motivo": motivo}); continue
        h = t.hash()
        if h in visti:
            duplicati.append({"nome": t.nome, "cache_di": visti[h]}); continue
        visti[h] = t.nome
        pack = help_pack(t)
        if t.debole:
            costo += t.costo_min * PROXY_COST          # scoperta presto, quasi gratis
            if not t.recuperabile:
                fermate_proxy.append(t.nome); continue
            # rescue: helper + scope ridotto + resume da checkpoint (niente redo intero)
            costo_rescue = t.costo_min * (1 - CHECKPOINT_SAVE) * 0.8
            costo += costo_rescue
            soccorse.append({"nome": t.nome, "helper": pack["helper"],
                             "costo_rescue_min": round(costo_rescue, 2)})
        else:
            costo += t.costo_min
        pianificate.append({**asdict(t), "hash": h, "help_pack": pack})
    # Onde anti-contesa: max 1 pesante per onda, RAM onda entro budget.
    onde, onda, ram_onda, pesanti_onda = [], [], 0, 0
    for p in sorted(pianificate, key=lambda x: (-x["valore"] / max(x["costo_min"], 1), x["nome"])):
        if onda and (ram_onda + p["ram_mb"] > BUDGET_RAM_MB or (p["pesante"] and pesanti_onda >= 1)):
            onde.append(onda); onda, ram_onda, pesanti_onda = [], 0, 0
        onda.append(p["nome"]); ram_onda += p["ram_mb"]; pesanti_onda += bool(p["pesante"])
    if onda: onde.append(onda)
    ram_picco = 0
    by_nome = {p["nome"]: p for p in pianificate}
    for o in onde:
        ram_picco = max(ram_picco, sum(by_nome[n]["ram_mb"] for n in o))
    gruppi_merge = [ [p["nome"] for p in pianificate[i:i+5]] for i in range(0, len(pianificate), 5) ]
    piano = {"pianificate": [p["nome"] for p in pianificate],
             "help_pack": [p["help_pack"] for p in pianificate],
             "duplicati_cache": duplicati, "bloccate_regole": bloccate,
             "fermate_proxy": fermate_proxy, "soccorse_rescue": soccorse,
             "onde": onde, "ram_picco_mb": ram_picco,
             "costo_supportato_min": round(costo, 2),
             "gruppi_merge": gruppi_merge,
             "valore": round(sum(p["valore"] for p in pianificate), 2)}
    piano["hash_piano"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    return piano
