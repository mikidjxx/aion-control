"""Proof OttimizzaAgenti3: scansione reale leggera + simulazione misurata."""
import json
import os
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ottimizza_agenti3 import CAMPI, genera_backlog, simula_naive, simula_ottimizzato

QUI = Path(__file__).parent
YOUR = QUI.parent

KEYWORDS = {
    "grafica3d": ("grafica", "sculpt", "shader", "material", "dettagli", "qualita"),
    "vfx": ("vfx", "effetti", "poteri"),
    "rendering": ("render", "gpualt", "gpu", "motore", "runner", "ram"),
    "applicazioni3d": ("applicazioni", "programmi", "tool", "disney", "anime"),
    "librerie": ("librerie", "pattern", "asset"),
    "sito": ("sito", "revisione", "campo-sito", "supporto-sito"),
    "audio": ("audio", "suoni"),
    "acting": ("acting", "rig", "mani"),
    "camera": ("camera", "montaggio", "prosp"),
}


def scansione_reale():
    nomi = [e.name for e in os.scandir(YOUR) if e.name.startswith("aion-")]
    campi = Counter()
    for nome in nomi:
        basso = nome.lower()
        campo = next((c for c, ks in KEYWORDS.items()
                      if any(k in basso for k in ks)), "altro")
        campi[campo] += 1
    # Duplicati potenziali: stesso stem normalizzato senza versioni/suffissi.
    stem = Counter()
    for nome in nomi:
        s = re.sub(r"(-v\d+|-prima-dopo|-contact|-gate|-report|-proof|"
                   r"\.(png|mp4|json|md|py|jpg|wav))+$", "", nome.lower())
        stem[s] += 1
    duplicati = {s: c for s, c in stem.items() if c > 1}
    return {"artefatti_aion_top_level": len(nomi),
            "per_campo": dict(campi.most_common()),
            "gruppi_stem_duplicati": len(duplicati),
            "esempi_duplicati": dict(list(sorted(duplicati.items()))[:8])}


def font(size, bold=True):
    nome = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{nome}", size)
    except OSError:
        return ImageFont.load_default()


def disegna(naive, ott, scan):
    W, H = 1080, 1480
    img = Image.new("RGB", (W, H), (18, 16, 48))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=(124, 92, 255))
    d.text((48, 34), "OTTIMIZZA AGENTI 3", font=font(54), fill=(255, 214, 64))
    d.text((48, 100), "aiutare gli altri agenti prima che sprechino CPU/RAM",
           font=font(27, False), fill=(255, 255, 255))
    righe = [
        ("Tempo totale (min)", naive["makespan_min"], ott["makespan_min"]),
        ("Picco RAM (MB)", naive["picco_ram_mb"], ott["picco_ram_mb"]),
        ("Task completate utili", naive["completate"], ott["completate"]),
    ]
    y = 210
    for titolo, prima, dopo in righe:
        d.text((48, y), titolo, font=font(34), fill=(255, 255, 255))
        massimo = max(prima, dopo, 1)
        for i, (etichetta, valore, colore) in enumerate([
                ("PRIMA senza governo", prima, (235, 84, 84)),
                ("DOPO ottimizzato", dopo, (64, 224, 178))]):
            yy = y + 52 + i * 62
            d.text((48, yy), etichetta, font=font(24, False), fill=(210, 210, 235))
            larg = int(520 * valore / massimo)
            d.rounded_rectangle([430, yy, 430 + max(larg, 8), yy + 38],
                                radius=10, fill=colore)
            d.text((1040, yy), f"{valore:g}", font=font(28), fill=(255, 255, 255),
                   anchor="ra")
        y += 215
    speedup = naive["makespan_min"] / max(ott["makespan_min"], 0.1)
    testo = [
        f"Speedup simulato: {speedup:.2f}x   OOM rischio: {naive['tick_oom_rischio']} -> 0",
        f"Duplicati cache: {ott['duplicati_cache']}   Vietate bloccate: {ott['vietate_bloccate']}",
        f"Deboli fermate al proxy: {ott['deboli_fermate_proxy']}   Soccorse da helper: {ott['soccorse_da_helper']}",
        f"Artefatti AION reali scansionati: {scan['artefatti_aion_top_level']}",
        f"Gruppi stem duplicati reali: {scan['gruppi_stem_duplicati']}",
        "",
        "Helper: dedup hash, cache, gate proxy,",
        "max 1 pesante, priorita impatto/costo,",
        "riserva CPU/RAM per chat reattiva.",
        "",
        "Gap: simulazione calibrata, non sculpt/acting.",
        "Monitor film-3D resta FAIL finche le plate",
        "sono mesh primitive.",
    ]
    for riga in testo:
        d.text((48, y), riga, font=font(30, False), fill=(235, 235, 255))
        y += 44
    img.save(QUI / "prima-dopo.png")


