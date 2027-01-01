"""Gate benchmark film-3D AION: boccia i keyframe procedurali/piatti.

Verdetto Mirko (2027-01-01): la proof procedurale "fa schifo", il livello
richiesto e' quello dei video benchmark film-3D. Questo gate misura, su
un'immagine (keyframe o character sheet), le proprieta' che distinguono
davvero un rendering professionale da un disegno procedurale a campiture
piatte:

- continuita' di shading: quota di gradienti morbidi (modellato continuo)
  contro campiture piatte identiche pixel a pixel;
- morbidezza dei bordi: niente contorno a inchiostro uniforme e aliasing;
- ricchezza tonale: colori unici per area di primo piano;
- ricchezza colore: varieta' di saturazione (materiali, luce, AO);
- densita' di dettaglio: micro-gradienti di texture, non solo contorni.

Misure oneste su PIL+numpy (OpenCV usato solo se installato, per il check
volti). Niente trucchi: i punteggi di riferimento misurati il 2027-01-01
sono in docs/motore-benchmark.md (procedurale 24.9/100 BOCCIATO, cast sheet
professionale 82.5/100 PROMOSSO). Il gate non giudica storia o composizione:
un'immagine piatta ma ben composta viene bocciata lo stesso, perche' il
benchmark richiesto e' la finitura film-3D.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
from PIL import Image

try:  # opzionale: presente in requirements, non sempre nella VM
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None

SOGLIA_PROMOSSO = 60.0
SOGLIA_MIGLIORABILE = 45.0

PESI = dict(
    continuita_shading=30.0,
    assenza_campiture_piatte=20.0,
    bordi_morbidi=15.0,
    ricchezza_tonale=15.0,
    ricchezza_colore=10.0,
    densita_dettaglio=10.0,
)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _scala(valore: float, zero: float, pieno: float) -> float:
    """0 a `zero`, 1 a `pieno` (funziona anche con pieno < zero)."""
    if pieno == zero:
        return 0.0
    return _clamp01((valore - zero) / (pieno - zero))


def _maschera_primo_piano(a: np.ndarray) -> tuple[np.ndarray, bool]:
    """Primo piano = pixel lontani dal colore di sfondo (mediana bordi).

    Su una cast sheet lo sfondo crema piatto domina le statistiche globali:
    senza maschera anche il professionale sembra piatto. Se il primo piano
    e' quasi tutto o quasi niente (scena piena), si usa l'intera immagine.
    """
    bordi = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    sfondo = np.median(bordi, axis=0)
    dist = np.sqrt(((a - sfondo) ** 2).sum(2))
    fg = dist > 40
    quota = float(fg.mean())
    if quota < 0.05 or quota > 0.92:
        return np.ones(fg.shape, dtype=bool), False
    return fg, True


def metriche(img: Image.Image) -> dict:
    """Metriche grezze (primo piano) di un'immagine RGB."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    if a.shape[0] < 16 or a.shape[1] < 16:
        raise ValueError("immagine troppo piccola per il gate benchmark")
    fg, maschera_usata = _maschera_primo_piano(a)
    grigio = a.mean(2)

    gx = np.abs(np.diff(grigio, axis=1))
    gy = np.abs(np.diff(grigio, axis=0))
    coppie_x = fg[:, :-1] & fg[:, 1:]
    coppie_y = fg[:-1] & fg[1:]
    grad = np.concatenate([gx[coppie_x], gy[coppie_y]])
    if grad.size == 0:
        raise ValueError("primo piano vuoto: niente da valutare")

    # campitura piatta: vicino quasi identico in tutti i canali (robusto
    # anche se il procedurale viene salvato JPEG/WebP)
    diff_canali = np.abs(np.diff(a, axis=1)).max(2)
    piatto = float((diff_canali[coppie_x] <= 2).mean())

    lap = np.abs(-4 * grigio[1:-1, 1:-1] + grigio[:-2, 1:-1]
                 + grigio[2:, 1:-1] + grigio[1:-1, :-2] + grigio[1:-1, 2:])
    lap_fg = lap[fg[1:-1, 1:-1]]

    pixel_fg = a[fg]
    colori_unici = len(np.unique(pixel_fg.astype(np.uint8), axis=0))
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1.0), 0.0)[fg]

    scuri = pixel_fg[grigio[fg] < 80]
    # contorno a inchiostro: pixel scuri quasi tutti dello stesso colore
    varieta_scuri = float(scuri.std(0).mean()) if len(scuri) > 50 else 30.0

    return dict(
        dimensione=list(img.size),
        maschera_primo_piano=maschera_usata,
        quota_primo_piano=round(float(fg.mean()), 3),
        gradiente_morbido=round(float(((grad >= 0.5) & (grad < 12)).mean()), 4),
        gradiente_medio=round(float(((grad >= 12) & (grad < 40)).mean()), 4),
        bordi_duri=round(float((grad >= 40).mean()), 4),
        campiture_piatte=round(piatto, 4),
        colori_unici_primo_piano=int(colori_unici),
        colori_per_10k_pixel=round(colori_unici / max(len(pixel_fg), 1) * 10000),
        saturazione_media=round(float(sat.mean()), 3),
        saturazione_deviazione=round(float(sat.std()), 3),
        varieta_pixel_scuri=round(varieta_scuri, 1),
        nitidezza_laplaciano_medio=round(float(lap_fg.mean()), 2),
        laplaciano_p90=round(float(np.percentile(lap_fg, 90)), 1),
    )


