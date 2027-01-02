# Animazioni JavaScript in AION (2027-01-02)

Una sola timeline, cinque renderer. Modulo: `studio/js_animation_25d.py`.

| Backend | Livelli | Uso | Licenza |
|---|---|---|---|
| WAAPI `element.animate` | L0/L2/L3/L5 | UI sito + preview, pause/reverse/seek | API nativa |
| `requestAnimationFrame` | L1-L4 | canvas/fisica fixed-timestep deterministico | API nativa |
| IntersectionObserver | L0 | reveal allo scroll, niente scroll listener | API nativa |
| GSAP | solo UI sito | timeline menu/card/transizioni | Standard No Charge (Webflow) |
| Lottie | L3/UI | loop vettoriali JSON mascotte/icone | MIT |
| Three.js | L1/L5 | layer 3D + camera keyframes | MIT |

## Regole

- Solo `transform`/`opacity`: il guard rifiuta width/top/margin (layout thrash).
- `prefers-reduced-motion`: movimento disattivato, stato istantaneo (snippet
  sito + CSS già presente). Lo snippet aggiunge WAAPI/IO/rAF, oggi assenti.
- Export deterministico: `sample_timeline(tracks, durata, fps=60)` produce
  frame identici a ogni run (121 frame per 2s), stessa spec per preview
  browser, finishing ffmpeg/Godot e QA movimento.
- Energia per livello: personaggi L2/L3 devono dominare ambiente L1
  (demo: 1168 vs 0,36); env-only viene rifiutato, come da movement levels.
- GSAP guard licenza: la Standard No Charge (eff. 2025-04-30) consente uso
  commerciale inclusi plugin ex-Club, ma vieta l'uso in tool visuali
  no-code di animazione concorrenti di Webflow. AION è un prodotto di
  creazione animazioni: GSAP solo per chrome UI del sito, mai editor
  timeline/builder utente. Le timeline motore usano WAAPI/rAF nativi.
- Lottie/Three MIT: liberi anche commerciali, mantenere notice.

## Integrazione sito

`site_snippet()` va inserito in `public/index.html` nel merge coordinato
con fix difetti/icone (stesso file): reveal `.reveal` via IO+WAAPI,
loop rAF fixed-step per canvas/mascotte. Nessun handler esistente toccato.
