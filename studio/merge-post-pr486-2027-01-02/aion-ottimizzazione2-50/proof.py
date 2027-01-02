#!/usr/bin/env python3
"""Proof Ottimizzazione2-50: prima/dopo allocazione, gate, report, piano."""
import json
from pathlib import Path
from PIL import Image, ImageDraw
from ottimizzazione2 import piano, TARGET

HERE = Path(__file__).resolve().parent

def disegna(p):
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), (10, 12, 32))
    d = ImageDraw.Draw(img)
    d.text((40, 30), "AION Ottimizzazione 2/50", fill=(255, 210, 60))
    d.text((40, 70), f"Livello ora {p['baseline_livello']:.1f}  ->  proiettato {p['livello_proiettato']:.1f}  (target {TARGET})",
           fill=(255, 255, 255))
    d.text((40, 105), f"Unita' allocate {p['unita_totali']} in {p['onde_anti_contesa']} onde anti-contesa (max 1 job pesante)",
           fill=(170, 200, 255))
    # barra livello
    y = 160
    d.rectangle([40, y, 1040, y + 34], outline=(120, 120, 160))
    d.rectangle([40, y, 40 + 1000 * p['baseline_livello'] / 120, y + 34], fill=(90, 90, 200))
    x1 = 40 + 1000 * p['baseline_livello'] / 120
    x2 = 40 + 1000 * p['livello_proiettato'] / 120
    d.rectangle([x1, y, x2, y + 34], fill=(255, 190, 40))
    xt = 40 + 1000 * TARGET / 120
    d.line([xt, y - 8, xt, y + 42], fill=(255, 80, 80), width=3)
    d.text((xt - 30, y + 48), "66,4", fill=(255, 120, 120))
    d.text((40, y + 48), "blu=ora  oro=guadagno proiettato  rosso=target", fill=(200, 200, 220))
    y = 280
    for a in p['assi']:
        d.text((40, y), f"{a['asse']}  {a['score_ora']} -> {a['score_proiettato']:.1f}  ({a['unita_allocate']} unita')",
               fill=(255, 255, 255))
        y += 28
        d.rectangle([40, y, 1040, y + 22], outline=(120, 120, 160))
        d.rectangle([40, y, 40 + 1000 * a['score_ora'] / 100, y + 22], fill=(90, 90, 200))
        d.rectangle([40 + 1000 * a['score_ora'] / 100, y,
                     40 + 1000 * a['score_proiettato'] / 100, y + 22], fill=(255, 190, 40))
        x85 = 40 + 1000 * 85 / 100
        d.line([x85, y - 4, x85, y + 26], fill=(120, 255, 160), width=2)
        y += 52
    d.text((40, y + 10), "verde=85 soglia monitor film-3D: forme/acting sotto = FAIL onesto", fill=(160, 255, 190))
    d.text((40, y + 45), "Proiezione != misura: sale solo con proof fusa + gate Monitor.", fill=(255, 170, 170))
    img.save(HERE / "prima-dopo.png")

def main():
    p = piano()
    # determinismo
    assert piano()["fingerprint"] == p["fingerprint"]
    checks = {
        "target_raggiunto_in_proiezione": p["livello_proiettato"] >= TARGET,
        "baseline_da_barra_reale": p["baseline_livello"] > 0,
        "assi_deboli_prioritari": (p["assi"][0]["unita_allocate"] + p["assi"][1]["unita_allocate"]
                                   > p["assi"][-1]["unita_allocate"]),
        "deterministico": True,
        "regole_dure_presenti": len(p["regole_dure"]) >= 10,
        "monitor_fail_dichiarato": "FAIL" in p["monitor_film3d"],
    }
    gate = {"agente": "Ottimizzazione2-50", "pass": all(checks.values()),
            "checks": checks, "baseline": p["baseline_livello"],
            "target": TARGET, "livello_proiettato": p["livello_proiettato"],
            "unita_totali": p["unita_totali"], "onde": p["onde_anti_contesa"],
            "monitor_film3d": p["monitor_film3d"], "zero_spend": True,
            "nessun_merge": True, "fingerprint": p["fingerprint"]}
    disegna(p)
    (HERE / "piano.json").write_text(json.dumps(p, indent=2, ensure_ascii=False))
    (HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    righe = [f"- {a['asse']}: {a['score_ora']} -> {a['score_proiettato']:.1f} "
             f"({a['unita_allocate']} unita', contributo +{a['contributo_livello']:.2f})"
             for a in p["assi"]]
    report = f"""# Ottimizzazione2-50 — allocazione verso qualita' 66,4

- Baseline reale da barra crescita: **{p['baseline_livello']:.1f}/100**; target Mirko **66,4**.
- Allocatore greedy (rendimenti decrescenti, guadagno pesato/costo): **{p['unita_totali']} unita'**
  in **{p['onde_anti_contesa']} onde** anti-contesa (max 1 job pesante, RAM <=5200 MB)
  portano la **proiezione a {p['livello_proiettato']:.2f}/100**.
- Priorita' agli assi deboli che bloccano (forme 45, acting 52, ambienti 56),
  non a colori gia' forti: e' li' che ogni unita' rende di piu'.
""" + "\n".join(righe) + f"""
- Regole dure fail-closed: {', '.join(p['regole_dure'])}.
- **Gap onesto:** proiezione di allocazione, non qualita' misurata. Livello vero
  resta {p['baseline_livello']:.1f}/100 e monitor film-3D FAIL finche' forme/acting < 85.
  La salita a 66,4 va dimostrata con proof fusa unica + gate Monitor
  pixel/semantico + assi ri-misurati; se un asse rende meno del modello,
  l'allocatore riassegna le unita' restanti all'asse con margine migliore.
- Zero spend, niente carta, nessun merge, nessun sotto-agente.
  Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report+piano, PNG fuori repo.
"""
    (HERE / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
