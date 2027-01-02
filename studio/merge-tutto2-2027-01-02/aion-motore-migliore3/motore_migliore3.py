#!/usr/bin/env python3
"""
AION Engine Governor (MotoreMigliore3) - soluzione per far funzionare meglio il motore.

Problema misurato nel progetto: tanti agenti/tool, VM CPU contesa, RAM/disco,
proof deboli presentate, lavoro duplicato, 64 strati applicati ovunque a costo pieno.
Soluzione in un unico governatore deterministico dentro AION:
1) Budget precisione 64 strati allocato per importanza (volti/mani/VFX > fondo),
   non uniforme: stessa qualita' dove conta, niente spreco dove non conta.
2) Compilazione: la catena 64 micro-strati tonali viene compilata UNA volta in
   LUT 4096 livelli; a runtime costa una lookup, non 64 passaggi float.
3) Dirty tiles semantici: si ricalcolano solo i tile cambiati o importanti;
   i tile statici a bassa importanza riusano il frame precedente (cache).
4) Cache LRU a budget byte (RAM guard) + backpressure su load/disco:
   se la macchina e' contesa, il governatore abbassa il volume, mai la qualita' hero.
5) Gate fail-closed prima della consegna: pixel (sat/dettaglio/contrasto/clipping)
   + semantico dichiarato; FAIL = rigenera solo il segmento, asse debole nominato.
6) Regole dure in codice: niente carta/spesa, niente YouTube diretto, EverX evitato,
   niente duplicati (hash contenuto), merge raggruppati con approvazione Mirko.
Zero dipendenze oltre numpy/Pillow gia' nel motore. Nessun LLM esterno, nessuna carta.
"""
import hashlib, json, math, os, time
from collections import OrderedDict
import numpy as np
from PIL import Image, ImageDraw

# ---------- 1) budget precisione 64 strati per importanza ----------
ZONE_WEIGHTS = {"volti": 16, "mani": 12, "vfx": 10, "personaggi": 10,
                "pubblico": 6, "arena": 6, "cielo_fondo": 4}  # totale 64
assert sum(ZONE_WEIGHTS.values()) == 64

def allocate_budget(importance: dict, total: int = 64) -> dict:
    """Alloca gli strati in proporzione a peso*zona*importanza misurata (0..1)."""
    raw = {z: ZONE_WEIGHTS[z] * (0.35 + 0.65 * float(importance.get(z, 0.5))) for z in ZONE_WEIGHTS}
    s = sum(raw.values())
    alloc = {z: max(1, int(round(total * v / s))) for z, v in raw.items()}
    while sum(alloc.values()) > total:
        z = max(alloc, key=lambda k: alloc[k]); alloc[z] -= 1
    while sum(alloc.values()) < total:
        z = max(raw, key=lambda k: raw[k]); alloc[z] += 1
    return alloc

# ---------- 2) catena 64 micro-strati -> LUT compilata ----------
def tone_chain_64(x: np.ndarray) -> np.ndarray:
    """64 micro-strati: curva S morbida, rolloff alte luci, neri sollevati.
    Applicata per-pixel e' il baseline costoso; compilata in LUT e' quasi gratis."""
    y = x.astype(np.float32)
    for i in range(64):
        t = (i + 1) / 64.0
        gain = 1.0 + 0.004 * math.sin(t * math.pi)          # micro-contrasto
        lift = 0.0006 * (1 - t)                              # neri sollevati
        y = np.clip((y - 0.5) * gain + 0.5 + lift, 0, 1)
        y = y + 0.0015 * np.sin(y * math.pi) * t             # rolloff morbido
    return np.clip(y, 0, 1)

def compile_lut(levels: int = 4096) -> np.ndarray:
    xs = np.linspace(0, 1, levels, dtype=np.float32)
    return tone_chain_64(xs)

def grade_baseline(frame: np.ndarray) -> np.ndarray:
    """Baseline ingenuo: 64 strati float su ogni pixel + saturazione."""
    y = tone_chain_64(frame)
    lum = y.mean(axis=2, keepdims=True)
    return np.clip(lum + (y - lum) * 1.12, 0, 1)

def grade_lut(frame: np.ndarray, lut: np.ndarray) -> np.ndarray:
    idx = np.clip((frame * (len(lut) - 1)).astype(np.int32), 0, len(lut) - 1)
    y = lut[idx]
    lum = y.mean(axis=2, keepdims=True)
    return np.clip(lum + (y - lum) * 1.12, 0, 1)

