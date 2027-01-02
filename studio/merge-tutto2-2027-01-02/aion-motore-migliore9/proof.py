"""Proof MotoreMigliore9: Shot Compiler vs baseline naive, stessi pixel."""
import copy
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from motore_migliore9 import SHOT_OK, ShotCompiler, naive_run, resource_guard

HERE = Path(__file__).parent
base = np.asarray(Image.open(HERE / "base-frame.png").convert("RGB"))
params = {"grade_strength": 0.8, "detail_strength": 0.9,
          "vignette_strength": 0.7, "ember_seed": 7, "ember_count": 140}

compiler = ShotCompiler()
out1, run1 = compiler.compile_and_run(SHOT_OK, base, params)
out2, run2 = compiler.compile_and_run(SHOT_OK, base, params)  # identico
p_vig = {**params, "vignette_strength": 0.4}
out3, run3 = compiler.compile_and_run(SHOT_OK, base, p_vig)   # 1 parametro
p_emb = {**p_vig, "ember_seed": 99}
out4, run4 = compiler.compile_and_run(SHOT_OK, base, p_emb)   # seed VFX

naive_out, naive = naive_run(SHOT_OK, base, params)
mae = float(np.abs(out1.astype(np.float32) - naive_out.astype(np.float32)).mean())

bad = copy.deepcopy(SHOT_OK)
bad.update({"megalodon_count": 2, "rival_side": "left",
            "rival_height_m": 3.0, "text_in_scene": True})
t0 = time.perf_counter()
_, rejected = compiler.compile_and_run(bad, base, params)
reject_s = time.perf_counter() - t0
_, naive_bad = naive_run(bad, base, params)

guard = resource_guard()
m = run1["metrics"]
checks = {
    "run1_esegue_7_nodi": len(run1["executed"]) == 7,
    "run2_identico_0_nodi": run2["executed"] == [] and len(run2["cached"]) == 7,
    "cambio_vignetta_solo_valle_2_nodi": run3["executed"] == ["composite", "metrics"],
    "cambio_seed_vfx_3_nodi": run4["executed"] == ["embers", "composite", "metrics"],
    "pixel_identici_al_naive_mae0": mae == 0.0,
    "manifest_deterministico": run1["manifest_hash"] == run2["manifest_hash"],
    "budget_esattamente_64": sum(run1["budget64"].values()) == 64,
    "shot_invalido_respinto_0_nodi": rejected["rejected"] and rejected["executed"] == [],
    "naive_spreca_render_su_invalido": len(naive_bad["executed"]) == 7 and naive_bad["rejected"],
    "gate_pixel_monitor": m["saturation"] >= 0.30 and m["detail_gradient"] >= 0.025
                          and m["contrast_std"] >= 0.14,
}
gate = {
    "agent": "MotoreMigliore9",
    "solution": "Shot Compiler unico: contratto fail-fast + DAG incrementale cache-hash + budget 64 + guardia risorse",
    "checks": checks,
    "pass": all(checks.values()),
    "metrics_output": m,
    "benchmark_mechacat": {"saturation": 0.337, "detail_gradient": 0.0562, "contrast": 0.155},
    "run1": {k: run1[k] for k in ("executed", "cached", "budget64", "manifest_hash", "seconds")},
    "run2_identical": {k: run2[k] for k in ("executed", "cached", "seconds")},
    "run3_vignette_change": {k: run3[k] for k in ("executed", "cached", "seconds")},
    "run4_ember_seed_change": {k: run4[k] for k in ("executed", "cached", "seconds")},
    "naive": {"executed": naive["executed"], "seconds": naive["seconds"], "mae_vs_compiler": mae},
    "invalid_shot": {"compiler_errors": rejected["errors"], "compiler_seconds": reject_s,
                     "compiler_nodes": 0, "naive_nodes_wasted": len(naive_bad["executed"]),
                     "naive_seconds_wasted": naive_bad["seconds"]},
    "resource_guard": guard,
    "honest_gap": "Compilatore/orchestrazione: non crea sculpt/acting. Monitor semantico film-3D resta FAIL finche' le plate sono mesh primitive.",
}
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo
sheet = Image.new("RGB", (540, 508), (18, 16, 38))
sheet.paste(Image.fromarray(base), (0, 28))
sheet.paste(Image.fromarray(out1), (270, 28))
d = ImageDraw.Draw(sheet)
d.text((8, 8), "PRIMA: moduli scollegati, tutto ri-renderizzato", fill=(255, 220, 120))
d.text((278, 8), "DOPO: Shot Compiler, stessi pixel, cache DAG", fill=(140, 255, 190))
sheet.save(HERE / "prima-dopo.png")

