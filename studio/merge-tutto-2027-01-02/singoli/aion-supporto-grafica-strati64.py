#!/usr/bin/env python3
"""Supporto Grafica AION: precisione filtri a 64 strati tonali.

Confronta 7 vs 64 strati con la stessa correzione totale target:
curva tonale, saturazione selettiva, split-tone e dettaglio locale.
I 64 strati non aggiungono forza bruta: campionano la correzione in
micro-bande sovrapposte, riducendo errore di curva, salti di derivata
(banding) e clipping. Accumulo float32 + dither ordinato finale.
"""
import json, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path.home() / "workspace/your_files"
SRC = ROOT / "aion-graficasup4-ambienti-profondita-dopo.png"
OUT_IMG = ROOT / "aion-supporto-grafica-strati64-prima-dopo.png"
OUT_GATE = ROOT / "aion-supporto-grafica-strati64-gate.json"
OUT_REPORT = ROOT / "aion-supporto-grafica-strati64-report.md"

def target_curve(x):
    x = np.clip(x, 0, 1)
    # Ombre sollevate, contrasto ai medi, rolloff alte luci; estremi fissi.
    return np.clip(x + 0.030*np.sin(2*np.pi*x)*np.sin(np.pi*x)
                   + 0.035*x*(1-x)**2 - 0.020*x**2*(1-x), 0, 1)

def strata_weights(lum, n):
    centers = np.linspace(0, 1, n, dtype=np.float32)
    width = 2.0 / max(n - 1, 1)
    w = np.maximum(0, 1 - np.abs(lum[..., None] - centers) / width).astype(np.float32)
    w /= np.maximum(w.sum(axis=2, keepdims=True), 1e-8)
    return centers, w

def apply_strata(img, n):
    """img float32 HxWx3 in [0,1]. Ritorna immagine corretta float32.

    Precisione 64 strati senza costo per-pixel: le correzioni degli strati
    sono precalcolate in una LUT luminanza a 4096 livelli e poi mappate.
    Stessa matematica, niente tensore HxWx64 in RAM.
    """
    lum = (img @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).astype(np.float32)
    centers = np.linspace(0, 1, n, dtype=np.float32)
    delta = (target_curve(centers) - centers).astype(np.float32)
    sat_gain = (0.22*np.sin(np.pi*centers)).astype(np.float32)
    shadow_tint = np.array([0.010, 0.004, 0.030], dtype=np.float32)
    high_tint = np.array([0.030, 0.016, -0.012], dtype=np.float32)
    tint = ((1-centers)[:, None]**2 * shadow_tint + centers[:, None]**2 * high_tint).astype(np.float32)
    lut_x = np.linspace(0, 1, 4096, dtype=np.float32)
    _, lw = strata_weights(lut_x[:, None], n)
    lw = lw[:, 0, :]
    lut_d = lw @ delta
    lut_s = lw @ sat_gain
    lut_t = lw @ tint
    idx = np.clip((lum * 4095).astype(np.int32), 0, 4095)
    d = lut_d[idx][..., None]
    s = lut_s[idx][..., None]
    t = lut_t[idx]
    out = img + d
    gray = (out @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32))[..., None]
    out = gray + (out - gray) * (1 + s) + t
    # Dettaglio locale identico per 7 e 64: confronto equo sulla precisione.
    blur = np.asarray(Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(2)), dtype=np.float32) / 255
    out = out + 0.16 * (out - blur)
    return out.astype(np.float32)

def curve_error(n):
    x = np.linspace(0, 1, 8192, dtype=np.float32)
    centers, w = strata_weights(x[:, None], n)
    approx = x + (w[:, 0, :] @ (target_curve(centers) - centers).astype(np.float32))
    err = np.abs(approx - target_curve(x))
    deriv = np.gradient(approx, x)
    jump = np.max(np.abs(np.diff(deriv)))
    return float(err.mean()), float(err.max()), float(jump)