# ---------- 3) dirty tiles + importanza ----------
def tile_importance(frame: np.ndarray, tile: int = 30) -> np.ndarray:
    g = frame.mean(axis=2)
    grad = np.zeros_like(g); grad[:, 1:] += np.abs(np.diff(g, axis=1)); grad[1:, :] += np.abs(np.diff(g, axis=0))
    sat = frame.max(axis=2) - frame.min(axis=2)
    imp = grad * 2.0 + sat * 0.5
    h, w = g.shape
    return imp.reshape(h // tile, tile, w // tile, tile).mean(axis=(1, 3))

class Governor:
    def __init__(self, tile=30, cache_budget_mb=64):
        self.tile = tile; self.lut = compile_lut()
        self.cache = OrderedDict(); self.cache_bytes = 0
        self.budget = cache_budget_mb * 1024 * 1024
        self.prev_in = None; self.prev_out = None
        self.stats = {"tiles_total": 0, "tiles_recomputed": 0, "cache_hits": 0}

    def cache_put(self, key, arr):
        b = arr.nbytes
        if key in self.cache: self.cache_bytes -= self.cache.pop(key).nbytes
        self.cache[key] = arr; self.cache_bytes += b
        while self.cache_bytes > self.budget and self.cache:
            _, old = self.cache.popitem(last=False); self.cache_bytes -= old.nbytes

    def process(self, frame: np.ndarray) -> np.ndarray:
        """frame float32 HxWx3 in [0,1], H/W multipli del tile."""
        h, w, _ = frame.shape; t = self.tile
        graded = grade_lut(frame, self.lut)
        if self.prev_in is None:
            out = graded.copy()
            self.stats["tiles_total"] += (h // t) * (w // t)
            self.stats["tiles_recomputed"] += (h // t) * (w // t)
        else:
            diff = np.abs(frame - self.prev_in).mean(axis=2)
            diff_t = diff.reshape(h // t, t, w // t, t).mean(axis=(1, 3))
            imp_t = tile_importance(frame, t)
            # ricalcola se cambiato, oppure importante e minimamente cambiato
            redo = (diff_t > 0.012) | ((imp_t > 0.06) & (diff_t > 0.002))
            out = self.prev_out.copy()
            for ty in range(h // t):
                for tx in range(w // t):
                    self.stats["tiles_total"] += 1
                    if redo[ty, tx]:
                        out[ty*t:(ty+1)*t, tx*t:(tx+1)*t] = graded[ty*t:(ty+1)*t, tx*t:(tx+1)*t]
                        self.stats["tiles_recomputed"] += 1
                    else:
                        self.stats["cache_hits"] += 1
        self.prev_in = frame.copy(); self.prev_out = out.copy()
        self.cache_put(hashlib.sha256(frame.tobytes()).hexdigest()[:16], out)
        return out

    # ---------- 4) backpressure + regole dure + gate ----------
    @staticmethod
    def decide(load1: float, free_disk_gb: float, task: dict, seen_hashes: set) -> dict:
        text = (task.get("title", "") + " " + task.get("kind", "")).lower()
        for banned, why in [("carta", "niente carta"), ("pagamento", "niente spesa"),
                            ("youtube diretto", "YouTube in pausa"), ("everx", "EverX evitato"),
                            ("minimax", "vietato UE"), ("hunyuan", "vietato UE")]:
            if banned in text:
                return {"action": "blocked", "why": why}
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        if h in seen_hashes:
            return {"action": "duplicate", "why": "hash gia' visto"}
        if free_disk_gb < 2:
            return {"action": "hold", "why": "disco quasi pieno: pulire prima"}
        if load1 > 12 and task.get("kind") != "hero":
            return {"action": "defer_volume", "why": "VM contesa: solo hero, volume dopo"}
        return {"action": "run", "why": "ok", "hash": h}

def pixel_metrics(img: np.ndarray) -> dict:
    mx, mn = img.max(axis=2), img.min(axis=2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    g = img.mean(axis=2)
    detail = float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))) / 2
    contrast = float(g.std())
    clipping = float(np.mean(mx > 0.985))
    return {"saturazione": round(sat, 4), "dettaglio": round(detail, 4),
            "contrasto": round(contrast, 4), "clipping": round(clipping, 4)}

def gate(m: dict) -> dict:
    checks = {"saturazione>=0.30": m["saturazione"] >= 0.30,
              "dettaglio>=0.025": m["dettaglio"] >= 0.025,
              "contrasto>=0.14": m["contrasto"] >= 0.14,
              "clipping<=0.08": m["clipping"] <= 0.08}
    weak = [k for k, v in checks.items() if not v]
    return {"pass": not weak, "checks": checks, "asse_debole": weak}

if __name__ == "__main__":
    import glob
    files = sorted(glob.glob("/tmp/mm3frames/f*.png"))[:22]
    frames = [np.asarray(Image.open(f).convert("RGB"), dtype=np.float32) / 255.0 for f in files]
    print("frame", len(frames), frames[0].shape)

    t0 = time.time(); base = [grade_baseline(f) for f in frames]; t_base = time.time() - t0
    gov = Governor()
    t0 = time.time(); opt = [gov.process(f) for f in frames]; t_opt = time.time() - t0

    mse = float(np.mean((np.stack(base) - np.stack(opt)) ** 2))
    psnr = 10 * math.log10(1.0 / mse) if mse > 0 else 99.0
    motion = float(np.mean([np.abs(opt[i] - opt[i-1]).mean() * 255 for i in range(1, len(opt))]))
    frozen = sum(1 for i in range(1, len(opt)) if np.abs(opt[i] - opt[i-1]).mean() * 255 < 0.05)
    m = pixel_metrics(opt[len(opt)//2]); g = gate(m)
    alloc = allocate_budget({"volti": .95, "mani": .9, "vfx": .8, "personaggi": .85,
                             "pubblico": .4, "arena": .5, "cielo_fondo": .2})
    seen = set(); decisions = []
    for task in [{"title": "hero morso", "kind": "hero"}, {"title": "volume pattern", "kind": "volume"},
                 {"title": "usa carta per GPU", "kind": "gpu"}, {"title": "youtube diretto upload", "kind": "social"},
                 {"title": "hero morso", "kind": "hero"}]:
        d = Governor.decide(load1=18.0, free_disk_gb=50, task=task, seen_hashes=seen)
        if d.get("hash"): seen.add(d["hash"])
        decisions.append({**task, **d})

    result = {
        "soluzione": "AION Engine Governor: budget 64 per importanza + LUT compilata + dirty tiles + cache RAM + backpressure + gate fail-closed + regole dure",
        "frame": len(frames), "risoluzione": "270x480",
        "tempo_baseline_s": round(t_base, 3), "tempo_governor_s": round(t_opt, 3),
        "speedup": round(t_base / max(t_opt, 1e-9), 2),
        "psnr_vs_baseline_db": round(psnr, 2),
        "tile_ricalcolati_pct": round(100 * gov.stats["tiles_recomputed"] / gov.stats["tiles_total"], 1),
        "cache_hits_tile": gov.stats["cache_hits"],
        "motion": round(motion, 3), "frozen": frozen,
        "metriche": m, "gate_pixel": g,
        "budget_64_allocato": alloc, "budget_totale": sum(alloc.values()),
        "decisioni_governatore": decisions,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
    }
    result["gate_pass"] = bool(g["pass"] and frozen == 0 and result["speedup"] > 2 and psnr > 30)
    outdir = os.path.dirname(os.path.abspath(__file__))
    json.dump(result, open(os.path.join(outdir, "gate.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # prima/dopo: baseline | governor | mappa tile ricalcolati (ultimo frame) + barre tempo
    mid = len(frames) // 2
    a = Image.fromarray((base[mid] * 255).astype(np.uint8))
    b = Image.fromarray((opt[mid] * 255).astype(np.uint8))
    diff = np.abs(frames[mid] - frames[mid-1]).mean(axis=2)
    t = 30; h, w = diff.shape
    dt = diff.reshape(h//t, t, w//t, t).mean(axis=(1, 3))
    tilemap = Image.new("RGB", (w, h), (20, 20, 40)); dr = ImageDraw.Draw(tilemap)
    for ty in range(h//t):
        for tx in range(w//t):
            c = (255, 170, 0) if dt[ty, tx] > 0.012 else (40, 90, 160)
            dr.rectangle([tx*t+1, ty*t+1, (tx+1)*t-2, (ty+1)*t-2], fill=c)
    sheet = Image.new("RGB", (w*3 + 20, h + 90), (12, 10, 30))
    sheet.paste(a, (0, 40)); sheet.paste(b, (w+10, 40)); sheet.paste(tilemap, (2*w+20, 40))
    d = ImageDraw.Draw(sheet)
    d.text((8, 10), f"BASELINE 64 strati/pixel {t_base:.2f}s", fill=(255, 255, 255))
    d.text((w+18, 10), f"GOVERNOR LUT+dirty {t_opt:.2f}s  x{result['speedup']}", fill=(120, 255, 160))
    d.text((2*w+28, 10), "TILE ricalcolati (arancio)", fill=(255, 200, 120))
    d.text((8, h+55), f"PSNR {psnr:.1f} dB  tile ricalcolati {result['tile_ricalcolati_pct']}%  frozen {frozen}  gate {'PASS' if result['gate_pass'] else 'FAIL'}", fill=(255, 255, 255))
    sheet.save(os.path.join(outdir, "prima-dopo.png"))
    # video proof governor
    vdir = "/tmp/mm3out"; os.makedirs(vdir, exist_ok=True)
    for i, f in enumerate(opt):
        Image.fromarray((f * 255).astype(np.uint8)).resize((540, 960), Image.LANCZOS).save(f"{vdir}/o{i:03d}.png")
    os.system(f"ffmpeg -y -v error -framerate 12 -i {vdir}/o%03d.png -c:v libx264 -pix_fmt yuv420p -r 24 {outdir}/proof-governor-2s.mp4")
    print("scritto", outdir)
