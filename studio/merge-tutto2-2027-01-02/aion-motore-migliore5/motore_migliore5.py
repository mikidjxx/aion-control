"""AION MotoreMigliore5 — Adaptive Engine Scheduler (originale, zero dipendenze oltre numpy/Pillow).

Problema reale del motore oggi: ogni agente applica la sua pipeline a piena
risoluzione, con 64 micro-strati ricalcolati per frame, concorrenza non
governata (load VM >30, OOM) e strategie fisse (cache/dirty-tile) anche
quando lo shot le rende inutili.

Soluzione: un unico livello di controllo sopra le pipeline esistenti.
1. PROFILA la macchina (load, RAM libera, core) e lo shot (proxy).
2. SCEGLIE la strategia per shot: compila i 64 strati in LUT, dettaglio a
   mezza risoluzione, dirty-tile SOLO se la frazione sporca e' bassa,
   concorrenza limitata in base al carico, gate proxy prima del full-res.
3. ESEGUE con budget: checkpoint per shot, stima tempo/RAM prima di partire,
   rifiuta configurazioni che sforano (niente OOM a meta' render).
"""
import os, time, json, hashlib
import numpy as np

# ---------- profilo macchina ----------
def profile_machine():
    load1 = os.getloadavg()[0]
    cores = os.cpu_count() or 1
    mem_avail_mb = None
    try:
        with open('/proc/meminfo') as f:
            for line in f:
                if line.startswith('MemAvailable:'):
                    mem_avail_mb = int(line.split()[1]) // 1024
                    break
    except OSError:
        pass
    return {'load1': round(load1, 2), 'cores': cores, 'mem_avail_mb': mem_avail_mb}

def choose_plan(machine, dirty_ratio, frame_px, ram_budget_mb=512):
    """Decisioni deterministiche e loggabili, niente magia."""
    load_per_core = machine['load1'] / max(1, machine['cores'])
    # concorrenza: mai saturare una VM gia' contesa (causa OOM/timeout storici)
    if load_per_core > 2.0:
        workers = 1
    elif load_per_core > 1.0:
        workers = 2
    else:
        workers = min(4, machine['cores'])
    # dirty-tile solo se conviene davvero
    use_dirty = dirty_ratio < 0.45
    # dettaglio: mezza risoluzione se carico alto o frame grande
    detail_scale = 0.5 if (load_per_core > 1.0 or frame_px > 400_000) else 1.0
    # stima RAM: array float32 RGB pieno = px*3*4 byte; baseline ne tiene ~6 vivi,
    # ottimizzato ~2 (LUT uint8 + dettaglio half)
    px = frame_px
    ram_baseline_mb = px * 3 * 4 * 6 / 1e6
    ram_opt_mb = (px * 3 + px * detail_scale**2 * 4) / 1e6
    fits = ram_opt_mb <= ram_budget_mb
    return {
        'workers': workers,
        'use_dirty_tiles': bool(use_dirty),
        'dirty_ratio_misurato': round(float(dirty_ratio), 3),
        'detail_scale': detail_scale,
        'compile_64_strati_in_lut': True,
        'gate_proxy_prima_fullres': True,
        'checkpoint_per_shot': True,
        'ram_stimata_baseline_mb': round(ram_baseline_mb, 1),
        'ram_stimata_ottimizzata_mb': round(ram_opt_mb, 1),
        'ram_budget_mb': ram_budget_mb,
        'entro_budget': bool(fits),
        'load_per_core': round(load_per_core, 2),
    }

# ---------- i 64 micro-strati: definizione unica, due esecuzioni ----------
def _layer_strengths():
    # 8 gruppi x 8 strati, forza decrescente (stesso principio filtri64 Mirko)
    return [0.012 * (1.0 - i / 96.0) for i in range(64)]

