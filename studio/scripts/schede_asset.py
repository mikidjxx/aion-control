#!/usr/bin/env python3
"""Schede asset: fogli personaggio/ambiente e ritaglio con trasparenza.

- foglio: mette in griglia le immagini (tre viste, varianti) con etichette;
- ritaglio: rende trasparente lo sfondo quasi bianco/uniforme e ritaglia
  ai bordi del soggetto (cutout pronto per il motore 2.5D).
Se studio/design_tools/ è presente viene segnalato; in sua assenza si
usano queste funzioni locali, senza bloccare il lavoro.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

ESTENSIONI = {".png", ".jpg", ".jpeg", ".webp"}


def crea_foglio(immagini: list[Path], uscita: Path, colonne: int = 3,
                lato: int = 420, dry_run: bool = False) -> Path:
    """Griglia etichettata di immagini (scheda personaggio in tre viste ecc.)."""
    if dry_run:
        C.log(f"[dry-run] creerei il foglio {uscita} da {len(immagini)} immagini")
        return uscita
    from PIL import Image, ImageDraw

    if not immagini:
        raise ValueError("nessuna immagine per il foglio")
    righe = (len(immagini) + colonne - 1) // colonne
    banda = 26
    foglio = Image.new("RGB", (colonne * lato, righe * (lato + banda)), (30, 30, 36))
    disegno = ImageDraw.Draw(foglio)
    for i, percorso in enumerate(immagini):
        img = Image.open(percorso).convert("RGBA")
        img.thumbnail((lato, lato))
        x, y = (i % colonne) * lato, (i // colonne) * (lato + banda)
        foglio.paste(img, (x + (lato - img.width) // 2, y + (lato - img.height) // 2), img)
        disegno.text((x + 8, y + lato + 6), percorso.stem[:48], fill=(255, 220, 120))
    C.assicura_cartella(uscita.parent)
    foglio.save(uscita)
    C.log(f"Foglio scritto: {uscita} ({len(immagini)} immagini)")
    return uscita


def ritaglia(ingresso: Path, uscita: Path, soglia: int = 242,
             margine: int = 8, dry_run: bool = False) -> Path:
    """Sfondo chiaro quasi uniforme -> trasparente, poi ritaglio ai bordi."""
    if dry_run:
        C.log(f"[dry-run] ritaglierei {ingresso} in {uscita} (soglia {soglia})")
        return uscita
    import numpy as np
    from PIL import Image

    img = Image.open(ingresso).convert("RGBA")
    dati = np.asarray(img).astype(np.int16)
    # Sfondo = pixel chiari e poco saturi (bianco/grigio chiaro).
    chiaro = (dati[..., :3].min(axis=2) >= soglia)
    alfa = np.where(chiaro, 0, 255).astype(np.uint8)
    risultato = np.dstack([np.asarray(img)[..., :3], alfa])
    ritagliata = Image.fromarray(risultato, "RGBA")
    riquadro = ritagliata.getbbox()
    if riquadro:
        x0, y0, x1, y1 = riquadro
        ritagliata = ritagliata.crop((max(0, x0 - margine), max(0, y0 - margine),
                                      min(img.width, x1 + margine), min(img.height, y1 + margine)))
    C.assicura_cartella(uscita.parent)
    ritagliata.save(uscita)
    C.log(f"Ritaglio scritto: {uscita} ({ritagliata.width}x{ritagliata.height})")
    return uscita


def raccogli_immagini(cartella: Path) -> list[Path]:
    return sorted(p for p in cartella.iterdir()
                  if p.is_file() and p.suffix.lower() in ESTENSIONI)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Crea fogli/schede asset e ritagli trasparenti pronti per il motore.")
    sotto = p.add_subparsers(dest="azione", required=True)
    pf = sotto.add_parser("foglio", help="griglia etichettata da una cartella di immagini")
    pf.add_argument("cartella", type=Path, help="cartella con le immagini (viste/varianti)")
    pf.add_argument("--uscita", type=Path, default=Path("scheda.png"), help="file del foglio")
    pf.add_argument("--colonne", type=int, default=3, help="colonne della griglia (predefinito: 3)")
    C.aggiungi_argomenti_comuni(pf)
    pr = sotto.add_parser("ritaglio", help="rende trasparente lo sfondo chiaro e ritaglia")
    pr.add_argument("immagine", type=Path, help="immagine da ritagliare")
    pr.add_argument("--uscita", type=Path, help="file PNG di uscita (predefinito: nome-cutout.png)")
    pr.add_argument("--soglia", type=int, default=242,
                    help="quanto chiaro deve essere lo sfondo, 0-255 (predefinito: 242)")
    C.aggiungi_argomenti_comuni(pr)
    args = p.parse_args(argv)

    design = C.trova_design_tools()
    C.log(f"Design tools: {'presenti in ' + str(design) if design else 'non ancora integrati, uso le funzioni locali'}")
    if args.azione == "foglio":
        if not args.cartella.is_dir():
            C.avviso(f"cartella non trovata: {args.cartella}")
            return 2
        crea_foglio(raccogli_immagini(args.cartella), args.uscita, args.colonne,
                    dry_run=args.dry_run)
    else:
        if not args.immagine.exists():
            C.avviso(f"immagine non trovata: {args.immagine}")
            return 2
        uscita = args.uscita or args.immagine.with_name(args.immagine.stem + "-cutout.png")
        ritaglia(args.immagine, uscita, args.soglia, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
