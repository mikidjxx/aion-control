# AION ORBIT — Stagione 1

Serie ufficiale del motore interno, **Stile AION Rubber-Hose**.
Un astronauta si teleporta nello spazio e gli capitano sempre cose strane.

## Regole della serie (decise da Mirko)

- **Niente voci/dialoghi per ora**: episodi visivi, pantomima e recitazione
  facciale. Audio = musica + effetti puliti, nessun eco.
- Ogni episodio **pianeta diverso**, con palette, abitanti e **regola
  assurda** diversi. L'astronauta incontra o vede cose assurde.
- Short verticali 25–45 secondi, 30fps, niente testo in scena.

## Personaggi

- **L'Astronauta** (originale): tuta bianca, casco vetro, ciuffo marrone,
  zaino azzurro, stivali rossi, guanti bianchi, telecomando teleport al
  polso con pulsante rosso. Arti a tubo, occhi pie-cut, espressioni grandi.
- **Alieno verde** a tre occhi su antenne: abitante curioso ricorrente.
- **Robotino**: cuore-lampada giallo, guanti bianchi, compagno muto.
- Cameo: **criceto e papera spaziali** in bolla; AION come controllo
  missione/narratore visivo (cartelli, monitor, pollice in su — senza voce).

## Regola teleport / formula episodio

1. **Arrivo** (0–6s): teleport a spirale, atterraggio, prima reazione.
2. **Cosa assurda** (6–14s): la regola del pianeta si rivela in faccia.
3. **Escalation** (14–21s): abitanti + gag fisica sempre più grande.
4. **Twist** (21–27s): il pianeta non è quello che sembra.
5. **Cliffhanger teleport** (27–30s): pulsante, spirale, via — prossimo pianeta.

Arco stagione: il telecomando si scarica a ogni salto; nell'Ep.10 si rompe
e l'astronauta deve farsi aiutare dagli abitanti di tutti i pianeti.

## Episodi stagione 1

| Ep | Pianeta | Regola assurda | Hook |
|----|---------|----------------|------|
| 1 | Gelatina | il suolo rimbalza | rimbalza sempre più in alto… poi il pianeta apre un occhio |
| 2 | Specchio | tutto si muove al contrario | saluta e il suo riflesso scappa |
| 3 | Calzini | piovono calzini giganti | un calzino lo ingoia come un sacco a pelo |
| 5 | Lumache Turbo | lumache velocissime | gara persa contro una lumaca con casco |
| 5 | Gravità Pazza | la gravità cambia direzione | cade in su, poi di lato, poi in diagonale |
| 4 | Bolle | tutto vive dentro bolle | la sua bolla si innamora di un'altra bolla |
| 7 | Denti | montagne che sorridono | una montagna gli fa l'occhiolino |
| 8 | Eco Visiva | ogni gesto si ripete in ritardo | si stringe la mano da solo, tre volte |
| 9 | Formaggio | topi giganti astronauti | il criceto spaziale viene scambiato per re |
| 10 | Punto Interrogativo | il teleport si rompe | tutti gli abitanti tornano ad aiutarlo |

Generatore pianeti nel motore: `PLANETS` in `studio/simple_style_25d.py`
(palette cielo/suolo/accento + regola per episodio), libreria gag
`GAG_LIBRARY`, sfondi spaziali a strati, effetto teleport a spirale.

## Episodio 1 — Pianeta Gelatina (prova renderizzata)

30s, 720×1280, 30fps, nessuna voce. Caption inglese pronta:

> He teleported to a jelly planet… and the planet woke up 👀🪐
> AION ORBIT Ep.1 — new planet, new absurd problem every episode!
> #shorts #cartoon #astronaut #space #rubberhose #aionorbit #animation

AI-generated animation disclosure da mantenere in pubblicazione.

## Episodio 1 REMAKE (tool veri, 2026-12-31)

Mirko sul primo Ep.1: "fa schifo" — rifatto con i tool di animazione
(dettagli e stati onesti in `docs/tool-animazione.md`): xsheet/tween/
squash&stretch/IK (`studio/animation_tools_25d.py`), pianeta hero
Blender Cycles, inbetween optical-flow OpenCV, finishing ffmpeg
(curves/eq/unsharp/vignette/loudnorm). Renderer:
`studio/orbit_ep1_remake_25d.py` (30s, 720×1280, 30fps, niente voci).
Caption inglese:

> He teleported to a jelly planet… and the planet woke up 👀🪐
> AION ORBIT Ep.1 REMAKE — bouncing higher and higher was a mistake!
> #shorts #cartoon #astronaut #space #rubberhose #aionorbit #animation

AI-generated animation disclosure da mantenere in pubblicazione.

Stato reale (bible `studio/orbit_bible.json`): Ep.1 Gelatina, Ep.2 Specchio, Ep.3 Calzini, Ep.4 Bolle, Ep.5 Lumache Turbo completati; prossimi Gravità Pazza, Denti, Eco Visiva, Formaggio, Punto Interrogativo. Personaggi Livello 2 cel shading, preset fluido60, niente voci.