def grade_baseline(frame_u8):
    """Esecuzione ingenua attuale: 64 passaggi float32 a piena risoluzione."""
    x = frame_u8.astype(np.float32) / 255.0
    for s in _layer_strengths():
        # micro-curva tonale per strato
        x = x + s * x * (1.0 - x) * (x - 0.5) * 4.0
        x = np.clip(x, 0.0, 1.0)
    # saturazione selettiva
    gray = x.mean(axis=2, keepdims=True)
    x = np.clip(gray + (x - gray) * 1.18, 0.0, 1.0)
    return x

def compile_lut():
    """Compila i 64 strati in una LUT 4096: stessa curva, costo ~zero per frame."""
    xs = np.linspace(0, 1, 4096, dtype=np.float32)
    y = xs.copy()
    for s in _layer_strengths():
        y = y + s * y * (1.0 - y) * (y - 0.5) * 4.0
        y = np.clip(y, 0.0, 1.0)
    # LUT uint8 indicizzata dal valore 0..255 (interpolazione inclusa nel campionamento)
    idx = np.linspace(0, 4095, 256).astype(np.int32)
    return (y[idx] * 255.0 + 0.5).astype(np.uint8)

def _box_blur(gray, r=2):
    # blur separabile via cumsum, niente scipy
    k = 2 * r + 1
    p = np.pad(gray, ((0, 0), (r, r)), mode='edge')
    c = np.cumsum(p, axis=1, dtype=np.float32)
    c = np.pad(c, ((0, 0), (1, 0)))
    horiz = (c[:, k:] - c[:, :-k]) / k
    p = np.pad(horiz, ((r, r), (0, 0)), mode='edge')
    c = np.cumsum(p, axis=0, dtype=np.float32)
    c = np.pad(c, ((1, 0), (0, 0)))
    return (c[k:, :] - c[:-k, :]) / k

def detail_baseline(x_float, amount=0.55):
    gray = x_float.mean(axis=2)
    blur = _box_blur(gray, 2)
    d = (gray - blur) * amount
    return np.clip(x_float + d[:, :, None], 0.0, 1.0)

def grade_optimized(frame_u8, lut, detail_scale=0.5, amount=0.55):
    """LUT uint8 + saturazione fusa + dettaglio a mezza risoluzione."""
    x = lut[frame_u8].astype(np.float32) / 255.0
    gray = x.mean(axis=2, keepdims=True)
    x = np.clip(gray + (x - gray) * 1.18, 0.0, 1.0)
    g = x.mean(axis=2)
    if detail_scale < 1.0:
        small = g[::2, ::2]
        d_small = (small - _box_blur(small, 2)) * amount
        # upsample bilineare 2x (nearest creava blocchi: PSNR 29,6 -> corretto)
        ys = np.linspace(0, d_small.shape[0] - 1, g.shape[0])
        xs = np.linspace(0, d_small.shape[1] - 1, g.shape[1])
        y0 = np.floor(ys).astype(np.int32); x0 = np.floor(xs).astype(np.int32)
        y1 = np.minimum(y0 + 1, d_small.shape[0] - 1)
        x1 = np.minimum(x0 + 1, d_small.shape[1] - 1)
        wy = (ys - y0).astype(np.float32)[:, None]
        wx = (xs - x0).astype(np.float32)[None, :]
        d = (d_small[np.ix_(y0, x0)] * (1 - wy) * (1 - wx) +
             d_small[np.ix_(y0, x1)] * (1 - wy) * wx +
             d_small[np.ix_(y1, x0)] * wy * (1 - wx) +
             d_small[np.ix_(y1, x1)] * wy * wx)
    else:
        d = (g - _box_blur(g, 2)) * amount
    return np.clip(x + d[:, :, None], 0.0, 1.0)

def dirty_ratio(prev_u8, cur_u8, tile=48, thresh=2.0):
    d = np.abs(cur_u8.astype(np.int16) - prev_u8.astype(np.int16)).mean(axis=2)
    h, w = d.shape
    dirty = total = 0
    for y in range(0, h, tile):
        for x0 in range(0, w, tile):
            total += 1
            if d[y:y+tile, x0:x0+tile].mean() > thresh:
                dirty += 1
    return dirty / max(1, total)

def plan_hash(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:16]
