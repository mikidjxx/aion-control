"""Prova prima/dopo Batch 2: router FLUX/Z-Image + LoRA + single sheet.

Esegue davvero, in CPU e senza spendere quota:
1. piano router con quota ZeroGPU residua dichiarata (default 22s, stato
   2027-01-01 sera): klein/Z-Image bloccati dal guard, fallback onesto;
2. gate identita' sulla cast sheet professionale reale: conta le facce
   ripetute che il benchmark gate finitura (73.9/100) non vede;
3. single sheet pulite per personaggio dai soli pannelli verificati,
   slot contaminati in coda rigenerazione (override QA visiva registrati);
4. pacchetti LoRA astronauta+criceto (dataset pulito, config Kaggle).
Output: PNG prima/dopo + JSON con tutti i numeri. Nessuna generazione
finta: gli slot mancanti restano MANCANTE finche' quota/Kaggle non
permettono la rigenerazione vera.
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

try:
    import image_node_router_25d as router
    import lora_identity_pack_25d as lora
    import single_sheet_25d as single
except Exception:  # pragma: no cover
    from studio import image_node_router_25d as router  # type: ignore
    from studio import lora_identity_pack_25d as lora  # type: ignore
    from studio import single_sheet_25d as single  # type: ignore

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# QA visiva registrata (guardata a vista il 2027-01-01): il proxy CPU
# boccia il profilo robot (guscio bianco ~ tuta) e lascia passare come
# sospetta la faccia astronauta arrabbiata nella riga criceto.
OVERRIDE = {
    "criceto": {"expr-arrabbiato": "quarantena: QA visiva, faccia "
                                   "astronauta nella riga criceto"},
    "robotino": {"profilo": "reintegra: QA visiva, profilo robot "
                            "corretto (falso positivo proxy)"},
}


def _font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def esegui(cast_sheet_path: str, out_png: str, work_dir: str,
           quota_seconds_left: float = 22.0,
           quota_reset_in_s: float = 22 * 3600) -> dict:
    os.makedirs(work_dir, exist_ok=True)
    img = Image.open(cast_sheet_path).convert("RGB")
    pannelli, reference = single.pannelli_cast_sheet(img)
    expr = [p for p in pannelli if p["slot"].startswith("expr-")]
    gate_id = single.valuta_pannelli(expr, reference)

    piano = router.pianifica(
        "aion_astronaut and aion_hamster teleport arrival, absurd planet",
        refs=["ref-astronauta.png", "ref-criceto.png"],
        trigger="aion_astronaut", identity_critical=True,
        quota_seconds_left=quota_seconds_left,
        quota_reset_in_s=quota_reset_in_s)

    workflows = {}
    for personaggio in ("astronauta", "criceto", "alieno", "robotino"):
        workflows[personaggio] = single.workflow(
            personaggio, pannelli, reference,
            os.path.join(work_dir, "single-sheets"),
            quota_seconds_left=quota_seconds_left,
            quota_reset_in_s=quota_reset_in_s,
            override=OVERRIDE.get(personaggio))

    # Pacchetti LoRA dai pannelli verificati (quarantena esclusa dal pack).
    pacchetti = {}
    for personaggio in ("astronauta", "criceto"):
        suoi = []
        for p in pannelli:
            if p["personaggio"] != personaggio:
                continue
            slot = next(s for s in single.SLOT if s["id"] == p["slot"])
            voce = dict(immagine=p["immagine"], vista=slot["vista"],
                        espressione=slot["espressione"],
                        sorgente=f"cast-sheet {p['slot']}")
            override = OVERRIDE.get(personaggio, {}).get(p["slot"], "")
            if override.startswith("quarantena"):
                voce["quarantena_visiva"] = override
            suoi.append(voce)
        # Ritagli dal keyframe professionale promosso (stessa identita',
        # scena vera): allargano il dataset oltre la sheet crema.
        kf_path = os.path.join(os.path.dirname(cast_sheet_path),
                               "aion-benchmark-keyframe-portale.webp")
        if os.path.exists(kf_path):
            kf = Image.open(kf_path).convert("RGB")
            box = ((60, 320, 720, 980) if personaggio == "astronauta"
                   else (540, 820, 1100, 1420))
            suoi.append(dict(immagine=kf.crop(box),
                             vista="action scene, floating",
                             espressione="joyful surprise",
                             sorgente="keyframe portale promosso"))
        altre = {k: v for k, v in reference.items() if k != personaggio}
        pacchetti[personaggio] = lora.costruisci_pacchetto(
            personaggio, suoi,
            os.path.join(work_dir, "lora-packages", personaggio),
            reference[personaggio], altre)

    report = dict(
        quota_dichiarata_s=quota_seconds_left,
        router_piano=piano,
        gate_identita_espressioni={
            k: gate_id[k] for k in ("totale", "sbagliate", "sospette",
                                    "verdetto", "motivi")},
        single_sheets={p: dict(
            presenti=w["single_sheet"]["slot_presenti"],
            mancanti=w["single_sheet"]["slot_mancanti"],
            sospetti=w["slot_sospetti"],
            override=w["override_qa_visiva"],
            coda=[c["slot"] for c in w["coda_rigenerazione"]])
            for p, w in workflows.items()},
        lora={p: dict(trigger=m["trigger"],
                      immagini=m["immagini_dataset"],
                      quarantena=m["quarantena"], avvisi=m["avvisi"])
              for p, m in pacchetti.items()},
        onesta="nessuna immagine generata in questa prova: quota "
               "ZeroGPU insufficiente e Kaggle bloccato; slot mancanti "
               "in coda, pacchetti LoRA pronti ma training non lanciato")
    with open(os.path.join(work_dir, "batch2-report.json"), "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False, default=str)
    _disegna(img, expr, gate_id, workflows, piano, pacchetti, out_png)
    return report


def _disegna(img, expr, gate_id, workflows, piano, pacchetti, out_png):
    W, H = 1680, 2200
    tela = Image.new("RGB", (W, H), (24, 22, 34))
    d = ImageDraw.Draw(tela)
    d.text((40, 28), "AION Batch 2 - FLUX.2 klein / Z-Image + LoRA identita'",
           font=_font(40, True), fill=(255, 214, 120))
    d.text((40, 82), "Prima: cast unico generato insieme = faccia "
                     "astronauta ripetuta. Dopo: single sheet verificate.",
           font=_font(26), fill=(230, 228, 240))

    # PRIMA: cast sheet con riquadri rossi sui pannelli sbagliati.
    prima = img.copy()
    dp = ImageDraw.Draw(prima)
    for p, voce in zip(expr, gate_id["pannelli"]):
        if voce["qa"]["verdetto"] == "SBAGLIATA-RIPETUTA":
            dp.rectangle(p["bbox"], outline=(230, 40, 40), width=10)
        elif voce["qa"]["verdetto"] == "SOSPETTA":
            dp.rectangle(p["bbox"], outline=(240, 170, 30), width=8)
    prima.thumbnail((760, 1350), Image.LANCZOS)
    tela.paste(prima, (40, 150))
    d.text((40, 150 + prima.height + 12),
           f"PRIMA - gate finitura 73.9 PROMOSSO ma identita': "
           f"{gate_id['sbagliate']}/16 espressioni SBAGLIATE, "
           f"{gate_id['sospette']} sospette",
           font=_font(24, True), fill=(255, 120, 110))

    # DOPO: 4 single sheet pulite.
    x0, y0, lato = 850, 150, 395
    d.text((x0, y0 - 8), "DOPO - single sheet (solo pannelli verificati)",
           font=_font(26, True), fill=(140, 255, 170))
    for i, personaggio in enumerate(
            ("astronauta", "criceto", "alieno", "robotino")):
        sheet = Image.open(workflows[personaggio]["single_sheet"]["file"])
        sheet.thumbnail((lato, lato), Image.LANCZOS)
        x = x0 + (i % 2) * (lato + 18)
        y = y0 + 34 + (i // 2) * (lato + 46)
        tela.paste(sheet, (x, y))
        w = workflows[personaggio]
        d.text((x, y + lato + 6),
               f"{personaggio}: {len(w['single_sheet']['slot_presenti'])}"
               f"/9 slot, {len(w['single_sheet']['slot_mancanti'])} in coda",
               font=_font(22), fill=(230, 228, 240))

    # Banda 3 aggiunte.
    yb = 1620
    d.rectangle([0, yb, W, H], fill=(34, 32, 50))
    righe = [
        ("1 ROUTER IMMAGINE", "FLUX.2 klein 4B + Z-Image Turbo Apache-2.0; "
         "9B/dev/Hunyuan/MiniMax bloccati licenza; HF Inference API non "
         "gratuita per account free -> bloccata zero-spese."),
        ("", f"Quota dichiarata ~22s < riserva 45s: guard BLOCCA ZeroGPU, "
             f"dry-run pronto, fallback {piano['nodo']}. Nessuna quota spesa."),
        ("2 LoRA IDENTITA'", "Pacchetti Kaggle pronti: "
         + "; ".join(f"{m['trigger']} {m['immagini_dataset']} img pulite, "
                     f"{m['quarantena']} quarantena"
                     for m in pacchetti.values())
         + ". Training NON lanciato (Kaggle troppo nuovo)."),
        ("3 SINGLE SHEET", "Un personaggio per sheet, prompt specie-"
         "bloccato, gate identita' per slot, rigenerazione solo slot "
         "bocciato (max 3, poi MANCANTE dichiarato)."),
        ("GAP ONESTO", "Slot mancanti e LoRA aspettano reset quota (~22h) "
         "o sblocco Kaggle: questa prova non contiene immagini generate."),
    ]
    y = yb + 26
    for titolo, testo in righe:
        if titolo:
            d.text((40, y), titolo, font=_font(25, True),
                   fill=(255, 214, 120))
            y += 34
        riga = ""
        for parola in testo.split():
            if len(riga) + len(parola) + 1 > 102:
                d.text((40, y), riga, font=_font(23),
                       fill=(230, 228, 240))
                y += 30
                riga = parola
            else:
                riga = f"{riga} {parola}".strip()
        if riga:
            d.text((40, y), riga, font=_font(23), fill=(230, 228, 240))
            y += 30
        y += 10
    os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
    tela.save(out_png)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cast = argv[0] if argv else os.path.expanduser(
        "~/workspace/your_files/aion-benchmark-cast-sheet.webp")
    out = argv[1] if len(argv) > 1 else os.path.expanduser(
        "~/workspace/your_files/aion-batch2-flux-lora-prima-dopo.png")
    work = argv[2] if len(argv) > 2 else os.path.expanduser(
        "~/workspace/aion-batch2-work/batch2-output")
    report = esegui(cast, out, work)
    print(json.dumps({k: report[k] for k in
                      ("gate_identita_espressioni", "lora", "onesta")},
                     indent=1, ensure_ascii=False))
    print("router nodo:", report["router_piano"]["nodo"],
          "| proof:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
