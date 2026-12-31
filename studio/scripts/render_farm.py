#!/usr/bin/env python3
"""Coda di render a segmenti, riprendibile, salvata in JSONL.

Ogni riga della coda è un lavoro: comando (lista, mai shell), stato
(in-attesa/fatto/errore), tentativi. Se il processo si interrompe, al
riavvio riprende dai lavori non completati. Pensata per render lunghi
spezzati in segmenti e per rigenerare solo il segmento bocciato dal QA.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

CODA_PREDEFINITA = Path("render-coda.jsonl")


def leggi_coda(percorso: Path) -> list[dict]:
    if not percorso.exists():
        return []
    lavori = []
    for riga in percorso.read_text(encoding="utf-8").splitlines():
        if riga.strip():
            lavori.append(json.loads(riga))
    return lavori


def scrivi_coda(percorso: Path, lavori: list[dict], dry_run: bool = False) -> None:
    testo = "".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lavori)
    C.scrivi_testo(percorso, testo, dry_run)


def aggiungi(percorso: Path, nome: str, comando: list[str], dry_run: bool = False) -> dict:
    lavori = leggi_coda(percorso)
    lavoro = {"id": len(lavori) + 1, "nome": nome, "comando": comando,
              "stato": "in-attesa", "tentativi": 0, "aggiunto": datetime.now().isoformat(timespec="seconds")}
    lavori.append(lavoro)
    scrivi_coda(percorso, lavori, dry_run)
    C.log(f"Aggiunto alla coda: #{lavoro['id']} {nome}")
    return lavoro


def esegui_coda(percorso: Path, max_lavori: int = 0, dry_run: bool = False) -> dict:
    """Esegue i lavori in attesa (o in errore); salta quelli già fatti."""
    lavori = leggi_coda(percorso)
    fatti = errori = saltati = 0
    for lavoro in lavori:
        if lavoro["stato"] == "fatto":
            saltati += 1
            continue
        if max_lavori and fatti + errori >= max_lavori:
            C.log("Limite lavori per questa sessione raggiunto, mi fermo qui.")
            break
        C.log(f"Eseguo #{lavoro['id']} {lavoro['nome']}: {' '.join(lavoro['comando'])}")
        if dry_run:
            C.log("[dry-run] non eseguo davvero")
            fatti += 1
            continue
        lavoro["tentativi"] += 1
        try:
            subprocess.run(lavoro["comando"], check=True, capture_output=True, text=True)
            lavoro["stato"] = "fatto"
            lavoro["finito"] = datetime.now().isoformat(timespec="seconds")
            fatti += 1
        except (subprocess.CalledProcessError, FileNotFoundError) as errore:
            lavoro["stato"] = "errore"
            lavoro["ultimo_errore"] = str(errore)[:300]
            errori += 1
            C.avviso(f"lavoro #{lavoro['id']} fallito, resta in coda per la ripresa")
        scrivi_coda(percorso, lavori)  # stato salvato dopo ogni lavoro
    riepilogo = {"fatti": fatti, "errori": errori, "saltati_gia_fatti": saltati,
                 "totale": len(lavori)}
    C.log(f"Coda: {fatti} fatti, {errori} errori, {saltati} già fatti, {len(lavori)} totali.")
    return riepilogo


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Coda di render a segmenti riprendibile (file JSONL, ripresa dopo interruzioni).")
    p.add_argument("--coda", type=Path, default=CODA_PREDEFINITA,
                   help="file della coda (predefinito: render-coda.jsonl)")
    sotto = p.add_subparsers(dest="azione", required=True)
    pa = sotto.add_parser("aggiungi", help="aggiunge un lavoro alla coda")
    pa.add_argument("--nome", required=True, help="nome leggibile del segmento")
    pa.add_argument("comando", nargs=argparse.REMAINDER,
                    help="comando da eseguire, dopo -- (es. -- python3 studio/render.py ...)")
    C.aggiungi_argomenti_comuni(pa)
    pe = sotto.add_parser("esegui", help="esegue/riprende i lavori in attesa")
    pe.add_argument("--max-lavori", type=int, default=0,
                    help="massimo lavori in questa sessione, 0 = tutti")
    C.aggiungi_argomenti_comuni(pe)
    ps = sotto.add_parser("stato", help="mostra lo stato della coda")
    C.aggiungi_argomenti_comuni(ps)
    args = p.parse_args(argv)

    if args.azione == "aggiungi":
        comando = args.comando[1:] if args.comando[:1] == ["--"] else args.comando
        if not comando:
            C.avviso("manca il comando: mettilo dopo --")
            return 2
        aggiungi(args.coda, args.nome, comando, args.dry_run)
    elif args.azione == "esegui":
        riepilogo = esegui_coda(args.coda, args.max_lavori, args.dry_run)
        return 1 if riepilogo["errori"] else 0
    else:
        for lavoro in leggi_coda(args.coda):
            C.log(f"#{lavoro['id']} [{lavoro['stato']}] {lavoro['nome']} "
                  f"(tentativi: {lavoro['tentativi']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
