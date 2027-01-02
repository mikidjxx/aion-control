#!/usr/bin/env python3
"""Gate camera automatico AION arena — pronto da integrare nel motore.

Uso:
  python3 aion-agente2-camera-gate.py [--manifest MANIFEST.json] [--out REPORT.json]

Manifest: lista di asset con osservazioni per frame/pannello (boxes da
object-index pass Blender/Godot quando disponibili):
  {"file": "...png", "tipo": "frame|contact", "shot": 2|null,
   "soggetti_richiesti": ["aion","rivale"], "boxes": {"aion":[x0,y0,x1,y1]|null,...},
   "megalodonte_max_per_pannello": 1, "duplicati": false, "asse_ok": true,
   "testo_in_scena": false, "occlusione_fg_frac": 0.06, "note": "..."}

Regole (spec aion-agente2-camera-render-spec.json v2):
  file esistente >0 byte; soggetti richiesti visibili (box non nullo, h>0);
  asse Aion sinistra / rivale destra (centri box o flag); scala pari-Z
  rivale/Aion = 1.615 +-15% quando entrambi i box sono presenti;
  megalodonte <=1 per pannello; nessun duplicato; nessun testo;
  occlusione foreground <=0.20. Contact/collage: ammessi solo come audit
  visivo, mai come prova px (serve frame singolo) -> warning, non pass px.
Exit: 0 tutti pass, 2 almeno un fail.
"""
import argparse, json, os, sys

YF = os.path.expanduser("~/workspace/your_files")
SCALA_TARGET, TOL, FG_MAX = 4.2 / 2.6, 0.15, 0.20

def audit_asset(a):
    path = a["file"] if os.path.isabs(a["file"]) else os.path.join(YF, a["file"])
    checks, warnings = {}, []
    checks["file_ok"] = os.path.exists(path) and os.path.getsize(path) > 0
    if checks["file_ok"]:
        try:
            from PIL import Image
            a["_risoluzione"] = list(Image.open(path).size)
        except Exception:
            a["_risoluzione"] = None
    boxes = a.get("boxes") or {}
    for nome in a.get("soggetti_richiesti", []):
        b = boxes.get(nome)
        checks[f"soggetto_{nome}_visibile"] = bool(b) and (b[3] - b[1]) > 0
    if boxes.get("aion") and boxes.get("rivale"):
        ca = (boxes["aion"][0] + boxes["aion"][2]) / 2
        cr = (boxes["rivale"][0] + boxes["rivale"][2]) / 2
        checks["asse_aion_sx_rivale_dx"] = ca < cr
        ha, hr = boxes["aion"][3] - boxes["aion"][1], boxes["rivale"][3] - boxes["rivale"][1]
        if a.get("pari_z", True) and ha > 0:
            ratio = hr / ha
            a["_scala_misurata"] = round(ratio, 3)
            checks["scala_1_615_tol15"] = abs(ratio - SCALA_TARGET) / SCALA_TARGET <= TOL
    elif "asse_ok" in a:
        checks["asse_aion_sx_rivale_dx"] = bool(a["asse_ok"])
    if "megalodonte_max_per_pannello" in a:
        checks["megalodonte_max_1"] = a["megalodonte_max_per_pannello"] <= 1
    if "duplicati" in a:
        checks["nessun_duplicato"] = not a["duplicati"]
    if "testo_in_scena" in a:
        checks["nessun_testo"] = not a["testo_in_scena"]
    if "occlusione_fg_frac" in a:
        checks["occlusione_fg_le_20pct"] = a["occlusione_fg_frac"] <= FG_MAX
    if a.get("tipo") == "contact":
        warnings.append("contact/collage: audit visivo ok, prova px richiede frame singoli con boxes")
    a["checks"] = checks
    a["warnings"] = warnings
    a["pass"] = all(checks.values()) if checks else False
    return a

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=f"{YF}/aion-agente2-camera-audit-manifest.json")
    ap.add_argument("--out", default=f"{YF}/aion-agente2-camera-audit-report.json")
    args = ap.parse_args()
    assets = [audit_asset(a) for a in json.load(open(args.manifest))]
    report = {"gate": "camera-arena-v2", "asset_totali": len(assets),
              "pass": sum(a["pass"] for a in assets),
              "fail": sum(not a["pass"] for a in assets), "asset": assets}
    json.dump(report, open(args.out, "w"), indent=1, ensure_ascii=False)
    for a in assets:
        ko = [k for k, v in a["checks"].items() if not v]
        print(("PASS " if a["pass"] else "FAIL "), a["file"], a.get("_risoluzione"),
              ("KO:" + ",".join(ko)) if ko else "", "|", a.get("note", ""))
    print(f"GATE {report['pass']}/{report['asset_totali']} pass -> {args.out}")
    sys.exit(0 if report["fail"] == 0 else 2)
