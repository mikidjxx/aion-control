"""Supporto20-11 AION: finire prima e meglio fondendo i moduli in una proof unica.

Angolo specifico (diverso dai supporti generici): il collo di bottiglia ora non
e' produrre altri moduli separati, e' FONDERLI in una sola animazione esempio
e aggiornare la barra. Questo modulo ordina quel lavoro sul percorso critico:

- grafo dipendenze reale della fusione (sculpt/acting -> fisica/IK -> PBR/
  texture/shader -> particelle/fog/SSR -> post -> gate -> barra -> merge);
- percorso critico calcolato: solo le task sul percorso critico possono
  ritardare la consegna, le altre si preparano in parallelo leggero;
- onde anti-contesa: max 1 job pesante (render) per onda, RAM <= 5200 MB
  con riserva chat, perche' la VM ha 4 vCPU / 7,8 GiB e load alto;
- preparazione anticipata: tutto cio' che non dipende dal render pesante
  (LUT, mappe, cue audio, gate proxy, brief) parte PRIMA, cosi' il render
  pesante non aspetta mai input mancanti;
- dedup per fingerprint, regole dure fail-closed (niente carta/spesa,
  YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati,
  Kaggle mai pubblicabile);
- gate proxy presto: la proof debole si boccia al proxy, non a render finito;
  retry solo segmento bocciato, max 3, poi escalation a Mirko;
- help-pack per asse debole con helper nominato e consiglio concreto AION.

Solo stdlib, nessun codice copiato, zero spend.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

RAM_BUDGET_MB = 5200
LIVELLO_ORA = 55.1
LIVELLO_FILM3D = 100.0

# Assi barra crescita: score Monitor noti, peso somma 64 (regola Mirko).
ASSI = {
    "forme_sculpt": {"score": 45, "peso": 14, "helper": "Grafica3D1/DisneyReplica3",
                     "consiglio": "sculpt topologia pulita + strand veri in scena; mai subdivision su mesh mergiate (OOM)"},
    "ambienti": {"score": 48, "peso": 10, "helper": "ShaderAmbienti1/RenderProsp",
                 "consiglio": "profondita' 1/Z vera, pubblico/lava/fossato in scena, non plate piatta"},
    "acting": {"score": 52, "peso": 12, "helper": "Qualita2/Agente4",
               "consiglio": "shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615"},
    "suoni_vfx": {"score": 55, "peso": 6, "helper": "EffettiSpeciali/Particelle",
                  "consiglio": "VFX in scena su sculpt, audio sync -14 LUFS su ogni proof"},
    "movimenti": {"score": 58, "peso": 8, "helper": "FisicaMovimenti/InverseKinematics",
                  "consiglio": "foot-plant IK slide 0, catene secondarie criniera/cravatta, penetrazione suolo 0"},
    "shader": {"score": 62, "peso": 6, "helper": "MaterialiPBR/TexturePBR",
               "consiglio": "32 materiali + mappe PBR in scena, dettaglio >=0,040 poi 0,056, non solo post"},
    "colori": {"score": 74, "peso": 8, "helper": "DettagliGrafica2/PostProcessing",
               "consiglio": "LUT 64 strati compilata, Aion grigio-blu via ciano, occhio destro rivale rosso"},
}

REGOLE_VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
                  "hunyuan", "kaggle pubblicabile")

INVARIANTI = ("Aion sinistra 2,6m, 1 dente oro, cravatta oro gazelle, via ciano; "
              "rivale destra 4,2m scala 1,615, solo occhio destro anatomico rosso, "
              "sinistro cicatrice; esattamente 1 megalodonte; niente testo in scena; "
              "benchmark Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155; "
              "audio -14 LUFS; frozen 0; un movimento camera per shot.")


@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipende_da: tuple = ()
    guadagno_barra: float = 0.0  # punti barra attesi se gate reale PASS

    @property
    def fingerprint(self) -> str:
        raw = f"{self.campo}|{self.nome.strip().lower()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def vietata(task: Task) -> bool:
    testo = f"{task.nome} {task.campo}".lower()
    return any(r in testo for r in REGOLE_VIETATE)


def help_pack(task: Task) -> dict:
    asse = ASSI.get(task.campo, ASSI["forme_sculpt"])
    return {
        "task": task.nome,
        "campo": task.campo,
        "helper": asse["helper"],
        "consiglio": asse["consiglio"],
        "invarianti": INVARIANTI,
        "budget": {"minuti": task.minuti, "ram_mb": task.ram_mb,
                   "pesante": task.pesante},
        "rescue": "proxy-gate al 5% del costo; retry solo segmento bocciato, "
                  "max 3 tentativi, poi escalation a Mirko",
    }


def percorso_critico(tasks: list[Task]) -> tuple[list[str], float]:
    """Cammino piu' lungo nel DAG (minuti): e' il minimo tempo possibile."""
    per_nome = {t.nome: t for t in tasks}
    memo: dict[str, tuple[float, list[str]]] = {}

    def visita(nome: str) -> tuple[float, list[str]]:
        if nome in memo:
            return memo[nome]
        t = per_nome[nome]
        best_t, best_p = 0.0, []
        for dep in t.dipende_da:
            if dep in per_nome:
                dt, dp = visita(dep)
                if dt > best_t:
                    best_t, best_p = dt, dp
        memo[nome] = (best_t + t.minuti, best_p + [nome])
        return memo[nome]

    risultati = [visita(t.nome) for t in tasks]
    minuti, cammino = max(risultati, key=lambda r: r[0])
    return cammino, round(minuti, 2)


def pianifica(tasks: list[Task]) -> dict:
    """Onde anti-contesa rispettando dipendenze, max 1 pesante, RAM budget.

    Priorita': task sul percorso critico prima, poi valore barra/minuto
    pesato sull'asse debole (peso64 * gap verso 85).
    """
    bloccate, uniche, visti = [], [], {}
    duplicati = 0
    for t in tasks:
        if vietata(t):
            bloccate.append(t.nome)
            continue
        if t.fingerprint in visti:
            duplicati += 1
            continue
        visti[t.fingerprint] = t
        uniche.append(t)

    critico, minuti_critici = percorso_critico(uniche)
    set_critico = set(critico)

    def priorita(t: Task) -> float:
        asse = ASSI.get(t.campo, {"score": 55, "peso": 6})
        gap = max(0.0, 85.0 - asse["score"])
        valore = asse["peso"] * gap / max(t.minuti, 1.0)
        bonus = 1000.0 if t.nome in set_critico else 0.0
        return bonus + valore + t.guadagno_barra * 10.0

    fatte: set[str] = set()
    restanti = sorted(uniche, key=priorita, reverse=True)
    onde = []
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if not all(d in fatte or d not in visti and d not in
                       {x.nome for x in uniche} for d in t.dipende_da):
                # dipendenza presente ma non ancora fatta: aspetta
                if any(d in {x.nome for x in uniche} and d not in fatte
                       for d in t.dipende_da):
                    continue
            if t.pesante and pesanti >= 1:
                continue
            if ram + t.ram_mb > RAM_BUDGET_MB and onda:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += 1 if t.pesante else 0
            restanti.remove(t)
            if len(onda) >= 4:
                break
        if not onda:  # dipendenze circolari o RAM singola oltre budget: forza la prima pronta
            pronte = [t for t in restanti
                      if all(d in fatte for d in t.dipende_da
                             if d in {x.nome for x in uniche})]
            scelta = (pronte or restanti)[0]
            onda = [scelta]
            restanti.remove(scelta)
            ram = scelta.ram_mb
            pesanti = 1 if scelta.pesante else 0
        for t in onda:
            fatte.add(t.nome)
        onde.append({
            "task": [t.nome for t in onda],
            "ram_mb": ram,
            "pesanti": pesanti,
            "minuti_onda": max(t.minuti for t in onda),
        })

    minuti_piano = round(sum(o["minuti_onda"] for o in onde), 2)
    minuti_seriali = round(sum(t.minuti for t in uniche), 2)
    piano = {
        "pianificate": len(uniche),
        "duplicati_rimossi": duplicati,
        "bloccate_regole": bloccate,
        "onde": onde,
        "n_onde": len(onde),
        "ram_max_onda_mb": max((o["ram_mb"] for o in onde), default=0),
        "pesanti_max_onda": max((o["pesanti"] for o in onde), default=0),
        "minuti_seriali": minuti_seriali,
        "minuti_piano": minuti_piano,
        "minuti_percorso_critico": minuti_critici,
        "percorso_critico": critico,
        "speedup_modello": round(minuti_seriali / minuti_piano, 2) if minuti_piano else 0,
        "help_pack": [help_pack(t) for t in uniche],
        "livello_ora": LIVELLO_ORA,
        "livello_obiettivo": LIVELLO_FILM3D,
    }
    piano["hash"] = hashlib.sha256(
        json.dumps({k: piano[k] for k in ("onde", "percorso_critico")},
                   sort_keys=True).encode()).hexdigest()[:16]
    return piano
