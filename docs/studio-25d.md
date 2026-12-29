# AION Studio: scene in 2.5D

Dal 28 dicembre 2026 lo studio anima in 2.5D (scelta di Master): figure ritagliate dal disegno che si muovono davvero, forme semplici, contorni netti. Tutto gira su processore, senza servizi esterni e senza costi.

| Passo | Comando | Risultato |
|---|---|---|
| Ritaglio | `python studio/cut_25d.py MODELLI disegno.png CARTELLA [x,y,raggio ...]` | `figure.png`, `background.png`, `depth.png` |
| Movimento | `python studio/puppet_25d.py CARTELLA/s01.json CARTELLA/s01.mp4` | clip 1080x1920, 24 fps, massimo 30 s |
| Pezzi rigidi | `python studio/workshop.py render25d CARTELLA` | clip 576x1024 da `sNN.rig.json` |

`x,y,raggio` indica le luci del personaggio che vanno tolte anche dallo sfondo. Guardare sempre i tre livelli prima di animare e la clip prima del montaggio: i test controllano il programma, non la bellezza.

## IA usate

- **isnet-anime** (Apache 2.0): stacca i personaggi dallo sfondo.
- **LaMa** (Apache 2.0): ridipinge lo sfondo dietro di loro, così quando si muovono non resta un doppione.
- **Depth Anything V2 Small** (Apache 2.0; gli altri formati no): dà la distanza, così la camera muove di più ciò che è vicino.

I file dei modelli non stanno nel repository: gli indirizzi sono in testa a `studio/cut_25d.py`. Pacchetti: `numpy opencv-python-headless onnxruntime`.

## Limiti

`puppet_25d.py` è fatto per gesti calmi: respiro, testa, braccia, orecchie, coda, occhi e bocca. Una rotazione oltre circa 15 gradi deforma il disegno. Corse e lotte richiedono uno scheletro. La bocca segue il volume della voce, non le singole vocali.

Esempio di scena (misure in pixel del disegno, tempi in secondi):

```json
{"duration": 5, "figure": "figure.png", "background": "background.png", "depth": "depth.png", "figure_depth": 0.8,
 "camera": [[0, -34, 0, 1.02], [5, 34, -6, 1.09]], "fog": 0.7, "embers": 26,
 "bends": [{"name": "arm", "pivot": [195, 470], "area": [[60, 180], [262, 180], [245, 470], [120, 500]], "soft": 16,
            "keys": [[0, 0, 0, 6], [0.8, 0, 0, -7], [1.5, 0, 0, 5]]},
           {"name": "breath", "pivot": [380, 700], "area": [[-50, -50], [820, -50], [820, 520], [-50, 520]], "soft": 70,
            "motion": {"name": "breathing", "strength": 1.6}}],
 "blinks": [{"eye": [352, 246, 19, 10.5], "times": [0.7, 2.6]}],
 "mouth": {"at": [383, 293], "width": 24, "voice": "zeta.wav", "from": 1.2},
 "glows": [{"at": [178, 300], "radius": 120, "follow": "arm", "strength": 0.42}]}
```

