"""SupportoAvanzato6 - supporto avanzato a tutte le task AION.

Modulo originale, solo stdlib. Non crea un altro render scollegato:
aiuta gli agenti esistenti prima, durante e dopo la task.

- Triage: classifica campo, peso, asse debole e rischio.
- Playbook di soccorso per campo (dettaglio, acting, forme, shader,
  movimenti, ambienti, suoni, colori, VFX, sito, tool, GPU, librerie).
- Memoria fallimenti reali AION iniettata solo se pertinente.
- Dedup per fingerprint, regole dure fail-closed (niente carta/spesa,
  niente YouTube diretto, EverX evitato, MiniMax/Hunyuan UE vietati,
  Kaggle solo interno non commerciale).
- Admission control: max 1 job pesante + 3 leggeri, budget RAM VM,
  riserva per chat reattiva, proxy-first sui pesanti deboli.
- Checkpoint/resume: una task interrotta riparte dall'ultimo checkpoint,
  retry solo sul segmento bocciato, max 3 tentativi poi escalation Mirko.
- Merge raggruppati ~5 task = 1 approvazione, consegna standard
  prima/dopo + gate + report + script.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

BUDGET_RAM_MB = 5200          # VM 7,8 GiB, riserva chat/sistema
MAX_PESANTI = 1
MAX_LEGGERI = 3
MAX_TENTATIVI = 3
TASK_PER_MERGE = 5

INVARIANTI = (
    "Aion sinistra 2,6m 1 dente oro cravatta oro gazzelle via ciano; "
    "rivale destra 4,2m scala 1,615 solo occhio destro anatomico rosso "
    "sinistro cicatrice; arena vulcano 1 megalodonte; niente testo; "
    "flash max 3/s; audio -14 LUFS; benchmark Mecha Cat saturazione "
    "0,337 dettaglio 0,0562 contrasto 0,155; monitor film-3D FAIL "
    "finche forme/acting < 85."
)

# Playbook di soccorso: asse debole -> aiuto concreto gia' provato in AION.
PLAYBOOK = {
    "dettaglio": "micro-dettaglio in scena + DettagliGrafica2, soglia 0,040 poi 0,0562",
    "acting": "shapekey + camera vicina picchi + margini >=24px, frozen 0",
    "forme": "sculpt teste/mani, smooth+bump, MAI subdivision su mesh mergiate (OOM)",
    "shader": "loader 32 materiali in scena Godot/Blender, non solo post",
    "movimenti": "foot IK + easing/spring, jerk giu', contatto suolo 0px",
    "ambienti": "parallasse 1/Z vera, pubblico/lava/cielo, niente 2.5D piatto",
    "suoni": "pyloudnorm -14 LUFS, sync cue entro 11ms, niente voci Orbit",
    "colori": "LUT 64 strati compilata, clipping <=8%, Aion via ciano",
    "vfx": "anelli/beam/braci sincronizzati ai beat, flash <=3/s",
    "sito": "handler prima dei guard, feedback immediato al click, touch 44px",
    "tool": "licenza commerciale Italia verificata, wrapper+gate, vendor fuori repo",
    "gpu": "ZeroGPU 231/300s hero + Flow in AION, niente carta, quota fail-closed",
    "librerie": "ricette valide solo applicate in scena con gate monitor PASS",
    "camera": "1 movimento per shot, soggetti 25-60% quadro, scala 1,615",
}

# Fallimenti reali da non ripetere: parola chiave -> avviso.
MEMORIA_FALLIMENTI = {
    "subdivision": "OOM garantito su mesh GLB mergiate v004, anche livello 1",
    "scala": "arena GLB gia' scalata 0,23333: mai applicare scala due volte",
    "occhio": "rivale: solo occhio destro anatomico rosso, sinistro cicatrice",
    "ciano": "Aion troppo ciano bocciato: grigio-blu profondo, via ciano",
    "disco": "workspace pieno ENOSPC: proof/vendor fuori repo, controllare df",
    "contesa": "load VM oltre 30 con render paralleli: max 1 pesante",
    "pubblica": "tasto senza feedback sembra morto: disabilita+testo+notice",
    "quota": "ZeroGPU 0s il 2027-01-02: niente auto-retry, solo segmento bocciato",
}

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "modal")


@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    asse_debole: str = "dettaglio"
    dipende_da: tuple = ()
    checkpoint: float = 0.0      # frazione gia' fatta (resume)
    tentativi: int = 0

    @property
    def fingerprint(self) -> str:
        raw = f"{self.campo}|{self.nome.lower().strip()}|{self.asse_debole}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    @property
    def vietata(self) -> str | None:
        testo = self.nome.lower()
        for v in VIETATE:
            if v in testo:
                return v
        return None

    @property
    def minuti_residui(self) -> float:
        # Resume da checkpoint + soccorso playbook sull'asse debole (-25%).
        return self.minuti * (1.0 - self.checkpoint) * 0.75


def brief_supporto(task: Task) -> str:
    """Brief compatto con aiuto mirato, al posto del contesto intero."""
    avvisi = [v for k, v in MEMORIA_FALLIMENTI.items()
              if k in task.nome.lower() or k in task.campo.lower()]
    righe = [
        f"TASK {task.nome} [{task.campo}] pesante={task.pesante}",
        f"AIUTO {task.asse_debole}: {PLAYBOOK.get(task.asse_debole, 'gate proxy presto')}",
        f"INVARIANTI {INVARIANTI}",
        f"BUDGET RAM<={BUDGET_RAM_MB}MB max {MAX_PESANTI} pesante, "
        f"retry solo segmento bocciato max {MAX_TENTATIVI}, poi escalation Mirko",
        "CONSEGNA prima/dopo + gate JSON + report + script, binari fuori repo",
    ]
    righe += [f"AVVISO {a}" for a in avvisi]
    return "\n".join(righe)


def pianifica(tasks: list[Task]) -> dict:
    """Piano deterministico con dedup, regole dure, onde anti-contesa."""
    visti, uniche, duplicati, bloccate = {}, [], 0, []
    for t in tasks:
        if t.vietata:
            bloccate.append({"nome": t.nome, "regola": t.vietata})
        elif t.fingerprint in visti:
            duplicati += 1            # il duplicato diventa helper, non redo
        else:
            visti[t.fingerprint] = t
            uniche.append(t)

    # Ordine topologico semplice e deterministico (dipendenze prima).
    ordinate, fatte, restanti = [], set(), list(uniche)
    while restanti:
        pronte = [t for t in restanti
                  if all(d in fatte or d not in visti for d in t.dipende_da)]
        if not pronte:                # ciclo: sblocca in ordine nome
            pronte = [sorted(restanti, key=lambda x: x.nome)[0]]
        pronte.sort(key=lambda x: (not x.pesante, -x.minuti, x.nome))
        for t in pronte:
            ordinate.append(t)
            fatte.add(t.fingerprint)
            restanti.remove(t)

    # Simulazione work-conserving: admission max 1 pesante + 3 leggeri,
    # RAM entro budget, 3,2 core utili (riserva chat) condivisi tra attive.
    coda = list(ordinate)
    attive: list[list] = []          # [task, minuti_core_restanti]
    tempo = picco_ram = 0.0
    max_pesanti = 0
    completate = []
    while coda or attive:
        ammessa = True
        while ammessa:
            ammessa = False
            for t in list(coda):
                pesanti = sum(1 for x, _ in attive if x.pesante)
                leggeri = len(attive) - pesanti
                ram = sum(x.ram_mb for x, _ in attive)
                if (t.pesante and pesanti >= MAX_PESANTI) or \
                        (not t.pesante and leggeri >= MAX_LEGGERI) or \
                        ram + t.ram_mb > BUDGET_RAM_MB:
                    continue
                coda.remove(t)
                attive.append([t, t.minuti_residui])
                ammessa = True
        if not attive:               # task singola oltre budget: proxy
            t = coda.pop(0)
            attive.append([t, t.minuti_residui])
        picco_ram = max(picco_ram, sum(x.ram_mb for x, _ in attive))
        max_pesanti = max(max_pesanti,
                          sum(1 for x, _ in attive if x.pesante))
        quota = 3.2 / len(attive)    # core per task attiva
        dt = min(restanti for _, restanti in attive) / quota
        tempo += dt
        for voce in attive:
            voce[1] -= quota * dt
        finite = [v for v in attive if v[1] <= 1e-9]
        for voce in finite:
            attive.remove(voce)
            completate.append(voce[0].nome)
    makespan = tempo
    onde = [ordinate[i:i + TASK_PER_MERGE]
            for i in range(0, len(ordinate), TASK_PER_MERGE)]
    piano = {
        "task_totali": len(tasks),
        "pianificate": len(uniche),
        "duplicati_rimossi": duplicati,
        "bloccate_regole": bloccate,
        "onde": [[t.nome for t in onda] for onda in onde],
        "makespan_min": round(makespan, 1),
        "picco_ram_mb": picco_ram,
        "max_pesanti_concorrenti": max_pesanti,
        "completate_ordine": completate,
        "aiuti_playbook": len(uniche),
        "gruppi_merge": -(-len(uniche) // TASK_PER_MERGE),
        "brief_caratteri": sum(len(brief_supporto(t)) for t in uniche),
    }
    piano["hash_piano"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano


def naive(tasks: list[Task]) -> dict:
    """Baseline senza supporto: tutto in parallelo, thrash oltre RAM fisica."""
    ram_totale = sum(t.ram_mb for t in tasks)
    # Tutto insieme su 4 vCPU: oltre RAM fisica efficienza crolla a 0,35
    # (swap/contesa, comportamento reale VM con load oltre 30).
    efficienza = 0.35 if ram_totale > 7800 else 1.0
    makespan = sum(t.minuti for t in tasks) / (4 * efficienza)
    return {
        "makespan_min": round(makespan, 1),
        "picco_ram_mb": ram_totale,
        "oom_rischio": sum(1 for t in tasks if t.ram_mb > 1500),
        "approvazioni": len(tasks),
        "brief_caratteri": len(tasks) * 4200,     # contesto intero ripetuto
    }
