# AION Runner PC — spec WebGPU/WebCodecs per aion-control (ciclo 3, Agente 5)

Zero spend, nessun account nuovo, niente YouTube direct. Il PC Windows di Mirko diventa
il render finale realtime; la VM resta regia/QA/finishing; il cloud gratis resta solo hero.

## Perché (misure già verificate)
- VM senza GPU: Cycles 60–180 s/frame, 10 s animazione = 4–12 ore. Godot llvmpipe 1–3 s/frame.
- PC con WebGPU + WebCodecs H.264 hardware: 720×1280 realtime realistico → 10 s in ~10–30 s.
- Modello GPU del PC ancora ignoto: la pagina benchmark lo misura da sola (adapter info).

## Architettura
```
aion-control (Cloudflare Worker, token dashboard esistente)
  #runner  pagina servita dal sito: shell HTML + runner-prototipo.js + muxer MP4 vendorizzato
     │  1. Mirko apre #runner in Chrome/Edge sul PC, fa login dashboard come già fa
     │  2. pagina scarica manifest job (JSON firmato, es. manifest-shot2.json)
     │  3. benchmark: navigator.gpu.requestAdapter + VideoEncoder.isConfigSupported
     │  4. render WebGPU (three.js/Babylon WebGPU o pipeline custom) a strati spec v3
     │  5. encode WebCodecs H.264 + mux MP4 faststart in locale
     │  6. ricarica MP4 + report + contact sheet (POST multipart HTTPS)
  /api/runner/jobs        GET  lista job pendenti (auth dashboard)
  /api/runner/jobs/:id    GET  manifest + asset firmati a scadenza breve
  /api/runner/upload      POST multipart: job_id, manifest_sha256, report_json, video_mp4, contact_png
     └─ server: verifica token monouso, sha256, dimensione max, poi gate QA hero
        (frozen/flash/box/scala/megalodonte) prima di promuovere il segmento
```

## Manifest job
Schema `aion-runner-job/1`, esempio completo: `manifest-shot2.json` (shot 2 spec v3:
20 mm, truck-right 1,2 m, camera interna r12.8, box attesi, 7 strati, gate).
Regole fisse in ogni manifest: arena Ø42 m import scala 0,23333, Aion sinistra 2,6 m
(1 dente oro, cravatta gazzelle), rivale destra 4,2 m (occhio sinistro mancante,
solo destro rosso), esattamente 1 megalodonte quando richiesto, niente testo in scena,
un solo movimento camera per shot, foreground screen-space occlusione ≤0,18.

## Benchmark GPU (pagina)
- `navigator.gpu.requestAdapter({powerPreference:"high-performance"})` → vendor/architettura/device.
- Limiti: maxTextureDimension2D, maxBufferSize; feature rilevanti.
- WebCodecs: `VideoEncoder.isConfigSupported` per avc1.640028 poi avc1.42001f,
  720×1280, 8 Mbps, 30 fps, `hardwareAcceleration:"prefer-hardware"`.
- Fallback dichiarati: WebGPU assente → WebGL2; WebCodecs H.264 assente →
  MediaRecorder (MP4 se supportato, altrimenti WebM da convertire in VM);
  niente di tutto → il PC non è runner, si resta VM+hero cloud.
- Output: report JSON scaricabile/inviabile, così taramo i profili senza chiedere a Mirko.

## Encode e MP4
- VideoFrame da canvas WebGPU, timestamp/duration in microsecondi, keyframe ogni 30 frame,
  backpressure su `encodeQueueSize` (mai accumulare frame in RAM).
- Contenitore MP4 faststart con muxer **vendorizzato nel sito** (niente CDN a runtime,
  niente dipendenze esterne): il prototipo locale produce chunk H.264 grezzi + report
  proprio perché il muxer va incluso nella build del sito, non caricato da terzi.
- Audio fuori dal runner: cue sheet separata, mix -14 LUFS al finishing in VM.

## Sicurezza token (critico)
- Riusa il login dashboard esistente; il runner riceve un **token monouso per job**,
  scadenza ≤15 min, legato a `job_id` e hash del manifest.
- Token solo in header `Authorization: Bearer`, **mai in URL/query** (finirebbe nei log),
  mai in localStorage/sessionStorage, mai in chat, azzerato dalla pagina dopo l'invio.
- Upload solo HTTPS, dimensione max dichiarata (es. 200 MB), sha256 verificato server-side,
  content-type controllato, file in quarantena finché il gate QA non passa.
- Asset del job serviti con URL firmati a scadenza breve; nessun segreto nel manifest.
- Il token runner storico non è salvato localmente: questo schema lo sostituisce,
  nessuna rotazione manuale richiesta a Mirko oltre il normale login dashboard.

## Ricarica MP4
POST multipart: `job_id`, `manifest_sha256`, `report_json`, `video_mp4`, `contact_png`.
Risposte: 200 accettato in QA / 401 token scaduto (rigenera dal sito) / 409 job già
completato / 413 troppo grande / 422 hash non coincide. Retry solo su rete, mai a raffica:
il job resta pendente finché un upload non passa il gate.

## Prototipo locale consegnato
`runner-prototipo.js` + shell descritta in testa al file (canvas 720×1280, bottoni
benchmark/render/download/upload dry-run). Render sintetico 2.5D a 7 strati dello shot 2
(42 frame, parallasse truck, soggetti ai box attesi): dimostra benchmark, encode,
report e upload sicuro. **Non** è il render 3D finale e non va spacciato per tale.

## Passi di integrazione nel sito (merge raggruppato, non da solo)
1. Sezione `#runner` in aion-control con shell + JS + muxer vendorizzato.
2. Endpoint jobs/upload con token monouso e quarantena QA.
3. Benchmark reale sul PC di Mirko → profili tarati sulla sua GPU.
4. Primo job vero: shot 2 con modelli v003, gate px object-index prima di promuovere.
5. Poi episodi interi: VM manda manifest 8 shot, PC renderizza, VM finisce e pubblica.

## Gap onesto
Il runner sblocca velocità e luci/materiali realtime, non la qualità da solo:
mesh primitive, texture sottili, rig senza skinning completo e acting senza shape key
applicate restano il limite film-3D. WebGPU/WebCodecs dipendono da Chrome/Edge aggiornati
e dalla GPU reale del PC, da misurare col benchmark prima di promettere tempi.
