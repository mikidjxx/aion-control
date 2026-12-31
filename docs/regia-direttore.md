# Regia Direttore — insegnare al motore a dirigere come una troupe

Il Director System (`studio/director_system_25d.py`) non allunga i prompt:
codifica in regole validate il modo in cui lavora una troupe vera.
Se una clip viola una regola, il planner la **rifiuta o la spezza** prima
del render. Vale per il motore procedurale e per le combo manuali con IA
video (Muse / Wan): il piano JSON e i prompt generati seguono la stessa
struttura.

## Le 7 regole

### 1. Immagini prima, movimento dopo
Prima di animare qualsiasi cosa, la produzione genera e salva:
- **scheda personaggio** per ogni protagonista: tre viste (fronte / lato /
  retro), palette, proporzioni, emblema e un *fingerprint* (hash di
  palette+proporzioni+emblema) che identifica il personaggio;
- **plate ambiente vuoto**: la stessa arena di serie, senza personaggi e
  senza folla, una per ogni luce usata (giorno/alba/tramonto/tempesta/notte);
- **keyframe di inizio e fine** di ogni clip.

Il motore poi *collega* immagini esistenti invece di inventare la scena da
zero a ogni frame. La QA verifica che fingerprint della scheda e del piano
coincidano e che la palette del personaggio sia presente nei keyframe:
stesso personaggio, riconoscibile in ogni clip.

### 2. Clip corte, una sola azione
- Ogni clip dura **5–10 secondi** (20 s = 2×10 o 4×5, mai una clip da 20).
- Ogni clip ha **una sola azione leggibile**, un solo verbo:
  «Luna scaglia il barile verso Tigra» sì; «Luna corre, salta e colpisce» no.
- **Massimo 2 protagonisti attivi** per clip. Tutti gli altri sono sfondo
  (attenuati, fermi) o folla.
- Il planner spezza da solo le azioni multiple («Ugo corre e salta poi Goro
  ruggisce» → 3 clip) e declassa a sfondo il terzo protagonista.

### 3. Beat a tempo, causa → effetto
Ogni clip è divisa in 3 blocchi scalati sulla durata
(su 10 s: **0–3 / 3–6 / 6–10 s**; su 6,7 s: 0–2 / 2–4 / 4–6,7 s):

| Beat | Ruolo | Esempio |
|---|---|---|
| 0–30% | preparazione | il peso si sposta, il corpo si carica, l'azione diventa leggibile |
| 30–60% | azione | il verbo accade; il contatto con la superficie produce particelle |
| 60–100% | conseguenza | l'effetto si propaga, le particelle ricadono, posa finale leggibile |

L'animazione segue i beat: pose preparazione → azione → assestamento,
con anticipazione e overshoot cartoon solo nel beat d'azione.

### 4. Camera semplice: un solo movimento
Esattamente **un** movimento per clip, scelto tra:
`tracking_laterale` (segue di lato, zoom fermo), `push_in_lento`
(avvicinamento, centro fermo), `pull_back` (allontanamento, centro fermo),
`statico`. Mai rotazione+zoom+taglio insieme: il validatore rifiuta clip
con più di un movimento camera.

### 5. Fisica, non aggettivi
Vietati nei brief e nei prompt generati gli aggettivi vuoti: *epico,
bellissimo, incredibile, spettacolare, meraviglioso, fantastico,
straordinario, magnifico, stupendo, emozionante, leggendario…*
Il linter li segnala e **riscrive** il brief in descrizione fisica concreta:

> ❌ «Scontro epico e spettacolare nell'arena!»
> ✅ «Scontro nell'arena. Fisica: sabbia asciutta con attrito basso, piedi
> che slittano e sollevano polvere a ogni appoggio, peso spostato in
> avanti, polvere che ricade lentamente dietro i passi.»

Ogni clip dichiara quattro campi fisici obbligatori: **superficie**,
**attrito**, **equilibrio**, **particelle** (polvere / acqua / foglie /
braci / coriandoli) — le particelle *vendono* il movimento perché nascono
dal contatto, salgono, vengono frenate dall'attrito dell'aria e ricadono
per gravità.

