# Dialoghi doppiati locali (TTS offline) — Milestone 3

I personaggi possono parlare con voci vere generate **in locale, gratis, senza
chiavi e senza servizi esterni**. Modulo: `studio/dialogue_tts_25d.py`.
YouTube non è toccato; la coda del runner non è toccata.

## Come funziona (scratch track prima)

Come in produzione vera, **prima l'audio, poi l'animazione**:

1. Copione JSON: personaggi con voce/pitch/velocità/tema musicale, battute
   con testo italiano e inglese, emozione, pausa, SFX.
2. Sintesi vocale locale battuta per battuta (backend qui sotto).
3. **Scratch track**: le durate *misurate* delle voci fissano la timeline
   (`*-scratch-voci.wav` + timeline nel JSON). L'animazione si sincronizza
   all'audio, non il contrario.
4. **Lip-sync**: apertura bocca dall'inviluppo RMS della voce (finestre
   40 ms, normalizzato e smussato) × forma del visema approssimato dal
   grafema (A/E/I/O/U, M per m-b-p bocca chiusa, F denti, S, L…).
   Il becco della papera si apre con la stessa curva.
5. **Acting facciale** legato a voce ed emozione: sopracciglia, occhi
   (sorpresa/gioia/serio/triste/rabbia), battito palpebre, guance/blush,
   bob e inclinazione della testa sull'energia vocale, gesti braccia/ali,
   squash, orecchie/ciuffo che si muovono.
