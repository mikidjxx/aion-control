"""Base44 come nodo MANUALE satellite AION. Zero spese, niente account da noi.

Ricerca 2027-01-01 (pricing/docs/terms Base44, Wix):
- Free: 25 message credits/mese (max 5/giorno), 100 integration credits,
  fino a 5 app, app PUBBLICHE (non private), niente dominio custom.
- Export codice ZIP e sync GitHub solo da Builder ($40/mese annuale):
  sul free il codice NON esce. Anche esportato, il backend resta Base44
  (niente self-hosting): database/login/funzioni dipendono dal loro SDK.
- Termini: l'utente possiede codice/app generati e puo' usarli
  commercialmente, MA concede a Base44 licenza perpetua sui dati/output
  per gestire/migliorare il servizio, training incluso (escluso solo
  Enterprise). Mai dati privati, segreti, token o dati personali dei fan.

Verdetto: Base44 NON entra nel nucleo (sito/motore restano Cloudflare +
repo nostro). Uso genuino e legale: app satellite PUBBLICHE usa-e-getta
create a mano da Mirko con pacchetto prompt generato dal motore:
votazione prossimo pianeta, raccolta idee gag, guida episodi fan.
I risultati rientrano in AION via CSV esportato a mano e validato qui.
Niente scraping, niente automazione del builder, niente account creati.
"""
from __future__ import annotations

import csv
import io
import re

NODO = dict(
    id="base44-satellite", provider=None, stato="manuale",
    modello="Base44 free (app builder Wix), solo manuale Mirko",
    quota="25 message credits/mese (5/giorno), 100 integration credits, 5 app pubbliche",
    costo_minuti=0.0,
    nota="satellite pubblico fan; mai nucleo, mai dati privati/segreti",
)

# Regole dure del nodo: se una richiesta le viola, il pacchetto non nasce.
VIETATO = [
    "segreti", "token", "password", "api key", "dati personali",
    "email dei fan", "pagamenti", "login utenti aion", "database motore",
    "coda pubblicazione", "upload youtube", "upload tiktok",
]

TEMPLATE = {
    "votazione-pianeta": dict(
        titolo="Vota il prossimo pianeta AION ORBIT",
        scopo="I fan votano il prossimo pianeta dell'astronauta e del criceto.",
        campi=["pianeta", "voti"],
        prompt=("Create a public, mobile-first voting page for the cartoon "
                "series AION ORBIT. Show 4 planet options with big emoji-free "
                "cards, one vote button each, live percentage bars and a "
                "thank-you state. No login, no personal data, no payments. "
                "Dark navy background, violet accents, rounded cards, "
                "English text. Store only planet name and vote count.")),
    "idee-gag": dict(
        titolo="Proponi una gag AION",
        scopo="Raccolta idee gag pubbliche da trasformare in episodi.",
        campi=["idea", "personaggio", "voti"],
        prompt=("Create a public, mobile-first idea board for AION-STUDIO "
                "cartoons. Visitors submit a short gag idea (max 140 chars) "
                "and pick a character (astronaut, hamster, robot, alien). "
                "No login, no names, no emails, no payments. List ideas "
                "with a like button. Dark navy background, violet accents, "
                "English text. Store only idea, character and likes.")),
    "guida-episodi": dict(
        titolo="Guida episodi AION",
        scopo="Catalogo pubblico episodi con link ai canali ufficiali.",
        campi=["episodio", "titolo", "link"],
        prompt=("Create a public, mobile-first episode guide for AION "
                "ORBIT. Grid of episode cards with title, planet and a "
                "watch button linking out. No login, no personal data, no "
                "payments, no video hosting. Dark navy background, violet "
                "accents, English text.")),
}


def guard_richiesta(testo: str) -> list[str]:
    """Motivi di blocco in italiano; lista vuota = richiesta pulita."""
    basso = (testo or "").lower()
    return [f"vietato su Base44 free pubblico: {v}" for v in VIETATO
            if v in basso]


def pacchetto(tipo: str, opzioni: list[str] | None = None) -> dict:
    """Pacchetto manuale pronto da incollare in Base44 (Mirko, a mano)."""
    if tipo not in TEMPLATE:
        raise ValueError(f"tipo satellite sconosciuto: {tipo} "
                         f"(validi: {', '.join(TEMPLATE)})")
    t = TEMPLATE[tipo]
    prompt = t["prompt"]
    if opzioni:
        pulite = [o.strip() for o in opzioni if o.strip()][:8]
        problemi = guard_richiesta(" ".join(pulite))
        if problemi:
            raise ValueError("; ".join(problemi))
        prompt += " Options: " + ", ".join(pulite) + "."
    return dict(
        tipo=tipo, titolo=t["titolo"], scopo=t["scopo"], prompt=prompt,
        campi_csv=t["campi"],
        checklist=[
            "Crea account free Base44 tu, nessuna carta",
            "Nuova app: incolla il prompt (1 message credit, max 5/giorno)",
            "App pubblica: niente dati privati, segreti o login AION",
            "Controlla su telefono, poi condividi il link ai fan",
            "Ogni tanto esporta i dati in CSV e reimportali in AION",
            "Mai pagare Builder per export: il nucleo resta nostro",
        ],
        quota=NODO["quota"],
    )


def valida_csv(tipo: str, testo_csv: str) -> dict:
    """Valida il CSV rientrato da Base44 prima di usarlo nel motore."""
    if tipo not in TEMPLATE:
        raise ValueError(f"tipo satellite sconosciuto: {tipo}")
    attesi = TEMPLATE[tipo]["campi"]
    righe = list(csv.DictReader(io.StringIO(testo_csv or "")))
    if not righe:
        return dict(ok=False, motivi=["CSV vuoto"], righe=[])
    colonne = [c.strip().lower() for c in (righe[0].keys() or [])]
    motivi = []
    for campo in attesi:
        if campo not in colonne:
            motivi.append(f"colonna mancante: {campo}")
    pulite = []
    for r in righe[:500]:
        riga = {k.strip().lower(): (v or "").strip()[:200]
                for k, v in r.items() if k}
        if any(re.search(r"[\w.]+@[\w.]+\.\w+", v) for v in riga.values()):
            motivi.append("riga con email scartata: niente dati personali")
            continue
        pulite.append(riga)
    return dict(ok=not motivi, motivi=motivi, righe=pulite)


if __name__ == "__main__":
    import json
    import sys
    tipo = sys.argv[1] if len(sys.argv) > 1 else "votazione-pianeta"
    print(json.dumps(pacchetto(tipo), ensure_ascii=False, indent=2))
