# 3D cartoon AION — «Deve essere un 3D cartoon»

Obiettivo di Mirko: look 3D cartoon stilizzato tipo Pixar/DreamWorks, non
pupazzi piatti 2D. Ci sono **tre percorsi**, selezionabili ovunque con
`visual_style`:

| Preset | Cosa fa davvero | Dove gira |
|---|---|---|
| `3d-cartoon` (default) | Pseudo-3D volumetrico: shading per-pixel (diffuse+specular+fresnel/rim), arena in prospettiva, parallasse a 5 strati, ombre dinamiche, illusione di orbita camera, DOF, raggi di luce. Applicato anche sopra film v3/arena/cartone/gara. | Ovunque, zero GPU, deterministico |
| `3d-cartoon-blender` | 3D vero: mesh low-poly stilizzate, rig a pivot con keyframe, arena geometrica con folla/pilastri/stendardi, camera che orbita davvero, luci/ombre/DOF del renderer. In coda applica il look pseudo-3D (il render vero dura minuti: si lancia a mano, vedi sotto) e lo dichiara nei metadati. | Blender headless locale, Cycles CPU |
| `2.5d-classico` | Look storico piatto, per confronto/retrocompatibilità. | Ovunque |

Selezione: CLI (`--visual-style`), JSON del job (`"visual_style": "..."`),
pagina **engine** del sito (campo «Stile visivo», primo gruppo di campi).

```bash
# Pseudo-3D (clip campione arena, 12 s verticali)
python studio/cartoon3d_25d.py --out aion-3d.mp4 --duration 12
# Film v3 col look 3D cartoon
python studio/film_25d.py --visual-style 3d-cartoon --duration 30 --out film.mp4
# 3D vero Blender (probe + clip + sprite ibridi)
python studio/blender3d_25d.py --probe
python studio/blender3d_25d.py --out blender.mp4 --duration 7.2 --fps 10 \
    --width 320 --height 568 --samples 10 --threads 4
python studio/blender3d_25d.py --sprites sprite-3d/
```

## Blender headless: fattibilità misurata (2026-12-31)

- **Versione pinnata**: Blender **4.2.9 LTS** portable Linux x64.
  Download **355.259.956 byte** da mirror ufficiale
  (`mirrors.ocf.berkeley.edu/blender/release/Blender4.2/...`; il sito
  principale risponde 403 a questo ambiente), estratto **~1,3 GB** in
  `~/workspace/tools/blender-4.2.9/` (fuori dal repo). Licenza
  **GPL-3.0-or-later**: Blender è libero e gli output renderizzati sono
  dell'utente. Nessun account, nessuna chiave, zero spesa.
- **Eevee NON gira qui**: abortisce con `Couldn't open libEGL.so.1` —
  manca il contesto OpenGL/EGL e non c'è GPU (i driver Mesa llvmpipe ci
  sono, il loader EGL no; i pacchetti apt non sono scaricabili in questo
  ambiente). Workbench idem. Su un PC con GPU/scheda video Eevee sarebbe
  il percorso veloce: la stessa scena è pronta.
- **Cycles CPU gira headless** senza display e con poca RAM di scena
  (proof 180×320: picco scena ~15 MB). La macchina ha ~8 GB quasi pieni
  (spesso <1 GB liberi) e ~1,5 CPU condivise: si renderizza con thread
  limitati, `nice`, campioni bassi + denoiser OpenImageDenoise, adaptive
  sampling. Mai destabilizzata durante le prove.
- **Tempi misurati per frame** (sotto carico variabile degli altri lavori):
  - proof minimale 180×320, 8 campioni: **~1,7 s** di render;
  - scena completa 270×480, 8 campioni, senza denoiser: **6,3 s**;
  - scena completa 360×640, 12 campioni, con denoiser: **~17,8 s**;
  - scena completa 320×568, 10 campioni, con denoiser: **media 15,1 s**
    (segmento campione 7,2 s a 10 fps = 72 frame, render totale 1085 s
    sotto contesa con altri lavori; senza contesa ~10–13 s/frame).
  - sprite ibridi 512×512, 24 campioni: **~7,7 s/frame** (4 angoli).
  - pseudo-3D 720×1280: **~3,0 s/frame** sotto contesa (144 frame, 6 s);
    il solo postprocess ottimizzato costa ~0,9 s/frame a 720×1280.
  - a 720×1280 pieni un frame costa circa 4–5× il 320×568: per episodi
    interi in 3D vero serve GPU esterna (sotto) o il percorso ibrido.
