#!/usr/bin/env python3
"""Da una descrizione a un piano episodio pronto per il motore 2.5D.

Applica la ricetta di regia: immagini prima (schede personaggio in tre
viste, ambiente vuoto, keyframe inizio/fine), clip brevi con una sola
azione leggibile e massimo due protagonisti attivi, beat temporizzati
0-3s/3-6s/6-10s, un solo movimento camera per clip, fisica concreta,
vincoli espliciti. Serie AION ORBIT: niente voci.
Se studio/autonomy_fast_lane_25d.py è presente e si chiede --render, lo
chiama; altrimenti scrive solo il piano e lo spiega in italiano.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

VINCOLI = ["anatomia stabile, niente arti extra", "massimo due protagonisti attivi per clip",
           "nessuna comparsa improvvisa", "niente testo, cartelli o scritte",
           "niente voci né dialoghi (AION ORBIT)", "stesso stile cartoon in ogni clip"]
BEAT = [(0, 3, "aggancio: i protagonisti entrano e si capisce subito il problema"),
        (3, 6, "escalation: l'azione cresce, un solo movimento camera"),
        (6, 10, "gag/payoff: chiusura leggibile e fotogramma finale pulito")]


def estrai_protagonisti(descrizione: str, massimo: int = 2) -> list[str]:
    """Nomi propri citati nella descrizione (euristica leggera, max 2 attivi)."""
    candidati = re.findall(r"\b[A-Z][a-zàèéìòù]{2,}\b", descrizione)
    visti = []
    for nome in candidati:
        if nome not in visti:
            visti.append(nome)
    return visti[:massimo] or ["Protagonista A", "Protagonista B"]


def crea_piano(titolo: str, descrizione: str, durata_s: int = 26,
               serie: str = "AION ORBIT") -> dict:
    """Piano episodio strutturato a partire dalla descrizione libera."""
    protagonisti = estrai_protagonisti(descrizione)
    clip = []
    inizio = 0
    numero = 1
    while inizio < durata_s:
        fine = min(durata_s, inizio + 10)
        clip.append({
            "clip": numero, "da_s": inizio, "a_s": fine,
            "azione": descrizione.strip() if numero == 1 else "continuazione coerente dell'azione precedente",
            "protagonisti_attivi": protagonisti,
            "camera": "un solo movimento semplice (pan lenta oppure zoom leggero)",
            "fisica": "gravità e rimbalzi concreti: gli oggetti cadono, rimbalzano una volta e si fermano",
            "beat": [{"da_s": inizio + a, "a_s": min(fine, inizio + b), "scopo": scopo}
                     for a, b, scopo in BEAT if inizio + a < fine],
            "keyframe_inizio": f"clip{numero:02d}-inizio.png",
            "keyframe_fine": f"clip{numero:02d}-fine.png",
        })
        inizio, numero = fine, numero + 1
    return {
        "titolo": titolo, "slug": C.slugify(titolo), "serie": serie,
        "descrizione": descrizione.strip(), "durata_s": durata_s, "voci": False,
        "immagini_prima": {
            "schede_personaggio": [f"{C.slugify(p)}-scheda-3viste.png" for p in protagonisti],
            "ambiente_vuoto": "ambiente-vuoto.png",
            "nota": "generare prima le immagini, poi le clip dai keyframe inizio/fine",
        },
        "protagonisti": protagonisti, "clip": clip, "vincoli": VINCOLI,
        "qa": "contact sheet ogni 2s con qa_contact_sheet.py; rigenerare solo il segmento bocciato",
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Trasforma una descrizione in piano episodio (beat, keyframe, vincoli) per il motore 2.5D.")
    p.add_argument("--titolo", required=True, help="titolo dell'episodio")
    p.add_argument("--descrizione", required=True,
                   help="descrizione libera dell'episodio, es. 'Leo insegue un calzino gigante sul pianeta Calzini'")
    p.add_argument("--durata", type=int, default=26, help="durata totale in secondi (predefinita: 26)")
    p.add_argument("--serie", default="AION ORBIT", help="nome della serie (predefinito: AION ORBIT)")
    p.add_argument("--uscita", type=Path, default=Path("episodi"),
                   help="cartella di uscita (predefinita: episodi)")
    p.add_argument("--render", action="store_true",
                   help="se presente la fast lane autonoma, avviala con questo piano")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)

    for nota in C.nota_moduli_opzionali():
        C.log(nota)
    piano = crea_piano(args.titolo, args.descrizione, args.durata, args.serie)
    cartella = args.uscita / piano["slug"]
    C.assicura_cartella(cartella, args.dry_run)
    percorso_piano = cartella / "piano-episodio.json"
    C.scrivi_json(percorso_piano, piano, args.dry_run)
    C.log(f"Piano pronto: {len(piano['clip'])} clip, protagonisti {', '.join(piano['protagonisti'])}, niente voci.")

    if args.render:
        fast_lane = C.trova_fast_lane()
        if fast_lane is None:
            C.avviso("render richiesto ma autonomy_fast_lane_25d.py non è ancora integrata: "
                     "ho scritto solo il piano, nessun render avviato.")
            return 0
        comando = [sys.executable, str(fast_lane), "--piano", str(percorso_piano)]
        try:
            C.esegui(comando, dry_run=args.dry_run, descrizione="Avvio la fast lane autonoma")
        except subprocess.CalledProcessError as errore:
            C.avviso(f"la fast lane ha restituito errore {errore.returncode}; piano conservato in {percorso_piano}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
