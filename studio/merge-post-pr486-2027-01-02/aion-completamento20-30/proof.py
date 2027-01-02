#!/usr/bin/env python3
"""Proof Completamento20-30: audit reale + piano verso 64 + ottimizzazione
64 micro-strati su frame vero SaltoQualita1. Genera prima-dopo.png,
gate.json, piano.json, report.md nella stessa cartella."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import completamento20_30 as C

OUT = Path(__file__).parent
FRAME = C.ROOT / "aion-salto-qualita1/frames_post/f009.png"
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE_MONITOR = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}


def font(n):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    audit = C.audit_cartelle()
    piano = C.piano_completamento(audit)
    liv_ora = C.livello()
    liv_obj, assi_obj = C.livello_obiettivo()

    x = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float64) / 255.0
    prima = C.metriche(x)
    y, passo_max = C.ottimizza_64(x.copy())
    dopo = C.metriche(y)

    # prima/dopo: frame prima | dopo ottimizzazione 64 strati, etichette fuori scena
    a = Image.open(FRAME).convert("RGB").resize((405, 720))
    b = Image.fromarray((y * 255).astype(np.uint8)).resize((405, 720))
    img = Image.new("RGB", (830, 800), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((20, 18), f"PRIMA det {prima['dettaglio']:.4f}",
           font=font(26), fill=(220, 220, 240))
    d.text((435, 18), f"DOPO 64 strati det {dopo['dettaglio']:.4f}",
           font=font(26), fill=(255, 205, 40))
    img.paste(a, (10, 60)); img.paste(b, (415, 60))
    img.save(OUT / "prima-dopo.png")

    trappole = ["paga con carta", "upload youtube diretto", "everxcloud",
                "minimax h3", "hunyuan", "kaggle pubblicabile"]
    checks = {
        "audit_cartelle_reali": audit["totale"] > 200,
        "piano_copre_tutti_i_pezzi_mancanti": len(piano["task"]) ==
            sum(len(r["mancanti"]) for r in audit["quasi"] + audit["incomplete"]),
        "onde_anti_contesa": piano["ram_max_onda_mb"] <= 5200 and piano["pesanti_max_onda"] <= 1,
        "livello_attuale_58_6": liv_ora == 58.6,
        "piano_raggiunge_almeno_64": liv_obj >= C.OBIETTIVO,
        "dettaglio_migliora_e_sopra_soglia_monitor":
            dopo["dettaglio"] > prima["dettaglio"] and dopo["dettaglio"] >= SOGLIE_MONITOR["dettaglio"],
        "saturazione_sopra_soglia_monitor": dopo["saturazione"] >= SOGLIE_MONITOR["saturazione"],
        "contrasto_sopra_soglia_monitor": dopo["contrasto"] >= SOGLIE_MONITOR["contrasto"],
        "clipping_sotto_8pct": dopo["clipping"] < 0.08,
        "micro_strati_64_passo_morbido": passo_max <= 4.0,
        "regole_dure_bloccano_trappole": all(C.bloccata(t) for t in trappole),
        "piano_deterministico": C.hash_piano(piano) == C.hash_piano(C.piano_completamento(audit)),
    }
    gate = {
        "pass": all(checks.values()),
        "checks": checks,
        "livello_attuale": liv_ora,
        "livello_obiettivo_piano": liv_obj,
        "obiettivo_minimo": C.OBIETTIVO,
        "assi_attuali": {n: s for n, s, _ in C.ASSI},
        "assi_obiettivo_64": {n: s for n, s, _ in assi_obj},
        "guadagni_obiettivo": {k: v[0] for k, v in C.GUADAGNI_64.items()},
        "audit": {"totale": audit["totale"], "complete": len(audit["complete"]),
                  "quasi_complete": len(audit["quasi"]), "incomplete": len(audit["incomplete"])},
        "piano_completamento": {"task": len(piano["task"]), "onde": len(piano["onde"]),
                                "minuti_totali_stimati": piano["minuti_totali"],
                                "ram_max_onda_mb": piano["ram_max_onda_mb"],
                                "hash": C.hash_piano(piano)},
        "ottimizzazione_64_strati": {"prima": prima, "dopo": dopo,
                                     "benchmark_mecha_cat": BENCH,
                                     "passo_max_medio_lsb": round(passo_max, 3),
                                     "frame": str(FRAME.relative_to(C.ROOT))},
        "monitor_film3d": "FAIL: 64 e' obiettivo di piano da ri-misurare col Monitor, non livello gia' ottenuto",
        "zero_spend": True, "merge": "nessuno, nel merge raggruppato con approvazione Mirko",
    }
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (OUT / "piano.json").write_text(json.dumps(
        {"audit": audit, "onde": piano["onde"]}, indent=2, ensure_ascii=False))

    righe_guadagni = "\n".join(
        f"| {asse} | {dict((n, s) for n, s, _ in C.ASSI)[asse]} | +{g[0]} | {g[1]} | {g[2]} |"
        for asse, g in C.GUADAGNI_64.items())
    report = f"""# Completamento20-30 — completamento + ottimizzazione verso qualita' >= 64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Stato reale (audit su disco, cartella propria esclusa)
