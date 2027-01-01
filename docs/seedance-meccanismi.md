# Meccanismi Seedance + tecnologie LTX/HF internalizzate in AION

Prova: **Ep.12 Pianeta Ombrelli** (`studio/orbit_ep12_ombrelli.py`), 20s
720x1280 nativo 60fps, niente voci, criceto protagonista più grande
dell'astronauta. Regola del pianeta: *piove solo sotto gli ombrelli aperti* —
l'astronauta si bagna da solo, il criceto usa l'ombrello come paracadute
(la pioggia risale nella cupola) e poi come barca, esita sul pulsante del
manico (ECU), chiude tutto: arcobaleno. Cliffhanger: mini ombrello aperto
clandestino sullo zaino.

Nessun modello/codice/peso proprietario copiato, zero spese, nessun
account/chiave, YouTube non toccato. Solo meccanismi pubblici ricostruiti
in originale e tecnologie eseguite davvero sulla VM senza GPU.

## Fonti ufficiali studiate

- ByteDance Seedance 2.0: https://seed.bytedance.com/en/blog/seedance-2-0-official-launch
  (multimodale unificato audio-video, fino a 9 immagini + 3 video + 3 audio
  con @tag, reference di composizione/movimento/camera/VFX/audio/storyboard,
  multi-shot 15s, estensione/editing, stereo multitrack allineato, fisica e
  movimento complesso, coerenza).
- ByteDance Seedance 2.5: https://seed.bytedance.com/en/blog/one-take-creation-flexible-referencing-introducing-seedance-2-5
  (30s in un passaggio, estensioni multi-round, fino a 30/10/10 reference,
  clay-render come riferimento spaziale/posa/camera/luce, editing a
  timestamp, green-screen/camera/reference editing).
- Paper: https://arxiv.org/abs/2506.09113
- LTX-2.5 (Lightricks): licenza LTX-2.x Community — uso libero sotto
  10M$ di ricavo annuo, codice Apache-2.0, pesi no; Space ufficiale
  Lightricks/LTX-2.5. ZeroGPU HF: quota giornaliera ~2 min anonimo /
  ~5 min account free (docs HF, da riverificare in UI).

## Mappatura meccanismo → equivalente AION (che alimenta il render)

| Meccanismo pubblico | Equivalente originale AION | Dove |
|---|---|---|
| Reference multimodali @Image/@Video/@Audio con ruoli | `ReferencePack` slot 9/3/3 e 30/10/10, ruoli identity/environment/prop/style/storyboard/motion/camera/audio, @tag validati, ancore palette/tratti | `studio/omni_reference_25d.py` |
| Multi-shot 15s/30s un passaggio | `DirectorTimeline`: shot contigui, una azione + una camera per shot, max 2 protagonisti, camera interpolata che guida zoom/pan del frame | idem, usato da Ep.12 |
| Primo/ultimo frame, coerenza | ancore `first_frame`/`last_frame` per shot + QA ancore + `palette_anchor_score` | idem |
| Fisica/movimento complesso | `PhysicsDescriptor` numerici (gravità, vento px/s, drag paracadute, buoyancy barca, contatto splash) che muovono pioggia/scroll/particelle | idem |
| Audio nativo multitrack stereo | `AudioPlan` music/ambience/sfx stereo con pan, cue sincronizzati per shot, sintesi WAV; voci = interfaccia lip-sync spenta | idem, 45 cue Ep.12 |
| Estensione multi-round / editing timestamp | `extend()`, `edit_segment(t0,t1)`, `regeneration_plan()` dai tempi difettosi del contact sheet | idem |
| Clay-render riferimento spaziale | `blockout_spec` + `render_clay_frame` (siluette grigie posa/camera/luce) | idem |
| Key-shot esterno | export manuale manifest+prompt con @tag, QA reimport; **solo extra opzionale**, nessuna API/chiave/automazione | `export_manual_package` |

Il nome del modulo è `omni_reference_25d` per non rivendicare il marchio
altrui.

## Tecnologie LTX/HF-Spaces internalizzate (non catalogo manuale)

Correzione Mirko recepita: gli Space gratuiti non sono una lista da guardare,
sono tecnologie da mettere **dentro** il motore. Il modello LTX-2.5 completo
(22B, decine di GB di pesi, GPU) **non gira in questa VM** (8GB RAM, niente
GPU) e non è stato scaricato né finto. Girano invece, su CPU e nel percorso
di render Ep.12, gli equivalenti funzionali originali in
`studio/ltx_tech_25d.py`:

| Tecnologia Space | Componente interno AION | Effetto misurato su Ep.12 |
|---|---|---|
| Audio-video congiunto LTX | `beat_accent/beat_phase`: pop ombrelli e squash criceto sul beat 152bpm | accento sul beat = 1.0, decade esponenziale; sync cue-evento max offset 0ms |
| Image+audio-to-video | `detect_onsets` + `conditioning_sheet` (primo frame + onda + beat) | sheet di conditioning generata dal WAV Ep.12 |
| IC-LoRA deblur | `deblur` unsharp edge-aware | sharpness frame 1098 → 1539 (+40%) con l'intera catena |
| IC-LoRA decompressione | `decompress` denoise edge-preserving | nella `finishing_chain` di ogni frame |
| SDR→HDR | `sdr_to_hdr` curva ACES approssimata + rolloff | nella catena, stile Livello 2 preservato |
| Alpha matte (Alpha Gen/VideoMaMa/MatAnyone) | `alpha_matte` feather+despill, `matte_glow` alone dal matte del criceto | glow visibile che separa il protagonista dal fondo |
| Upscaler (SeedVR2 Apache-2.0) | `upscale2x` Lanczos+dettaglio, dichiarato upscale | disponibile per key-shot, mai spacciato per nativo |
| Foley video→audio (MMAudio CC-BY-NC) | cue foley sincronizzati originali `AudioPlan`+`av_sync_map` | 45 cue, offset evento-cue 0ms; niente pesi NC nei finali |
| Storyboard / ultimo-frame | `storyboard_sheet`, `last_frame_compare` | continuità shot misurata (diff/hist) |
| Character replacement | `character_replacement` stesso layout, cast scambiato con matte | sheet di prova con cast AION proprio |
| Latente di scena / world model | `LayoutLatent` PCA su CPU dei layout-thumb, interpolazione transizioni | errore ricostruzione ~0.3/255 sui keyframe Ep.12; non è un generativo e non lo fingiamo |

