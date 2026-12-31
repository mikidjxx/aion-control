"""Script automazione: crescita continua della memoria asset AION.

Semina e fa crescere la libreria di ambienti, sfondi, personaggi, oggetti
ed effetti sempre nello stile Livello 2, cosi' il motore parte da una
memoria invece che da zero. Uso:
  python3 studio/scripts/libreria_asset.py seed
  python3 studio/scripts/libreria_asset.py grow --batch 24
  python3 studio/scripts/libreria_asset.py search "pianeta gelatina"
  python3 studio/scripts/libreria_asset.py qa
  python3 studio/scripts/libreria_asset.py sheet
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import aggiungi_argomenti_comuni, log  # noqa: E402
import asset_memory_25d as mem  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Memoria asset AION: crea in continuazione ambienti, sfondi e personaggi in stile")
    p.add_argument("cmd", choices=["seed", "grow", "search", "qa", "sheet", "stats"],
                   help="azione sulla libreria asset")
    p.add_argument("query", nargs="?", default="", help="testo da cercare in libreria")
    p.add_argument("--batch", type=int, default=24, help="quanti nuovi asset creare con grow")
    p.add_argument("--root", default=str(mem.DEFAULT_ROOT), help="cartella file asset")
    aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if args.dry_run:
        log(f"[dry-run] eseguirei '{args.cmd}' sulla libreria asset in {args.root}")
        return 0
    log(f"Libreria asset AION: azione {args.cmd}")
    return mem.main([args.cmd, args.query, "--root", args.root,
                     "--batch", str(args.batch)])


if __name__ == "__main__":
    sys.exit(main())
