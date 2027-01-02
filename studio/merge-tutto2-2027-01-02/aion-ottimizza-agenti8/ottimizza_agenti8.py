"""OttimizzaAgenti8 — aiuta gli altri agenti AION a lavorare meglio.

Non e' un altro coordinatore generico: e' un *pair optimizer* deterministico.
Per ogni agente prepara solo il contesto che gli serve, ripara i brief incompleti,
elimina duplicati, accoppia un aiutante complementare, serializza i job pesanti
e sposta il gate debole a inizio lavoro (proxy) invece che a render finito.
Zero dipendenze, zero spend, nessuna carta.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, field

# Registro fatti condivisi AION: la baseline lo incolla intero a ogni agente.
REGISTRO = {
    "identita": "Aion sinistra 2,6m, 1 dente oro, cravatta oro gazzelle, via ciano; rivale destra 4,2m scala 1,615, solo occhio destro anatomico rosso, sinistro cicatrice; esattamente 1 megalodonte; niente testo in scena.",
    "benchmark": "Benchmark Mecha Cat: saturazione 0,337, dettaglio gradiente 0,0562, contrasto 0,155; soggetti 25-60% quadro; audio sync circa -14 LUFS; frozen 0.",
    "regole": "Conversazione Mirko italiano; inglese solo contenuti pubblici; niente carta/spesa; niente YouTube diretto; EverX evitato; pubblicazione manuale; merge raggruppati ogni 3 tool / circa 5 task con approvazione Mirko.",
    "vm": "VM 4 vCPU 7,8 GiB nessuna GPU; mai subdivision su mesh GLB mergiate (OOM); Cycles CPU solo still hero; Godot llvmpipe previs/volume; dieta RAM instancing/culling/tile256.",
    "camera": "Un solo movimento camera per shot; margini soggetti >=24px; camera vicina ai picchi morso/ruggito/occhio rosso; parallasse 1/Z; profondita vera 7 strati.",
    "acting": "Acting leggibile: anticipazione, squash-stretch volume conservato, follow-through, peso/contatto piedi piantati, shapekey brow/jaw/cheek, mani grandi articolate.",
    "vfx": "VFX sincronizzati ai beat: anelli ruggito oro, shockwave morso, beam occhio rosso, braci, lava noise; flash <=3/s; sync audio entro circa 11ms.",
    "audio": "Audio synth originale, cue inhale/ruggito/chomp/slam/zap, loudness -14 LUFS, true peak sotto -1 dBTP, niente voci AION ORBIT per ora.",
    "librerie": "Pattern/layout: comporre da memoria ricette invece di ridisegnare; 64 micro-strati precisione non 7; ricette valide solo applicate in scena con gate monitor.",
    "gpu_alt": "Sostituti GPU: TileReuse, LightVault, Temporal Vault, cache pattern, SwarmRender, TileBudget-64, SAFR; moltiplicativi, non inventano sculpt/acting.",
    "sito": "Sito aion-control chiaro semplice, flusso Crea/Importa/Pubblica/Libreria, fix staging non applicati live finche non mergiati e verificati.",
    "tool": "Tool gratis licenze verificate MIT/BSD/Apache/GPL processo esterno; licenza codice diversa da licenza pesi; merge ogni 3 tool approvazione Mirko.",
}

CAMPO_CONTESTO = {
    "grafica3d": ["identita", "benchmark", "vm", "camera"],
    "dettagli": ["identita", "benchmark", "camera"],
    "effetti": ["identita", "benchmark", "vfx", "audio"],
    "applicazioni3d": ["identita", "vm", "tool", "regole"],
    "rendering": ["identita", "benchmark", "vm", "gpu_alt", "camera"],
    "anime": ["identita", "benchmark", "acting", "camera"],
    "librerie": ["identita", "benchmark", "librerie", "regole"],
    "sito": ["sito", "regole", "tool"],
    "audio": ["identita", "audio", "benchmark", "vfx"],
    "acting": ["identita", "benchmark", "acting", "camera", "audio"],
}

# Aiutante complementare: chi aiuta chi quando un agente si blocca sull'asse debole.
AIUTANTE = {
    "grafica3d": "dettagli", "dettagli": "grafica3d", "effetti": "audio",
    "applicazioni3d": "rendering", "rendering": "applicazioni3d",
    "anime": "acting", "librerie": "grafica3d", "sito": "tool",
    "audio": "effetti", "acting": "anime",
}

CLAUSOLE_OBBLIGATORIE = {
    "non sotto-agenti": "NON sotto-agenti: non lanciarli.",
    "proof": "Proof visibile prima/dopo obbligatoria.",
    "gate": "Gate misurato contro benchmark, asse debole nominato.",
    "zero spend": "Zero spend, niente carta.",
    "italiano": "Italiano nel report a Mirko.",
    "gap onesto": "Gap onesto: non dichiarare film-3D se monitor semantico FAIL.",
}


@dataclass
class Task:
    id: str
    campo: str
    brief: str
    minuti_cpu: float
    pesante: bool = False
    debole: bool = False          # proof che il gate boccia (scoperto tardi o presto)
    dipende_da: list = field(default_factory=list)


def _token(testo: str) -> set:
    return set(re.findall(r"[a-z0-9]+", testo.lower()))


def similarita(a: str, b: str) -> float:
    ta, tb = _token(a), _token(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def contesto_per(campo: str) -> str:
    chiavi = CAMPO_CONTESTO.get(campo, ["identita", "benchmark", "regole"])
    return "\n".join(f"[{k}] {REGISTRO[k]}" for k in chiavi)


def contesto_intero() -> str:
    return "\n".join(f"[{k}] {v}" for k, v in REGISTRO.items())


def ripara_brief(brief: str) -> tuple[str, list]:
    """Lint + auto-riparazione: un brief incompleto fa lavorare male l'agente."""
    basso = brief.lower()
    aggiunte = [testo for chiave, testo in CLAUSOLE_OBBLIGATORIE.items()
                if chiave not in basso]
    if aggiunte:
        brief = brief.rstrip() + " " + " ".join(aggiunte)
    return brief, aggiunte


