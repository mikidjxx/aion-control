#!/usr/bin/env python3
"""Pacchetto social di un episodio: copertina, caption, hashtag, formati.

Prepara SOLO i file locali (miniatura, testo, export 9:16 / 1:1 / 16:9).
Non pubblica nulla su nessuna piattaforma (YouTube escluso per scelta):
il caricamento resta manuale dall'import del pannello.
Caption in inglese preselezionata, variante italiana inclusa.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

FORMATI = {"9:16": (720, 1280), "1:1": (1080, 1080), "16:9": (1280, 720)}
HASHTAG_BASE = ["#animation", "#cartoon", "#shorts", "#aionorbit", "#funnycartoon",
                "#2danimation", "#indieanimation", "#viralvideo"]
HASHTAG_IT = ["#cartonianimati", "#animazione", "#aionorbit", "#cartoon"]


def hashtag(titolo: str, lingua: str = "en", massimo: int = 12) -> list[str]:
    """Hashtag vincenti di base + tag dal titolo, senza doppioni."""
    base = HASHTAG_BASE if lingua == "en" else HASHTAG_IT + HASHTAG_BASE[:4]
    extra = [f"#{parola}" for parola in C.slugify(titolo).split("-") if len(parola) > 3]
    visti, risultato = set(), []
    for tag in extra + base:
        if tag not in visti:
            visti.add(tag)
            risultato.append(tag)
    return risultato[:massimo]


def genera_caption(titolo: str, descrizione: str = "", lingua: str = "en") -> str:
    """Caption pronta da incollare: gancio, descrizione, hashtag."""
    if lingua == "it":
        gancio = f"{titolo} 🚀 Guarda fino alla fine!"
        chiusura = "Nuovo episodio AION ORBIT, senza voci: solo azione e risate."
    else:
        gancio = f"{titolo} 🚀 Watch till the end!"
        chiusura = "New AION ORBIT episode, no voices: pure action and laughs."
    parti = [gancio]
    if descrizione.strip():
        parti.append(descrizione.strip())
    parti.append(chiusura)
    parti.append(" ".join(hashtag(titolo, lingua)))
    return "\n\n".join(parti) + "\n"


def crea_copertina(video: Path, uscita: Path, secondo: float = 1.0,
                   titolo: str = "", dry_run: bool = False) -> Path:
    """Miniatura dal fotogramma scelto, con titolo grande in basso."""
    if dry_run:
        C.log(f"[dry-run] creerei la copertina {uscita} dal secondo {secondo:g}")
        return uscita
    C.assicura_cartella(uscita.parent)
    temporanea = uscita.with_suffix(".frame.png")
    C.esegui(["ffmpeg", "-y", "-v", "error", "-ss", str(secondo), "-i", str(video),
              "-frames:v", "1", str(temporanea)],
             descrizione=f"Estraggo il fotogramma di copertina al secondo {secondo:g}")
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(temporanea).convert("RGB")
    if titolo:
        disegno = ImageDraw.Draw(img, "RGBA")
        h = img.height
        disegno.rectangle([0, h - max(60, h // 8), img.width, h], fill=(0, 0, 0, 170))
        try:
            font = ImageFont.load_default(size=max(28, img.width // 16))
        except TypeError:  # Pillow vecchie senza parametro size
            font = ImageFont.load_default()
        disegno.text((16, h - max(60, h // 8) + 10), titolo.upper()[:42],
                     fill=(255, 220, 80), font=font)
    img.save(uscita)
    temporanea.unlink(missing_ok=True)
    C.log(f"Copertina scritta: {uscita}")
    return uscita


def esporta_formato(video: Path, uscita: Path, formato: str, dry_run: bool = False) -> Path:
    """Export in un altro rapporto: sfondo sfocato riempie, niente tagli brutti."""
    larghezza, altezza = FORMATI[formato]
    filtro = (f"[0:v]split[a][b];[a]scale={larghezza}:{altezza}:force_original_aspect_ratio=increase,"
              f"crop={larghezza}:{altezza},gblur=sigma=24[bg];"
              f"[b]scale={larghezza}:{altezza}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
    if not dry_run:
        C.assicura_cartella(uscita.parent)
    C.esegui(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-filter_complex", filtro,
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
              "-c:a", "aac", "-movflags", "+faststart", str(uscita)],
             dry_run=dry_run, descrizione=f"Esporto il formato {formato} ({larghezza}x{altezza})")
    return uscita


def crea_pack(video: Path, uscita_dir: Path, titolo: str, descrizione: str = "",
              formati: list[str] | None = None, secondo_copertina: float = 1.0,
              dry_run: bool = False) -> dict:
    """Crea tutto il pacchetto e ritorna il manifesto dei file."""
    slug = C.slugify(titolo)
    cartella = uscita_dir / slug
    C.assicura_cartella(cartella, dry_run)
    manifesto = {"titolo": titolo, "video_sorgente": str(video), "file": {}}
    manifesto["file"]["copertina"] = str(
        crea_copertina(video, cartella / f"{slug}.thumb.png", secondo_copertina, titolo, dry_run))
    for lingua, nome in (("en", "caption.txt"), ("it", "caption.it.txt")):
        percorso = cartella / nome
        C.scrivi_testo(percorso, genera_caption(titolo, descrizione, lingua), dry_run)
        manifesto["file"][f"caption_{lingua}"] = str(percorso)
    for formato in formati or list(FORMATI):
        nome = f"{slug}.{formato.replace(':', 'x')}.mp4"
        manifesto["file"][f"video_{formato}"] = str(
            esporta_formato(video, cartella / nome, formato, dry_run))
    C.scrivi_json(cartella / "pack.json", manifesto, dry_run)
    C.log("Pacchetto social pronto (nessuna pubblicazione effettuata).")
    return manifesto


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Prepara copertina, caption EN/IT, hashtag ed export 9:16/1:1/16:9. Non pubblica nulla.")
    p.add_argument("video", type=Path, help="video dell'episodio")
    p.add_argument("--titolo", required=True, help="titolo dell'episodio per caption e copertina")
    p.add_argument("--descrizione", default="", help="descrizione breve da inserire nella caption")
    p.add_argument("--uscita", type=Path, default=Path("pack-social"),
                   help="cartella base di uscita (predefinita: pack-social)")
    p.add_argument("--formati", default="9:16,1:1,16:9",
                   help="formati da esportare separati da virgola (predefinito: 9:16,1:1,16:9)")
    p.add_argument("--secondo-copertina", type=float, default=1.0,
                   help="secondo del fotogramma di copertina (predefinito: 1)")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if not args.video.exists():
        C.avviso(f"file non trovato: {args.video}")
        return 2
    formati = [f.strip() for f in args.formati.split(",") if f.strip() in FORMATI]
    if not formati:
        C.avviso("nessun formato valido: usa 9:16, 1:1 o 16:9")
        return 2
    crea_pack(args.video, args.uscita, args.titolo, args.descrizione,
              formati, args.secondo_copertina, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