report = f"""# MotoreMigliore9 — far funzionare meglio il motore

## Diagnosi
Il motore non e' debole per mancanza di moduli: e' debole perche' i moduli
sono scollegati. Ogni proof ri-renderizza tutto da zero, gli errori di
identita'/scala/camera si scoprono a fine pipeline, e sotto contesa VM
(load {guard['load1']}, RAM libera {guard['mem_available_mb']} MB) i render
pesanti paralleli vanno in OOM. Piu' agenti senza un compilatore comune
moltiplicano il lavoro sprecato, non la qualita'.

## Soluzione: AION Shot Compiler unico
1. **Contratto shot dichiarativo + validazione fail-fast** — invarianti
   Aion sx 2,6m / rivale dx 4,2m scala 1,615, 1 megalodonte, 1 dente oro,
   solo occhio destro rivale rosso, niente testo, 1 movimento camera,
   margini >=24px, audio -14 LUFS: controllati PRIMA del render.
2. **DAG incrementale con cache per hash di contenuto** — run identico
   0 nodi rieseguiti; cambiare la vignetta riesegue 2 nodi su 7;
   cambiare il seed VFX 3 su 7. Dirty-propagation, non re-render totale.
3. **Budget precisione 64 micro-strati** per zona (regola Mirko 64, non 7):
   {run1['budget64']} = 64 esatti.
4. **Guardia risorse** — legge load/RAM reali, sotto contesa seriale +
   proxy preview, stage pesanti mai in parallelo (regola anti-OOM).
   Decisione in questa proof: {guard['mode']}, workers {guard['workers']}.

## Misure (proof su frame arena reale 270x480)
- Run1 compiler: {len(run1['executed'])} nodi, {run1['seconds']:.3f}s
- Run2 identico: {len(run2['executed'])} nodi eseguiti, {len(run2['cached'])} da cache, {run2['seconds']:.4f}s
- Cambio vignetta: eseguiti {run3['executed']}
- Cambio seed braci: eseguiti {run4['executed']}
- Pixel compiler vs naive: MAE {mae} (identici, zero perdita qualita')
- Shot invalido (2 megalodonti, rivale a sinistra, scala errata, testo):
  compiler lo respinge in {reject_s*1000:.1f}ms con 0 nodi;
  baseline naive spreca {len(naive_bad['executed'])} nodi e {naive_bad['seconds']:.3f}s prima di accorgersene
- Output gate pixel: saturazione {m['saturation']}, dettaglio {m['detail_gradient']},
  contrasto {m['contrast_std']} (benchmark Mecha Cat 0,337 / 0,0562 / 0,155)
- Manifest deterministico: hash {run1['manifest_hash']} identico tra run

## Gate: {'PASS' if gate['pass'] else 'FAIL'} {sum(checks.values())}/{len(checks)}

## Gap onesto
E' il sistema nervoso del motore, non il muscolo: non crea sculpt, rig o
acting nuovi. Monitor semantico film-3D resta FAIL finche' le plate sono
mesh primitive. Il valore: ogni modulo esistente (Godot, Blender, Flow,
filtri 64, VFX, librerie) diventa un nodo dello stesso DAG con contratto
e cache, quindi il lavoro degli agenti si compone invece di ricominciare.
Prossimo passo: registrare gli stage reali come nodi, cache su disco
content-addressed, coda dell'agente indipendente che legge il manifest.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report.
"""
(HERE / "report.md").write_text(report)
print(json.dumps({"pass": gate["pass"], "checks": checks, "metrics": m,
                  "run1_s": round(run1["seconds"], 3), "run2_s": round(run2["seconds"], 4),
                  "reject_ms": round(reject_s * 1000, 1),
                  "naive_bad_s": round(naive_bad["seconds"], 3), "guard": guard}, indent=2))
