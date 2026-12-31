#!/usr/bin/env python3
"""Backup versionato degli asset con manifesto e impronte SHA-256.

Copia una cartella in una nuova cartella con data/ora (mai sovrascrive un
backup precedente) e scrive manifesto.json con dimensione e hash di ogni
file: così si può verificare che la copia sia integra. Solo locale.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402


def crea_backup(sorgente: Path, destinazione_base: Path, dry_run: bool = False) -> dict:
    if not sorgente.is_dir():
        raise FileNotFoundError(f"cartella sorgente non trovata: {sorgente}")
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    destinazione = destinazione_base / f"{sorgente.name}-{marca}"
    file_elenco = []
    for percorso in sorted(sorgente.rglob("*")):
        if percorso.is_file() and not percorso.is_symlink():
            relativo = percorso.relative_to(sorgente)
            file_elenco.append({"percorso": str(relativo),
                                "dimensione_byte": percorso.stat().st_size,
                                "sha256": C.sha256_file(percorso)})
            if dry_run:
                C.log(f"[dry-run] copierei {relativo} in {destinazione}")
            else:
                obiettivo = destinazione / relativo
                C.assicura_cartella(obiettivo.parent)
                shutil.copy2(percorso, obiettivo)
    manifesto = {"sorgente": str(sorgente), "destinazione": str(destinazione),
                 "creato": datetime.now().isoformat(timespec="seconds"),
                 "file": file_elenco,
                 "totale_byte": sum(f["dimensione_byte"] for f in file_elenco)}
    C.scrivi_json(destinazione / "manifesto.json", manifesto, dry_run)
    C.log(f"Backup {'simulato' if dry_run else 'completato'}: {len(file_elenco)} file, "
          f"{manifesto['totale_byte']} byte -> {destinazione}")
    return manifesto


def verifica_backup(cartella_backup: Path) -> dict:
    """Ricontrolla gli hash del manifesto; segnala file mancanti o diversi."""
    import json

    manifesto = json.loads((cartella_backup / "manifesto.json").read_text(encoding="utf-8"))
    problemi = []
    for voce in manifesto["file"]:
        percorso = cartella_backup / voce["percorso"]
        if not percorso.exists():
            problemi.append(f"mancante: {voce['percorso']}")
        elif C.sha256_file(percorso) != voce["sha256"]:
            problemi.append(f"diverso: {voce['percorso']}")
    C.log(f"Verifica backup: {len(manifesto['file'])} file, {len(problemi)} problemi.")
    for problema in problemi:
        C.avviso(problema)
    return {"file": len(manifesto["file"]), "problemi": problemi}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Backup versionato di una cartella asset con manifesto SHA-256.")
    p.add_argument("sorgente", type=Path, help="cartella da salvare")
    p.add_argument("--destinazione", type=Path, default=Path("backup"),
                   help="cartella base dei backup (predefinita: backup)")
    p.add_argument("--verifica", type=Path,
                   help="invece di copiare, verifica un backup esistente (cartella con manifesto.json)")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if args.verifica:
        return 1 if verifica_backup(args.verifica)["problemi"] else 0
    try:
        crea_backup(args.sorgente, args.destinazione, args.dry_run)
    except FileNotFoundError as errore:
        C.avviso(str(errore))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
