#!/usr/bin/env python3
"""SupportoAvanzato2 AION — supporto avanzato a TUTTE le task.

Modulo originale, sola stdlib, zero spend, niente carta.
Non crea un'altra proof scollegata: aiuta ogni agente PRIMA, DURANTE e DOPO.

PRIMA : triage, dedup hash, blocco regole dure, help-pack compatto per campo,
        gate proxy economico (il debole si scopre al 5% del costo, non a fine render).
DURANTE: admission control (max 1 pesante, budget RAM/CPU, riserva chat),
        checkpoint/resume, rescue mirato sull'asse debole, retry solo segmento bocciato.
DOPO  : consegna standard prima/dopo+gate+report+script, merge raggruppati ~5 task
        con approvazione Mirko, barra crescita aggiornata dagli score reali.

Invarianti AION sempre nel help-pack: Aion sinistra 2,6m 1 dente oro cravatta oro
via ciano; rivale destra 4,2m scala 1,615 solo occhio destro anatomico rosso,
sinistro cicatrice; arena vulcano 1 megalodonte; niente testo; audio -14 LUFS;
benchmark Mecha Cat saturazione 0,337 dettaglio 0,0562 contrasto 0,155.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass, field, asdict

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; "
              "rivale destra 4,2m scala 1,615 solo occhio destro rosso; "
              "arena vulcano 1 megalodonte; niente testo; audio -14 LUFS")
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
REGOLE_DURE = ("carta", "youtube diretto", "everx", "minimax", "hunyuan",
               "kaggle pubblicabile", "spesa", "pagamento")
BUDGET_RAM_MB = 5200          # VM 7,8 GiB, riserva chat/sistema
BUDGET_CORE = 3.2             # VM 4 vCPU, riserva 0,8 chat reattiva
MAX_PESANTI = 1
MAX_LEGGERI = 3
PROXY_COSTO = 0.05            # gate proxy = 5% del costo pieno
SOGLIA_PROXY = 40.0           # qualita attesa minima per partire pieni
RESCUE_GAIN = 18.0            # punti qualita attesi dal rescue mirato
RESCUE_COSTO = 0.15           # costo rescue = 15% task, mai redo intero
MAX_RETRY = 3                 # poi escalation a Mirko

# Playbook di soccorso per campo: helper + azioni concrete sull'asse debole.
PLAYBOOKS = {
    "grafica3d":   ("Sculpt/DisneyReplica3", "forme rotonde SDF/sculpt, niente primitive, camera vicina picchi"),
    "acting":      ("Qualita2", "shapekey faccia/mani, peso/contatto, margini >=24px, frozen 0"),
    "dettagli":    ("DettagliGrafica2", "micro-dettaglio in scena non solo post, dettaglio >=0,040 poi 0,056"),
    "effetti":     ("EffettiSpeciali1", "VFX sincronizzati ai beat, flash <=3/s, trapiano in Godot/Blender"),
    "rendering":   ("GPUReplace1", "plate cache+dirty tile+LUT64, 1 job pesante, niente subdiv mesh mergiate"),
    "gpu":         ("RisorseGPU1-3", "hero ZeroGPU/Flow a quota, volume locale, niente carta, fail-closed"),
    "sito":        ("RevisioneSito1-4", "handler prima dei guard, feedback click immediato, touch 44px"),
    "crea-video":  ("FixCreaVideo1-3", "tasti funzionanti con feedback, flusso 1-2-3-4 chiaro, niente click morti"),
    "tool":        ("Tool-Check/Search/Install", "licenza commerciale Italia verificata, merge ogni 3 tool"),
    "librerie":    ("LibrerieExp1-3", "ricette valide solo applicate in scena con gate monitor PASS"),
    "anime":       ("AnimeTech1-4", "cel/ink in shader su sculpt, x-sheet on-twos, impact solo ai picchi"),
    "disney":      ("DisneyReplica1-10", "meccanismi replicati originalmente, nessun codice/asset proprietario"),
    "ottimizza":   ("OttimizzaAgenti1-10", "dedup, contesto mirato, onde anti-contesa, helper asse debole"),
    "risorse":     ("RisorseGPU1-3", "solo risorse gratuite senza carta, commerciale verificato, mai gonfiare quote"),
    "audio":       ("pyloudnorm", "sync cue, -14 LUFS, true peak <=-1 dBTP, niente voci Orbit per ora"),
    "camera":      ("RenderProsp1-4", "1 movimento per shot, parallasse 1/Z, scala 1,615, niente croppature"),
}

@dataclass
class Task:
    id: str
    campo: str
    titolo: str
    costo_min: float
    ram_mb: int
    pesante: bool
    qualita: float                 # qualita attesa 0..100 (proxy)
    asse_debole: str = "dettaglio"
    hash_contenuto: str = ""
    dipendenze: tuple = ()
    vietata: str = ""              # motivo se viola regole dure
    def __post_init__(self):
        if not self.hash_contenuto:
            self.hash_contenuto = hashlib.sha256(
                f"{self.campo}|{self.titolo.strip().lower()}".encode()).hexdigest()[:12]
        t = self.titolo.lower()
        for r in REGOLE_DURE:
            if r in t:
                self.vietata = r

def help_pack(task: Task) -> dict:
    """Brief compatto: invarianti+playbook+budget, non il contesto intero ripetuto."""
    helper, azione = PLAYBOOKS.get(task.campo, ("SupportoAvanzato2", "gate proxy poi hero"))
    return {"task": task.id, "campo": task.campo, "helper": helper, "azione": azione,
            "asse_debole": task.asse_debole, "invarianti": INVARIANTI, "benchmark": BENCH,
            "budget": {"ram_mb": task.ram_mb, "pesante": task.pesante,
                       "proxy_min": round(task.costo_min * PROXY_COSTO, 2)},
            "consegna": "prima/dopo+gate.json+report.md+script, binari fuori repo",
            "regole": "niente carta/spesa/YouTube diretto/EverX; merge con approvazione Mirko"}

def triage(tasks):
    """Dedup + blocco vietate + proxy/rescue. Ritorna (pronte, stats)."""
    stats = {"duplicati": 0, "vietate_bloccate": 0, "rescue": 0, "escalation": 0,
             "proxy_min": 0.0}
    visti, pronte = {}, []
    for t in tasks:
        if t.vietata:
            stats["vietate_bloccate"] += 1
            continue
        if t.hash_contenuto in visti:      # duplicato -> helper, non lavoro rifatto
            stats["duplicati"] += 1
            continue
        visti[t.hash_contenuto] = t.id
        stats["proxy_min"] += t.costo_min * PROXY_COSTO
        if t.qualita < SOGLIA_PROXY:       # debole scoperto presto: rescue mirato
            t.qualita = min(100.0, t.qualita + RESCUE_GAIN)
            t.costo_min *= (1 + RESCUE_COSTO)
            stats["rescue"] += 1
            if t.qualita < SOGLIA_PROXY:   # ancora debole: escalation, non bruciare render
                stats["escalation"] += 1
                continue
        pronte.append(t)
    # priorita: valore/minuto, pesanti colli di bottiglia prima a parita
    pronte.sort(key=lambda t: (-(t.qualita / max(t.costo_min, 1)), not t.pesante, t.id))
    return pronte, stats

def pianifica(tasks, budget_ram=BUDGET_RAM_MB):
    """Admission control: max 1 pesante + max 3 leggeri, RAM mai sopra budget.
    Simulazione a eventi dichiarata, deterministica."""
    pronte, stats = triage(tasks)
    sched, fine = [], {}                    # id -> fine
    lane_libera = {"pesante": 0.0, "leggero": [0.0] * MAX_LEGGERI}
    for t in pronte:
        dep_fine = max([fine[d] for d in t.dipendenze if d in fine], default=0.0)
        if t.pesante:
            inizio_min = max(lane_libera["pesante"], dep_fine)
            lane = "pesante"
        else:
            i = min(range(MAX_LEGGERI), key=lambda k: lane_libera["leggero"][k])
            inizio_min = max(lane_libera["leggero"][i], dep_fine)
            lane = f"leggero{i}"
        # admission RAM: cerca il primo inizio >= inizio_min senza sforare budget
        candidati = sorted({inizio_min} | {s["fine"] for s in sched if s["fine"] >= inizio_min})
        inizio = None
        for c in candidati:
            sovrapposte = [s for s in sched if s["inizio"] < c + t.costo_min and c < s["fine"]]
            # picco RAM durante [c, c+costo): controlla ai punti di inizio sovrapposti
            punti = [c] + [s["inizio"] for s in sovrapposte if c < s["inizio"] < c + t.costo_min]
            picco = max(sum(s["ram_mb"] for s in sovrapposte if s["inizio"] <= p < s["fine"])
                        + t.ram_mb for p in punti)
            pesanti_conc = sum(1 for s in sovrapposte if s["pesante"]) + (1 if t.pesante else 0)
            if picco <= budget_ram and pesanti_conc <= MAX_PESANTI:
                inizio = c
                break
        if inizio is None:
            inizio = max([s["fine"] for s in sched], default=inizio_min)
        voce = {"id": t.id, "campo": t.campo, "inizio": round(inizio, 2),
                "fine": round(inizio + t.costo_min, 2), "ram_mb": t.ram_mb,
                "pesante": t.pesante, "lane": lane, "qualita": round(t.qualita, 1)}
        sched.append(voce)
        fine[t.id] = voce["fine"]
        if t.pesante:
            lane_libera["pesante"] = voce["fine"]
        else:
            lane_libera["leggero"][int(lane[-1])] = voce["fine"]
    makespan = max([s["fine"] for s in sched], default=0.0)
    punti = sorted({s["inizio"] for s in sched})
    picco_ram = max([sum(s["ram_mb"] for s in sched if s["inizio"] <= p < s["fine"])
                     for p in punti], default=0)
    return {"piano": sched, "stats": stats, "makespan_min": round(makespan, 1),
            "picco_ram_mb": picco_ram, "completate": len(sched)}

def naive(tasks, concorrenza=12):
    """Baseline senza supporto: FIFO, tanti in parallelo, thrash swap oltre RAM fisica.
    Modello dichiarato calibrato VM 4 vCPU / 7,8 GiB."""
    lavoro = sum(t.costo_min for t in tasks)          # duplicati+vietate+deboli inclusi
    finestra = sorted(tasks, key=lambda t: t.id)[:concorrenza]
    picco = sum(t.ram_mb for t in finestra)
    core_eff = BUDGET_CORE + 0.8
    if picco > 7800:
        core_eff *= 0.35                               # thrash swap osservato in contesa
    return {"makespan_min": round(lavoro / core_eff, 1), "picco_ram_mb": picco,
            "lavoro_min": round(lavoro, 1)}

def merge_packets(piano, per_pacchetto=5):
    ids = [s["id"] for s in piano]
    return [ids[i:i + per_pacchetto] for i in range(0, len(ids), per_pacchetto)]

def barra_livello(assi: dict) -> float:
    # pesi allineati alla BarraCrescita (55,1/100 con gli score Monitor correnti)
    pesi = {"forme": 0.195, "acting": 0.19, "movimenti": 0.13, "shader": 0.125,
            "ambienti": 0.11, "colori": 0.11, "suoni_vfx": 0.14}
    return round(sum(assi[k] * pesi[k] for k in pesi), 1)

if __name__ == "__main__":
    print(json.dumps({"playbooks": sorted(PLAYBOOKS), "benchmark": BENCH,
                      "budget_ram_mb": BUDGET_RAM_MB, "max_pesanti": MAX_PESANTI}, indent=2))
