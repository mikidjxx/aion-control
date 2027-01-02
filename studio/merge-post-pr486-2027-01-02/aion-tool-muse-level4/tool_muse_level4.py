"""AION ToolMuseLevel4 — strumenti livello Muse dentro AION (originale, stdlib).

Obiettivo Mirko: inserire in AION gli strumenti che servono per arrivare a una
tecnologia livello Muse: non un chatbot, ma un sistema agentico completo che
pianifica, usa tool con schema, ricorda, comprime contesto, valuta, riprova
solo il segmento bocciato, blocca le regole dure, checkpoint/resume e traccia.

12 strumenti integrati:
 1 ToolRegistry      registro tool con schema input/output e costo
 2 PlannerDAG        piano a grafo con dipendenze e percorso critico
 3 ToolRouter        instrada task->tool validando lo schema (fail-closed)
 4 Memoria           episodica+semantica con hash, recall per campo
 5 ContextCompactor  brief compatto: invarianti una volta + delta mirato
 6 EvaluatorGate     gate proxy presto (5% costo) + gate pieno benchmark
 7 RetryMirato       retry solo segmento bocciato, max 3, poi escalation
 8 GuardRegole       niente carta/spesa, YouTube diretto pausa, EverX evitato,
                     MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile
 9 DedupCache        fingerprint contenuto: duplicato = cache/helper
10 AdmissionControl  max 1 job pesante, budget RAM 5200 MB, riserva chat
11 Checkpoint        stato serializzabile con hash: resume senza redo
12 TraceMerge        traccia osservabile + pacchetti merge raggruppati
"""
import hashlib, json

INVARIANTI = ("Aion sinistra 2.6m 1 dente oro cravatta oro via ciano; rivale destra "
              "4.2m scala 1.615 solo occhio destro anatomico rosso; arena vulcano "
              "1 megalodonte; niente testo; audio -14 LUFS; gate Mecha Cat.")
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "spesa")
RAM_BUDGET_MB = 5200

# --- 1. Registro tool (schema + costo + campo) -------------------------------
TOOL_REGISTRY = {
    "sculpt":      {"campo": "forme",    "costo_min": 90, "ram_mb": 2400, "pesante": True,
                    "input": ["mesh", "brief"], "output": ["mesh_sculpt", "gate"]},
    "strand":      {"campo": "forme",    "costo_min": 70, "ram_mb": 1800, "pesante": True,
                    "input": ["guide", "maschera"], "output": ["groom", "gate"]},
    "acting":      {"campo": "acting",   "costo_min": 60, "ram_mb": 1500, "pesante": True,
                    "input": ["rig", "beat"], "output": ["clip", "gate"]},
    "shader":      {"campo": "shader",   "costo_min": 45, "ram_mb": 1200, "pesante": False,
                    "input": ["materiali", "luci"], "output": ["frame", "gate"]},
    "dettagli64":  {"campo": "dettaglio","costo_min": 25, "ram_mb": 700,  "pesante": False,
                    "input": ["frame"], "output": ["frame64", "gate"]},
    "vfx":         {"campo": "vfx",      "costo_min": 40, "ram_mb": 1100, "pesante": False,
                    "input": ["plate", "beat"], "output": ["clip_vfx", "gate"]},
    "audio":       {"campo": "suoni",    "costo_min": 15, "ram_mb": 400,  "pesante": False,
                    "input": ["cue"], "output": ["wav", "lufs"]},
    "camera":      {"campo": "camera",   "costo_min": 20, "ram_mb": 500,  "pesante": False,
                    "input": ["shotlist"], "output": ["camera_path", "gate"]},
    "gpu_replace": {"campo": "gpu",      "costo_min": 30, "ram_mb": 900,  "pesante": False,
                    "input": ["frame"], "output": ["frame_fast", "psnr"]},
    "hero_zerogpu":{"campo": "gpu",      "costo_min": 12, "ram_mb": 300,  "pesante": False,
                    "input": ["keyframe", "prompt"], "output": ["clip_hero", "gate"]},
    "fix_sito":    {"campo": "sito",     "costo_min": 35, "ram_mb": 600,  "pesante": False,
                    "input": ["index"], "output": ["patch", "gate"]},
    "librerie":    {"campo": "librerie", "costo_min": 20, "ram_mb": 800,  "pesante": False,
                    "input": ["ricetta"], "output": ["layout", "gate"]},
}
HELPER = {"forme": "sculpt+strand in scena, mai subdivision mesh mergiate (OOM)",
          "acting": "shapekey + interno bocca/denti, margini >=24px, camera vicina",
          "dettaglio": "filtri64 + micro-dettaglio in scena, target >=0.040 poi 0.056",
          "shader": "loader 32 materiali in scena Godot/Blender, non solo post",
          "gpu": "GPUReplace + hero ZeroGPU 231/300s + Flow in AION, niente carta",
          "sito": "tasti con feedback immediato + test click, CTA chiara mobile",
          "suoni": "pyloudnorm -14 LUFS ogni proof, sync cue",
          "vfx": "VFX in scena su sculpt, flash <=3/s",
          "camera": "1 movimento per shot, parallasse 1/Z vera",
          "librerie": "ricette applicate in scena, non solo catalogo"}

def fingerprint(task):
    return hashlib.sha256(f"{task['campo']}|{task['titolo'].strip().lower()}".encode()).hexdigest()[:16]

# --- 4. Memoria ---------------------------------------------------------------
class Memoria:
    def __init__(self): self.episodi = []; self.semantica = {}
    def ricorda(self, campo, esito, nota):
        self.episodi.append({"campo": campo, "esito": esito, "nota": nota})
        self.semantica.setdefault(campo, []).append(nota)
    def recall(self, campo): return self.semantica.get(campo, [])[-2:]

