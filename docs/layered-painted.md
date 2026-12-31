# Molti disegni sovrapposti — compositing multi-strato

Idea di Mirko: *"Forse vanno fatti molti disegni da sovrapporre"*. Esatto:
è la tecnica degli acetati dell'animazione classica, ora cuore del motore.

## Come funziona (`studio/layered_painted_25d.py`)

Ogni frame è una pila di decine di disegni separati, ognuno con z-order,
ancora, parallasse e moto secondario indipendenti (offset di timing: occhi,
bocca ed effetti in ritardo sul corpo, come capelli/orecchie/coda veri):

- **Ambiente**: cielo, sfondo lontano, medio, suolo, folla, primo piano
  occludente sfocato. Le plate dipinte vengono tagliate in bande con
  sfumatura alpha (`split_plate_layers`); per i temi senza plate dipinta
  (savana, città neon, spiaggia, caramelle, pista) ci sono plate
  procedurali a strati (`procedural_plate_layers`).
- **Personaggio** (`CharacterRig`): ombra di contatto, luce rim/glow,
  corpo dipinto, occhi separati (blink naturale, gaze, espressioni),
  bocca separata per lip-sync vero dall'ampiezza della voce
  (`amplitude_track` + `mouth_for_amplitude`), effetti separati.
- **Effetti**: sudore, scintille, polvere, linee di velocità, cuori,
  stelle KO — disegni propri, mai incollati nel corpo.
- **Luce**: rim/specular dalla sagoma, glow in screen, color script per
  scena (notte/tramonto/festa) e vignetta su tutta la pila.
- **Cache**: gli strati statici (cielo/fondo) si compongono una volta sola;
  decine di strati a 720×1280 restano economici.

## Movimento senza scatti

- Cicli di corsa veri a 4 frame (`run_cycle_pose`), non una posa che rimbalza.
- In-between tra pose (`inbetween`): warp sub-pixel + crossfade smootherstep
  invece del cambio posa secco. Misura con `motion_metrics`
  (frame-diff, jerk, picco, % frame fermi) prima/dopo.
- Respiro, bob, squash&stretch e lag per strato: vita anche nelle pose tenute.

## Asset

Manifest v2 in `~/workspace/aion-assets-painted` (mai binari nel repo):
20 sprite fase 1 + cicli corsa criceto/papera (4+4), espressioni e bocche
AION (8), veicoli dipinti (banana, fragola, pinguino, cipolla), plate
vulcano dipinta + plate arena. Describe-to-create usa
`pipeline: painted-layered` di default; senza manifest il runner ricade
sul procedurale, senza falsi completamenti.

## Limiti onesti

Non è parità Disney/Pixar: gli overlay occhi/bocca sono disegni procedurali
ancorati, non blendshape; le pose dipinte sono 4-8 per personaggio, non
24 disegni al secondo. Il prossimo salto: più pose intermedie dipinte,
ancore facciali per personaggio nel manifest, shot eroe Blender/AI manuali
con la ricetta da troupe (7 regole) per i momenti chiave.
