#!/usr/bin/env python3
"""Prepara un'intera stagione in blocco da una lista di descrizioni.

Ingresso: file .txt (una riga per episodio, "Titolo | descrizione") oppure
.json (lista di oggetti con titolo/descrizione/durata). Per ogni episodio
genera il piano con episodio_da_descrizione.py; con --render passa dalla
fast lane se presente. Riprendibile: gli episodi già fatti vengono saltati
salvo --forza. Stato salvato in stagione-stato.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import episodio_da_descrizione as EP  # noqa: E402


def leggi_lista(percorso: Path) -> list[dict]:
    """Legge la lista episodi da .json o .txt ('Titolo | descrizione')."""
    testo = percorso.read_text(encoding="utf-8")
    if percorso.suffix.lower() == ".json":
        dati = json.loads(testo)
        episodi = dati["episodi"] if isinstance(dati, dict) else dati
        return [{"titolo": e["titolo"], "descrizione": e.get("descrizione", ""),
                 "durata": int(e.get("durata", 26))} for e in episodi]
    episodi = []
    for riga in testo.splitlines():
        riga = riga.strip()
        if not riga or riga.startswith("#"):
            continue
        titolo, _, descrizione = riga.partition("|")
        episodi.append({"titolo": titolo.strip(), "descrizione": descrizione.strip(), "durata": 26})
    return episodi


def prepara_stagione(lista: Path, uscita: Path, render: bool = False,
                     forza: bool = False, dry_run: bool = False) -> dict:
    episodi = leggi_lista(lista)
    C.log(f"Stagione: {len(episodi)} episodi da {lista}")
    for nota in C.nota_moduli_opzionali():
        C.log(nota)
    percorso_stato = uscita / "stagione-stato.json"
    stato = {}
    if percorso_stato.exists() and not forza:
        try:
            stato = json.loads(percorso_stato.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            C.avviso("stato stagione illeggibile: riparto da zero")
    for i, ep in enumerate(episodi, 1):
        slug = C.slugify(ep["titolo"])
        if stato.get(slug, {}).get("stato") == "fatto" and not forza:
            C.log(f"[{i}/{len(episodi)}] salto '{ep['titolo']}' (già fatto)")
            continue
        C.log(f"[{i}/{len(episodi)}] preparo '{ep['titolo']}'")
        piano = EP.crea_piano(ep["titolo"], ep["descrizione"], ep["durata"])
        cartella = uscita / slug
        C.assicura_cartella(cartella, dry_run)
        C.scrivi_json(cartella / "piano-episodio.json", piano, dry_run)
        esito = "fatto"
        if render:
            fast_lane = C.trova_fast_lane()
            if fast_lane is None:
                C.avviso("fast lane non ancora integrata: piano scritto, render rimandato")
                esito = "piano-pronto"
            else:
                try:
                    C.esegui([sys.executable, str(fast_lane), "--piano",
                              str(cartella / "piano-episodio.json")], dry_run=dry_run)
                except subprocess.CalledProcessError:
                    esito = "errore-render"
        stato[slug] = {"titolo": ep["titolo"], "stato": esito, "clip": len(piano["clip"])}
        C.scrivi_json(percorso_stato, stato, dry_run)  # salva a ogni episodio: ripresa sicura
    fatti = sum(1 for v in stato.values() if v["stato"] == "fatto")
    C.log(f"Stagione finita: {fatti}/{len(episodi)} episodi completi.")
    return stato


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Prepara in blocco i piani di un'intera stagione da una lista di descrizioni.")
    p.add_argument("lista", type=Path, help="file .txt (Titolo | descrizione) o .json con gli episodi")
    p.add_argument("--uscita", type=Path, default=Path("stagione"),
                   help="cartella di uscita (predefinita: stagione)")
    p.add_argument("--render", action="store_true",
                   help="avvia anche la fast lane autonoma, se integrata")
    p.add_argument("--forza", action="store_true",
                   help="rifai anche gli episodi già completati")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if not args.lista.exists():
        C.avviso(f"lista non trovata: {args.lista}")
        return 2
    prepara_stagione(args.lista, args.uscita, args.render, args.forza, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
