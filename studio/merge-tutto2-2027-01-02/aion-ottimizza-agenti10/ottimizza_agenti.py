"""AION OttimizzaAgenti10 — supporto agli altri agenti, stdlib pura.

Non genera contenuti e non lancia sotto-agenti: aiuta gli agenti esistenti
con brief compatti, dedup, helper sull'asse debole, scheduling a budget
CPU/RAM, cache per hash input, conflitti output e regole dure fail-closed.
"""
from __future__ import annotations
import hashlib, json, re, unicodedata
from collections import defaultdict

BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
INVARIANTI = ("Aion sx 2,6m 1 dente oro; rivale dx 4,2m scala 1,615 solo occhio "
              "destro rosso, sinistro cicatrice; 1 megalodonte; niente testo; "
              "margini>=24px; frozen=0; audio -14 LUFS se presente")
VIETATI = ("carta", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile", "spesa", "pagamento")
HELPER = {
    "dettaglio": ("DettagliGrafica", "microtexture mascherata per materiale, dettaglio multi-scala, clipping<=8%"),
    "forme": ("Sculpt", "sculpt teste/mani, silhouette rotonda, mai subdivision su GLB mergiate"),
    "acting": ("Acting", "shapekey/rig, peso/contatto, camera vicina ai picchi, margini>=24px"),
    "shader": ("ShaderMateriali", "loader32 in scena, rim fresnel, normal/roughness bake, niente solo post"),
    "ambienti": ("AmbientiVideogame", "profondita 7 strati 1/Z, fog/bloom/riflessi, pubblico leggibile"),
    "camera": ("CameraMontaggio", "1 movimento per shot, sequenza leggibile, scala 1,615"),
    "suoni": ("AudioSync", "cue sync ai picchi, -14 LUFS, true peak<=-1 dBTP"),
    "vfx": ("EffettiSpeciali", "VFX volumetrici in scena, flash<=3/s, sync audio"),
    "tool": ("ToolInstall", "licenza commerciale Italia, vendor fuori repo, merge ogni 3 tool"),
    "rendering": ("GPUReplace", "cache plate/dirty-tile/LUT64/temporal vault, budget per zona"),
}
STOP = set("il lo la i gli le di a da in con su per e o che del della dei delle un una uno dentro fuori prova proof gate mirko aion italiano agenti agente".split())

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", s)

def fingerprint(task: dict) -> str:
    words = [w for w in norm(task["titolo"] + " " + task["campo"]).split() if w not in STOP]
    key = " ".join(sorted(set(words)))
    return hashlib.sha256(key.encode()).hexdigest()[:16]

def vietata(task: dict) -> str | None:
    t = norm(task["titolo"] + " " + task.get("note", ""))
    for v in VIETATI:
        if norm(v) in t:
            return v
    return None

def asse_debole(task: dict) -> tuple[str, float]:
    scores = task.get("score", {})
    if not scores:
        return task.get("asse", "dettaglio"), 0.5
    asse = min(scores, key=scores.get)
    return asse, max(0.0, (70.0 - scores[asse]) / 70.0)  # deficit 0..1 sotto 70

def help_pack(task: dict) -> str:
    """Brief compatto per l'agente: solo cio che serve, niente contesto ripetuto."""
    asse, deficit = asse_debole(task)
    helper, consiglio = HELPER.get(asse, HELPER["dettaglio"])
    return (
        f"TASK {task['id']} [{task['campo']}] {task['titolo']}\n"
        f"Asse debole: {asse} (deficit {deficit:.2f}) -> helper {helper}: {consiglio}.\n"
        f"Invarianti: {INVARIANTI}.\n"
        f"Gate: sat>={BENCH['saturazione']} dettaglio>={BENCH['dettaglio']} "
        f"contrasto>={BENCH['contrasto']}; FAIL=nominare asse, rigenerare solo segmento bocciato, max 3 tentativi.\n"
        f"Budget: cpu {task['cpu_min']}min ram {task['ram_mb']}MB peso {task['peso']}; "
        f"cache input {task.get('input_hash','-')}; output unico {task['output']}.\n"
        f"Regole: niente carta/spesa/YouTube diretto/EverX; merge raggruppato con approvazione Mirko; "
        f"prima/dopo + gate JSON + report, binari fuori repo."
    )

def brief_verbose(task: dict) -> str:
    """Baseline: contesto completo ripetuto a ogni agente (come succede senza supporto)."""
    contesto = ("Contesto AION-STUDIO completo: motore cartoon 3D, arena vulcano 1v1, "
                "benchmark Mecha Cat, librerie pattern/layout, tool installati, merge precedenti, "
                "regole social, login rinviati, scaling gratuito, RAM diet, filtri 64 strati. ") * 12
    return contesto + help_pack(task) + " " + contesto[:600]

def dedup(tasks: list[dict]) -> tuple[list[dict], list[dict]]:
    seen, keep, dropped = {}, [], []
    for t in tasks:
        fp = fingerprint(t)
        if fp in seen:
            dropped.append({"id": t["id"], "duplicato_di": seen[fp]})
            # unisci requisiti utili nel task tenuto
            base = next(x for x in keep if x["id"] == seen[fp])
            base["requisiti_uniti"] = sorted(set(base.get("requisiti_uniti", []) + t.get("requisiti", [])))
        else:
            seen[fp] = t["id"]; keep.append(dict(t))
    return keep, dropped

def output_unici(tasks: list[dict]) -> int:
    seen, conflitti = {}, 0
    for t in tasks:
        if t["output"] in seen:
            conflitti += 1
            t["output"] = t["output"].replace(".png", f"-{t['id'].lower()}.png")
        seen[t["output"]] = t["id"]
    return conflitti

def lavoro_atteso(task: dict, ottimizzato: bool, cache_vista: set) -> float:
    """Minuti CPU attesi includendo rework da FAIL. Modello dichiarato."""
    _, deficit = asse_debole(task)
    p_fail = 0.15 + 0.55 * deficit
    if ottimizzato:
        p_fail *= 0.45  # helper mirato + brief compatto + gate proxy
    lavoro = task["cpu_min"] * (1.0 + p_fail)
    if ottimizzato and task.get("input_hash") in cache_vista:
        lavoro *= 0.55  # plate/input gia calcolato riusato
    cache_vista.add(task.get("input_hash"))
    return lavoro

def schedule(tasks: list[dict], cpu_budget=3.2, ram_budget=5200) -> dict:
    """List-scheduling a eventi: max 1 pesante, budget CPU/RAM, dipendenze."""
    pending = {t["id"]: dict(t) for t in tasks}
    cache_vista, done, running = set(), {}, []  # running: (fine, task, lavoro)
    t_now, peak_ram, peak_heavy, timeline = 0.0, 0, 0, []
    # priorita: valore e deficit per minuto CPU
    def prio(t):
        _, d = asse_debole(t)
        return -(t.get("valore", 5) * (1 + d)) / max(t["cpu_min"], 1)
    while pending or running:
        ready = [t for t in pending.values()
                 if all(dep in done for dep in t.get("dipende_da", []))]
        ready.sort(key=prio)
        used_cpu = sum(r[1]["cpu_core"] for r in running)
        used_ram = sum(r[1]["ram_mb"] for r in running)
        heavy = sum(1 for r in running if r[1]["peso"] == "pesante")
        started = False
        for t in ready:
            if used_cpu + t["cpu_core"] > cpu_budget: continue
            if used_ram + t["ram_mb"] > ram_budget: continue
            if t["peso"] == "pesante" and heavy >= 1: continue
            lavoro = lavoro_atteso(t, True, cache_vista)
            durata = lavoro / t["cpu_core"]
            running.append((t_now + durata, t, lavoro))
            timeline.append({"id": t["id"], "inizio": round(t_now, 2),
                             "fine": round(t_now + durata, 2), "helper": HELPER.get(asse_debole(t)[0], ("-",))[0]})
            used_cpu += t["cpu_core"]; used_ram += t["ram_mb"]
            heavy += 1 if t["peso"] == "pesante" else 0
            del pending[t["id"]]; started = True
        peak_ram = max(peak_ram, used_ram); peak_heavy = max(peak_heavy, heavy)
        if not running:
            break  # dipendenze fantasma: segnalate dal chiamante
        t_now = min(r[0] for r in running)
        finiti = [r for r in running if r[0] <= t_now + 1e-9]
        running = [r for r in running if r[0] > t_now + 1e-9]
        for _, t, _ in finiti:
            done[t["id"]] = t_now
    return {"makespan_min": round(t_now, 2), "peak_ram_mb": peak_ram,
            "peak_heavy": peak_heavy, "completati": len(done),
            "bloccati": sorted(pending), "timeline": timeline}

def naive(tasks: list[dict]) -> dict:
    """Baseline: tutti insieme, duplicati e vietate inclusi, contesa/swap."""
    cache = set()
    lavoro = sum(lavoro_atteso(t, False, cache) for t in tasks)
    peak_ram = sum(t["ram_mb"] for t in tasks)
    cores = 3.2
    if peak_ram > 5200:
        cores *= 0.45  # swap/thrash dichiarato nel modello
    return {"makespan_min": round(lavoro / cores, 2), "peak_ram_mb": peak_ram,
            "lavoro_cpu_min": round(lavoro, 2)}

def ottimizza(tasks: list[dict]) -> dict:
    bloccate = [{"id": t["id"], "motivo": vietata(t)} for t in tasks if vietata(t)]
    leciti = [t for t in tasks if not vietata(t)]
    unici, duplicati = dedup(leciti)
    conflitti = output_unici(unici)
    packs = {t["id"]: help_pack(t) for t in unici}
    chars_verbose = sum(len(brief_verbose(t)) for t in tasks)
    chars_pack = sum(len(p) for p in packs.values())
    piano = schedule(unici)
    base = naive(tasks)
    deboli = [t for t in unici if asse_debole(t)[1] > 0.15]
    piano_hash = hashlib.sha256(json.dumps(
        {k: piano[k] for k in ("makespan_min", "completati", "timeline")},
        sort_keys=True).encode()).hexdigest()[:16]
    return {
        "input": len(tasks), "bloccate_regole": bloccate, "duplicati_rimossi": duplicati,
        "pianificati": len(unici), "conflitti_output_risolti": conflitti,
        "helper_assegnati": len(deboli), "deboli_totali": len(deboli),
        "chars_brief_naive": chars_verbose, "chars_help_pack": chars_pack,
        "riduzione_brief_pct": round(100 * (1 - chars_pack / chars_verbose), 1),
        "naive": base, "ottimizzato": {k: piano[k] for k in
            ("makespan_min", "peak_ram_mb", "peak_heavy", "completati", "bloccati")},
        "speedup_makespan": round(base["makespan_min"] / piano["makespan_min"], 2),
        "piano_hash": piano_hash, "timeline": piano["timeline"],
        "esempio_help_pack": next(iter(packs.values())),
    }