### 6. Vincoli espliciti su ogni clip
Ogni specifica di clip porta il blocco `constraints` completo:
anatomia stabile (mani e volto coerenti), nessun personaggio extra,
nessuna apparizione o sparizione improvvisa, **nessun testo, lettera o
cartello dentro la scena**, oggetti coerenti, identità coerente con la
scheda personaggio. Il prompt generato li ripete e il `negative_prompt`
li elenca per le combo IA. Il renderer procedurale non disegna testo in
scena per costruzione (titoli solo su thumbnail/metadata, fuori scena).

### 7. Controllo frame e rigenerazione per segmento
- **Contact sheet ogni 2 secondi** dell'episodio finito, con timestamp.
- **QA procedurale**: frame non neri/bianchi, movimento tra campioni,
  mani/volti/anatomia in quadro (giunti del rig), palette coerente nei
  keyframe, vincolo nessun-testo, max 2 protagonisti, camera singola,
  ffprobe (risoluzione verticale, durata, audio).
- Se un segmento è difettoso si **rigenera solo quello**: la cache
  incrementale (hash della specifica di clip) riusa tutti gli altri
  segmenti invariati — la prova confronta hash e mtime prima/dopo.

## Struttura di una clip (shot spec)

```json
{
  "index": 2, "at": 13.334, "duration": 6.667, "until": 20.001,
  "action": "Luna scaglia il barile verso Tigra",
  "protagonists": ["luna", "tigra"],
  "background": ["ugo", "folla"],
  "camera": "tracking_laterale", "camera_moves": ["tracking_laterale"],
  "light": "alba", "prop": "barile",
  "beats": [
    {"role": "preparazione", "from_s": 0.0, "to_s": 2.0,
     "cause": "il protagonista sposta il peso e prende la mira",
     "effect": "il corpo si carica e l'azione diventa leggibile"},
    {"role": "azione", "from_s": 2.0, "to_s": 4.0,
     "cause": "luna scaglia il barile verso tigra",
     "effect": "il contatto con la superficie produce polvere ..."},
    {"role": "conseguenza", "from_s": 4.0, "to_s": 6.667,
     "cause": "l'effetto dell'azione si propaga alla scena",
     "effect": "le particelle ricadono, l'equilibrio si ristabilisce ..."}
  ],
  "physics": {"surface": "sabbia asciutta dell'arena",
              "friction": "attrito basso: i piedi slittano ...",
              "balance": "peso spostato in avanti ...",
              "particles": "polvere sollevata dai piedi ...",
              "particles_kind": "polvere"},
  "constraints": {"anatomia_stabile": "...", "nessun_testo_in_scena": "..."},
  "assets": {"character_sheets": {"luna": "schede/scheda-luna.png"},
             "environment_plate": "plate/plate-arena-alba.png",
             "keyframe_start": "keyframe/clip-02-inizio.png",
             "keyframe_end": "keyframe/clip-02-fine.png"},
  "prompt": "Clip verticale 9:16 da 7 secondi, arena AION identica alla plate...",
  "negative_prompt": "testo, lettere, cartelli, personaggi extra, ..."
}
```

## Prompt template (per combo IA manuali)

```
Clip verticale 9:16 da {durata} secondi, arena identica alla plate vuota.
Protagonisti: {nomi}, identici alle schede personaggio (palette,
proporzioni, emblema). Una sola azione: {verbo + oggetto + bersaglio}.
Beat: 0-3s {preparazione} -> {effetto}; 3-6s {azione} -> {effetto fisico};
6-10s {conseguenza} -> {assestamento}. Camera: {un solo movimento}.
Superficie: {...}. Attrito: {...}. Equilibrio: {...}.
Particelle: {polvere/acqua/foglie/braci}. Vincoli: anatomia stabile,
nessun personaggio extra, nessuna apparizione improvvisa, nessun testo
o cartello in scena.
```
Allega sempre: scheda personaggio + plate vuota + keyframe inizio/fine.
Genera **una clip alla volta** e controllala prima di passare alla prossima.

