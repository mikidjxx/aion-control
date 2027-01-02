# EverXCloud Design Partner — candidatura pronta da incollare (EN)

Fatti: programma ufficiale, 48h su B300 intera gratis, selezione manuale team/lab/startup,
risposta umana ~1 giorno lavorativo, nessun credito automatico. La welcome hour separata
richiede carta verificata: **non farla**. Candidati tu personalmente come AION-STUDIO.
Testo onesto: siamo un progetto indie in costruzione, non promettiamo ricavi, utenti o
esclusiva. Se il form chiede cose che non sappiamo, lascia vuoto o usa le risposte brevi.

## Risposte brevi (campi form probabili)
- Project / company name: AION-STUDIO
- Website / links: https://aion-control.mikistassi97.workers.dev/ · YouTube @AION-STUDIO-i7z · TikTok @aionstudio2026 · Instagram @aionstudio2027
- Team size: 1 founder + AI-assisted production pipeline
- Location: Italy (EU)
- Workload type: Video generation / diffusion inference (Wan 2.2, LTX) + LoRA training tests
- GPU hours requested: 48 hours on one B300 (Design Partner program)
- Container ready: Yes — Docker image with ComfyUI + Wan 2.2 / LTX weights, batch job scripts prepared in advance
- Timeline: Ready to start within 7 days of approval; batch plan prepared hour by hour
- Commercial use: Independent animated shorts published on YouTube/TikTok/Instagram; models used are Apache-2.0 (Wan 2.2) or community-license (LTX, under revenue threshold)

## Testo lungo principale (incolla nel campo descrizione)
AION-STUDIO is an independent animated-cartoon studio based in Italy, building an autonomous
production engine for vertical 9:16 animated shorts (720x1280) published on YouTube, TikTok
and Instagram. We direct deterministic 3D scenes locally (Godot/Blender: rigs, camera, physics,
continuity) and use open video models only for hero segments that need film-grade materials,
facial acting and contact weight.

Our bottleneck is GPU time, not pipeline readiness. We have a prepared batch of Wan 2.2
(Apache-2.0) image-to-video hero shots for our arena series — fixed keyframes, prompts, seeds
and QA gates already defined — plus LTX hero tests and small character-consistency LoRA
training runs. On consumer/free-tier quotas we can generate roughly 1-2 hero clips per day;
a single 48-hour B300 window would let us clear the full prepared backlog, measure real
throughput/quality trade-offs, and publish a before/after case study of the workflow.

We will arrive with a ready Docker container (ComfyUI + model weights + batch scripts),
a job queue ordered by priority, and automated QA (contact sheets, identity checks) so no
GPU hour is wasted on setup or trial and error. We are happy to share honest feedback,
benchmarks and a public write-up of results for the Design Partner program.

## Batch 48h pianificato (ora per ora, pronto prima dell'approvazione)
- H0-H2: container pull, smoke test Wan 2.2 I2V 576x1024, verifica throughput reale.
- H2-H14: hero shot arena priorità 1-12 (morso, ruggito, slam, face-off, vittoria + varianti seed QA).
- H14-H26: episodi AION ORBIT hero segmenti (keyframe già pronti), Wan restyle da driving video.
- H26-H36: LoRA consistenza personaggi Aion/rivale (dataset crop già preparato), test identità.
- H36-H44: LTX hero test + upscale/interpolazione batch sui segmenti approvati QA.
- H44-H48: retry solo segmenti bocciati QA, export, backup risultati, report benchmark.

## Requisiti tecnici da dichiarare
- 1× B300 288GB, container Docker proprio, storage temporaneo ~200GB per pesi/output.
- Download pesi Wan 2.2/LTX da Hugging Face all'avvio o pre-caricati nell'immagine.
- Nessun dato personale/sensibile nel workload: solo keyframe cartoon originali nostri.

## Cosa NON promettere
- Niente ricavi, crescita canale o numero di utenti.
- Niente esclusiva, niente impegno a diventare cliente pagante.
- Niente uso di modelli con licenze incompatibili UE (niente MiniMax H3 / Hunyuan).
- Niente carta per la welcome hour: solo programma Design Partner.

## Se rispondono
Mandami la risposta prima di accettare qualsiasi cosa: verifichiamo condizioni, scadenze e
che il batch/container sia davvero pronto, così le 48h si sparano senza sprechi.
