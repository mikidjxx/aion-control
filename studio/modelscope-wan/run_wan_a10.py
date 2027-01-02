#!/usr/bin/env python3
"""AION Wan 2.2 su GPU 24GB (A10/3090/4090) — runner notebook, zero spend.

Uso lecito: PC Mirko / EverX / ZeroGPU / qualunque GPU commerciale.
ModelScope free compute: SOLO test interno non commerciale (termini .cn mainland).
Setup pesi/dipendenze su CPU gratis PRIMA di accendere la GPU; spegnere la GPU
subito dopo la generazione: la quota 36h si consuma a istanza accesa.

Esempio (ComfyUI gia' avviato su :8188, workflow in workflows/):
  python run_wan_a10.py --shot 4 --comfy http://127.0.0.1:8188
Senza --comfy fa solo dry-run di validazione (gate locale, nessuna GPU).
"""
import argparse, json, pathlib, sys, urllib.request

BASE = pathlib.Path(__file__).resolve().parent
SHOTS = {1: "comfy-shot1-faceoff.json", 2: "comfy-shot2-slam-dodge.json",
         3: "comfy-shot3-golden-roar.json", 4: "comfy-shot4-giant-bite.json",
         5: "comfy-shot5-victory-breach.json"}
ORDER = [4, 3, 2, 1, 5]  # morso, ruggito, slam, face-off, vittoria

def load(shot):
    p = BASE / "workflows" / SHOTS[shot]
    d = json.loads(p.read_text())
    meta = d.pop("_aion_meta", {})
    return meta, d

def validate(shot):
    meta, wf = load(shot)
    img = BASE / meta.get("input_image", "")
    assert img.exists(), f"input mancante: {img}"
    text = json.dumps(wf).lower()
    for must in ("gold tooth", "gazelle", "left eye missing", "megalodon"):
        assert must in text, f"vincolo identita' assente shot{shot}: {must}"
    samplers = [n for n in wf.values() if isinstance(n, dict)
                and n.get("class_type", "").startswith("KSampler")]
    assert samplers, f"nessun sampler shot{shot}"
    return meta, wf

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", type=int, choices=SHOTS, default=4)
    ap.add_argument("--comfy", default="", help="URL ComfyUI; vuoto = dry-run gate")
    a = ap.parse_args()
    for s in ORDER:
        meta, _ = validate(s)
        print(f"gate shot{s} {meta.get('slug')}: OK input={meta.get('input_image')}")
    meta, wf = validate(a.shot)
    if not a.comfy:
        print(f"DRY-RUN OK shot{a.shot}: nessuna GPU accesa, zero quota consumata.")
        return 0
    body = json.dumps({"prompt": wf}).encode()
    req = urllib.request.Request(a.comfy.rstrip("/") + "/prompt", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.read().decode()[:500])
    print("Inviato. Scarica l'MP4, QA contact sheet, POI shot successivo. Spegni la GPU.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
