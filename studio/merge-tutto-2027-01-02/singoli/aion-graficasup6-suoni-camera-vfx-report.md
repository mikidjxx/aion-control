# GraficaSup6 — Suoni / Camera / VFX superiori

Proof 6s 540×960, 72 frame nativi 12fps, output 24fps duplicazione dichiarata.
Zero spend, nessun merge, nessun sotto-agente.

## Camera
Unico push-in continuo 1.00→1.20 con ease, drift laterale, roll 0,6°,
shake smorzato solo agli impatti (ruggito/morso/occhio rosso).

## VFX
- Anelli ruggito oro da Aion a 2,0s
- Shockwave + 46 scintille morso a 3,5s
- Glow + raggio occhio rosso (solo lato rivale) a 5,0s
- 90 braci ascendenti, glow lava pulsante, vignetta cinematografica

## Suoni (sintesi originale)
Crowd swell, roar armoniche+rumore, chomp burst+thump 68Hz,
zap sweep 1800→300Hz, boom finale 46Hz.
Loudness misurata ffmpeg loudnorm: **−14,65 LUFS**, true peak **−2,15 dBTP**.
Sync audio↔VFX: roar −6ms, bite +4ms, red_eye +11ms.

## Gate PASS
Motion medio 2,299, 0 frame congelati, flash 0/s, saturazione 0,209,
dettaglio gradiente 0,0197, audio peak −2,85 dBFS.

## Gap onesto
Compositing camera/VFX/audio su plate v008: salto vero su suoni, camera e VFX,
ma NON film-3D. Monitor benchmark resta FAIL su forme/acting/dettaglio
(saturazione 0,209 vs Mecha Cat 0,337). Nel merge raggruppato: script come
modulo camera/VFX/audio del motore + gate; proof fuori repo.
Errori corretti iterando: OOM frame in RAM → streaming; convolve crowd
691M operazioni → cumsum; posizioni VFX ricalibrate su bocca/occhio veri;
true-peak AAC +3,2 dBTP → lowpass+headroom −2,15 dBTP.
