# Agente1 v009 — rig corpi + audio sync + criniera naturale (Godot CPU)

Benchmark: Mecha Cat (monitor sat 0,337, gradiente 0,056, contrasto 0,155, audio -14 LUFS).
Zero spend, nessun merge, login non toccati. Gap v008 attaccati: corpi blob senza rig,
criniera effetto parrucca, niente audio.

## Costruito (originale, Godot 4.8 llvmpipe CPU leggera)
- **Rig corpi vero**: gerarchia hips→chest→testa per entrambi; IK analitica 2-ossa
  gambe (ginocchio avanti) e braccia (gomito indietro) con segmenti+giunti sferici;
  piedi piantati a contatto, squash-stretch a volume conservato, peso che si sposta
  (crouch anticipazione → lunge ruggito → recoil/chest-beat/stomp rivale), ombre
  contatto dinamiche che stringono col peso. Timeline 3,0s.
- **Criniera naturale**: 3.400 strand in ~212 ciocche raggruppate (clumping:
  lunghezza/colore/droop per ciocca), gravità laterale, radice scura→punta oro,
  volume sopra la testa, secondary-motion con lag a molla dietro la testa.
  Prima: 1.100 strand corti dritti uniformi = parrucca.
- **Audio sync procedurale originale** (`audio_sync.py`): inhale 0,90s, ruggito
  1,35–2,05s picco 1,65s (mascella+anello), chest-beat 2,08/2,34s, stomp 2,58s
  (piede rivale a terra), fondo arena. Loudnorm misurato **-13,61 LUFS**, TP -1,17.
  Cue RMS: picco ruggito 0,243 vs quieto 0,006 (40×).

## Misure (gate, stessa metrica monitor)
- Dopo: sat 0,760 PASS, gradiente 0,0194 **FAIL** (<0,025, benchmark 0,056),
  contrasto 0,166 PASS. Pixel gate complessivo FAIL onesto.
- 36 frame nativi 540×960 12fps, motion diff medio 7,25, **0 congelati**;
  output 24fps minterpolate dichiarato + AAC stereo, 3,0s.
- Identità: Aion sx 1 dente oro, cravatta oro, grigio-blu via ciano; rivale dx
  più grande, solo occhio destro anatomico rosso, sinistro cicatrice; niente testo.

## Errori corretti iterando
Mani foreground enormi croppate, giunti cilindrici scoperti (aggiunte sfere giunto),
gambe nascoste dal torso (torso accorciato), polsino oro fluttuante, criniera a
tendina con top calvo (gravità ridotta, guscio più alto, strand top più lunghi),
camera troppo larga (soggetti piccoli, mezzo frame pavimento).

## Gap onesto (monitor: ancora FAIL film-3D)
Rig/audio/criniera veri e misurati e salto visibile nel prima/dopo, ma mesh
sculpt-blob, segmenti/giunti visibili invece di skinning, mani a rastrello,
gradiente dettaglio sotto soglia, fondo arena semplificato. Prossimo: sculpt su
topologia pulita GLB v004 con skinning vero, mani su braccia riggate con dita
segmentate, hero Wan/LTX o GPU PC Mirko.
Nel merge raggruppato: progetto `aion-agente1-rig-audio-mane/` (main.gd,
audio_sync.py, build_gate.py) + gate + report; proof fuori repo.
