"""Utilità condivise per gli script di automazione AION-STUDIO.

Solo libreria standard (+ Pillow/numpy/ffmpeg dove serve, importati dai
singoli script). Nessun segreto, nessuna pubblicazione, spesa zero:
tutto gira in locale. Log in italiano semplice.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

# Radice del repository dedotta dalla posizione: studio/scripts/_common.py
RADICE_REPO = Path(__file__).resolve().parents[2]
DIR_STUDIO = RADICE_REPO / "studio"


def log(messaggio: str) -> None:
    """Stampa una riga di log in italiano con orario."""
    print(f"[{datetime.now():%H:%M:%S}] {messaggio}", flush=True)


def avviso(messaggio: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] ATTENZIONE: {messaggio}", file=sys.stderr, flush=True)


def aggiungi_argomenti_comuni(parser) -> None:
    """Aggiunge --dry-run e --verbose (testi di aiuto in italiano)."""
    parser.add_argument("--dry-run", action="store_true",
                        help="prova a vuoto: mostra cosa farebbe, senza scrivere o cancellare nulla")
    parser.add_argument("--verbose", action="store_true",
                        help="mostra più dettagli durante il lavoro")


def slugify(testo: str, massimo: int = 60) -> str:
    """Trasforma un titolo in nome-file sicuro (minuscole, trattini)."""
    testo = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", testo).strip("-").lower()
    return (slug[:massimo].strip("-") or "senza-titolo")


def assicura_cartella(percorso: Path, dry_run: bool = False) -> Path:
    if dry_run:
        log(f"[dry-run] creerei la cartella {percorso}")
    else:
        percorso.mkdir(parents=True, exist_ok=True)
    return percorso


def scrivi_json(percorso: Path, dati, dry_run: bool = False) -> None:
    if dry_run:
        log(f"[dry-run] scriverei {percorso} ({len(json.dumps(dati, ensure_ascii=False))} caratteri JSON)")
        return
    assicura_cartella(percorso.parent)
    percorso.write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log(f"Scritto {percorso}")


def scrivi_testo(percorso: Path, testo: str, dry_run: bool = False) -> None:
    if dry_run:
        log(f"[dry-run] scriverei {percorso} ({len(testo)} caratteri)")
        return
    assicura_cartella(percorso.parent)
    percorso.write_text(testo, encoding="utf-8")
    log(f"Scritto {percorso}")


def sha256_file(percorso: Path, blocco: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for pezzo in iter(lambda: f.read(blocco), b""):
            h.update(pezzo)
    return h.hexdigest()


def esegui(comando: list[str], dry_run: bool = False, descrizione: str = "") -> subprocess.CompletedProcess | None:
    """Esegue un comando esterno (mai shell). In dry-run lo mostra soltanto."""
    if descrizione:
        log(descrizione)
    if dry_run:
        log("[dry-run] comando: " + " ".join(str(c) for c in comando))
        return None
    log("Comando: " + " ".join(str(c) for c in comando))
    return subprocess.run(comando, check=True, capture_output=True, text=True)


def strumento_disponibile(nome: str) -> str | None:
    """Percorso di ffmpeg/ffprobe ecc., oppure None se manca."""
    return shutil.which(nome)


def sonda_video(percorso: Path) -> dict:
    """Durata/dimensioni/fps via ffprobe; dizionario vuoto se non possibile."""
    if not strumento_disponibile("ffprobe") or not percorso.exists():
        return {}
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", str(percorso)],
            check=True, capture_output=True, text=True).stdout
        dati = json.loads(out)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return {}
    video = next((s for s in dati.get("streams", []) if s.get("codec_type") == "video"), {})
    fmt = dati.get("format", {})
    fps = 0.0
    if "/" in str(video.get("r_frame_rate", "")):
        num, den = video["r_frame_rate"].split("/")
        fps = float(num) / float(den) if float(den) else 0.0
    return {"durata_s": round(float(fmt.get("duration", 0) or 0), 3),
            "dimensione_byte": int(fmt.get("size", 0) or 0),
            "larghezza": video.get("width"), "altezza": video.get("height"),
            "fps": round(fps, 3)}


def trova_design_tools() -> Path | None:
    """Cartella studio/design_tools/ se integrata, altrimenti None."""
    candidata = DIR_STUDIO / "design_tools"
    return candidata if candidata.is_dir() else None


def trova_fast_lane() -> Path | None:
    """File studio/autonomy_fast_lane_25d.py se integrato, altrimenti None."""
    candidato = DIR_STUDIO / "autonomy_fast_lane_25d.py"
    return candidato if candidato.is_file() else None


def nota_moduli_opzionali() -> list[str]:
    """Messaggi chiari (non errori) sui moduli integrati separatamente."""
    note = []
    if trova_design_tools() is None:
        note.append("studio/design_tools/ non ancora presente: uso le funzioni locali di riserva.")
    if trova_fast_lane() is None:
        note.append("studio/autonomy_fast_lane_25d.py non ancora presente: preparo solo il piano, senza render automatico.")
    return note


def percorso_sicuro(percorso: Path, radice: Path) -> bool:
    """True se percorso sta dentro radice (protezione per pulizia/backup)."""
    try:
        percorso.resolve().relative_to(radice.resolve())
        return True
    except ValueError:
        return False