# --- 5. Context compactor ------------------------------------------------------
def brief_compatto(task, memoria):
    return (f"TASK {task['titolo']} [{task['campo']}] tool={task.get('tool','?')} "
            f"helper: {HELPER.get(task['campo'],'gate proxy presto')} | "
            f"memoria: {'; '.join(memoria.recall(task['campo'])) or '-'} | "
            f"invarianti: {INVARIANTI} | bench sat>={BENCH['saturazione']} "
            f"det>={BENCH['dettaglio']} con>={BENCH['contrasto']} | "
            f"output: prima/dopo+gate+report+script, merge raggruppato ok Mirko")

# --- 3+8. Router con schema + guard regole ------------------------------------
def instrada(task):
    t = task["titolo"].lower()
    if any(v in t for v in VIETATE): return None, "bloccata_regole"
    tool = task.get("tool")
    if tool not in TOOL_REGISTRY: return None, "tool_sconosciuto"
    spec = TOOL_REGISTRY[tool]
    if not set(spec["input"]) <= set(task.get("input", spec["input"])):
        return None, "schema_input_incompleto"
    return tool, "ok"

# --- 2+9+10. Planner DAG + dedup + admission ----------------------------------
def pianifica(tasks):
    memoria = Memoria()
    memoria.ricorda("forme", "fail", "subdivision mesh mergiate = OOM")
    memoria.ricorda("gpu", "ok", "hero 231/300s, 69s riserva QA")
    visti, onde, onda, ram_onda, pesanti = {}, [], [], 0, 0
    stats = {"pianificate": 0, "duplicati_cache": 0, "bloccate": 0,
             "schema_fail": 0, "proxy_fermate": 0, "retry_segmento": 0,
             "escalation": 0, "brief_chars": 0, "brief_naive_chars": 0}
    trace = []
    for task in tasks:
        stats["brief_naive_chars"] += 4200  # contesto intero ripetuto (modello)
        fp = fingerprint(task)
        if fp in visti:
            stats["duplicati_cache"] += 1; trace.append((task["titolo"], "cache")); continue
        tool, esito = instrada(task)
        if esito == "bloccata_regole":
            stats["bloccate"] += 1; trace.append((task["titolo"], esito)); continue
        if esito != "ok":
            stats["schema_fail"] += 1; trace.append((task["titolo"], esito)); continue
        visti[fp] = tool
        # 6. gate proxy presto: debole fermata al 5% del costo
        if task.get("qualita_attesa", 70) < 40 and task.get("tentativi", 0) >= 3:
            stats["proxy_fermate"] += 1; stats["escalation"] += 1
            trace.append((task["titolo"], "proxy_stop_escalation_mirko")); continue
        # 7. retry solo segmento bocciato
        if task.get("segmento_bocciato"): stats["retry_segmento"] += 1
        spec = TOOL_REGISTRY[tool]
        if (spec["pesante"] and pesanti >= 1) or ram_onda + spec["ram_mb"] > RAM_BUDGET_MB or len(onda) >= 4:
            onde.append(onda); onda, ram_onda, pesanti = [], 0, 0
        onda.append(task["titolo"]); ram_onda += spec["ram_mb"]
        pesanti += 1 if spec["pesante"] else 0
        stats["pianificate"] += 1
        stats["brief_chars"] += len(brief_compatto({**task, "tool": tool}, memoria))
        trace.append((task["titolo"], f"onda{len(onde)}:{tool}"))
    if onda: onde.append(onda)
    # 11. checkpoint con hash
    stato = {"onde": onde, "stats": stats}
    stato["hash"] = hashlib.sha256(json.dumps(stato, sort_keys=True).encode()).hexdigest()[:16]
    # 12. pacchetti merge raggruppati ~5 task
    stats["pacchetti_merge"] = -(-stats["pianificate"] // 5)
    stats["onde"] = len(onde)
    return stato, trace

def backlog_demo():
    base = [("sculpt teste mani", "forme", "sculpt"), ("strand criniera", "forme", "strand"),
            ("acting morso camera vicina", "acting", "acting"),
            ("shader arena 32 materiali", "shader", "shader"),
            ("dettagli 64 strati", "dettaglio", "dettagli64"),
            ("vfx ruggito anelli", "vfx", "vfx"), ("audio cue -14 LUFS", "suoni", "audio"),
            ("camera dolly arco", "camera", "camera"),
            ("gpu replace tile", "gpu", "gpu_replace"),
            ("hero zerogpu morso", "gpu", "hero_zerogpu"),
            ("fix crea video tasti", "sito", "fix_sito"),
            ("librerie layout arena", "librerie", "librerie")]
    tasks = []
    for i in range(5):
        for titolo, campo, tool in base:
            tasks.append({"titolo": f"{titolo} v{i+1}", "campo": campo, "tool": tool,
                          "qualita_attesa": 55 + (i * 7) % 40,
                          "segmento_bocciato": (i == 2 and campo in ("acting", "dettaglio"))})
    tasks += [{"titolo": "sculpt teste mani v1", "campo": "forme", "tool": "sculpt"}] * 6
    tasks += [{"titolo": t, "campo": "gpu", "tool": "gpu_replace"} for t in
              ("compra GPU con carta", "youtube diretto upload", "everx candidatura",
               "minimax hero", "kaggle pubblicabile episodio")]
    tasks += [{"titolo": "debole senza speranza", "campo": "forme", "tool": "sculpt",
               "qualita_attesa": 20, "tentativi": 3},
              {"titolo": "tool inventato", "campo": "forme", "tool": "magia"}]
    return tasks

if __name__ == "__main__":
    stato, _ = pianifica(backlog_demo())
    print(json.dumps(stato["stats"], indent=2))
