# Tool filtri / correzione colore — batch 3 tool

Richiesta Mirko 2027-01-02: «inserisci tool di filtri strumenti di correzione e cose cosi».
Zero spend, niente carta, nessun merge senza approvazione (regola merge ogni 3 tool).

## I 3 tool inseriti (modulo `filtri.py`)

1. **FFmpeg filter chain** — licenza LGPL/GPL, uso commerciale consentito
   (obblighi solo sulla distribuzione del binario FFmpeg).
   Filtri: `eq`, `vibrance`, `colorbalance`, `curves`, `colortemperature`,
   `hqdn3d` (denoise), `unsharp`, `vignette`, `lut3d`.
   Preset pronti: `aion_film`, `arena_calda`, `notte_fredda`, `cartoon_vivido`.
2. **OpenCV 4.10 correzione immagine** — Apache-2.0, commerciale libero.
   White-balance gray-world parziale (preserva palette), CLAHE solo canale L,
   gamma, denoise bilaterale, unsharp mask.
3. **Pillow + LUT .cube originale AION** — Pillow HPND commerciale libero;
   LUT `aion-film-look.cube` (17³) originale nostra: S-curve, neri sollevati,
   split-tone ombre calde / alte luci oro (via ciano), saturazione +18%.
   Usabile in FFmpeg `lut3d` e in editor esterni. Più `ImageEnhance` + UnsharpMask.

Nota installazione: tentativo `pip install scikit-image colour-science imageio`
fallito per quota workspace piena (15 GB, ENOSPC); usati tool già presenti
(FFmpeg di sistema, OpenCV vendor, Pillow) — nessun download, zero spend.
Scikit-image/colour-science restano candidati batch successivo se si libera spazio.

## Proof prima/dopo (frame arena v008 beauty_014 + video v008)

- Saturazione 0,656 → **0,690** (+0,033)
- Contrasto std 0,247 → **0,283** (+0,035)
- Dettaglio gradiente 0,0199 → **0,0351** (+76%)
- Luminanza 0,392 → 0,416; clipping alte luci 8,95% → 9,36% (+0,41, sotto soglia +2)
- Video corretto FFmpeg preset `aion_film` + LUT: 540×960, 24 fps, 53 frame,
  diff media 4,001, **0 frozen**

Prima iterazione troppo aggressiva (saturazione giù, clipping +6,2) corretta
tarando CLAHE 2,0→1,4, WB 0,55→0,30, unsharp 1,45→1,30.

## Gate

PASS (saturazione/contrasto/dettaglio su, clipping alte luci contenuto, 0 frozen).
Dettaglio in `gate.json`.

## Gap onesto

Filtri/correzione migliorano colore, contrasto e dettaglio di proof esistenti;
non trasformano mesh primitive in film-3D (monitor benchmark resta FAIL su
forme/acting). Unsharp spinto può dare bordi crunchy su frame già saturi:
preset dosati, non applicare due volte sullo stesso clip.

## Merge raggruppato (in attesa approvazione Mirko)

In repo solo file leggeri: `filtri.py`, `proof.py`, `gate.json`, `report.md`,
`aion-film-look.cube`. Video/PNG proof fuori repo.
