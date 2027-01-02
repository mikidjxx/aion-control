# Software online gratis direttamente nel codice AION

Mirko: «alcuni saranno pure software online che puoi mettere nel codice
direttamente». Fatto: 3 software online gratuiti integrati come modulo
AION unico, caricati da CDN con versione pinnata — niente installazione
per Mirko, niente account, niente carta, niente chiavi.

## I 3 software

1. **PixiJS 8.24.0 — MIT** — overlay VFX 2D WebGPU/WebGL sopra la scena:
   anelli ruggito oro, 90 braci, glow, marker corpi. CDN ESM jsDelivr.
2. **Matter.js 0.20.0 — MIT** — fisica corpi rigidi 2D: Aion/rivale/roccia
   lava su suolo, gravità, contatti, impulso recoil. CDN script jsDelivr.
3. **Tone.js 15.1.22 — MIT** — cue audio Web Audio ai beat (inhale 0,90s,
   ruggito 1,35s, morso 2,45s, slam 3,50s, zap occhio rosso 5,00s),
   limiter −1 dB. Parte solo dopo gesto utente (policy browser).

Licenze MIT verificate sui repo ufficiali: uso commerciale in Italia
consentito conservando notice copyright/licenza dei pacchetti.
Niente `latest`: versioni pinnate nel codice, così un aggiornamento
esterno non rompe AION di sorpresa.

## Come si usa in AION (browser/sito/runner PC)

```js
import { createAionOnlineStack } from "./software_online.mjs";
const stack = await createAionOnlineStack({ container: document.querySelector("#stage") });
stack.start();                       // fisica Matter + overlay Pixi sincronizzati
button.onclick = () => stack.playCues();  // Tone dopo gesto Mirko
```

Per test/CI le stesse versioni si iniettano da vendor locale
(`libs: { pixi, matter, tone }`), senza rete.

## Proof reale (Node, API vere da vendor locale)

Gate PASS 15/15 (`gate.json`, `proof.mjs`):

- registro: 3 software, tutti MIT, CDN pinnate con versione;
- layout arena: scala 1,615 (2,6m vs 4,2m), Aion sinistra x162,
  rivale destra x389, margini sx 101,5px / dx 44,0px su 540×960;
- Matter vero: roccia cade 120,2px e si posa (y 761,24), corpi finiti,
  asse preservato, impulso muove la roccia (speed 1,553);
- Pixi vero: Graphics anello+90 braci, bounds reali 541×928,
  classi Application/Container/BlurFilter presenti nella 8.24.0;
- Tone vero: Frequency A4 = 440 Hz, synth Membrane/Noise/Metal/Limiter
  presenti, cue plan monotono.

Errore corretto iterando: roccia layout a x281 si sovrapponeva al rivale
(bordo sinistro 282) e la fisica la spingeva via; spostata a x254 nel
varco tra i corpi, caduta pulita.

## Gap onesto

- Proof Node su API reali, ma canvas Pixi WebGL/WebGPU e audio Tone
  vanno verificati nel browser vero (PC Mirko o sito live): qui niente
  GPU/browser, quindi overlay e suono non sono ancora visti/sentiti.
- Prima/dopo è schematico dai dati del gate, non un render Pixi e non
  un salto film-3D: personaggi sagome, monitor semantico resta FAIL.
- CDN = dipendenza di rete al primo caricamento; per produzione
  offline/self-host scaricare i file `dist` pinnati nel repo con le
  notice MIT (vendor locale già pronto fuori repo, 121 MB con deps).
- Matter è fisica 2D: utile previs/peso/contatti, non sostituisce
  rig/skinning 3D. Pixi è overlay 2D sopra la scena, non sculpt.

Nel merge raggruppato con approvazione Mirko: `software_online.mjs`,
`proof.mjs`, `prima_dopo.py`, `gate.json`, `registro.json`, `report.md`;
vendor e PNG fuori repo. Zero spend, niente carta, EverX evitato.