def metrics(img):
    c = np.clip(img, 0, 1)
    mx, mn = c.max(axis=2), c.min(axis=2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    lum = c @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    grad = float(np.mean(np.abs(np.diff(lum, axis=1))) + np.mean(np.abs(np.diff(lum, axis=0)))) / 2
    clip = float(np.mean((img <= 0) | (img >= 1)) * 100)
    return {"saturazione": round(sat,4), "contrasto_std": round(float(lum.std()),4),
            "dettaglio_gradiente": round(grad,5), "clipping_pct": round(clip,3)}

def to_u8(img):
    # Dither ordinato Bayer 4x4: quantizzazione senza contour netti.
    bayer = (np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]], dtype=np.float32)+0.5)/16 - 0.5
    h, w = img.shape[:2]
    d = np.tile(bayer, (h//4+1, w//4+1))[:h, :w][..., None] / 255
    return (np.clip(img + d, 0, 1) * 255).astype(np.uint8)

def main():
    src = Image.open(SRC).convert("RGB").resize((540, 960), Image.LANCZOS)
    img = np.asarray(src, dtype=np.float32) / 255
    results = {}
    panels = [("PRIMA", src)]
    for n in (7, 64):
        t0 = time.perf_counter()
        out = apply_strata(img, n)
        dt = time.perf_counter() - t0
        mae, maxerr, jump = curve_error(n)
        results[str(n)] = {**metrics(out), "errore_curva_mae": round(mae,6),
                           "errore_curva_max": round(maxerr,6),
                           "salto_derivata_max": round(jump,4),
                           "tempo_s": round(dt,3)}
        panels.append((f"{n} STRATI", Image.fromarray(to_u8(out))))
    # Proof 3 pannelli con etichette fuori scena.
    W, H, bar = 540, 960, 44
    sheet = Image.new("RGB", (W*3, H+bar), (16, 14, 32))
    dr = ImageDraw.Draw(sheet)
    for i, (label, p) in enumerate(panels):
        sheet.paste(p, (i*W, bar))
        dr.text((i*W+18, 14), label, fill=(255, 210, 80))
    sheet.save(OUT_IMG, optimize=True)
    r7, r64 = results["7"], results["64"]
    checks = {
        "errore_curva_64_almeno_5x_minore": r64["errore_curva_max"] * 5 <= r7["errore_curva_max"],
        "salto_derivata_64_minore": r64["salto_derivata_max"] < r7["salto_derivata_max"],
        "clipping_64_non_peggio": r64["clipping_pct"] <= r7["clipping_pct"] + 0.5,
        "dettaglio_64_preservato": r64["dettaglio_gradiente"] >= r7["dettaglio_gradiente"] * 0.98,
        "saturazione_64_in_range": 0.30 <= r64["saturazione"] <= 0.75,
    }
    gate = {"supporto": "grafica strati precisione", "strati_confrontati": [7, 64],
            "metodo": "64 micro-bande tonali sovrapposte float32, stessa correzione totale, dither Bayer",
            "risultati": results, "checks": checks,
            "gate": "PASS" if all(checks.values()) else "FAIL",
            "gap_onesto": "precisione filtri vera e misurata; non trasforma mesh primitive/2.5D in film-3D, serve applicare stack in scena Godot/Blender e su clip con coerenza temporale"}
    OUT_GATE.write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    OUT_REPORT.write_text(
        "# Supporto Grafica — filtri a 64 strati\n\n"
        f"Gate **{gate['gate']}**. Stessa correzione totale, 7 vs 64 micro-bande tonali sovrapposte, accumulo float32, dither Bayer finale.\n\n"
        f"- Errore curva max: 7 strati {r7['errore_curva_max']} → 64 strati {r64['errore_curva_max']}\n"
        f"- Salto derivata (banding): {r7['salto_derivata_max']} → {r64['salto_derivata_max']}\n"
        f"- Dettaglio gradiente: {r7['dettaglio_gradiente']} → {r64['dettaglio_gradiente']}\n"
        f"- Saturazione: {r7['saturazione']} → {r64['saturazione']}; clipping {r7['clipping_pct']}% → {r64['clipping_pct']}%\n"
        f"- Tempo CPU frame 540x960: 7 strati {r7['tempo_s']}s, 64 strati {r64['tempo_s']}s\n\n"
        "Regola motore: 64 strati per precisione, non per forza. Ogni strato corregge una micro-banda "
        "(luce, colore, split-tone) con peso triangolare normalizzato; dettaglio locale separato e dosato. "
        "Gap onesto: proof su frame 2.5D, non film-3D; prossimo passo stack in scena e coerenza temporale su clip.\n")
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