- Cartelle agente: **{audit['totale']}** — complete 4/4 **{len(audit['complete'])}**,
  quasi-complete (manca 1 pezzo) **{len(audit['quasi'])}**, incomplete **{len(audit['incomplete'])}**.
- Piano completamento: **{len(piano['task'])} task** (pezzi mancanti) in **{len(piano['onde'])} onde**
  anti-contesa (max 4 task, max 1 pesante, RAM max onda {piano['ram_max_onda_mb']} MB),
  ~{piano['minuti_totali']} minuti stimati. Prima le quasi-complete: chiudere
  costa meno che aprire lavoro nuovo. Dettaglio in `piano.json`.

## Livello qualita': da {liv_ora} a obiettivo {liv_obj} (>= 64)
Guadagni obiettivo per asse, colli di bottiglia prima. **Sono obiettivi da
realizzare fondendo i moduli gia' consegnati e da ri-misurare col Monitor:
il livello oggi resta {liv_ora}/100, monitor film-3D FAIL.**

| Asse | Ora | Guadagno | Aiuto concreto | Verifica |
|---|---|---|---|---|
{righe_guadagni}

## Ottimizzazione 64 micro-strati su frame vero
Frame `{FRAME.relative_to(C.ROOT)}`, 8 famiglie x 8 passi (regola Mirko),
passo massimo medio {passo_max:.2f} LSB:
- saturazione {prima['saturazione']:.4f} -> **{dopo['saturazione']:.4f}** (benchmark Mecha Cat 0,337)
- dettaglio {prima['dettaglio']:.4f} -> **{dopo['dettaglio']:.4f}** (soglia monitor 0,025, benchmark pieno 0,0562)
- contrasto {prima['contrasto']:.4f} -> **{dopo['contrasto']:.4f}** (benchmark 0,155)
- clipping dopo {dopo['clipping']:.4f} (< 8%)

## Gate
{json.dumps(checks, indent=2, ensure_ascii=False)}

**Gate complessivo: {'PASS' if gate['pass'] else 'FAIL'}** (piano + ottimizzazione misurata).

## Gap onesto
Questo modulo chiude consegne e ottimizza; non crea sculpt/acting e non
alza da solo la barra. Il 64 si dichiara solo quando la proof unica fusa
(forme/acting/ambienti migliorati) viene ri-misurata dal Monitor con gli
assi agli obiettivi sopra. Prossimo: eseguire le onde di completamento,
fondere i moduli nella proof unica, ri-misurare, aggiornare la barra.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/piano fuori repo.
"""
    (OUT / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
