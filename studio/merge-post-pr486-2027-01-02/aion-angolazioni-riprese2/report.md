# AngolazioniRiprese2 — angolazioni, inquadrature, scenari, prospettive

Zero spend, niente carta, nessun merge eseguito, nessun sotto-agente.

## Cosa è stato integrato in AION

Modulo originale `angolazioni_riprese2.py`: grammatica di regia riusabile dal motore.
Ogni shot dichiara azimut, elevazione, focale equivalente, distanza, soggetto,
scenario, funzione narrativa ed esattamente **un movimento camera**.
Il validatore fail-closed blocca sequenze con poca varietà, movimenti duplicati,
più movimenti nello stesso shot o rischio di scavalcamento dell'asse 180°.

Sequenza arena di 6 shot, ciascuno 1 s:

1. **Establishing alto** 28 mm — geografia arena, dolly-in lento.
2. **Eroico dal basso Aion** 24 mm — potenza, lava in foreground, tilt-up.
3. **Sopra-spalla rivale** 50 mm — minaccia e profondità, push-in.
4. **Primo piano acting** 85 mm — faccia Aion, dente oro, occhio rosso, micro-pan.
5. **Top-down tattico** 32 mm — piattaforma, fossato, megalodonte, rotazione lenta.
6. **Tracking laterale** 35 mm — azione e parallasse tribune/foreground.

Scenari distinti: vulcano al crepuscolo, lava foreground, fossato turchese,
pubblico bokeh, arena zenitale, tribune con aurora. Prospettiva da piattaforma
ellittica con radiali, fossato, foreground e parallasse; Aion sempre a sinistra,
rivale sempre a destra.

## Proof misurata

- Video `proof-6s.mp4`: 540×960, 6,0 s, 72 frame nativi a 12 fps,
  output 24 fps con duplicazione dichiarata, audio loudnorm target −14 LUFS.
- Metriche su campione dichiarato di 24 frame prima e 24 dopo, piena risoluzione.
- Prima frontale piatto: saturazione 0,2937, dettaglio 0,0031, contrasto 0,0860.
- Dopo: saturazione **0,5961**, dettaglio **0,0265**, contrasto **0,1625**,
  motion medio 20,402, frozen **0**.
- Benchmark Mecha Cat: saturazione 0,337, dettaglio 0,0562, contrasto 0,155.
- **Gate pixel PASS** sulle soglie monitor 0,30 / 0,025 / 0,14.
- **Gate regia PASS**: escursione azimut 66°, elevazione 78°, focali 24–85 mm,
  6 scenari, asse 180° rispettato, un movimento per shot.
- Invarianti: Aion sinistra 2,6 m con 1 dente oro e cravatta oro; rivale destra
  4,2 m, scala 1,615, solo occhio anatomico destro rosso e sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena.

Iterazioni oneste: prima versione con rivale sopra-spalla che mostrava petto/faccia
chiari anche da dietro e tracking che copriva Aion, corretta; dettaglio iniziale
0,0120 sotto soglia monitor, portato a 0,0265 con micro-trama in scena e rimisurato.

## Gap onesto

Monitor film-3D resta **FAIL**: proof 2.5D stilizzata con personaggi disegnati,
niente sculpt, skinning, strand veri o camera 3D su GLB. Il dettaglio è sopra la
soglia monitor ma al 47% del benchmark pieno Mecha Cat. Questa consegna prova la
grammatica di regia e la varietà leggibile delle inquadrature, non il look finale.

Prossimo passo: applicare `SEQUENZA_ARENA` alla camera Godot/Blender sui GLB v004
sculpt/strand, con margini ≥24 px verificati per shot e acting in primo piano.

## Merge raggruppato

Con approvazione Mirko: `angolazioni_riprese2.py`, `proof.py`, `finalize.py`,
`shot-list.json`, `gate.json`, `report.md`. PNG, MP4, WAV e frame fuori repo.
