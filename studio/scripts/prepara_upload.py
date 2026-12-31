#!/usr/bin/env python3
"""Prepara il manifesto per libreria/import del pannello aion-control.

Elenca i video pronti con titolo, formato, durata, dimensione, hash e
caption collegata, così l'import manuale è veloce e senza errori.
NON pubblica nulla e non carica nulla in rete (YouTube escluso):
produce solo un file manifesto locale da usare nel pannello.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import pack_social  # noqa: E402

ESTENSIONI_VIDEO = {".mp4", ".mov", ".webm", ".mkv"}


def titolo_da_nome(percorso: Path) -> str:
    return percorso.stem.replace("-", " ").replace("_", " ").strip().title()


def prepara(cartella: Path, uscita: Path, serie: str = "AION ORBIT",
            dry_run: bool = False) -> dict:
    video = sorted(p for p in cartella.rglob("*")
                   if p.is_file() and p.suffix.lower() in ESTENSIONI_VIDEO)
    voci = []
    for percorso in video:
        titolo = titolo_da_nome(percorso)
        caption_file = percorso.with_suffix(".caption.txt")
        info = C.sonda_video(percorso)
        voci.append({
            "file": str(percorso), "titolo": titolo, "serie": serie,
            "destinazione": "libreria/import pannello (caricamento manuale)",
            "durata_s": info.get("durata_s"), "larghezza": info.get("larghezza"),
            "altezza": info.get("altezza"),
            "formato": (f"{info['larghezza']}x{info['altezza']}"
                        if info.get("larghezza") else "sconosciuto"),
            "dimensione_byte": percorso.stat().st_size,
            "sha256": C.sha256_file(percorso),
            "caption": (caption_file.read_text(encoding="utf-8").strip()
                        if caption_file.exists()
                        else pack_social.genera_caption(titolo).strip()),
            "hashtag": pack_social.hashtag(titolo),
            "copertina": str(percorso.with_suffix(".thumb.png"))
                         if percorso.with_suffix(".thumb.png").exists() else None,
        })
        C.log(f"Pronto per import: {percorso.name} ({voci[-1]['formato']}, "
              f"{voci[-1]['durata_s']}s)")
    manifesto = {"serie": serie, "pubblicazione": "nessuna: solo preparazione locale",
                 "video": voci}
    C.scrivi_json(uscita, manifesto, dry_run)
    C.log(f"Manifesto import pronto: {len(voci)} video. Caricamento manuale dal pannello.")
    return manifesto


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Manifesto locale per libreria/import: titoli, formati, caption, hash. Non pubblica nulla.")
    p.add_argument("cartella", type=Path, help="cartella con i video pronti")
    p.add_argument("--uscita", type=Path, default=Path("manifesto-import.json"),
                   help="file manifesto da scrivere (predefinito: manifesto-import.json)")
    p.add_argument("--serie", default="AION ORBIT", help="nome serie (predefinito: AION ORBIT)")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if not args.cartella.is_dir():
        C.avviso(f"cartella non trovata: {args.cartella}")
        return 2
    prepara(args.cartella, args.uscita, args.serie, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
