# Modelli cinesi validi (batch 3, 2027-01-02)

Ricerca Mirko verificata su fonti ufficiali. Nessun generatore video
cinese hosted supera quota free + no carta + Italia + commerciale.

## 1. Immagini ZeroGPU (Apache-2.0, commerciali IT)
- **Z-Image-Turbo** (Tongyi-MAI, 6B, 8 step, 16GB VRAM locale):
  Space ufficiale `Tongyi-MAI/Z-Image-Turbo`, endpoint `/generate`.
  Prova anonima reale 2027-01-02: keyframe 720x1280 riuscita
  (`aion-zimage-keyframe.png`, criceto astronauta portale viola).
  Host `tongyi-mai-z-image-turbo.hf.space` da registrare nel
  connettore HF per usare la quota account invece dell'anonima.
- **Qwen-Image / 2512 / Edit-2511** (20B, Apache-2.0): Space
  ufficiale `Qwen/Qwen-Image`, host
  `qwen-qwen-image.hf.space` (verificato API HF 2027-01-02),
  prenota fino a 120s/chiamata; disattivare prompt
  enhancer (puo' chiamare DashScope). Qwen-Image 2.0 hosted escluso.

## 2. Video self-host (0 hosted free)
- **Wan 2.2 / Wan-Animate-2** Apache-2.0: animazione personaggio
  da driving video; riferimento 8xA800 720p / 2xA800 480p.
- **SkyReels V3** Skywork Community License: R2V/estensione/avatar;
  commerciale con attribuzione + copia licenza; mai servizio
  internet senza review/registrazione.

## 3. Esclusi
Kling/Vidu/PixVerse/Hailuo free non commerciali; MiniMax H3 e
HunyuanVideo 1.5 licenza esclude UE; Alibaba Model Studio carta;
BytePlus contraddizione no-carta; Dreamina quota IT non esatta.

## Quota ZeroGPU condivisa
300s/giorno account free (120 anonimo), reset 24h dal primo uso,
stessa per LTX/Wan/Z-Image/Qwen/RIFE. Piano default:
LTX hero 156s + Wan key-shot 75s = 231s riservati, residuo
immagini 69s (Z-Image si', Qwen no: servono 120s). Planner e guard
in `studio/chinese_models_25d.py`; gate benchmark + QA Gemini
obbligatori su ogni keyframe.

Fonti: huggingface.co/Tongyi-MAI/Z-Image-Turbo,
huggingface.co/spaces/Tongyi-MAI/Z-Image-Turbo,
github.com/Wan-Video/Wan-Animate-2,
github.com/SkyworkAI/SkyReels-V3 (LICENSE.txt), docs HF ZeroGPU.

## Host HF registrati e verificati (2027-01-02)

Reconnect completato da Mirko: host `lightricks-ltx-2-5.hf.space`,
`tongyi-mai-z-image-turbo.hf.space` e `qwen-qwen-image.hf.space`
registrati nel connettore HF. Verifica autenticata: LTX hero shot da
keyframe promossa e probe Z-Image/Qwen hanno risposto con errore quota
account (Z-Image 60s richiesti vs 0s rimasti; Qwen 120s vs 0s), nessun
InvalidAccessToken: host attivi, quota ZeroGPU condivisa esaurita quel
giorno. Piano quota: LTX 156s + Wan 75s = 231s riservati, residuo
immagini 69s (Z-Image 60s possibile, Qwen 120s no). Hero shot LTX da
ripetere dopo reset 24h dalla keyframe CLoD personaggi separati
(QA Gemini 85/100, promossa).
