"""SuperPro7 - super agente pro che aiuta gli altri agenti a raggiungere l'obiettivo AION.

Angolo specifico (diverso dagli ottimizzatori generici): MISSION LADDER.
Non ordina solo le task: scompone l'obiettivo di Mirko in traguardi misurabili
(55,1 -> 70 cartoon 3D credibile -> 85 vicino benchmark -> 100 FILM-3D -> 120
assurdo automatizzato), calcola per ogni asse il gap verso il prossimo
traguardo, assegna a ogni agente debole un helper nominato con l'azione
concreta gia' provata in AION, sblocca le dipendenze sul percorso critico e
ferma presto (proxy-gate) chi non puo' far salire la barra.

Solo stdlib. Zero spend, niente carta, niente YouTube diretto, EverX evitato,
MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile: regole dure fail-closed.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

# --- Obiettivo e traguardi (barra crescita Mirko) ---
LIVELLO_ORA = 55.1
TRAGUARDI = [
    (50, "primitive+"),
    (70, "cartoon 3D credibile"),
    (85, "vicino benchmark"),
    (100, "FILM-3D Mecha Cat"),
    (120, "assurdo automatizzato"),
]

# Assi Monitor/Supervisori: score ora, peso 64 strati (regola Mirko), helper, azione.
# Somma pesi = 64.
ASSI = {
    "forme":     dict(score=45, peso=12, helper="Grafica3D1+DisneyReplica3",
                      azione="sculpt topologia pulita + strand veri in scena; VIETATA subdiv su mesh mergiate (OOM)"),
    "ambienti":  dict(score=48, peso=8,  helper="RenderProsp3",
                      azione="profondita' 1/Z vera, pubblico/lava/fossato in scena Godot/Blender, niente 2.5D piatto"),
    "acting":    dict(score=52, peso=12, helper="Qualita2+Agente4",
                      azione="shapekey faccia/mascella + interno bocca/denti, mani grandi, margini >=24px, camera vicina ai picchi"),
    "suoni_vfx": dict(score=55, peso=6,  helper="EffettiSpeciali1+GraficaSup6",
                      azione="audio sync -14 LUFS su OGNI proof, VFX in scena su sculpt (non compositing 2.5D)"),
    "movimenti": dict(score=58, peso=8,  helper="ToolGruppoA+GPUReplace1",
                      azione="foot IK/contatto suolo, jerk basso, frozen 0, dirty-tile per volume senza GPU"),
    "shader":    dict(score=62, peso=8,  helper="GraficaSup2+DisneyReplica4",
                      azione="32 materiali applicati in scena (non preset su primitive), dettaglio >=0,040 poi 0,056"),
    "colori":    dict(score=74, peso=4,  helper="GraficaSup5+Filtri64",
                      azione="LUT 64 micro-strati compilata, Aion via ciano, clipping <=8%"),
    "motore":    dict(score=60, peso=6,  helper="MotoreMigliore10+AgenteIndipendente",
                      azione="governor unico: max 1 pesante, cache hash, hero ZeroGPU 231/300 + Flow in AION #flow"),
}
assert sum(a["peso"] for a in ASSI.values()) == 64

REGOLE_DURE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
               "kaggle pubblicabile", "pagamento", "abbonamento")

BUDGET_RAM_MB = 5200          # VM 7,8 GiB con riserva chat
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4
TENTATIVI_MAX = 3             # poi escalation a Mirko


def livello_da_assi(assi=ASSI) -> float:
    """Livello animazione pesato 64 strati, stessa scala della barra crescita."""
    return round(sum(a["score"] * a["peso"] for a in assi.values()) / 64, 1)


def prossimo_traguardo(livello=LIVELLO_ORA):
    for soglia, nome in TRAGUARDI:
        if livello < soglia:
            return soglia, nome
    return TRAGUARDI[-1]


def gap_per_asse(traguardo=None):
    """Quanto deve salire ogni asse debole perche' la barra raggiunga il traguardo.

    Strategia: salgono prima gli assi piu' deboli e pesanti (forme/acting),
    non si spreca budget su colori gia' sopra traguardo.
    """
    soglia, nome = traguardo or prossimo_traguardo()
    gap = []
    for asse, a in sorted(ASSI.items(), key=lambda kv: (kv[1]["score"], -kv[1]["peso"])):
        manca = max(0, soglia - a["score"])
        gap.append(dict(asse=asse, score=a["score"], peso=a["peso"],
                        target_asse=min(100, a["score"] + manca) if manca else a["score"],
                        manca=manca, helper=a["helper"], azione=a["azione"],
                        contributo_barra=round(manca * a["peso"] / 64, 2)))
    return soglia, nome, gap


@dataclass
class Task:
    id: str
    campo: str            # chiave in ASSI oppure campo libero
    titolo: str
    minuti: float = 30.0
    ram_mb: int = 800
    pesante: bool = False
    dipendenze: tuple = ()
    tentativi: int = 0
    score_atteso: float = 50.0   # qualita' attesa 0-100 dal proxy-gate
    testo: str = ""              # per dedup/regole

    def fingerprint(self) -> str:
        base = f"{self.campo}|{self.titolo.strip().lower()}"
        return hashlib.sha256(base.encode()).hexdigest()[:16]


def viola_regole(task: Task) -> str | None:
    t = f"{task.titolo} {task.testo}".lower()
    for r in REGOLE_DURE:
        if r in t:
            return r
    return None


def help_pack(task: Task) -> dict:
    """Aiuto concreto consegnato all'agente PRIMA che parta: helper, azione,
    invarianti arena, soglie benchmark, rescue. Brief compatto, non contesto intero."""
    asse = ASSI.get(task.campo, dict(score=50, peso=4, helper="SupportoAvanzato",
                                     azione="proxy-gate presto, retry solo segmento bocciato"))
    return dict(
        task=task.id, campo=task.campo, helper=asse["helper"], azione=asse["azione"],
        score_asse_ora=asse["score"],
        invarianti="Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
                   "scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo",
        soglie="benchmark Mecha Cat: saturazione >=0,337 dettaglio >=0,056 contrasto >=0,155; "
               "soglia monitor dettaglio >=0,025; frozen 0; audio -14 LUFS",
        rescue="checkpoint a ogni beat; se FAIL torna solo il segmento bocciato con asse debole "
               f"nominato, max {TENTATIVI_MAX} tentativi poi escalation Mirko",
        consegna="prima/dopo + gate.json + report.md + script; merge raggruppato ~5 task con ok Mirko",
    )


def pianifica(tasks: list[Task]) -> dict:
    """Piano mission-ladder: triage -> dedup -> proxy -> onde anti-contesa.

    Priorita' = contributo alla barra / minuto: prima le task che fanno salire
    gli assi deboli e pesanti verso il prossimo traguardo (percorso critico),
    non le task facili su assi gia' forti.
    """
    soglia, nome, gap = gap_per_asse()
    gap_map = {g["asse"]: g for g in gap}

    bloccate, duplicati, fermate_proxy, valide = [], [], [], []
    visti = {}
    for t in tasks:
        regola = viola_regole(t)
        if regola:
            bloccate.append(dict(id=t.id, motivo=f"regola dura: {regola}"))
            continue
        fp = t.fingerprint()
        if fp in visti:
            duplicati.append(dict(id=t.id, cache_di=visti[fp]))
            continue
        visti[fp] = t.id
        # Proxy-gate presto: debole cronico (3 tentativi) fermato al 5% del costo.
        if t.tentativi >= TENTATIVI_MAX and t.score_atteso < soglia:
            fermate_proxy.append(dict(id=t.id, motivo="escalation Mirko dopo 3 tentativi",
                                      costo_proxy_min=round(t.minuti * 0.05, 1)))
            continue
        valide.append(t)

    def priorita(t: Task) -> float:
        g = gap_map.get(t.campo)
        contributo = g["contributo_barra"] if g else 1.0
        # Bonus percorso critico: chi sblocca altri vale di piu'.
        sblocca = sum(1 for x in valide if t.id in x.dipendenze)
        return (contributo + 0.5 * sblocca) / max(t.minuti, 1.0)

    valide.sort(key=priorita, reverse=True)

    onde, fatte = [], set()
    restanti = list(valide)
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if len(onda) >= MAX_TASK_ONDA:
                break
            if any(d not in fatte for d in t.dipendenze):
                continue
            if t.pesante and pesanti >= MAX_PESANTI_ONDA:
                continue
            if ram + t.ram_mb > BUDGET_RAM_MB:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += 1 if t.pesante else 0
            restanti.remove(t)
        if not onda:  # dipendenze fantasma: sblocca la prima dichiarandolo
            t = restanti.pop(0)
            onda = [t]
            ram, pesanti = t.ram_mb, 1 if t.pesante else 0
        onde.append(dict(task=[t.id for t in onda], ram_mb=ram, pesanti=pesanti,
                         minuti=round(max(t.minuti for t in onda), 1)))
        fatte.update(t.id for t in onda)

    minuti_naive = round(sum(t.minuti for t in tasks), 1)
    minuti_piano = round(sum(o["minuti"] for o in onde)
                         + sum(f["costo_proxy_min"] for f in fermate_proxy), 1)
    piano = dict(
        livello_ora=LIVELLO_ORA, livello_da_assi=livello_da_assi(),
        prossimo_traguardo=dict(soglia=soglia, nome=nome),
        gap_assi=gap,
        task_totali=len(tasks), pianificate=len(valide),
        duplicati_cache=len(duplicati), bloccate_regole=len(bloccate),
        fermate_proxy=len(fermate_proxy),
        onde=onde, n_onde=len(onde),
        ram_max_onda_mb=max((o["ram_mb"] for o in onde), default=0),
        pesanti_max_onda=max((o["pesanti"] for o in onde), default=0),
        minuti_naive_seriali=minuti_naive, minuti_piano=minuti_piano,
        help_pack=[help_pack(t) for t in valide],
        bloccate=bloccate, duplicati=duplicati, fermate=fermate_proxy,
    )
    piano["hash"] = hashlib.sha256(
        json.dumps({k: v for k, v in piano.items() if k != "help_pack"},
                   sort_keys=True).encode()).hexdigest()[:16]
    return piano
