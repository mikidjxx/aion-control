# Ricerca YouTube per AION — verificata, niente hype (2027-01-02)

Video cercati su YouTube per motore/sito/cartone 15 minuti/GPU-AI-quantum/software.
Ogni affermazione utile è stata ricontrollata su fonti ufficiali (repo/docs).
Nessun contenuto copiato: solo meccanismi di produzione ricostruiti in AION.
Modulo: `studio/youtube_research_25d.py` (registro, guard, planner, test).

## Batch 3 integrato

1. **Pacchetto shot stile Ztoryc + ordine short-film** — storyboard → PDF,
   animatic temporizzato su audio scratch, timeline editing, scene per shot
   con asset dentro, naming `sh001…`, version lock, colour keys e pipeline
   test prima della produzione. Ztoryc è free/open source (fork Tahoma2D,
   v0.23.0 Windows/Linux) = programma manuale su PC Mirko, meccanismo nel motore.
   Planner 15 minuti: 900s / shot 5s = **180 shot**, ~15% hero su quota GPU,
   resto layout/pattern/Godot/Blender CPU. Onesto: 900s benchmark non è
   fattibile solo con GPU gratis oggi; l'animatic prova prima il timing.
2. **Pass NPR Blender** — Grease Pencil + Geometry Nodes anti line-flicker,
   camera projection, maschere linea/ombra, depth, EXR multilayer/AOV,
   preview bassa risoluzione, finale Cycles CPU o hero GPU esterna.
   Blender GPL, tutto nativo; Eevee in VM resta bloccato senza GPU.
3. **Planner ComfyUI locale per VRAM + scheduler split-and-solve** —
   Wan 2.2 TI2V-5B template ufficiale da 8GB solo con offloading (CLI Wan
   chiede 24GB), LTX-2.5 int8/conv VAE 16–32GB (download completo ~66GiB,
   mai in VM), formule frame Wan `4n+1` / LTX `8n+1`. Scheduler Max-Cut
   split-and-solve classico misurato contro ottimo esatto e random:
   è la baseline che un esperimento QAOA deve battere a pari costo.

## Video utili (meccanismo, non copia)

- Ztoryc export PDF/animatic/shot: https://www.youtube.com/watch?v=0rWXP0fdRzM
- Blender NPR NOXIOUS breakdown: https://www.youtube.com/watch?v=51aK8POWKQA
- How to animate a short film (ordine pipeline): https://www.youtube.com/watch?v=nNSjx10dUio
- LTX-2.5 × Wan 2.2 ComfyUI setup: https://www.youtube.com/watch?v=T-sWw1_OXyA
- AI movies shot by shot ComfyUI (360 layout, pose): https://www.youtube.com/watch?v=YpuSE9hcal8
- QAOA step by step (stato onesto): https://www.youtube.com/watch?v=IFM06tjjP-I
- QAOA split & solve 900 stocks: https://www.youtube.com/watch?v=WjEezez9OSA

## Hype scartato dal guard

- "Unlimited free, no watermark, no sign-in": falso, ZeroGPU 300s/giorno condivisi.
- "VPN loophole reset limiti": circonvenzione quote, vietata.
- MiniMax H3: licenza esclude EU/Italia, solo meccanismi generici.
- Colab + ngrok come API GPU 24/7: GPU non garantita, sessioni cappate, termini.
- LTX 2.3 8GB "rivale dei closed": versione vecchia, LoRA Civitai licenza da verificare.
- RunningHub/Seedance sponsorizzato: crediti a pagamento.
- QAOA "risolve NP-hard ora": nessun vantaggio pratico dimostrato (docs IBM).

## Coordinamento

H24: planner assegna hero shot alla quota del giorno, resto CPU sempre
disponibile. Quantum: solo ottimizzazione vs baseline classica, mai render.
Sito/manuale 15 minuti: pacchetto shot alimenta Crea video e il manuale;
upload sempre manuale Mirko, voci default inglese.