6. **Mix**: voce davanti, musica procedurale che si abbassa sotto la voce
   (ducking dall'inviluppo), SFX sintetizzati (ding/whoosh/boing/pop),
   **leitmotiv** di 3 note alla prima entrata di ogni personaggio,
   **firma sonora AION** (Do–Sol–Do + ruggito morbido) a inizio/fine,
   limiter morbido e loudnorm ffmpeg a −14 LUFS / −1,5 dBTP in export.
7. **Testi**: bolle di dialogo e sottotitoli bruciati opzionali
   (`--no-bubbles`, `--no-subtitles`), più sidecar sempre generati:
   `*.it.srt`, `*.en.srt` e `*.captions.vtt` accessibile (chi parla,
   emozione, descrizione suoni). Scheda **cast** (voce/pitch/velocità/tema
   per personaggio) nel JSON, per coerenza tra episodi e credits.

## Backend: valutazione onesta (misurata in questo ambiente)

RAM qui: ~8 GB quasi tutti usati (~0,5 GB liberi durante il lavoro).
Nessun backend a pagamento, nessun account, nessuna chiave.

| Backend | Lingue | Licenza | Disco | RAM stimata | Stato qui |
|---|---|---|---|---|---|
| Piper | IT + EN veri | MIT (voce: licenza per-voce da controllare) | binario ~30 MB + voce 20–65 MB | 100–400 MB | **Installato e funzionante** (via libera di Mirko): venv `piper-tts` in `~/workspace/tools/piper-venv`, voci `it_IT-paola-medium` + `it_IT-riccardo-x_low` in `~/workspace/models/piper` |
| Kokoro (onnx) | IT (`if_sara`, `im_nicola`) + EN | Apache-2.0 codice e modello | ~340 MB modello+voci | 300–900 MB | **Non installato**: hook già in `sound.speak`/`render.py`, runtime e modello assenti |
| eSpeak-NG | IT + EN veri | GPL-3.0 | ~15 MB | 20–80 MB | **Non installato**: bridge pronto, robotico ma italiano vero |
| ffmpeg flite (libflite) | **solo EN** (awb/kal/kal16/rms/slt) | BSD-style CMU | 0, già nel sistema | 20–60 MB | **Gira davvero**: usato per il campione (inglese parlato) |
| Blip formanti AION | ritmo IT/EN | codice AION | 0 | 10–40 MB | **Gira davvero**: fallback onesto, non sono parole |
| Festival | EN (+ voci extra) | MIT-style | ~50–200 MB | 50–200 MB | Non installato, qualità datata: scartato |
| Audacity | — (editor, non TTS) | GPL-3.0 | ~150 MB+ GUI | 300 MB–1 GB | Non adatto headless qui: mix/master li fa ffmpeg; utile a mano sul PC di Mirko |

Note misurate:

- Piper installato con il via libera di Mirko («Via libera per Piper: voci
  italiane vere»): `pip install piper-tts` in venv workspace + voci ufficiali
  rhasspy/piper-voices (Paola medium 61 MB, Riccardo x_low 27 MB). Il binario
  portable rhasspy 2023.11 è presente in `~/workspace/tools/piper` ma crasha
  con la voce Paola (fonemi multi-codepoint): il bridge preferisce il venv.
- Cast italiano: criceto/papera/femmina = Paola (pitch per personaggio),
  AION/narratore/maschio = Riccardo. Campione: `SAMPLE_SCRIPT_IT`.
- `auto` sceglie: per l'italiano Piper → Kokoro → eSpeak → blip
  (**flite mai per l'italiano**: leggerebbe l'italiano con fonetica
  inglese). Per l'inglese Kokoro → Piper → flite → eSpeak → blip.
- Pitch/velocità per personaggio: nativi dove il backend li supporta,
  altrimenti `rubberband` ffmpeg (pitch e tempo indipendenti).

### Installazione locale futura (da approvare, zero spesa)

```bash
# Piper (consigliato per l'italiano): binario portable + voce in workspace
#   voce consigliata: it_IT-paola-medium (.onnx + .onnx.json, ~63 MB)
#   metterla in ~/workspace/models/piper/ oppure $AION_PIPER_VOICES
# eSpeak-NG: binario di sistema/portable, poi viene rilevato da solo
# Kokoro: pip kokoro-onnx nel venv locale + kokoro-v1.0.onnx/voices-v1.0.bin
#   in studio/ (checksum in studio/models.sha256) o $KOKORO
python3 studio/dialogue_tts_25d.py --check   # verifica cosa gira davvero
```

## Campione generato

Scena verticale 720×1280, 23,0 s, Criceto/Papera/AION: **inglese parlato
vero** (flite: AION `awb` pitch 0,92, Criceto `slt` pitch 1,38, Papera
`kal` pitch 1,42) con **sottotitoli e bolle in italiano**, sting, leitmotiv,
musica duckata. Loudness misurata −14,7 LUFS, true peak −1,9 dBTP.
Sintesi ~1,0–1,7 s/battuta; render completo misurato in report.
Limite onesto: flite è robotico e solo inglese; l'italiano parlato vero
arriva appena Piper/eSpeak/Kokoro vengono installati (bridge già pronto,
stesso copione: basta `language: "it"`).

## Copione JSON

```json
{
  "title": "La sfida", "language": "it", "subtitle_language": "it",
  "characters": {
    "Criceto": {"preset": "criceto", "pitch": 1.38, "speed": 1.05},
    "Papera":  {"preset": "papera"},
    "AION":    {"preset": "aion"}
  },
  "options": {"subtitles": true, "bubbles": true, "music": true,
              "sfx": true, "sting": true, "captions_sidecar": true},
  "lines": [
    {"chi": "Criceto", "testo_it": "Quei semi sono miei!",
     "testo_en": "Those seeds are mine!", "pausa": 0.3,
     "emozione": "serio", "sfx": "ding"}
  ]
}
```

Preset: `criceto`, `papera`, `aion`, `narratore`, `femmina`, `maschio`
(ognuno con voce flite/Kokoro, pitch, velocità, colore e tema musicale).
Chiavi inglesi equivalenti (`character`, `text`, `pause`, `emotion`).

## Comandi

```bash
python3 studio/dialogue_tts_25d.py --check
python3 studio/dialogue_tts_25d.py --sample --out-dir out-dialoghi
python3 studio/dialogue_tts_25d.py --script copione.json --out-dir out --backend auto
python3 studio/dialogue_tts_25d.py --script copione.json --no-video   # solo scratch+mix+JSON
# dal motore:
python3 studio/autonomous_25d.py --tts-check
python3 studio/autonomous_25d.py --dialogue-sample --out aion-dialogo.mp4
python3 studio/autonomous_25d.py --dialogue-script copione.json --out scena.mp4
```

Pagina motore (`#engine`): nuovi parametri **Dialoghi**
(blip/voci/sottotitoli), **Lingua dialoghi** (it/en/it-en),
**Voce locale (TTS)** (auto/piper/kokoro/espeak/flite/blip),
**Bolle di dialogo** (si/no). I job vecchi senza questi campi vengono
normalizzati ai default sicuri.

## In coda (non fatto qui, onesto)

- Italiano parlato vero: installazione Piper/eSpeak/Kokoro da approvare.
- Visemi da fonemi veri (Piper/espeak li espongono) invece che da grafemi.
- Voci registrate `voices/NN.wav` per battuta nel percorso dialoghi
  (già supportate da `render.py` per gli episodi tram).
- Audacity: solo uso manuale sul PC, nessun bridge headless sensato qui.
