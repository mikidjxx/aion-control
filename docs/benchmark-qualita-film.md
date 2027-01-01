# Benchmark qualità film (reference Mirko, 2027-01-01)

Mirko ha caricato un video di riferimento (10s, 1280x720, 24fps) dicendo
"deve fare tipo queste". Analisi per tratti tecnici generali — **nessun
personaggio, asset o IP copiati**: il benchmark è la finitura, non il
contenuto. I personaggi restano quelli AION Livello 2.

## Cosa si vede nel riferimento (analisi frame)

- **Look**: cartoon 3D da film, pelle con subsurface morbida, capelli a
  ciocche scolpite, tessuti con pieghe, metallo lucido, pietra porosa.
- **Facce/mani**: espressioni grandi e leggibili (stupore, ghigno, paura),
  mani con dita articolate che recitano (presa sul pulsante, dito che
  esita prima di premere).
- **Camera**: varietà vera — wide portale, medium a terra, close-up
  reazioni, extreme close-up sul pulsante rosso; push-in lenti, DOF
  cinematografica, bloom sulle alte luci.
- **VFX**: portale vortice luminoso, blocchi levitanti con glow ciano,
  particelle di sabbia a contatto con il suolo, flash finale.
- **Timing/gag**: beat leggibili in 10s — arrivo, scoperta, tentazione
  pulsante, esitazione in ECU, pressione, flash. Escalation chiara.
- **Movimento misurato**: dinamismo ~183/s a 24fps, frozen 2.5% — il
  riferimento NON è frenetico: tiene le inquadrature e recita. La qualità
  percepita viene da finitura + acting + camera, non dal caos. Il nostro
  gate dinamismo resta per gli short verticali, ma va affiancato da
  "shot tenuti e recitati" nei beat chiave.

## Traduzione in motore (roadmap integrazioni)

1. **Character finish**: sprite dipinti SS Livello 2+ per tutto il cast
   (`painted_cast_25d`, fatto Ep.8); prossimo: pose mani/dita dedicate,
   ciocche capelli a strati, pieghe tessuto, subsurface guance più forte.
2. **Materiali**: smalto/gengiva (Ep.7), metallo/vetro/gemma (cast Ep.8);
   prossimo: pietra porosa, sabbia granulare, oro spazzolato, tessuto.
3. **Lighting**: key/fill/rim + bloom/vignetta/grana (fatto); prossimo:
   DOF selettiva per piano, god rays, riflessi speculari animati.
4. **VFX**: portale vortice, glow levitante, particelle contatto, flash
   (Ep.8: anelli eco Godot emissivi, onde, spirali teleport); prossimo:
   vortice portale a spirale shader-like, polvere/sabbia a contatto piedi.
5. **Camera grammar**: wide/medium/close-up/ECU con focal crop (Ep.8:
   medium coro, ECU faccia criceto, ECU pulsante rosso); prossimo:
   rack focus tra piani, push-in lenti tenuti, reazione close-up.
6. **Facial/hand acting**: 4 espressioni cast (fatto); prossimo: sguardo
   direzionato, blink, bocca aperta/chiusa, mani che indicano/premono.
7. **Ambiente**: canyon scolpito Godot con profondità reale (Ep.8);
   prossimo: set Godot per pianeta riusabili da libreria, props dettagliati.

## Gap onesto

Siamo a cartoon 2.5D dipinto + ambiente 3D Godot software-GL: mancano
anatomia 3D vera, subsurface fisico, capelli/tessuti simulati, mani
articolate. Il percorso per avvicinarsi: cast 3D Godot/Blender con
materiali toon, oppure key-shot manuali su GPU gratuita (Wan/ToonCrafter)
con le nostre schede come ancore. Ogni episodio deve chiudere un tratto
del benchmark e mostrarlo nel campione.