Extra manuale opzionale (non il titolo): categorie deduplicate degli Space
in `SPACE_CATEGORIES` con stato/licenza/input e pacchetto
`manual_space_package` (segmenti ≤5s, QA reimport). Da evitare: cloni senza
readme/con token, foley con pesi non-commerciali nei finali monetizzati,
licenze che escludono l'UE (Hunyuan), automazione che spreca quota ZeroGPU,
dati privati su Space sconosciuti.

## Crescita memoria motore

- Pattern/layout: **59.020 → 69.258 ricette** (+10.238): 8 motivi nuovi
  disegnati veri (raindrop, puddle, rainbow, umbrella-boat, parachute,
  splash-crown, storm-cloud, wind-swirl), ombrello a pannelli colorati con
  smerli/gocce, tema `ombrelli-tempesta`, 5 layout, 3 transizioni.
  Ricette generabili su richiesta, non file materializzati.
- Libreria asset: **545 → 566 record** (+21: motivi/layout/tema Ep.12,
  episodi/motori/storyboard/audio-plan).
- Bible: Ep.12 `done` con hook EN/IT e metodo.

## Gap onesto

Resta un motore 2.5D deterministico (cast 3D toon + pattern dipinti), non un
modello video generativo: niente LTX/Seedance veri in locale, niente GPU.
Il salto è di regia/controllo/coerenza/finishing misurabile, non di
fotorealismo film-3D. Per i key-shot generativi restano le lane manuali
gratuite (quota limitata) con pacchetti già pronti e QA di reimport.

## Nodo GPU esterno gratuito: Wan2.2 su ZeroGPU

Space esatto `zerogpu-aoti/wan2-2-fp8da-aoti-faster`: Wan2.2 I2V A14B FP8
AOTI + Lightning, 4-8 step, max 832px, 16fps, fino a ~5s, muto, Apache-2.0.
Client originale in `studio/wan_zerogpu_node_25d.py` sul protocollo coda
Gradio (connessione persistente per le repliche), endpoint `/generate_video`
con 9 input (immagine, prompt, steps, negative, durata, 2 guidance, seed,
randomize) da https://huggingface.co/blog/Jacob123222/image-to-video-huggingface

Regole: guard quota locale **1 key-shot per run/giorno**, niente token di
default (`HF_TOKEN` solo da env/secret se Mirko lo imposta, mai in chat),
timeout+1 retry di rete, solo keyframe AION propri. Reimport: QA metadati,
contact sheet, upscale dichiarato a 720x1280 + interpolazione 16→60fps,
audio AION sopra (la clip Wan è muta). Onesto: è un nodo GPU **esterno** su
quota ZeroGPU condivisa (anonimo ~2 min/giorno, free ~5 min/giorno, coda e
rifiuti quota possibili), non gira nella VM e non è garantito.

## Orchestratore GPU gratuiti (survey + routing)

`studio/gpu_orchestrator_25d.py`: coda job, routing per
capacità/quota/affidabilità, ledger quota giornaliero prudente, retry con
fallback che finisce **sempre** sul CPU interno. Provider: HF ZeroGPU
(Wan/LTX/ToonCrafter/RIFE/RealESRGAN, ~2 min/giorno anonimo, ~5 free),
Kaggle (T4 x2, ~30h/settimana, sessioni 12h, API kernel ufficiale:
il carico pesante pianificabile), Colab free (**solo manuale**: i termini
vietano remote-control/worker sul free), Vidnoz (**solo pacchetto manuale
opzionale**: Gen vs Flex sono prodotti diversi, report contrastanti su
free/watermark/diritti commerciali, API a crediti separata, scraping =
rischio termini; l'equivalente I2V interno resta il titolo).

Setup una-tantum di Mirko (esatto, niente account creati da noi, zero spese):
1. HF (opzionale): account free tuo → token Read → secret/env `HF_TOKEN`.
2. Kaggle: account tuo → verifica telefono → Settings/API/Create New Token
   → `KAGGLE_USERNAME`/`KAGGLE_KEY` nei secret, mai in chat.
3. Colab/Vidnoz: nessun setup automatico, solo pacchetti manuali.
Secret solo env/vault; niente circonvenzione, multi-account o scraping.

Risultato misurato Ep.12: dinamismo **712/s** (gate 650 superato, ECU
esitazione tenuta per leggibilità), frozen 0%. Key-shot Wan reale generato
dal keyframe Ep.12: 480x832 16fps 3,06s muto in 33,8s end-to-end senza
token (quota anonima), identità criceto/ombrello preservata nel contact
sheet; finito a 720x1280 60fps con audio AION (`finish_to_60fps`).
