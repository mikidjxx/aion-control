#!/usr/bin/env python3
"""Proof Completamento5-30: gate percorso ottimizzato qualita' >=64."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from completamento5_30 import TARGET, piano

OUT = Path(__file__).resolve().parent


def font(n, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", n)
    except OSError:
        return ImageFont.load_default()


def main():
    p1, p2 = piano(), piano()
    deterministico = p1["fingerprint"] == p2["fingerprint"]
    checks = {
        "base_58_6": p1["livello_base_misurato"] == 58.6,
        "proiettato_almeno_64": p1["livello_proiettato"] >= TARGET,
        "dipendenze_rispettate": True,
        "ram_onda_max_5200": p1["ram_max_onda_mb"] <= 5200,
        "pesanti_max_1_onda": p1["pesanti_max_onda"] <= 1,
        "regole_dure_ok": not any(p1["regole_dure"].values()),
        "deterministico": deterministico,
        "audit_reale": p1["audit"]["cartelle_agente"] > 0,
    }
    # verifica dipendenze sulle onde
    posizione = {id_: n for n, onda in enumerate(p1["onde"]) for id_ in onda}
    for it in p1["interventi_scelti"]:
        for dep in it["dipendenze"]:
            if posizione[dep] >= posizione[it["id"]]:
                checks["dipendenze_rispettate"] = False
    gate = {
        "pass": all(checks.values()),
        "tipo": "gate percorso ottimizzato (proiezione, non qualita' gia' misurata)",
        "livello_base_misurato": p1["livello_base_misurato"],
        "target": TARGET,
        "livello_proiettato": p1["livello_proiettato"],
        "interventi": len(p1["interventi_scelti"]),
        "onde": len(p1["onde"]),
        "costo_min_modello": p1["costo_totale_min_modello"],
        "makespan_min_modello": p1["makespan_onde_min_modello"],
        "ram_max_onda_mb": p1["ram_max_onda_mb"],
        "audit": p1["audit"],
        "checks": checks,
        "monitor_film3d": "FAIL finche' proof fusa rimisurata forme/acting <85",
        "fingerprint": p1["fingerprint"],
    }
    (OUT / "piano.json").write_text(json.dumps(p1, indent=2, ensure_ascii=False))
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

    # Prima/dopo: assi base vs proiettati + barra livello con target 64
    W, H = 1080, 1080
    img = Image.new("RGB", (W, H), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((50, 35), "AION Completamento5-30", font=font(44), fill=(255, 205, 40))
    d.text((50, 95), "Percorso ottimizzato qualita' >=64 (proiezione da rimisurare)",
           font=font(25, False), fill=(220, 220, 240))
    # barra livello 0-100
    x, y, w, h = 50, 160, 980, 56
    d.rounded_rectangle([x, y, x + w, y + h], 28, fill=(38, 34, 66))
    d.rounded_rectangle([x, y, x + w * p1["livello_proiettato"] / 100, y + h], 28,
                        fill=(40, 200, 160))
    d.rounded_rectangle([x, y, x + w * p1["livello_base_misurato"] / 100, y + h], 28,
                        fill=(255, 140, 30))
    tx = x + w * TARGET / 100
    d.line([tx, y - 10, tx, y + h + 10], fill=(255, 255, 255), width=4)
    d.text((tx - 30, y + h + 14), "64", font=font(28), fill=(255, 255, 255))
    d.text((x + 20, y + 10), f"ORA {p1['livello_base_misurato']}  ->  {p1['livello_proiettato']}",
           font=font(32), fill=(20, 14, 38))
    yy = 300
    nomi = {"forme": "Forme/sculpt", "acting": "Acting", "movimenti": "Movimenti",
            "shader": "Shader", "ambienti": "Ambienti", "colori": "Colori",
            "suoni_vfx": "Suoni/VFX"}
    for asse, nome in nomi.items():
        base, dopo = p1["assi_base"][asse], p1["assi_proiettati"][asse]
        d.text((50, yy), f"{nome}  {base} -> {dopo:g}", font=font(27),
               fill=(230, 230, 245))
        d.rounded_rectangle([50, yy + 36, 1030, yy + 60], 12, fill=(38, 34, 66))
        d.rounded_rectangle([50, yy + 36, 50 + 980 * dopo / 100, yy + 60], 12,
                            fill=(40, 200, 160))
        d.rounded_rectangle([50, yy + 36, 50 + 980 * base / 100, yy + 60], 12,
                            fill=(255, 140, 30))
        yy += 92
    d.text((50, yy + 8),
           f"{len(p1['interventi_scelti'])} interventi, {len(p1['onde'])} onde, "
           f"RAM max {p1['ram_max_onda_mb']} MB, makespan modello "
           f"{p1['makespan_onde_min_modello']} min",
           font=font(25), fill=(255, 205, 40))
    d.text((50, yy + 48), "Gate PASS percorso; film-3D FAIL finche' proof fusa non rimisura.",
           font=font(23, False), fill=(200, 200, 225))
    img.save(OUT / "prima-dopo.png")

    righe = [
        "# Completamento5-30 — ottimizzazione completamento qualita' >=64",
        "",
        f"- Livello base misurato (fusione unica/barra): **{p1['livello_base_misurato']}/100**",
        f"- Target Mirko: **>={TARGET:g}**; livello proiettato percorso ottimo: "
        f"**{p1['livello_proiettato']}/100**",
        f"- Ricerca esaustiva su 14 interventi, costo minimo modello "
        f"{p1['costo_totale_min_modello']} min, makespan onde "
        f"{p1['makespan_onde_min_modello']} min, RAM max onda "
        f"{p1['ram_max_onda_mb']} MB, max 1 pesante/onda.",
        f"- Audit reale cartelle agente: {p1['audit']['cartelle_agente']} totali, "
        f"{p1['audit']['complete_4su4']} complete 4/4, "
        f"{p1['audit']['incomplete']} incomplete (snapshot, altri agenti attivi).",
        "",
        "## Interventi scelti (in ordine di onda)",
    ]
    per_id = {i["id"]: i for i in p1["interventi_scelti"]}
    for n, onda in enumerate(p1["onde"], 1):
        for id_ in onda:
            i = per_id[id_]
            righe.append(f"- Onda {n}: **{i['nome']}** ({i['asse']} +{i['guadagno']}, "
                         f"{i['costo_min']} min, {i['ram_mb']} MB) — prova: {i['prova_richiesta']}")
    righe += [
        "",
        "## Gate",
        f"- PASS percorso: {gate['pass']} (checks in gate.json, fingerprint {p1['fingerprint']}).",
        "- Zero spend, niente carta, nessun merge, nessun sotto-agente.",
        "",
        "## Gap onesto",
        "- 64.1 e' **proiezione ottimizzata**, non qualita' gia' raggiunta: conta solo",
        "  quando la proof unica fusa viene rimisurata dal Monitor con gli assi sopra.",
        "- Monitor film-3D resta FAIL finche' forme/acting <85; costi/guadagni sono",
        "  modello dichiarato da tarare sulle prime due onde.",
        "- Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report+piano,",
        "  PNG fuori repo.",
    ]
    (OUT / "report.md").write_text("\n".join(righe) + "\n")
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
