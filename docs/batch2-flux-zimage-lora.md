# Batch 2: FLUX.2 klein / Z-Image + LoRA identità + single sheet

Tre aggiunte, zero spese, niente merge automatico. Prova visiva:
`aion-batch2-flux-lora-prima-dopo.png` (generata da
`studio/proof_batch2_25d.py`, che esegue davvero gate, workflow e
pacchetti in CPU senza spendere quota).

## Licenze verificate (2027-01-01, model card ufficiali)

| Modello | Licenza | Uso AION |
|---|---|---|
| `black-forest-labs/FLUX.2-klein-4B` | Apache-2.0 | inferenza distilled 4 step, multi-reference editing |
| `black-forest-labs/FLUX.2-klein-base-4B` | Apache-2.0 | training LoRA (base undistilled; adapter poi sul distilled) |
| `Tongyi-MAI/Z-Image-Turbo` | Apache-2.0 | inferenza 8 step, guidance 0, solo testo |
| `Tongyi-MAI/Z-Image` | Apache-2.0 | base fine-tunabile |
| FLUX.2 klein 9B / FLUX.2 dev / FLUX.1 dev | FLUX Non-Commercial | **bloccati** nel router |
| Hunyuan / MiniMax | esclusioni UE | **bloccati** nel router |

HF Inference Providers **non è gratuito** per account free (crediti
mensili "None", verificato dic 2026): il nodo è presente nel router ma
bloccato zero-spese, mai scelto in automatico. La via gratuita HF resta
ZeroGPU Spaces (5 min/giorno condivisi con Wan).

## 1. Router nodi immagine — `studio/image_node_router_25d.py`

Catena: Space ufficiale klein 4B (endpoint `infer`, stessi input di
`src/hf-motion.mjs` drawScene, reference per identità) → Space ufficiale
Z-Image-Turbo (`/generate`, schema completo da leggere da `/config`
prima del primo uso: il piano è dry-run finché non è verificato) → AI
Horde Z-Image (fallback esistente, prompt pubblici, niente reference) →
Kaggle klein+LoRA (solo con LoRA allenato e account sbloccato) → CPU
locale `studio/draw.py`. Inference API e procedurale dichiarati
bloccati in ogni piano.

Quota guard: riserva 45s ZeroGPU prima della chiamata (durata allocata
dallo Space non pubblicata: riserva prudente da calibrare sul delta
quota della prima generazione riuscita). Con ~22s residui dichiarati il
2027-01-01 sera e reset ~22h, il guard **blocca** e produce dry-run:
nessuna quota spesa in questa prova. Account `aion2026a` verificato
(whoami 200, free); endpoint quota HF ha risposto 403 al token del
connettore, quindi il residuo va dichiarato dal chiamante. Dalla VM
Muse il token del connettore vale solo sugli host registrati
(huggingface.co + Space Wan): per lo Space klein serve il secret del
Worker (già in produzione) o reconnect con host aggiunto.

## 2. LoRA identità — `studio/lora_identity_pack_25d.py`

Pacchetto Kaggle completo per personaggio: dataset pulito con caption
trigger (`aion_astronaut`, `aion_hamster`), config ai-toolkit klein
base 4B (arch `flux2_klein_4b`, rank 16, lr 8e-5, quantize qfloat8,
low_vram, bucket 768/1024 per T4 16GB) e variante Z-Image-Turbo con
assistant adapter ostris obbligatorio (Turbo distillato: senza adapter
il LoRA rompe gli 8 step), `train_kaggle.py` con check GPU e smoke
20 step. **Training non lanciato**: account Kaggle family troppo nuovi.

Dataset reali dalla prova: astronauta 8 immagini pulite / 0 quarantena,
criceto 5 / 3 quarantena. Sotto il target 15-25: prima del training
vero vanno rigenerati gli slot mancanti delle single sheet, altrimenti
overfit/identità debole. QA identità CPU (istogramma primo piano vs
reference propria/altrui + benchmark gate): proxy onesto, non
riconoscimento facciale; borderline a QA visiva/VLM.

## 3. Single sheet anti-faccia-ripetuta — `studio/single_sheet_25d.py`

Difetto misurato: la cast sheet professionale promossa dal gate
finitura (73.9/100) ha **9/16 espressioni sbagliate** (faccia
astronauta nelle righe criceto/alieno/robot) e 2 sospette. Generare
tutto il cast insieme contamina le identità; il gate finitura non lo
vede perché misura shading, non identità.

Fix: una sheet per personaggio, 9 slot dichiarati, prompt
specie-bloccato (cosa deve esserci / cosa mai), gate identità per
pannello con quarantena, rigenerazione solo dello slot bocciato via
router (max 3 tentativi, poi MANCANTE dichiarato), override QA visiva
registrati nel JSON (falso positivo profilo robot reintegrato, faccia
astronauta arrabbiata nella riga criceto in quarantena visiva).

Single sheet pulite assemblate dai pannelli verificati: astronauta
7/9, criceto 4/9, alieno 3/9, robotino 3/9. Slot mancanti in coda:
aspettano reset quota ZeroGPU o sblocco Kaggle. Nessuna immagine di
questa prova è generata: è il prima/dopo del difetto e del workflow.

## Prossimi passi quando si sblocca

1. Reset quota (~22h dal 2027-01-01 sera): rigenerare 2 slot
   astronauta + 5 criceto con klein multi-reference (1-2 immagini/run,
   calibrare la riserva quota sul delta reale), gate identità+benchmark
   su ogni slot.
2. Dataset LoRA a 15-25 immagini pulite per personaggio.
3. Sblocco Kaggle: smoke 20 step, training klein base 4B, scelta
   checkpoint dai sample, QA identità prima di promuovere il LoRA.
