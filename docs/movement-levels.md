# Movement levels L0-L5 (move-in-action)

Modulo: `studio/movement_levels_25d.py`. Nato dal verdetto di Mirko sulla
prova acting-leap: si muoveva solo l'ambiente, in modo confuso.

- L0 layout/timing: beat, una azione leggibile, anticipazione, contatti.
- L1 ambiente: pulse portale, ripple suolo, parallasse lenta (cappata).
- L2 corpo: traiettoria salto/hop/step, squash-stretch, lean.
- L3 arti/faccia: braccia, head bob/tilt, sciarpa con lag secondario.
- L4 props/contatto: ombra sincronizzata all'altezza, polvere all'atterraggio,
  particelle con direzione del beat, squash del suolo.
- L5 camera/finish: tracking segue la radice eroe (mai shake casuale),
  push solo sul beat eroe, transizioni smear brevi (0,3s), vignetta/DOF.

`choreography(beat, t)` è pura e deterministica: stessa spec per render
ffmpeg/Godot, preview JS (WAAPI/rAF, vedi `docs/js-animation.md`) e QA.

`motion_qa()` rifiuta: ambiente che domina i personaggi, personaggi quasi
fermi, faccia/arti che non recitano, contatto suolo debole, movimento
confuso (inversioni radice > 3/s), frame congelati > 5%.

Coordinamento: i layer densi (68/frame, `docs/continuita-layers-densi.md`)
danno profondità; questi livelli decidono cosa si muove e quanto. Hero
LTX/Wan al reset quota ZeroGPU resta il salto acting vero.
