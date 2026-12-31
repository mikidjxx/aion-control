# Pipeline di produzione animata AION

Dottrina del motore, in parole nostre: un cartone non si "genera", si
produce in fasi, come in uno studio. Le 7 regole di regia
(`docs/regia-direttore.md`) dicono come dirigere ogni clip; questa
pipeline dice in che ordine si lavora e cosa deve essere approvato
prima di spendere tempo sul passaggio successivo. Codice:
`studio/production_pipeline_25d.py`, stato live in
`studio/progress_25d.py` (campi `production_phase`, `crew_role`,
`tecnica`).

## Le 8 fasi (con gate)

1. **Scrittura e storyboard** — dallo script ai pannelli disegnati; su
   ogni pannello è annotato il movimento di camera (uno solo). Le
   revisioni di storia si fanno qui, su carta, dove costano zero.
2. **Musiche e dialoghi** — prima si registra una traccia guida
   (scratch: ritmo e dialoghi provvisori), poi l'animazione si
   sincronizza su quella. Mai il contrario: rifare i tempi a disegni
   finiti è il modo più caro di lavorare.
3. **Animatic / story reel** — i pannelli montati sulla traccia guida
   diventano un filmato grezzo. Qui si scopre se la storia regge e se
   i tempi respirano; le scene tagliate in questa fase **non si
   animano mai**.
4. **Layout e timing** — schede personaggio (viste fronte/lato/retro ed
   espressioni), design dei fondali, direzione artistica con color
   script (palette ed emozione scena per scena) e Xsheet: la tabella
   frame per frame con pose, camera, dialoghi ed effetti.
5. **Animazione** — pose chiave, pose di passaggio (assistant),
   pulizia della linea (clean-up), frame intermedi (inbetween).
   Gli effetti (oggetti, veicoli, fuoco, pioggia, esplosioni) si
   animano su un livello separato. Ogni segmento si revisiona e, se
   serve, si rifà da solo.
6. **Background** — i fondali dipinti guidano l'occhio: colore, luce ed
   emozione, composizione sulla regola dei terzi, una versione per
   scena coerente col color script.
7. **Compositing e VFX** — assemblaggio dei livelli, montaggio,
   unificazione del colore, effetti visivi pianificati (non improvvisati)
   e colonna sonora finale.
8. **Esportazione** — formati di consegna, crediti completi della
   troupe ed eventuale breve scena post-credits.

Ogni fase ha un **gate**: artefatti obbligatori senza i quali il codice
rifiuta di avanzare (`PipelineJob.advance`), e un loop di revisione che
torna alla fase giusta (`PipelineJob.revise`). Niente animazione senza
animatic approvato.

## Tecniche (le sceglie il brief)

- **Tradizionale frame-by-frame digitale**: disegni on-twos, linea viva.
- **Rotoscoping**: si traccia il movimento da dati di riferimento
  forniti (keyframe tracciati). Onestà: il motore non fa computer
  vision su video veri; senza riferimento non inventa movimento.
- **Stop-motion look**: timing a scatti (pose tenute 3 frame) e texture
  materiche.
- **Cut-out con pupazzi riggati**: il motore attuale, articolazioni
  interpolate in modo fluido.

## Troupe virtuale

Undici ruoli come moduli con input, output e controllo qualità:
storyboard artist, character designer, background designer, art
director/colorista, key animator, assistant, clean-up, inbetweener,
SFX artist, compositore/sound designer, editor/compositor. Lo stato
live mostra fase e ruolo attivo: nel monitor si vede *chi* sta
lavorando, non solo una percentuale.

## Competenze codificate

- **Prospettiva**: orizzonte, punti di fuga e griglia dei terzi
  (`perspective_guides`, fondale con guide in prova).
- **Teoria del colore**: palette per stagione e ora del giorno
  (`palette`), applicate da color script e fondali.
- **12 principi**: in `PRINCIPLES_12`, implementati in forma procedurale
  da `animation_quality_25d.py`.
- **Osservazione dal riferimento**: checklist in
  `REFERENCE_OBSERVATION` (peso, pose estreme, tempi reali, follow-through).
- **Scadenze di pipeline**: `deadline_plan` ripartisce i giorni tra le
  fasi con i relativi gate.
- **Padronanza software**: mappa strumento-da-studio → modulo AION in
  `SOFTWARE_MASTERY`.

## Uso

```bash
python3 studio/production_pipeline_25d.py --brief "plastilina a scatti"   # piano JSON + tecnica
python3 studio/production_pipeline_25d.py --proof ~/workspace/your_files  # prova leggera
python3 -m unittest studio.test_production_pipeline_25d
```

La prova genera storyboard, scratch, animatic MP4, model sheet, color
script, Xsheet JSON/CSV, fondale con guide, contatto frame finali,
crediti e manifest.

## Limiti onesti

Lo scratch è metronomo/toni, non voci o musica vera; i personaggi sono
pupazzi 2.5D procedurali, non animazione cinematografica; la prova è a
bassa risoluzione e il render pieno resta al motore film. Servizi AI
esterni: solo manuali, zero spesa, nessun segreto nel repo.
