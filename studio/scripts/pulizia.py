#!/usr/bin/env python3
"""Pulizia dei file intermedi di render, sicura per costruzione.

Predefinito: prova a vuoto (dry-run) — elenca cosa cancellerebbe e quanto
spazio libererebbe, senza toccare nulla. Per cancellare davvero serve
--esegui esplicito. Tocca solo file intermedi noti dentro la cartella
indicata, mai video finali, mai collegamenti simbolici.
"""
from __future__ import annotations

import argparse
import fnmatch
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

MODELLI_INTERMEDI = ["frame-*.png", "*.tmp", "*.part", "*.log", "*-segmento-*.mp4",
                     "*.frame.png", "__pycache__"]
CARTELLE_INTERMEDIE = {"__pycache__", ".cache-render", "frame-temporanei"}


def trova_intermedi(radice: Path, giorni_minimi: float = 0) -> list[Path]:
    """File intermedi sotto radice, più vecchi di giorni_minimi."""
    limite = time.time() - giorni_minimi * 86400
    trovati = []
    for percorso in radice.rglob("*"):
        if percorso.is_symlink() or not percorso.is_file():
            continue
        if not C.percorso_sicuro(percorso, radice):
            continue
        nome = percorso.name
        intermedio = (any(fnmatch.fnmatch(nome, m) for m in MODELLI_INTERMEDI)
                      or any(parte in CARTELLE_INTERMEDIE for parte in percorso.parts))
        if intermedio and percorso.stat().st_mtime <= limite:
            trovati.append(percorso)
    return sorted(trovati)


def pulisci(radice: Path, esegui: bool = False, giorni_minimi: float = 0,
            dry_run: bool = False) -> dict:
    """Elenca (e solo con esegui=True cancella) i file intermedi."""
    effettivo_dry = dry_run or not esegui
    candidati = trova_intermedi(radice, giorni_minimi)
    totale = sum(p.stat().st_size for p in candidati)
    for percorso in candidati:
        if effettivo_dry:
            C.log(f"[dry-run] cancellerei {percorso} ({percorso.stat().st_size} byte)")
        else:
            percorso.unlink()
            C.log(f"Cancellato {percorso}")
    if effettivo_dry:
        C.log(f"Prova a vuoto: {len(candidati)} file, {totale} byte liberabili. "
              "Per cancellare davvero aggiungi --esegui.")
    else:
        C.log(f"Pulizia fatta: {len(candidati)} file cancellati, {totale} byte liberati.")
    return {"file": len(candidati), "byte": totale, "eseguito": not effettivo_dry}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Elenca/cancella i file intermedi di render. Predefinito: prova a vuoto, non cancella.")
    p.add_argument("cartella", type=Path, help="cartella da ripulire (solo al suo interno)")
    p.add_argument("--esegui", action="store_true",
                   help="cancella davvero (senza questo flag è solo una prova)")
    p.add_argument("--giorni-minimi", type=float, default=0,
                   help="tocca solo file più vecchi di N giorni (predefinito: 0)")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if not args.cartella.is_dir():
        C.avviso(f"cartella non trovata: {args.cartella}")
        return 2
    pulisci(args.cartella, args.esegui, args.giorni_minimi, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