def deduplica(tasks: list, soglia: float = 0.90) -> tuple[list, list]:
    tenuti, scartati = [], []
    for t in tasks:
        dup = next((k for k in tenuti
                    if k.campo == t.campo and similarita(k.brief, t.brief) >= soglia), None)
        (scartati if dup else tenuti).append(
            {"id": t.id, "duplicato_di": dup.id} if dup else t)
    return tenuti, scartati


def onde(tasks: list, max_leggeri: int = 4) -> list:
    """Schedule a onde: max 1 pesante per onda (anti-contesa VM), leggeri intorno."""
    rimanenti = {t.id: t for t in tasks}
    fatti, piano = set(), []
    while rimanenti:
        pronti = [t for t in rimanenti.values()
                  if all(d in fatti or d not in {x.id for x in tasks}
                         for d in t.dipende_da)]
        if not pronti:  # dipendenza circolare: sblocca il primo, dichiarato
            pronti = [next(iter(rimanenti.values()))]
        pesanti = [t for t in pronti if t.pesante]
        leggeri = [t for t in pronti if not t.pesante]
        onda = (pesanti[:1] + leggeri[:max_leggeri]) or pronti[:1]
        piano.append([t.id for t in onda])
        for t in onda:
            fatti.add(t.id)
            del rimanenti[t.id]
    return piano


def rescue(task: Task, minuti_bloccato: float) -> dict:
    """Aiuto concreto a un agente bloccato: checkpoint, scope ridotto, proxy."""
    if minuti_bloccato < 10:
        return {"azione": "continua", "aiutante": None}
    return {
        "azione": "checkpoint+proxy+scope-ridotto",
        "aiutante": AIUTANTE.get(task.campo),
        "istruzione": (f"Salva checkpoint, prova proxy 1/4 risoluzione, "
                       f"chiedi review asse debole a {AIUTANTE.get(task.campo)}, "
                       f"rigenera solo il segmento bocciato."),
    }


def ottimizza(tasks: list) -> dict:
    tenuti, scartati = deduplica(tasks)
    brief_riparati, clausole = {}, 0
    for t in tenuti:
        nuovo, aggiunte = ripara_brief(t.brief)
        brief_riparati[t.id] = nuovo
        clausole += len(aggiunte)
    piano = onde(tenuti)
    by_id = {t.id: t for t in tenuti}
    max_pesanti_onda = max(
        (sum(1 for i in onda if by_id[i].pesante) for onda in piano), default=0)

    # --- Simulazione costi: baseline ingenua vs ottimizzata (modello dichiarato)
    # Baseline: contesto intero a tutti, duplicati eseguiti, deboli scoperti a
    # fine lavoro (costo pieno sprecato), pesanti in parallelo con contesa x2.2.
    ctx_intero = len(contesto_intero())
    ctx_baseline = ctx_intero * len(tasks)
    ctx_ottimizzato = sum(len(contesto_per(t.campo)) for t in tenuti)
    cpu_baseline = sum(t.minuti_cpu for t in tasks)
    pesanti_paralleli = sum(1 for t in tasks if t.pesante)
    cpu_baseline *= 1.0 + 0.30 * max(0, pesanti_paralleli - 1)  # contesa VM
    cpu_baseline += sum(t.minuti_cpu for t in tasks if t.debole)  # rifare da zero
    cpu_ottimizzato = sum(t.minuti_cpu for t in tenuti)
    # Gate proxy: il debole si scopre al 12% del costo, si rifa' solo il segmento.
    cpu_ottimizzato += sum(0.12 * t.minuti_cpu for t in tenuti if t.debole)

    risultato = {
        "task_totali": len(tasks),
        "task_tenuti": len(tenuti),
        "duplicati_eliminati": len(scartati),
        "duplicati": scartati,
        "clausole_aggiunte": clausole,
        "brief_completi_dopo": sum(
            1 for b in brief_riparati.values()
            if all(k in b.lower() for k in CLAUSOLE_OBBLIGATORIE)),
        "onde": piano,
        "max_pesanti_per_onda": max_pesanti_onda,
        "contesto_caratteri_baseline": ctx_baseline,
        "contesto_caratteri_ottimizzato": ctx_ottimizzato,
        "contesto_riduzione_pct": round(100 * (1 - ctx_ottimizzato / ctx_baseline), 1),
        "cpu_minuti_baseline": round(cpu_baseline, 1),
        "cpu_minuti_ottimizzato": round(cpu_ottimizzato, 1),
        "speedup_cpu": round(cpu_baseline / cpu_ottimizzato, 2),
        "aiutanti": {t.id: AIUTANTE.get(t.campo) for t in tenuti},
        "rescue_esempio": rescue(tenuti[0], 15) if tenuti else None,
        "invarianti_preservati": all(
            "1 dente oro" in contesto_per(t.campo) or t.campo == "sito"
            for t in tenuti),
    }
    risultato["hash_piano"] = hashlib.sha256(
        json.dumps({k: risultato[k] for k in
                    ("onde", "duplicati", "cpu_minuti_ottimizzato")},
                   sort_keys=True).encode()).hexdigest()[:16]
    return risultato