- La scena è **tutta procedurale** (`studio/blender3d_25d.py`, eseguito
  dentro Blender): eroe e mostro gorilla con rig a pivot (spalle/testa),
  AION arbitro (corpo leone, testa squalo, smoking, cravatta crema, dente
  d'oro) sul podio, arena con gradinate/folla/8 pilastri/stendardi,
  montagne/nuvole/sole, orbita camera vera −30°…+30° con push-in e DOF
  f/4.5, ciclo duello 2,4 s (carica → pugno → impatto → reazione),
  squash&stretch. ~366 oggetti, ~90k triangoli. I pilastri frontali sono
  esclusi dal settore camera (in orbita occludevano i combattenti: nel
  campione il tratto Blender è rimontato dai frame liberi). Contorni cartoon
  Freestyle disponibili con `--freestyle` (più lento).

## Ibrido: asset 3D dentro il motore 2.5D

- `blender3d_25d.py --sprites DIR` esporta **sprite trasparenti** dell'eroe
  3D (turntable 4 angoli, film trasparente Cycles).
- `composite_sprite()` li mette dentro un frame 2.5D/pseudo-3D: il
  personaggio 3D vero recita sopra l'arena veloce del motore. È il modo
  economico per avere «personaggi 3D» in episodi lunghi: si renderizza
  una volta la libreria di pose/angoli, poi il motore compone a 24 fps.
- Stesso principio per **plate/keyframe**: render Blender dell'arena vuota
  come sfondo, personaggi del motore sopra (o viceversa).

## Fuel manuale: keyframe IA e GPU esterna (niente automazione sprecata)

- **Keyframe IA come look fuel (manuale)**: character sheet in 3 viste,
  arena vuota, keyframe inizio/fine generati a mano (Muse/ChatGPT/Claude
  o servizi gratuiti già nel pannello) → riferimento per palette/proporzioni
  della scena Blender e del pseudo-3D, oppure plate da comporre. Regole di
  regia già nel Director System: clip corte, una azione, max 2 protagonisti,
  beat a tempo, una mossa camera, fisica concreta, vincoli espliciti,
  QA contact sheet ogni 2 s. Nessuna chiamata automatica da qui.
- **GPU esterna manuale per 3D pesante** (verificare sempre termini/quote
  gratuite al momento dell'uso; nessun account creato da AION):
  1. **PC di Mirko con Blender**: stessa scena, Eevee su GPU = secondi a
     frame a 720×1280. Percorso consigliato per episodi 3D veri.
  2. **Render farm community** (es. SheepIt): punti guadagnati renderizzando
     per altri; manuale, file .blend da caricare a mano.
  3. **Notebook cloud gratuiti** (es. Colab/Kaggle): Blender headless con
     GPU a sessioni limitate; manuale, termini da rispettare.
  In tutti i casi il file da portare fuori è la scena generata da
  `blender3d_25d.py`; il risultato rientra dal passo Importa del sito.

## Gap onesto verso Pixar/DreamWorks

Cosa c'è ora: volume e luce coerente, personaggi 3D veri low-poly con
acting a keyframe, arena/prospettiva/parallasse, ombre e DOF veri (Blender)
o simulati bene (pseudo-3D), regia a beat, audio procedurale.

Cosa manca per il livello film: mesh scolpite con topologia da animazione
facciale (blendshape), rig completi IK/FK con dita e spine, capelli/stoffa
simulati, texture dipinte (skin, costumi), global illumination e
subsurface pieni a campioni alti, motion capture o acting da animatore,
render farm GPU. Il pseudo-3D resta un'illusione 2D molto curata; il
Blender locale è 3D vero ma low-poly e lento in CPU. Il salto successivo
vero è: modelli migliori (scolpiti o da librerie libere con licenza
compatibile) + Eevee/GPU sul PC o farm manuale + libreria sprite/pose
ibrida per gli episodi lunghi.

## Test

```bash
cd studio && python3 -m unittest test_cartoon3d_25d   # 8 test
node --test tests/cartoon3d-style.test.mjs            # preset nel pannello
```