## Errori da evitare

- **Prompt-romanzo**: tre azioni, cinque personaggi e due movimenti camera
  in una clip da 20 s. Il modello/motore ne esegue metà e inventa il resto.
- **Aggettivi al posto della fisica**: «epico» non dice a nessuno cosa
  disegnare; «piedi che slittano sulla sabbia sollevando polvere» sì.
- **Testo in scena**: cartelli e scritte inventate sono il difetto più
  visibile. Vietato dal vincolo, verificato in QA.
- **Personaggi che cambiano**: senza scheda e fingerprint, palette e
  proporzioni derivano da clip a clip.
- **Rigenerare tutto per un difetto**: si rigenera il singolo segmento,
  gli altri si riusano dalla cache.
- **Camera acrobatica**: rotazione+zoom+taglio insieme rende l'azione
  illeggibile. Un movimento, scelto bene.

## Uso

```bash
# Controlla/riscrive un brief (regola 5)
python3 studio/director_system_25d.py --lint "Duello epico e spettacolare!"

# Solo piano + schede/plate/keyframe (regola 1), niente render
python3 studio/director_system_25d.py --duration 40 --plan-only \
  --production-dir produzione-regia

# Episodio completo: immagini -> clip -> QA -> assemblaggio
python3 studio/director_system_25d.py \
  --brief "Scontro epico e spettacolare: La Sfida delle Tre Stelle" \
  --duration 40 --workers 3 \
  --production-dir produzione-regia --out episodio-regia.mp4 \
  --prove-regen-segment 2

# Rigenera solo la clip 2 di una produzione esistente (regola 7)
python3 studio/director_system_25d.py --production-dir produzione-regia \
  --regen-segment 2 --out episodio-regia.mp4

# Dal motore autonomo (modalita' regia)
python3 studio/autonomous_25d.py --director-brief "La Sfida delle Tre Stelle" \
  --duration 40 --production-dir produzione-regia --out episodio-regia.mp4
python3 studio/autonomous_25d.py --mode regia --duration 40 --scene-only
```

La cartella di produzione contiene: `piano-regia.json` (shot list completa),
`schede/`, `plate/`, `keyframe/`, `clip/` (segmenti con cache),
`contact-sheet-2s.png`, `qa-regia.json`, `thumbnail.png`, `metadata.json`,
`asset-manifest.json`.

## Checklist finale

- [ ] Schede personaggio (3 viste), plate vuota e keyframe inizio/fine
      esistono **prima** del render del movimento
- [ ] Ogni clip 5–10 s, un solo verbo d'azione, max 2 protagonisti attivi
- [ ] 3 beat causa→effetto per clip, contigui, coprono tutta la clip
- [ ] Un solo movimento camera per clip
- [ ] Nessun aggettivo vuoto in brief/prompt; superficie, attrito,
      equilibrio e particelle dichiarati e visibili
- [ ] Blocco vincoli completo su ogni clip; nessun testo in scena
- [ ] Contact sheet ogni 2 s ispezionata: mani, volti, oggetti, testo
      inventato, personaggi coerenti con le schede
- [ ] Segmenti difettosi rigenerati singolarmente, altri riusati
- [ ] ffprobe: verticale 9:16, durata giusta, audio presente
- [ ] Thumbnail e metadata pronti (caption/hashtag in inglese)

Onestà: il renderer resta animazione 2.5D procedurale sul cast riggato —
non parità con film IA/3D. Il salto è nel *metodo*: la stessa disciplina
di regia vale identica quando le clip le genera un modello video esterno.

Percorso secondario MANUALE OpenArt (pacchetto shot dalle stesse 7
regole, clip restituite `shot-XX.mp4`, composite con fallback e QA ogni 2s):
vedi `docs/openart-manuale.md` e `studio/openart_manual_25d.py`.
