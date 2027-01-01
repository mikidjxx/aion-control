# Servizi gratuiti integrati — ricerca 2027-01-01

Regole AION: zero spese, niente account creati da noi, niente
circonvenzione/multi-account, token solo env/secret, quota rispettata
(pacing + ledger), solo asset AION propri verso servizi esterni.

## Verita' sulla quota GPU gratuita
ZeroGPU Hugging Face: quota **condivisa tra tutti gli Space**
(~2 min/giorno anonimo per IP, ~5 min/giorno account free, reset ~24h
dal primo uso). Aggiungere nodi aumenta affidabilita' e funzioni
(es. first/last frame), **non** la quota. Verificato dal vivo
2027-01-01: dopo il key-shot Ep.12, i nodi Wan rispondono
"ZeroGPU quota exceeded". Aumento potenza vero:
1. **Token HF gratuito di Mirko** (account free, Read token in secret
   `HF_TOKEN`, mai in chat): 2 -> 5 min/giorno, quota personale.
2. **Kaggle** (account suo + verifica telefono + API token in secret):
   T4x2, ~30h GPU/settimana, automazione API kernel ufficiale.
   Qui girano Wan/LTX/ACE-Step/RIFE/upscale pianificabili.

## Immagini professionali gratuite
| Servizio | Licenza | Quota | Automazione | Stato |
|---|---|---|---|---|
| FLUX.1 schnell Space ufficiale BFL | Apache-2.0 | ZeroGPU condivisa, pochi s/img | API coda Gradio | automatable |
| Z-Image Turbo (Tongyi-MAI) | Apache-2.0 | ZeroGPU, ~12s/img | API `/generate` | automatable |
| Qwen-Image (pre-2026) | Apache-2.0 | ZeroGPU, lento 20B | API coda | automatable |
| Qwen-Image-2.1 | Research | - | - | **avoid** |
| FLUX.2 klein 4B (edit reference) | Apache-2.0 | ZeroGPU | API coda | automatable |
| FLUX dev / klein 9B | non commerciale | - | - | **avoid** |
| Pollinations Classic | termini Pollinations, logo | 1 img/45s IP, ~768px, logo | HTTP GET pacing 46s | usable-now (bozze) |
| Hunyuan Image | non UE | - | - | **avoid** |

## Video GPU gratuiti
| Nodo | Licenza | Quota | Note |
|---|---|---|---|
| Wan AOTI faster | Apache-2.0 | ZeroGPU condivisa | verificato Ep.12, 480x832 16fps |
| Wan r3gm preview | Apache-2.0 | stessa quota | **first+last frame**, 17 input |
| Wan Saravutw Lightning | Apache-2.0 | stessa quota | **first+last frame**, 16 input |
| LTX Spaces | Community <10M$ | ZeroGPU | manuale finche' endpoint non verificato |
| Kaggle T4x2 | modelli Apache/MIT | ~30h/sett | API kernel, account Mirko |
| Vidnoz | diritti free contrastanti | ~1/giorno? | solo manuale, niente scraping |
| Colab free | termini: no worker | non garantita | solo notebook manuale |

## Montaggio
CapCut/Clipchamp online: **nessuna API ufficiale**; termini CapCut
vietano script automatizzati e reverse engineering. Non automatizzare.
Montaggio AION interno (ffmpeg/OpenCV): timeline beat, tagli, xfade/
morph, camera moves, color, caption, loudnorm -14 LUFS, contact
sheet QA. Export draft manuale opzionale per Mirko.

## Audio gratuito
| Modello | Uso | Licenza | Stato |
|---|---|---|---|
| ACE-Step v1/1.5 | musica | Apache-2.0/MIT | automatable (Space/Kaggle) |
| Stable Audio Open | SFX/foley 47s | Community <1M$, gated | manual |
| Kokoro-82M | TTS 54 voci | Apache-2.0 | **usable-now CPU locale** |
| Qwen3-TTS | TTS+cloning 3s | Apache-2.0 | automatable GPU/Kaggle |
| Piper IT | TTS italiano | voci varie | gia' integrato |
| Chatterbox | cloning | MIT, ritirato, watermark | manual |
| MusicGen | musica | CC-BY-NC | **avoid commerciale** |
| MMAudio | foley | CC-BY-NC | **avoid commerciale** |

## Fonti (consultate 2027-01-01)
- HF ZeroGPU quota/MCP: huggingface.co/docs/hub/spaces-mcp-servers
- Wan Spaces misurati: huggingface.co/blog/Jacob123222/image-to-video-huggingface
- Pollinations Classic API: github.com/pollinations/pollinations APIDOCS.md
- Licenze immagini: diffusion.love/guides/open-image-model-licenses;
  quantacloud.net/guides/open-source-image-generation-models
- Audio: opussounds.directory; wearethemusicmakers.co;
  assemblyai.com/blog/free-open-source-text-to-speech
- CapCut API/termini: no-lang.com/en/learn/capcut-api-en