def controllo_volti_mani(img: Image.Image) -> dict:
    """Placeholder onesto: senza OpenCV niente finta rilevazione.

    Con OpenCV usa la Haar cascade volti inclusa nel pacchetto; le mani
    non hanno un rilevatore leggero affidabile: restano verifica visiva.
    """
    if cv2 is None:
        return dict(disponibile=False, volti=None,
                    nota="OpenCV non installato: controllo volti/mani "
                         "da fare a vista sulla contact sheet")
    try:
        cascata = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        grigio = cv2.cvtColor(np.asarray(img.convert("RGB")),
                              cv2.COLOR_RGB2GRAY)
        volti = cascata.detectMultiScale(grigio, 1.1, 5)
        return dict(disponibile=True, volti=int(len(volti)),
                    nota="Haar frontale: i volti cartoon 3D possono non "
                         "essere rilevati; mani sempre a vista")
    except Exception as exc:  # pragma: no cover
        return dict(disponibile=False, volti=None,
                    nota=f"OpenCV presente ma controllo fallito: {exc}")


def valuta(img: Image.Image) -> dict:
    """Punteggio 0-100, verdetto e motivi in italiano."""
    m = metriche(img)
    componenti = dict(
        # modellato continuo: dal 20% di gradienti morbidi (piatto) all'80%
        continuita_shading=_scala(m["gradiente_morbido"], 0.20, 0.80),
        # campiture identiche: 60% = disegno piatto, 5% = shading vero
        assenza_campiture_piatte=_scala(m["campiture_piatte"], 0.60, 0.05),
        # bordi: pochi salti duri + scuri vari (niente inchiostro uniforme)
        bordi_morbidi=0.6 * _scala(m["bordi_duri"], 0.08, 0.01)
        + 0.4 * _scala(m["varieta_pixel_scuri"], 10.0, 32.0),
        # toni: scala logaritmica, 800 colori/10k px = palette piatta
        ricchezza_tonale=_scala(math.log(max(m["colori_per_10k_pixel"], 1)),
                                math.log(800), math.log(3500)),
        ricchezza_colore=_scala(m["saturazione_deviazione"], 0.10, 0.30),
        densita_dettaglio=_scala(m["gradiente_medio"], 0.03, 0.14),
    )
    punti = {k: round(componenti[k] * PESI[k], 1) for k in PESI}
    punteggio = round(sum(punti.values()), 1)

    motivi = []
    if m["campiture_piatte"] > 0.35:
        motivi.append(
            f"campiture piatte {m['campiture_piatte']:.0%} del primo piano: "
            "riempimenti uniformi procedurali, niente modellato")
    if m["gradiente_morbido"] < 0.45:
        motivi.append(
            f"shading continuo solo {m['gradiente_morbido']:.0%}: mancano "
            "gradienti morbidi di luce/materiale tipo film-3D")
    if m["bordi_duri"] > 0.045:
        motivi.append(
            f"bordi duri {m['bordi_duri']:.1%}: contorni netti/aliasing, "
            "non bordi morbidi da rendering")
    if m["varieta_pixel_scuri"] < 18:
        motivi.append("pixel scuri quasi tutti dello stesso colore: "
                      "contorno a inchiostro uniforme")
    if m["colori_per_10k_pixel"] < 1500:
        motivi.append(
            f"palette povera: {m['colori_per_10k_pixel']} colori/10k pixel "
            "di primo piano")
    if not motivi:
        motivi.append("modellato continuo, bordi morbidi e palette ricca: "
                      "finitura coerente col benchmark film-3D")

    if punteggio >= SOGLIA_PROMOSSO:
        verdetto = "PROMOSSO"
    elif punteggio >= SOGLIA_MIGLIORABILE:
        verdetto = "DA MIGLIORARE"
    else:
        verdetto = "BOCCIATO"
    return dict(punteggio=punteggio, verdetto=verdetto,
                soglia_promosso=SOGLIA_PROMOSSO, punti=punti,
                metriche=m, motivi=motivi,
                controllo_volti_mani=controllo_volti_mani(img))


def valuta_file(percorso: str) -> dict:
    with Image.open(percorso) as img:
        risultato = valuta(img)
    risultato["file"] = percorso
    return risultato


def promosso(percorso: str, soglia: float = SOGLIA_PROMOSSO) -> bool:
    return valuta_file(percorso)["punteggio"] >= soglia


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("uso: benchmark_gate_25d.py immagine [immagine...]",
              file=sys.stderr)
        return 2
    esito = 0
    for percorso in argv:
        r = valuta_file(percorso)
        print(json.dumps(r, indent=1, ensure_ascii=False))
        if r["verdetto"] != "PROMOSSO":
            esito = 1
    return esito


if __name__ == "__main__":
    raise SystemExit(main())