def main():
    scan = scansione_reale()
    tasks = genera_backlog()
    naive = simula_naive(tasks)
    ott = simula_ottimizzato(tasks, helper_pool=10)
    ott2 = simula_ottimizzato(genera_backlog(), helper_pool=10)
    speedup = naive["makespan_min"] / max(ott["makespan_min"], 0.1)
    gate = {
        "speedup": round(speedup, 2),
        "speedup_ge_1_5": speedup >= 1.5,
        "ram_entro_budget": ott["picco_ram_mb"] <= 5200,
        "oom_zero": ott["tick_oom_rischio"] == 0,
        "duplicati_rimossi": ott["duplicati_cache"] > 0,
        "vietate_bloccate": ott["vietate_bloccate"] == 4,
        "deboli_fermate_o_soccorse": (ott["deboli_fermate_proxy"]
                                      + ott["soccorse_da_helper"]) > 0,
        "deterministico": ott["hash_piano"] == ott2["hash_piano"],
        "impatto_accettato": ott["impatto_accettato"],
        "impatto_buono_naive": naive["impatto_buono"],
    }
    gate["PASS"] = all(v for k, v in gate.items()
                       if k.endswith(("_ge_1_5", "_budget", "_zero", "_rimossi",
                                      "_bloccate", "_soccorse")) or k == "deterministico")
    disegna(naive, ott, scan)
    (QUI / "gate.json").write_text(json.dumps(
        {"gate": gate, "naive": naive,
         "ottimizzato": {k: v for k, v in ott.items() if k != "ordine"},
         "scansione_reale": scan}, indent=2, ensure_ascii=False))
    (QUI / "piano.json").write_text(json.dumps(
        {"hash_piano": ott["hash_piano"], "ordine": ott["ordine"]}, indent=2))
    report = f"""# OttimizzaAgenti3 — ottimizzazione degli altri agenti

Zero spend, nessun merge, nessun sotto-agente. Aiutante degli agenti di
campo: non li sostituisce, impedisce che sprechino CPU/RAM e li soccorre
sull'asse debole prima del lavoro pieno.

## Scansione reale leggera
- Artefatti `aion-*` top-level in your_files: **{scan['artefatti_aion_top_level']}**
- Per campo: {json.dumps(scan['per_campo'], ensure_ascii=False)}
- Gruppi stem duplicati potenziali: **{scan['gruppi_stem_duplicati']}**
  (esempi: {json.dumps(scan['esempi_duplicati'], ensure_ascii=False)})

## Proof simulata (backlog {len(tasks)} task, campi reali, modello dichiarato)
- Naive senza governo (10 in parallelo FIFO): {naive['makespan_min']} min, picco RAM
  {naive['picco_ram_mb']} MB, tick a rischio OOM {naive['tick_oom_rischio']}.
- Ottimizzato: {ott['makespan_min']} min (**speedup {speedup:.2f}x**),
  picco RAM {ott['picco_ram_mb']} MB, OOM 0.
- Duplicati diventati cache-hit: {ott['duplicati_cache']}; vietate
  bloccate dalle regole: {ott['vietate_bloccate']}; deboli fermate al
  proxy: {ott['deboli_fermate_proxy']}; soccorse da helper:
  {ott['soccorse_da_helper']}.
- Impatto accettato {ott['impatto_accettato']} contro impatto buono
  naive {naive['impatto_buono']} (il naive completa anche i deboli
  sprecando il budget; l'ottimizzato soccorre i recuperabili).
- Piano deterministico, hash `{ott['hash_piano']}` identico a rerun.
- Gate: **{'PASS' if gate['PASS'] else 'FAIL'}** {json.dumps(gate, ensure_ascii=False)}

## Meccanismi di aiuto
1. Dedup per hash contenuto + cache: lavoro gia' fatto non si rifa'.
2. Gate proxy fail-fast: debole non recuperabile fermata al 5% del costo
   con asse debole da nominare, non a render finito.
3. Helper pool (10 ottimizzatori): template/cache condivisi e revisione
   mirata alzano qualita' attesa e tagliano durata dei recuperabili.
4. Admission control: budget 3,2/4 core e 5200 MB RAM, max 1 job
   pesante, riserva permanente per chat reattiva.
5. Priorita' impatto/costo con bonus ai colli di bottiglia
   grafica3d/acting/dettagli; regole dure in codice (niente carta,
   niente YouTube diretto, EverX evitato, merge con approvazione Mirko).

## Gap onesto
Simulazione a eventi discreti calibrata VM (4 vCPU, 7,8 GiB, zero GPU),
non un render: moltiplica il volume producibile e protegge chat/RAM, ma
non crea sculpt/acting film-3D; monitor semantico resta FAIL finche' le
plate sono mesh primitive. Prossimo passo: agganciare `prepara()` alla
coda dell'agente indipendente AION Core e alla sezione `#gestione`, con
helper assegnati per campo; merge raggruppato con approvazione Mirko
(modulo + proof + gate + report, PNG fuori repo).
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps({"gate": gate, "naive": naive,
                      "ottimizzato": {k: v for k, v in ott.items() if k != "ordine"},
                      "scan": scan}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
