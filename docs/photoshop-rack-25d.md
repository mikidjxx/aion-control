# Suite Photoshop-equivalente + rack hardware virtuale

Risposta alla domanda di Mirko ("non può essere utile insegnargli
Photoshop? se serve un hardware crealo o inventati qualcosa"): sì, ed è
stato costruito come **software headless**, non come Photoshop vero e non
come hardware vero. Zero spesa, offline, nessuna installazione pesante.

## Cosa c'è

`studio/photoshop_25d.py` (Pillow + numpy; OpenCV usato solo se già
presente — in questo ambiente è **assente** e non è stato installato):

- **Livelli** (`Document`/`Layer`): opacità, offset, visibilità, maschera,
  blend mode normal/multiply/screen/overlay/soft_light/add/darken/
  lighten/difference.
- **Maschere**: alpha, luminanza, pennello (tratti), feather.
- **Scontorno**: chroma key con despill, flood-fill dai bordi per sfondi
  uniformi, `auto`, rifinitura bordo (curva alpha + choke).
- **Pennelli**: paint, erase, clone stamp, heal approssimato (contesto
  sfumato, non content-aware).
- **Ritocco**: rimozione polvere/graffi (mediana locale), inpaint per
  diffusione (difetti piccoli: riempie col colore vicino, non inventa
  dettaglio).
- **Colore**: livelli, curve, HSL, temperatura, LUT preset
  warm/cold/teal_orange/mono/vintage/arena, `grade()`.
- **Filtri**: blur, sharpen, denoise, glow, vignetta, grana (con seme).
- **Testo**: solo `title_card`/`thumbnail`/`cover`. `purpose="in_scene"`
  solleva errore (regola 6 del Director: nessun testo in scena).
- **Compositing**: personaggio su plate con ombra di contatto
  sintetizzata, riflesso a dissolvenza, match della luce col plate.
- **Upscale** Lanczos + sharpen (non super-resolution AI), **batch**
  su schede/keyframe/thumbnail con report tempi.

Collegamento alla ricetta Director (stesso modulo):
`director_clean_sheet` (regola 1: scheda pulita/scontornata),
`director_composite_keyframe` (keyframe su plate vuoto),
`director_grade_plate`, `director_thumbnail` (titolo solo in copertina),
`director_qa_retouch` (regola 7: difetto piccolo → ritocco; grande →
`needs_regen=True`, rigenera il segmento).

`studio/studio_rack_25d.py` — rack virtuale, prestazioni misurate:

- **GPU virtuale**: contratto software. Se `studio/vgpu_25d.py` viene
  integrato lo delega (`detect_capabilities`), altrimenti backend
  dichiarato `cpu-numpy-pillow (stub contratto)`. Nessuna GPU fisica.
- **Nodi render**: pool di thread locali con coda/attivi/completati/
  falliti/tempi reali.
- **Cache storage**: LRU in RAM per asset/frame con hit/miss/eviction.
- **Rig camera** (i 4 movimenti della regola 4 + closeup) e **rig luci**
  (arena_giorno, tramonto_volcano, notte_luna, studio_scheda,
  teal_orange_cinema) applicabili alle immagini.
- `StudioRack.status()`: JSON con le stesse chiavi base di
  `progress_25d.py` (contratto `#engine-live`) + sezione `rack`.

Demo: `python3 studio/demo_photoshop_25d.py` → PNG prima/dopo scheda,
keyframe su plate, thumbnail, varianti grading + report JSON.
Test: `python3 -m unittest studio.test_photoshop_rack_25d` (12 test).

## Inventario bisogni (misurato in questo ambiente)

| Bisogno | Stato |
|---|---|
| Fotoritocco/compositing | presente (questa suite) |
| GIMP/Krita/Inkscape/ImageMagick | assenti, non installati (peso/RAM); non servono al motore |
| Font titoli | Baloo2 OFL nel repo, fallback DejaVu/Noto/default |
| Musica/SFX | generatori procedurali in `sound.py`; nessuna libreria campioni |
| TTS | hook Kokoro in `sound.speak` + `requirements.txt`; runtime/modello **non presenti** in questo ambiente → le voci non parlano finché non viene installato localmente |
| ffmpeg | presente |
| Storage/cache | LRU RAM + disco locale; nessun cloud (zero spesa) |
| Coda render | locale (thread + segmenti Director); nessuna coda distribuita |
| Monitoraggio | `progress_25d.py` → `#engine-live`; rack compatibile |
| GPU | virtuale (contratto); nessuna GPU fisica aggiunta |
| AI esterne | solo import manuale dal sito, mai automazione a pagamento |

`needs_inventory()` in `studio_rack_25d.py` rigenera questo inventario
dai controlli reali (moduli/comandi presenti).

## Limiti onesti vs Photoshop/hardware veri

- Niente selezione semantica/AI (soggetto, capelli), niente content-aware
  fill vero, niente super-resolution AI, niente PSD con livelli
  modificabili in Photoshop, niente pennelli sensibili alla pressione.
- Scontorno affidabile su green screen/sfondi uniformi; su foto complesse
  il bordo resta approssimato.
- Il rack non aggiunge potenza di calcolo: organizza CPU/cache/preset e
  misura i tempi. La velocità vera resta quella della macchina.
- Personaggi/plate delle demo sono disegnati proceduralmente: mostrano
  gli strumenti, non la qualità finale del cast.
