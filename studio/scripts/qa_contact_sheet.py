#!/usr/bin/env python3
"""Controllo qualità: contact sheet ogni 2 secondi + metriche di dinamismo.

Misura quanto si muove l'immagine tra un fotogramma e l'altro (differenza
media) e quanta parte del video è praticamente ferma. Serve come cancello
QA: un episodio troppo statico viene segnalato prima della pubblicazione.
Serie AION ORBIT: niente voci, quindi il controllo è solo visivo.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

# Soglie del cancello dinamismo (differenza media 0-255 tra fotogrammi).
SOGLIA_MOTO_MINIMO = 2.0      # sotto: episodio troppo fermo
SOGLIA_FERMO = 1.0            # coppia di fotogrammi considerata "ferma"
SOGLIA_FRAZIONE_FERMA = 0.5   # oltre metà coppie ferme: bocciato


def metriche_dinamismo(fotogrammi) -> dict:
    """Metriche da una lista di array numpy in scala di grigi (o RGB).

    Ritorna moto medio/massimo, frazione di coppie ferme e verdetto.
    Con meno di 2 fotogrammi il verdetto è 'dati insufficienti'.
    """
    import numpy as np

    if len(fotogrammi) < 2:
        return {"fotogrammi": len(fotogrammi), "moto_medio": 0.0, "moto_massimo": 0.0,
                "frazione_ferma": 1.0, "verdetto": "dati insufficienti"}
    differenze = []
    for a, b in zip(fotogrammi, fotogrammi[1:]):
        differenze.append(float(np.mean(np.abs(a.astype(np.float32) - b.astype(np.float32)))))
    moto_medio = sum(differenze) / len(differenze)
    frazione_ferma = sum(1 for d in differenze if d < SOGLIA_FERMO) / len(differenze)
    ok = moto_medio >= SOGLIA_MOTO_MINIMO and frazione_ferma <= SOGLIA_FRAZIONE_FERMA
    return {"fotogrammi": len(fotogrammi),
            "differenze": [round(d, 3) for d in differenze],
            "moto_medio": round(moto_medio, 3),
            "moto_massimo": round(max(differenze), 3),
            "frazione_ferma": round(frazione_ferma, 3),
            "verdetto": "ok" if ok else "troppo statico"}


def estrai_fotogrammi(video: Path, cartella: Path, ogni_secondi: float = 2.0,
                      larghezza: int = 320, dry_run: bool = False) -> list[Path]:
    """Estrae un fotogramma ogni N secondi con ffmpeg."""
    C.assicura_cartella(cartella, dry_run)
    modello = cartella / "frame-%04d.png"
    C.esegui(["ffmpeg", "-y", "-v", "error", "-i", str(video),
              "-vf", f"fps=1/{ogni_secondi},scale={larghezza}:-2", str(modello)],
             dry_run=dry_run, descrizione=f"Estraggo un fotogramma ogni {ogni_secondi:g} s da {video.name}")
    return [] if dry_run else sorted(cartella.glob("frame-*.png"))


def crea_contact_sheet(immagini: list[Path], uscita: Path, colonne: int = 4,
                       etichette: list[str] | None = None, dry_run: bool = False) -> Path:
    """Griglia di fotogrammi con etichetta temporale sotto ognuno."""
    from PIL import Image, ImageDraw

    if dry_run:
        C.log(f"[dry-run] creerei la contact sheet {uscita} da {len(immagini)} fotogrammi")
        return uscita
    if not immagini:
        raise ValueError("nessun fotogramma per la contact sheet")
    miniature = [Image.open(p).convert("RGB") for p in immagini]
    w, h = miniature[0].size
    righe = (len(miniature) + colonne - 1) // colonne
    banda = 22
    foglio = Image.new("RGB", (colonne * w, righe * (h + banda)), (24, 24, 28))
    disegno = ImageDraw.Draw(foglio)
    for i, mini in enumerate(miniature):
        x, y = (i % colonne) * w, (i // colonne) * (h + banda)
        foglio.paste(mini, (x, y))
        etichetta = etichette[i] if etichette and i < len(etichette) else f"#{i + 1}"
        disegno.text((x + 6, y + h + 5), etichetta, fill=(255, 220, 120))
    C.assicura_cartella(uscita.parent)
    foglio.save(uscita)
    C.log(f"Contact sheet scritta: {uscita} ({len(miniature)} fotogrammi)")
    return uscita


def analizza_video(video: Path, uscita_dir: Path, ogni_secondi: float = 2.0,
                   dry_run: bool = False) -> dict:
    """Pipeline completa: estrazione, contact sheet, metriche, rapporto JSON."""
    import numpy as np
    from PIL import Image

    info = C.sonda_video(video)
    C.log(f"Video: {video} durata={info.get('durata_s', '?')}s "
          f"{info.get('larghezza', '?')}x{info.get('altezza', '?')}")
    with tempfile.TemporaryDirectory(prefix="aion-qa-") as tmp:
        frames = estrai_fotogrammi(video, Path(tmp), ogni_secondi, dry_run=dry_run)
        if dry_run:
            rapporto = {"video": str(video), "info": info, "dry_run": True,
                        "ogni_secondi": ogni_secondi}
            C.scrivi_json(uscita_dir / f"{video.stem}.qa.json", rapporto, dry_run=True)
            C.log("[dry-run] creerei anche la contact sheet e calcolerei le metriche")
            return rapporto
        etichette = [f"{i * ogni_secondi:g}s" for i in range(len(frames))]
        sheet = crea_contact_sheet(frames, uscita_dir / f"{video.stem}.contact.png",
                                   etichette=etichette)
        grigi = [np.asarray(Image.open(p).convert("L")) for p in frames]
        metriche = metriche_dinamismo(grigi)
    rapporto = {"video": str(video), "info": info, "ogni_secondi": ogni_secondi,
                "contact_sheet": str(sheet), "dinamismo": metriche}
    C.scrivi_json(uscita_dir / f"{video.stem}.qa.json", rapporto)
    C.log(f"Dinamismo: moto medio {metriche['moto_medio']}, "
          f"frazione ferma {metriche['frazione_ferma']}, verdetto: {metriche['verdetto']}")
    return rapporto


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Contact sheet ogni 2 secondi e controllo dinamismo (moto/fermo) di un video.")
    p.add_argument("video", type=Path, help="file video da controllare (mp4/mov/webm)")
    p.add_argument("--uscita", type=Path, default=Path("qa"),
                   help="cartella di uscita per contact sheet e rapporto (predefinita: qa)")
    p.add_argument("--ogni-secondi", type=float, default=2.0,
                   help="intervallo tra fotogrammi in secondi (predefinito: 2)")
    C.aggiungi_argomenti_comuni(p)
    args = p.parse_args(argv)
    if not args.video.exists():
        C.avviso(f"file non trovato: {args.video}")
        return 2
    rapporto = analizza_video(args.video, args.uscita, args.ogni_secondi, args.dry_run)
    # Codice 1 se il cancello QA boccia: utile in catene automatiche.
    return 1 if rapporto.get("dinamismo", {}).get("verdetto") == "troppo statico" else 0


if __name__ == "__main__":
    raise SystemExit(main())
