"""OttimizzaAgenti2 — supporto agli altri agenti AION.

Modulo originale, zero dipendenze. Aiuta gli agenti invece di duplicarli:
1. brief compatti con invarianti/regole una sola volta (meno token, meno errori);
2. dedup per hash contenuto e blocco regole dure prima di partire;
3. token risorse: max 1 job pesante, leggeri in parallelo limitato;
4. aiuto mirato per campo: cache/plate/LUT/proxy-gate suggeriti dal tipo task;
5. merge raggruppati ogni 3 tool / ~5 task, approvazione Mirko richiesta.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

INVARIANTI = (
    "Aion sx 2,6m 1 dente oro cravatta oro via ciano; rivale dx 4,2m scala 1,615 "
    "solo occhio destro rosso sinistro cicatrice; 1 megalodonte; niente testo; "
    "1 movimento camera/shot; margini >=24px; audio -14 LUFS se presente."
)
REGOLE = (
    "Italiano con Mirko, inglese solo contenuti pubblici. Niente carta/spesa, "
    "niente YouTube diretto, EverX evitato, pubblicazione manuale/Buffer solo con ok. "
    "Gate pixel+semantico vs Mecha Cat (sat 0,337 dettaglio 0,0562 contrasto 0,155); "
    "FAIL = asse debole nominato, rigenera solo segmento bocciato. "
    "Niente subdivision su GLB mergiate (OOM). Proof fuori repo, merge raggruppato."
)

AIUTI_CAMPO = {
    "grafica3d": "riusa sculpt/shapekey v009 + loader32; proxy 270x480 prima del pieno",
    "vfx": "riusa plate cachata + dirty-tile; VFX solo ROI soggetti",
    "rendering": "Shot Compiler DAG cache hash; 64 strati compilati in LUT",
    "applicazioni3d": "LOD per-parte meshoptimizer; vendor fuori repo, licenza verificata",
    "dettagli": "dettaglio mascherato per materiale, clipping <=8%",
    "gpu_alt": "combina TileReuse/LightVault/TemporalVault, misura vs baseline",
    "librerie": "ricette valide solo applicate in scena con gate monitor",
    "tool": "3 tool per merge, licenze commerciali Italia, proof reale",
    "sito": "fix staging + test, click live solo dopo merge approvato",
    "audio": "pyloudnorm -14 LUFS, cue sync ai beat",
    "acting": "rig NLA + mani grandi camera vicina, peso/contatto misurati",
    "camera": "margini veri, parallasse 1/Z, 1 movimento per shot",
    "anime": "cel/ink in shader su sculpt, X-sheet on-twos",
    "disney": "replica meccanismi originale, nessun codice/asset proprietario",
}

VIETATI = ("carta", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")


@dataclass
class Task:
    nome: str
    campo: str
    minuti_cpu: float
    ram_mb: int
    pesante: bool = False
    dipende_da: str | None = None
    priorita: int = 50  # 0..100, dettaglio/qualita visibile pesa di piu
    extra: dict = field(default_factory=dict)

    @property
    def chiave(self) -> str:
        raw = json.dumps([self.nome.strip().lower(), self.campo], ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def brief_compatto(task: Task) -> str:
    aiuto = AIUTI_CAMPO.get(task.campo, "riusa moduli esistenti, proxy prima del pieno")
    dep = f" Dipende da: {task.dipende_da}." if task.dipende_da else ""
    return (
        f"{task.nome} [{task.campo}] NON sotto-agenti. {INVARIANTI} {REGOLE} "
        f"Aiuto: {aiuto}.{dep} Consegna: prima/dopo, proof, gate JSON, report, gap onesto."
    )


def brief_naive(task: Task) -> str:
    # Baseline: contesto lungo ripetuto per intero a ogni agente.
    contesto = (INVARIANTI + " " + REGOLE + " ") * 6
    return f"{task.nome} [{task.campo}] {contesto} Fai proof e gate."


def pianifica(tasks: list[Task], budget_ram_mb: int = 5200, max_leggeri: int = 3) -> dict:
    visti: dict[str, Task] = {}
    duplicati, bloccati, pronti = [], [], []
    for t in tasks:
        testo = t.nome.lower()
        if any(v in testo for v in VIETATI):
            bloccati.append(t.nome)
            continue
        if t.chiave in visti:
            duplicati.append(t.nome)
            continue
        visti[t.chiave] = t
        pronti.append(t)

    # Ordine: dipendenze prima, poi priorita alta, pesanti serializzati.
    nomi = {t.nome for t in pronti}
    ordinati: list[Task] = []
    resto = sorted(pronti, key=lambda t: -t.priorita)
    while resto:
        avanzato = False
        for t in list(resto):
            if t.dipende_da is None or t.dipende_da not in nomi or any(o.nome == t.dipende_da for o in ordinati):
                ordinati.append(t)
                resto.remove(t)
                avanzato = True
        if not avanzato:  # ciclo dipendenze: sblocca il piu prioritario, dichiarato
            ordinati.append(resto.pop(0))

    # Simulazione makespan: 1 pesante alla volta, leggeri fino a max_leggeri,
    # RAM mai oltre budget (job oltre budget degradato a proxy mezza risoluzione).
    tempo = 0.0
    in_corso: list[tuple[float, Task]] = []  # (fine, task)
    picco_ram = 0
    degradati = []
    coda = list(ordinati)
    completati = []
    while coda or in_corso:
        # avvia finche possibile
        avviato = True
        while avviato:
            avviato = False
            pesante_attivo = any(t.pesante for _, t in in_corso)
            leggeri_attivi = sum(1 for _, t in in_corso if not t.pesante)
            ram_attiva = sum(t.ram_mb for _, t in in_corso)
            for t in list(coda):
                if t.pesante and pesante_attivo:
                    continue
                if not t.pesante and leggeri_attivi >= max_leggeri:
                    continue
                ram = t.ram_mb
                minuti = t.minuti_cpu
                if ram > budget_ram_mb:
                    degradati.append(t.nome)
                    ram = budget_ram_mb // 2
                    minuti *= 1.4  # proxy piu lento ma niente OOM
                if ram_attiva + ram > budget_ram_mb and in_corso:
                    continue
                in_corso.append((tempo + minuti, t))
                picco_ram = max(picco_ram, ram_attiva + ram)
                coda.remove(t)
                avviato = True
                break
        if not in_corso:
            break
        fine = min(f for f, _ in in_corso)
        tempo = fine
        completati.extend(t.nome for f, t in in_corso if f == fine)
        in_corso = [(f, t) for f, t in in_corso if f != fine]

    gruppi_merge = []
    for i in range(0, len(ordinati), 5):
        gruppi_merge.append([t.nome for t in ordinati[i:i + 5]])

    return {
        "pianificati": [t.nome for t in ordinati],
        "duplicati_rimossi": duplicati,
        "bloccati_regole": bloccati,
        "degradati_proxy": degradati,
        "makespan_min": round(tempo, 1),
        "picco_ram_mb": picco_ram,
        "gruppi_merge": gruppi_merge,
        "brief": {t.nome: brief_compatto(t) for t in ordinati},
    }
