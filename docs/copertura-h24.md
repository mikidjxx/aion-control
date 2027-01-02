# Copertura H24 — audit quote/reset, scheduler pacing, watchdog

Richiesta Mirko 2027-01-02: «dobbiamo riuscire ad avere h24 coperto sempre».
Verita' onesta: **nessuna quota GPU gratuita copre 24h di video premium**
(ZeroGPU = 300 s/giorno). H24 si copre a strati: quota gratuita +
riserva con reset a fuso diverso + fallback locale zero-quota. Cosi'
ogni capacita' e' sempre coperta; cambia il livello, mai il buco.

## Audit reset (ora Roma, inverno) — i fusi scaglionati sono la chiave
| Nodo | Quota prudente AION | Reset |
|---|---|---|
| CLoD immagini/cervello | 4 img, 45 req/giorno | 01:00 Roma (UTC) |
| Groq / OpenRouter / qBraid | 90 / 40 req, 90 job | 01:00 Roma (UTC) |
| Gemini famiglia x3 | 350 req ciascuno | ~09:00 Roma (Pacifico) |
| Vaaya token/TTS EN/Whisper | 180k token, 4.500 car. | 19:30 Roma (IST) |
| HF ZeroGPU LTX/Wan/Z/Qwen | 300 s GPU condivisi | rolling 24h dal 1o uso |
| Flow manuale | 5 clip/giorno | rolling; evita 15–18 Roma |
| Tesser CPU | $5 finiti, 600 min-awake | nessun reset: finito |
| Locale VM/runner | illimitato (procedurale, ONNX, Kokoro/Piper) | sempre, se acceso |
| Cloudflare watchdog | 100k req/giorno, cron 5 min | 01:00 Roma |

## Batch 3
1. **Audit copertura per capacita'** (`studio/h24_coverage_25d.py`):
   cervello/immagini/video/audio/CPU/GPU, strati ordinati quota →
   riserva → locale. Simulazione domanda costante: **24/24 ore
   coperte in ogni capacita'**; ore premium prima del degrado:
   cervello 23, immagini 23, audio 23, GPU 15, video 10.
2. **Scheduler pacing**: tetto cumulato proporzionale all'ora con
   riserva 15% serale — le quote non si bruciano al mattino. Hero
   shot LTX programmato subito dopo reset ZeroGPU (156 s), poi Wan
   75 s, residuo 69 s a Z-Image (60 s); Qwen 120 s solo giorno
   senza hero. Pacchetti Flow fuori 15–18 Roma; Vids entro 31 gen.
3. **Watchdog**: a ogni giro cron dichiara nodo attivo per capacita',
   degrado su fallback locale con ora di reset, runner spento →
   leggeri cloud SVG / pesanti in coda con avviso. Mai fake, mai spesa.

## Buchi veri che restano (non copribili gratis)
- Video premium generativo: ~1 hero shot LTX + 1 Wan al giorno, non H24.
  Il resto del giorno: Godot/procedurale locale + Flow manuale.
- Se VM e PC di Mirko sono spenti: resta solo watchdog Cloudflare
  (SVG leggeri + coda sorvegliata), niente MP4 pesanti.
- Tesser finito ($5): CPU remota si esaurisce, locale resta primario.
- Diritti commerciali CLoD/Vaaya-TTS da confermare: guard gia' attivo.

Coordinamento: modulo nuovo senza toccare `public/index.html` (fix
Design-7 in corso) ne' i file manuale-15; da agganciare a router/
watchdog esistenti nel merge unico. Quandela escluso, Kaggle mai
commerciale, voci inglesi default.
