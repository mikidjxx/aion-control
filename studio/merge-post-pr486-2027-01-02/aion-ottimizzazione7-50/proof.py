#!/usr/bin/env python3
"""Proof Ottimizzazione7-50: misura su frame reali fusione-proof-unica."""
import json, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from ottimizzazione7 import (BENCH, metriche, ottimizza_frame,
                             ottimizza_sequenza_tile, piano_66_4)

QUI = Path(__file__).parent
FRAMES = sorted((QUI.parent / "aion-fusione-proof-unica" / "frames").glob("f*.png"))
assert FRAMES, "frame fusione non trovati"
frames = [Image.open(p).convert("RGB") for p in FRAMES]

# --- qualita' pixel su frame centrale ---
centrale = frames[len(frames) // 2]
prima_m, dopo_img = metriche(centrale), ottimizza_frame(centrale)
dopo_m = metriche(dopo_img)
dopo_img.save(QUI / "frame-ottimizzato.png")

# --- velocita': passata piena vs tile-cache (stessa sequenza) ---
def _min_tempo(fn, giri=3):  # min-di-3: contesa VM falserebbe una misura singola
    best = 1e9
    for _ in range(giri):
        t0 = time.perf_counter(); r = fn(); best = min(best, time.perf_counter() - t0)
    return best, r

t_pieno, pieni = _min_tempo(lambda: [ottimizza_frame(f) for f in frames])
t_tile, (tile_out, rielab, totali) = _min_tempo(lambda: ottimizza_sequenza_tile(frames))
speedup = round(t_pieno / max(t_tile, 1e-6), 2)
quota_tile = round(rielab / totali, 3)

piano = piano_66_4()
gate = {
    "modulo": "Ottimizzazione7-50",
    "target_qualita_mirko": 66.4,
    "livello_ora_misurato_barra": piano["livello_ora"],
    "livello_piano_allocazione": piano["livello_piano"],
    "piano_raggiunge_target": piano["livello_piano"] >= 66.4,
    "pixel_prima": prima_m, "pixel_dopo": dopo_m, "benchmark_mecha_cat": BENCH,
    "dettaglio_migliorato": dopo_m["dettaglio"] > prima_m["dettaglio"],
    "clipping_ok": dopo_m["clipping"] <= 0.08,
    "frame_sequenza": len(frames),
    "tempo_passata_piena_s": round(t_pieno, 3),
    "tempo_tile_cache_s": round(t_tile, 3),
    "speedup_tile": speedup,
    "tile_rielaborati": rielab, "tile_totali": totali, "quota_tile_rielaborati": quota_tile,
    "assi_piano": piano["assi"],
    "monitor_film3d": "FAIL finche' forme/acting < 85: 66,4 e' piano allocato, non livello gia' misurato",
    "zero_spend": True, "merge": "nessuno, raggruppato con approvazione Mirko",
}
gate["pass"] = bool(gate["piano_raggiunge_target"] and gate["dettaglio_migliorato"]
                    and gate["clipping_ok"] and speedup > 1.0)
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

# --- prima/dopo visivo: frame + barre assi ora->target piano ---
def font(n):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)
    except OSError: return ImageFont.load_default()

W, H = 1080, 1500
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((40, 30), "OTTIMIZZAZIONE 7/50 — verso 66,4", font=font(40), fill=(255, 205, 40))
d.text((40, 85), f"Livello ora {piano['livello_ora']}  ->  piano {piano['livello_piano']} (target Mirko 66,4)",
       font=font(28), fill=(220, 220, 240))
for i, (im, lab) in enumerate([(centrale, "PRIMA"), (dopo_img, "DOPO 64 strati LUT")]):
    thumb = im.resize((480, 853))
    x = 40 + i * 520
    img.paste(thumb, (x, 140))
    d.text((x, 1005), lab, font=font(26), fill=(255, 205, 40))
d.text((40, 1050), f"dettaglio {prima_m['dettaglio']}->{dopo_m['dettaglio']}  sat {prima_m['saturazione']}->{dopo_m['saturazione']}"
       f"  contr. {prima_m['contrasto']}->{dopo_m['contrasto']}  clip {dopo_m['clipping']}",
       font=font(24), fill=(200, 200, 225))
d.text((40, 1090), f"tile-cache: speedup {speedup}x, tile rielaborati {rielab}/{totali} ({quota_tile:.0%})",
       font=font(24), fill=(200, 200, 225))
y = 1140
for r in piano["assi"]:
    d.text((40, y), f"{r['asse']}: {r['ora']}->{r['target']}", font=font(23), fill=(230, 230, 245))
    d.rounded_rectangle([560, y + 2, 1040, y + 22], 10, fill=(38, 34, 66))
    d.rounded_rectangle([560, y + 2, 560 + 480 * r["target"] / 100, y + 22], 10, fill=(40, 200, 190))
    d.rounded_rectangle([560, y + 2, 560 + 480 * r["ora"] / 100, y + 22], 10, fill=(255, 140, 30))
    y += 42
d.text((40, y + 8), "Arancione=ora, verde=piano. Livello sale solo a proof rimisurata Monitor.",
       font=font(22), fill=(170, 170, 200))
img.save(QUI / "prima-dopo.png")

report = f"""# Ottimizzazione7-50 — ottimizzazione tutto verso qualita' 66,4

Angolo: ottimizzazione **misurata su frame reali** della proof fusa
(`aion-fusione-proof-unica`, {len(frames)} frame), non solo piano.

## Misurato
- Pixel frame centrale: dettaglio {prima_m['dettaglio']} -> **{dopo_m['dettaglio']}**,
  saturazione {prima_m['saturazione']} -> {dopo_m['saturazione']},
  contrasto {prima_m['contrasto']} -> {dopo_m['contrasto']},
  clipping dopo {dopo_m['clipping']} (limite 0,08).
  Benchmark Mecha Cat: dettaglio {BENCH['dettaglio']}, sat {BENCH['saturazione']}, contrasto {BENCH['contrasto']}.
- Velocita': passata piena {t_pieno:.2f}s vs tile-cache {t_tile:.2f}s =
  **speedup {speedup}x**; tile rielaborati {rielab}/{totali} ({quota_tile:.0%}).
- 64 micro-strati compilati in LUT: una passata invece di 64.

## Allocazione assi esatta a 66,4 (da {piano['livello_ora']})
""" + "\n".join(f"- {r['asse']}: {r['ora']}->{r['target']} (peso {r['peso']}, +{r['guadagno_pesato']} pesati) — {r['modulo']}"
                for r in piano["assi"]) + f"""
- Somma guadagni pesati {piano['guadagno_pesato_totale']} = +7,8 -> **{piano['livello_piano']}**.

## Gap onesto
Gate PASS su ottimizzazione pixel/velocita' e piano allocato; **66,4 non e'
ancora livello misurato**: sale solo quando i moduli mappati sono fusi nella
proof unica e il Monitor rimisura. Monitor film-3D resta FAIL (forme/acting < 85).
Zero spend, niente carta, nessun merge: file leggeri nel merge raggruppato
con approvazione Mirko, PNG fuori repo.
"""
(QUI / "report.md").write_text(report)
print(json.dumps({k: gate[k] for k in ("pass", "livello_ora_misurato_barra",
      "livello_piano_allocazione", "pixel_prima", "pixel_dopo", "speedup_tile",
      "quota_tile_rielaborati")}, indent=2, ensure_ascii=False))
