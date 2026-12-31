#!/usr/bin/env python3
"""Controllo salute dell'ambiente: strumenti, moduli, spazio disco.

Verifica Python, Pillow, numpy, ffmpeg/ffprobe, la presenza dei moduli
integrati separatamente (design_tools, fast lane) e i moduli del motore
in studio/ (il "rack"). Non modifica nulla: solo rapporto in italiano,
opzionalmente salvato in JSON con --uscita.
"""
from __future__ import annotations

import argparse
import platform
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402


def versione_modulo(nome: str) -> str | None:
    try:
        modulo = __import__(nome)
        return getattr(modulo, "__version__", "presente")
    except ImportError:
        return None


def controlla() -> dict:
    rapporto = {
        "python": platform.python_version(),
        "sistema": platform.system(),
        "pillow": versione_modulo("PIL"),
        "numpy": versione_modulo("numpy"),
        "ffmpeg": C.strumento_disponibile("ffmpeg"),
        "ffprobe": C.strumento_disponibile("ffprobe"),
        "design_tools": str(C.trova_design_tools()) if C.trova_design_tools() else None,
        "fast_lane": str(C.trova_fast_lane()) if C.trova_fast_lane() else None,
        "moduli_motore": sorted(p.name for p in C.DIR_STUDIO.glob("*.py"))
                         if C.DIR_STUDIO.is_dir() else [],
        "script": sorted(p.name for p in Path(__file__).resolve().parent.glob("*.py")),
    }
    uso = shutil.disk_usage(C.RADICE_REPO if C.RADICE_REPO.exists() else Path.cwd())
    rapporto["disco_libero_gb"] = round(uso.free / 1e9, 2)
    rapporto["problemi"] = [nome for nome in ("pillow", "numpy", "ffmpeg", "ffprobe")
                            if not rapporto[nome]]
    return rapporto


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Controlla strumenti (ffmpeg, Pillow, numpy), moduli del motore e spazio disco.")
    p.add_argument("--uscita", type=Path, help="salva anche il rapporto in questo file JSON")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    rapporto = controlla()
    C.log(f"Python {rapporto['python']} su {rapporto['sistema']}")
    for nome in ("pillow", "numpy", "ffmpeg", "ffprobe"):
        valore = rapporto[nome]
        C.log(f"{nome}: {valore if valore else 'MANCANTE'}")
    C.log(f"design_tools: {rapporto['design_tools'] or 'non ancora integrati (ok, funzioni locali attive)'}")
    C.log(f"fast lane: {rapporto['fast_lane'] or 'non ancora integrata (ok, solo piani)'}")
    C.log(f"Moduli motore in studio/: {len(rapporto['moduli_motore'])} "
          f"({', '.join(rapporto['moduli_motore'][:8]) or 'nessuno in questa vista'})")
    C.log(f"Script di automazione: {len(rapporto['script'])}")
    C.log(f"Disco libero: {rapporto['disco_libero_gb']} GB")
    if args.uscita:
        C.scrivi_json(args.uscita, rapporto, args.dry_run)
    if rapporto["problemi"]:
        C.avviso("strumenti mancanti: " + ", ".join(rapporto["problemi"]))
        return 1
    C.log("Ambiente pronto per gli script di automazione.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
