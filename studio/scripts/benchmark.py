#!/usr/bin/env python3
"""Benchmark leggero della macchina: immagini, numeri, codifica video.

Misura in pochi secondi ridimensionamento Pillow, operazioni numpy e
(opzionale, --ffmpeg) una mini codifica di prova. Utile per capire se
questa macchina regge i render e confrontare prima/dopo modifiche.
Non scrive nulla salvo il rapporto JSON richiesto con --uscita.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402


def misura(nome: str, funzione) -> dict:
    inizio = time.perf_counter()
    funzione()
    secondi = round(time.perf_counter() - inizio, 4)
    C.log(f"{nome}: {secondi} s")
    return {"prova": nome, "secondi": secondi}


def prova_pillow() -> None:
    from PIL import Image
    img = Image.new("RGB", (1920, 1080), (80, 120, 200))
    for _ in range(20):
        img.resize((720, 1280)).resize((360, 640))


def prova_numpy() -> None:
    import numpy as np
    a = np.random.default_rng(7).random((720, 1280), dtype=np.float32)
    for _ in range(20):
        float(np.mean(np.abs(a - np.roll(a, 3, axis=1))))


def prova_ffmpeg() -> None:
    with tempfile.TemporaryDirectory(prefix="aion-bench-") as tmp:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                        "-i", "testsrc=size=720x1280:rate=24:duration=2",
                        "-c:v", "libx264", "-preset", "veryfast",
                        str(Path(tmp) / "prova.mp4")], check=True, capture_output=True)


def esegui_benchmark(con_ffmpeg: bool = False, dry_run: bool = False) -> dict:
    if dry_run:
        C.log("[dry-run] eseguirei le prove Pillow/numpy" + (" e ffmpeg" if con_ffmpeg else ""))
        return {"dry_run": True, "prove": []}
    prove = [misura("Pillow ridimensionamento x20", prova_pillow),
             misura("numpy differenza fotogrammi x20", prova_numpy)]
    if con_ffmpeg:
        if C.strumento_disponibile("ffmpeg"):
            prove.append(misura("ffmpeg codifica 2s 720x1280", prova_ffmpeg))
        else:
            C.avviso("ffmpeg non trovato: salto la prova di codifica")
    totale = round(sum(p["secondi"] for p in prove), 4)
    C.log(f"Benchmark finito in {totale} s totali.")
    return {"prove": prove, "totale_s": totale}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Benchmark leggero: Pillow, numpy e (opzionale) codifica ffmpeg di prova.")
    p.add_argument("--ffmpeg", action="store_true", help="includi la mini codifica ffmpeg (2 s)")
    p.add_argument("--uscita", type=Path, help="salva il rapporto in questo file JSON")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    rapporto = esegui_benchmark(args.ffmpeg, args.dry_run)
    if args.uscita:
        C.scrivi_json(args.uscita, rapporto, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
