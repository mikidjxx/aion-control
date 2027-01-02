"""SuperPro6 — super agente pro che aiuta gli altri agenti AION verso l'obiettivo.

Obiettivo: livello animazione 55,1/100 -> 100 FILM-3D (benchmark Mecha Cat),
120 assurdo automatizzato. Monitor film-3D FAIL finche' forme/acting < 85.

Non crea un'altra proof scollegata: aiuta gli agenti esistenti prima/durante/dopo.
- Prima: help-pack compatto (invarianti una volta + delta mirato sull'asse debole),
  dedup per fingerprint (il duplicato diventa helper, mai lavoro rifatto),
  regole dure fail-closed, gate proxy al 5% del costo.
- Durante: onde anti-contesa max 1 job pesante, budget RAM 5.200 MB con
  riserva chat, checkpoint con hash (resume se la chat si blocca).
- Dopo: retry solo segmento bocciato max 3 poi escalation a Mirko,
  consegna standard prima/dopo+gate+report+script, merge raggruppati ~5 task.

Solo stdlib, zero spend, niente carta, nessun sotto-agente.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

LIVELLO_ANIMAZIONE = 55.1   # barra crescita, obiettivo 100 film-3D / 120 assurdo
RAM_BUDGET_MB = 5200        # VM 7,8 GiB, riserva per chat reattiva
MAX_PESANTI_ONDA = 1
MAX_TENTATIVI = 3

# Priorita' 64 strati (regola Mirko: 64 micro-strati precisi, non 7 grossi)
PRIORITA_64 = {
    "dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
    "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3,
}
assert sum(PRIORITA_64.values()) == 64

# Helper mirato per asse debole: chi aiuta chi, con consiglio concreto gia' provato
HELPER = {
    "dettaglio": ("DettagliGrafica2 + filtri64",
                  "micro-dettaglio in scena, target gradiente >=0,040 poi 0,056"),
    "acting": ("Qualita2 + camera vicina",
               "shapekey + interno bocca/denti, margini >=24px, scala 1,615"),
    "forme": ("Sculpt topologia pulita + strand",
              "mai subdivision su mesh mergiate (=OOM), shell fur a ciocche"),
    "shader": ("GraficaSup2 + loader 32 materiali",
               "materiali applicati in scena Godot/Blender, non solo post"),
    "movimenti": ("GruppoA foot-IK + easing/spring",
                  "penetrazione suolo 0, jerk basso, frozen 0"),
    "ambienti": ("RenderProsp parallasse 1/Z",
                 "pubblico/lava/fossato in scena, 1 megalodonte, profondita' vera"),
    "suoni": ("pyloudnorm + soundfile",
              "audio sync -14 LUFS su ogni proof, peak <= -1 dBFS"),
    "colori": ("GraficaSup5 LUT .cube 33",
               "saturazione >=0,30, Aion via ciano, clipping <=8%"),
    "vfx": ("EffettiSpeciali + DisneyReplica5 comp",
            "VFX in scena su sculpt, flash <=3/s, sync ai beat"),
    "camera": ("RenderProsp dolly/arco/FOV",
               "1 movimento camera per shot, soggetti 25-60% del quadro"),
    "gpu": ("GPUReplace + ZeroGPU/Flow in AION",
            "hero 231/300s + 69 riserva, niente carta, volume locale"),
    "sito": ("FixCreaVideo patch + gate click",
             "feedback immediato su ogni tasto, test prima del merge"),
    "tool": ("Tool-Check/Search/Install",
             "tool valido solo applicato in scena, merge ogni 3 tool"),
    "librerie": ("LibrerieExp + selezione top256",
                 "ricette applicate Godot/Blender con gate monitor PASS"),
}

# Regole dure fail-closed: bloccate prima di consumare CPU
VIETATE = ("carta", "spesa", "youtube diretto", "everx",
           "minimax", "hunyuan", "kaggle pubblicabile", "pagamento")

INVARIANTI = (
    "Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
    "scala 1,615 solo occhio destro anatomico rosso, sinistro cicatrice; arena "
    "vulcano O42m fossato turchese esattamente 1 megalodonte; niente testo; "
    "benchmark Mecha Cat saturazione 0,337 dettaglio 0,0562 contrasto 0,155; "
    "audio -14 LUFS; frozen 0; conversazione Mirko italiano."
)


@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    tentativi: int = 0
    debole: bool = False  # bocciata al gate proxy, da soccorrere

    def fingerprint(self) -> str:
        return hashlib.sha256(f"{self.campo}:{self.nome.lower()}".encode()).hexdigest()[:12]


def help_pack(task: Task) -> str:
    helper, consiglio = HELPER.get(task.campo, ("SupportoAvanzato", "gate proxy prima del pieno"))
    return (f"[{task.campo}] {task.nome} | helper: {helper} | {consiglio} | "
            f"budget {task.minuti:.0f}min/{task.ram_mb}MB | {INVARIANTI}")


def pianifica(tasks: list[Task]) -> dict:
    """Piano deterministico: dedup, regole, proxy, onde, merge raggruppati."""
    visti: dict[str, Task] = {}
    duplicati, bloccate, escalation, soccorse, valide = [], [], [], [], []
    for t in tasks:
        if any(v in t.nome.lower() for v in VIETATE):
            bloccate.append(t.nome)
            continue
        fp = t.fingerprint()
        if fp in visti:  # duplicato -> helper del primo, mai rifatto
            duplicati.append(t.nome)
            continue
        visti[fp] = t
        if t.debole and t.tentativi >= MAX_TENTATIVI:
            escalation.append(t.nome)  # fermata al proxy, decide Mirko
            continue
        if t.debole:
            soccorse.append(t.nome)  # helper sull'asse debole, retry solo segmento
        valide.append(t)

    # Priorita' valore/minuto pesata 64 strati, pesanti mai in parallelo
    valide.sort(key=lambda t: -(PRIORITA_64.get(t.campo, 4) / max(t.minuti, 1)))
    onde: list[list[Task]] = []
    for t in valide:
        for onda in onde:
            if (sum(x.ram_mb for x in onda) + t.ram_mb <= RAM_BUDGET_MB
                    and sum(x.pesante for x in onda) + t.pesante <= MAX_PESANTI_ONDA
                    and len(onda) < 4):
                onda.append(t)
                break
        else:
            onde.append([t])

    # Modello dichiarato VM 4 vCPU: naive tutto insieme con thrash swap
    ram_naive = sum(t.ram_mb for t in tasks)
    thrash = 3.5 if ram_naive > 7800 else 1.0
    minuti_naive = sum(t.minuti for t in tasks) / 4 * thrash
    minuti_piano = sum(max(t.minuti for t in onda) for onda in onde if onda)
    # helper riduce costo soccorse del 25%, dedup/proxy gia' esclusi dal piano
    minuti_piano *= 1 - 0.25 * (len(soccorse) / max(len(valide), 1))

    piano = {
        "livello_animazione": LIVELLO_ANIMAZIONE,
        "obiettivo": "100 FILM-3D / 120 assurdo",
        "task_totali": len(tasks),
        "pianificate": len(valide),
        "duplicati_helper": len(duplicati),
        "bloccate_regole": len(bloccate),
        "escalation_mirko": len(escalation),
        "soccorse_helper": len(soccorse),
        "onde": len(onde),
        "max_pesanti_onda": max((sum(t.pesante for t in o) for o in onde), default=0),
        "ram_max_onda_mb": max((sum(t.ram_mb for t in o) for o in onde), default=0),
        "ram_naive_mb": ram_naive,
        "minuti_naive_modello": round(minuti_naive, 1),
        "minuti_piano_modello": round(minuti_piano, 1),
        "speedup_modello": round(minuti_naive / minuti_piano, 2) if minuti_piano else 0,
        "pacchetti_merge": -(-len(valide) // 5),
        "help_pack_esempio": help_pack(valide[0]) if valide else "",
    }
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano
