"""OttimizzaAgenti4 — aiuta gli altri agenti AION a lavorare meglio.

Modulo originale, zero dipendenze, deterministico. Non genera contenuti:
rende ogni task più corto, non duplicato, schedulato senza contesa e
verificabile prima di partire.

Meccanismi:
1. Brief compattato: invarianti AION sempre presenti, contesto tagliato a
   budget caratteri (il contesto lungo e ripetuto è il primo spreco).
2. Dedup semantico leggero: hash su campo+obiettivo normalizzato+asset.
3. Onde di scheduling: max 1 task pesante (render/sculpt) per onda,
   leggeri in parallelo limitato dal carico; dipendenze rispettate.
4. Gate pre-volo fail-closed: task vietate (carta/YouTube diretto/EverX/
   pesi non commerciali UE) bloccate prima di consumare CPU.
5. Retry mirato: al FAIL si rigenera solo il segmento/asse debole,
   mai l'intera task (max 3 tentativi poi escalation a Mirko).
6. Pacchetto consegna standard: prima/dopo + gate JSON + report + script,
   così il merge raggruppato non deve inseguire file mancanti.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field

INVARIANTI = (
    "Aion sx 2,6m 1 dente oro cravatta oro via ciano; rivale dx 4,2m "
    "scala 1,615 solo occhio destro anatomico rosso sinistro cicatrice; "
    "esattamente 1 megalodonte; niente testo in scena; 1 movimento "
    "camera/shot; margini >=24px; audio -14 LUFS; frozen 0; "
    "benchmark Mecha Cat sat>=0,30 dettaglio>=0,025 contrasto>=0,14; "
    "niente carta/spesa/YouTube diretto/EverX; italiano con Mirko, "
    "inglese solo contenuti pubblici; NON sotto-agenti; zero spend; "
    "nessun merge senza approvazione Mirko; gap onesto obbligatorio."
)

VIETATI = ("carta di credito", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "compra", "abbonamento")
PESANTI = ("render", "sculpt", "cycles", "raymarch", "shell fur", "strand")


def _norm(testo: str) -> str:
    t = unicodedata.normalize("NFKD", testo.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


@dataclass
class Task:
    campo: str
    obiettivo: str
    asset: str = ""
    contesto: str = ""
    dipende_da: tuple[str, ...] = ()
    minuti_stimati: float = 10.0

    @property
    def chiave(self) -> str:
        base = f"{_norm(self.campo)}|{_norm(self.obiettivo)}|{_norm(self.asset)}"
        return hashlib.sha256(base.encode()).hexdigest()[:12]

    @property
    def pesante(self) -> bool:
        return any(p in _norm(self.obiettivo + " " + self.campo) for p in PESANTI)

    @property
    def vietata(self) -> str | None:
        testo = _norm(self.obiettivo + " " + self.contesto)
        for v in VIETATI:
            if _norm(v) in testo:
                return v
        return None


def brief_compattato(task: Task, budget_caratteri: int = 900) -> str:
    """Brief corto e completo: obiettivo + invarianti + consegna standard."""
    testa = f"[{task.campo}] {task.obiettivo.strip()}"
    if task.asset:
        testa += f" Asset: {task.asset}."
    coda = ("Consegna: prima/dopo PNG, proof, gate.json, report.md, script; "
            "misure reali, niente numeri inventati. " + INVARIANTI)
    spazio = budget_caratteri - len(testa) - len(coda) - 2
    contesto = task.contesto.strip()
    if spazio > 40 and contesto:
        contesto = contesto[:spazio].rsplit(" ", 1)[0] + "…"
        return f"{testa} Contesto: {contesto} {coda}"
    return f"{testa} {coda}"


def pianifica(tasks: list[Task], carico_per_core: float = 1.0,
              core: int = 4) -> dict:
    """Dedup + blocco vietate + onde con max 1 pesante, dipendenze ok."""
    viste: dict[str, Task] = {}
    duplicati, bloccate, coda = [], [], []
    for t in tasks:
        if t.vietata:
            bloccate.append({"chiave": t.chiave, "campo": t.campo,
                             "obiettivo": t.obiettivo, "motivo": t.vietata})
        elif t.chiave in viste:
            duplicati.append({"chiave": t.chiave, "campo": t.campo,
                              "obiettivo": t.obiettivo})
        else:
            viste[t.chiave] = t
            coda.append(t)

    # Parallelismo leggeri dal carico reale: VM contesa -> pochi alla volta.
    if carico_per_core >= 3:
        max_leggeri = 1
    elif carico_per_core >= 1.5:
        max_leggeri = 2
    else:
        max_leggeri = max(1, core - 1)

    onde: list[list[Task]] = []
    fatte: set[str] = set()
    restanti = list(coda)
    while restanti:
        pronte = [t for t in restanti
                  if all(d in fatte or d not in viste for d in t.dipende_da)]
        if not pronte:  # ciclo dipendenze: sblocca la prima, dichiarato
            pronte = [restanti[0]]
        onda: list[Task] = []
        pesante_usato = False
        leggeri = 0
        for t in pronte:
            if t.pesante and not pesante_usato:
                onda.append(t); pesante_usato = True
            elif not t.pesante and leggeri < max_leggeri:
                onda.append(t); leggeri += 1
        if not onda:
            onda = [pronte[0]]
        onde.append(onda)
        for t in onda:
            fatte.add(t.chiave)
            restanti.remove(t)

    minuti_naive = sum(t.minuti_stimati for t in tasks)
    # Modello dichiarato: onda dura quanto il suo task più lungo (parallelo
    # reale limitato), duplicati/vietate non consumano CPU.
    minuti_piano = sum(max(t.minuti_stimati for t in onda) for onda in onde)
    return {
        "onde": [[{"chiave": t.chiave, "campo": t.campo,
                   "obiettivo": t.obiettivo, "pesante": t.pesante,
                   "brief": brief_compattato(t)} for t in onda]
                 for onda in onde],
        "duplicati_rimossi": duplicati,
        "bloccate_regole": bloccate,
        "max_leggeri_per_onda": max_leggeri,
        "minuti_naive": round(minuti_naive, 1),
        "minuti_piano_modello": round(minuti_piano, 1),
    }


def retry_mirato(esito_gate: dict, tentativi: int = 0) -> dict:
    """FAIL -> rigenera solo asse debole; PASS -> consegna; 3 FAIL -> Mirko."""
    if esito_gate.get("pass"):
        return {"azione": "consegna", "rigenera": None}
    if tentativi >= 3:
        return {"azione": "escalation_mirko", "rigenera": None}
    asse = esito_gate.get("asse_debole", "dettaglio")
    return {"azione": "rigenera_solo_segmento", "rigenera": asse,
            "tentativo": tentativi + 1,
            "nota": "tutto il resto resta in cache, non si rifà"}


if __name__ == "__main__":
    demo = [Task("grafica3d", "sculpt teste arena", "glb v004", minuti_stimati=25),
            Task("grafica3d", "Sculpt teste arena!", "GLB v004", minuti_stimati=25),
            Task("tool", "installa 3 tool audio", minuti_stimati=8),
            Task("sito", "fix caption pubblica", minuti_stimati=6),
            Task("gpu", "attiva carta per GPU cloud", minuti_stimati=5)]
    print(json.dumps(pianifica(demo, carico_per_core=5.0), indent=1,
                     ensure_ascii=False)[:1200])
