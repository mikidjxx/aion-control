"""Pacchetto LoRA identita' AION pronto per Kaggle + QA identita' CPU.

Batch 2 (2027-01-01), aggiunta 2. Dal consistency pack / dalle single
sheet verificate costruisce un pacchetto training completo e lanciabile
su Kaggle quando l'account si sblocca (oggi family account troppo nuovi:
training NON lanciato, e questo modulo non finge il contrario):

- dataset/<trigger>/ immagini 1024 quadrate + caption .txt col trigger
  stabile (aion_astronaut, aion_hamster, ... da consistency_pack_25d);
- pannelli in quarantena esclusi PRIMA del dataset: faccia ripetuta /
  personaggio sbagliato (vedi single_sheet_25d) nel training = LoRA che
  impara l'identita' sbagliata;
- config ai-toolkit (ostris) per FLUX.2-klein-base-4B (Apache-2.0, arch
  flux2_klein_4b: si allena sulla base undistilled, l'adapter gira poi
  sul distilled 4 step) e variante Z-Image-Turbo con training adapter
  ostris obbligatorio (Turbo e' distillato: senza adapter il LoRA
  rompe gli 8 step; alternativa base Tongyi-MAI/Z-Image);
- train_kaggle.py: script kernel con check GPU/VRAM, smoke 20 step,
  training, copia .safetensors in /kaggle/working. T4 16GB = config
  prudente (quantize qfloat8, low_vram, bucket 768 prima di 1024,
  batch 1, gradient checkpointing): da verificare sul kernel reale,
  T4 e' Turing e bf16 puo' essere lento/emulato;
- QA identita' CPU onesta: istogramma colore primo piano vs reference
  propria e vs reference degli altri personaggi (margine), benchmark
  gate finitura, duplicato quasi-identico. NON e' riconoscimento
  facciale e NON e' un embedding semantico: e' un filtro che becca il
  difetto vero osservato (faccia astronauta nelle righe altrui) e manda
  i casi borderline a QA visiva/VLM (Gemini family) prima di promuovere.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image

try:
    import benchmark_gate_25d as gate
    import consistency_pack_25d as pack
except Exception:  # pragma: no cover
    from studio import benchmark_gate_25d as gate  # type: ignore
    from studio import consistency_pack_25d as pack  # type: ignore

TARGET_IMMAGINI = (15, 25)  # character LoRA: poche, varie, pulite


# --- Feature identita' CPU (niente face recognition) -----------------------
def istogramma_primo_piano(img: Image.Image, bins: int = 8) -> np.ndarray:
    """Istogramma RGB normalizzato dei pixel lontani dallo sfondo crema.

    Lo sfondo piatto delle sheet domina i confronti grezzi: senza maschera
    ogni pannello sembra uguale a ogni altro (coseno ~0.9 tra specie
    diverse, misurato sulla cast sheet reale).
    """
    a = np.asarray(img.convert("RGB").resize((96, 96))).astype(np.float32)
    a = a / 255.0
    bordi = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    sfondo = np.median(bordi, axis=0)
    dist = np.sqrt(((a - sfondo) ** 2).sum(2))
    px = a[dist > 0.12]
    if len(px) < 50:  # scena piena: usa tutto
        px = a.reshape(-1, 3)
    h, _ = np.histogramdd(px, bins=(bins, bins, bins),
                          range=((0, 1), (0, 1), (0, 1)))
    v = h.reshape(-1).astype(np.float64)
    return v / max(v.sum(), 1e-9)


def _coseno(a: np.ndarray, b: np.ndarray) -> float:
    den = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / den) if den else 0.0


def phash(img: Image.Image) -> int:
    """Hash percettivo 64 bit: duplicati/copie, non identita'."""
    g = np.asarray(img.convert("L").resize((32, 32))).astype(np.float32)
    # DCT semplificata via media blocchi 4x4 -> confronto con mediana
    blocchi = g.reshape(8, 4, 8, 4).mean(axis=(1, 3))
    med = np.median(blocchi)
    bits = (blocchi > med).reshape(-1)
    out = 0
    for b in bits:
        out = (out << 1) | int(b)
    return out


def distanza_phash(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def qa_identita(candidato: Image.Image, reference_propria: Image.Image,
                reference_altre: dict | None = None,
                con_gate: bool = True) -> dict:
    """Punteggio identita' 0-100 + verdetto, con motivi in italiano.

    Componenti: somiglianza alla propria reference (istogramma),
    margine contro la reference altrui piu' simile (faccia ripetuta =
    margine negativo), finitura benchmark gate. Un duplicato quasi
    pixel-identico della reference non e' una vista nuova: penalizzato.
    """
    h_cand = istogramma_primo_piano(candidato)
    cos_propria = _coseno(h_cand, istogramma_primo_piano(reference_propria))
    migliore_altra, nome_altra = 0.0, None
    for nome, ref in (reference_altre or {}).items():
        c = _coseno(h_cand, istogramma_primo_piano(ref))
        if c > migliore_altra:
            migliore_altra, nome_altra = c, nome
    margine = cos_propria - migliore_altra
    dist_dup = distanza_phash(phash(candidato), phash(reference_propria))
    gate_score = gate.valuta(candidato)["punteggio"] if con_gate else None

    punti = dict(
        somiglianza_propria=round(max(0.0, min(1.0,
                                    (cos_propria - 0.35) / 0.55)) * 45, 1),
        margine_altri=round(max(0.0, min(1.0,
                                  (margine + 0.05) / 0.35)) * 35, 1),
        finitura_gate=round((gate_score or 0) / 100 * 20, 1),
    )
    punteggio = round(sum(punti.values()), 1)
    motivi = []
    if nome_altra and margine < -0.02:
        verdetto = "SBAGLIATA-RIPETUTA"
        motivi.append(
            f"pannello piu' simile a {nome_altra} ({migliore_altra:.2f}) "
            f"che alla propria reference ({cos_propria:.2f}): faccia "
            f"ripetuta/personaggio sbagliato, quarantena")
    elif margine < 0.08:
        verdetto = "SOSPETTA"
        motivi.append(
            f"margine identita' stretto ({margine:+.2f} vs {nome_altra}): "
            f"QA visiva/VLM obbligatoria prima di promuovere")
    elif margine >= 0.08 and cos_propria >= 0.40 and (
            gate_score is None or gate_score >= gate.SOGLIA_PROMOSSO):
        # Regola decisionale sul margine, non sul composito: un pannello
        # di scena con sfondo ricco ha istogramma lontano dalla sheet
        # crema anche se il personaggio e' quello giusto (misurato sul
        # keyframe portale promosso: coseno ~0.43, margine +0.10/+0.16).
        verdetto = "IDENTITA-OK"
        motivi.append("identita' coerente con la propria reference e "
                      "distante dagli altri personaggi")
    else:
        verdetto = "SOSPETTA"
        motivi.append("somiglianza/finitura sotto soglia: rigenerare "
                      "o QA visiva")
    if dist_dup <= 4:
        motivi.append(f"quasi duplicato della reference (phash dist "
                      f"{dist_dup}): non conta come vista nuova")
    if gate_score is not None and gate_score < gate.SOGLIA_PROMOSSO:
        motivi.append(f"benchmark gate {gate_score}/100 sotto soglia "
                      f"{gate.SOGLIA_PROMOSSO}: finitura non promossa")
    return dict(punteggio=punteggio, verdetto=verdetto, punti=punti,
                coseno_propria=round(cos_propria, 3),
                coseno_altra_migliore=round(migliore_altra, 3),
                altra_migliore=nome_altra,
                margine=round(margine, 3),
                distanza_phash_reference=dist_dup,
                gate=gate_score, motivi=motivi,
                nota="proxy CPU istogramma+gate: non e' riconoscimento "
                     "facciale ne' embedding; borderline -> QA visiva/VLM")


# --- Config training --------------------------------------------------------
def config_yaml_klein(trigger: str, n_immagini: int,
                      dataset_path: str = "dataset") -> str:
    steps = max(1200, min(2500, n_immagini * 90))
    return f"""# AION LoRA identita' {trigger} - FLUX.2 klein base 4B (Apache-2.0)
# Si allena sulla BASE undistilled; l'adapter gira poi sul distilled
# FLUX.2-klein-4B (4 step). Mai klein 9B/dev: licenza non-commerciale.
# Kaggle T4 16GB: quantize+low_vram+bucket 768; smoke 20 step prima.
job: extension
config:
  name: aion_{trigger}_klein4b
  process:
    - type: diffusion_trainer
      training_folder: output
      device: cuda:0
      trigger_word: {trigger}
      network:
        type: lora
        linear: 16
        linear_alpha: 16
      save:
        dtype: float16
        save_every: 250
        max_step_saves_to_keep: 6
      datasets:
        - folder_path: {dataset_path}/{trigger}
          caption_ext: txt
          caption_dropout_rate: 0.05
          resolution: [768, 1024]
          cache_latents_to_disk: true
      train:
        batch_size: 1
        steps: {steps}
        gradient_accumulation_steps: 1
        train_unet: true
        train_text_encoder: false
        gradient_checkpointing: true
        noise_scheduler: flowmatch
        timestep_type: weighted
        optimizer: adamw8bit
        lr: 8.0e-5
        dtype: bf16
      model:
        name_or_path: black-forest-labs/FLUX.2-klein-base-4B
        arch: flux2_klein_4b
        quantize: true
        quantize_te: true
        qtype: qfloat8
        qtype_te: qfloat8
        low_vram: true
        model_kwargs:
          match_target_res: false
      sample:
        sampler: flowmatch
        sample_every: 250
        width: 768
        height: 768
        seed: 42
        guidance_scale: 4.0
        sample_steps: 28
        prompts:
          - "{trigger}, front view, neutral expression, studio background"
          - "{trigger}, three-quarter view, surprised expression"
          - "{trigger}, jumping on an absurd planet, cinematic light"
meta:
  name: "[name]"
  version: "1.0"
"""


def config_yaml_zimage(trigger: str, n_immagini: int,
                       dataset_path: str = "dataset") -> str:
    steps = max(1500, min(3000, n_immagini * 110))
    return f"""# AION LoRA identita' {trigger} - Z-Image Turbo (Apache-2.0)
# Turbo e' distillato a 8 step: training SOLO con assistant adapter
# ostris (de-distilling), altrimenti il LoRA rompe gli 8 step/CFG 0.
# Alternativa senza adapter: base Tongyi-MAI/Z-Image (arch zimage).
job: extension
config:
  name: aion_{trigger}_zimage_turbo
  process:
    - type: diffusion_trainer
      training_folder: output
      device: cuda:0
      trigger_word: {trigger}
      network:
        type: lora
        linear: 16
        linear_alpha: 16
      save:
        dtype: float16
        save_every: 250
        max_step_saves_to_keep: 6
      datasets:
        - folder_path: {dataset_path}/{trigger}
          caption_ext: txt
          caption_dropout_rate: 0.05
          resolution: [768, 1024]
          cache_latents_to_disk: true
      train:
        batch_size: 1
        steps: {steps}
        gradient_accumulation_steps: 1
        train_unet: true
        train_text_encoder: false
        gradient_checkpointing: true
        noise_scheduler: flowmatch
        timestep_type: weighted
        optimizer: adamw8bit
        lr: 5.0e-5
        dtype: bf16
      model:
        name_or_path: Tongyi-MAI/Z-Image-Turbo
        arch: zimage
        assistant_lora_path: ostris/zimage_turbo_training_adapter/zimage_turbo_training_adapter_v2.safetensors
        quantize: true
        quantize_te: true
        qtype: qfloat8
        low_vram: true
      sample:
        sampler: flowmatch
        sample_every: 250
        width: 768
        height: 768
        seed: 42
        guidance_scale: 1.0
        sample_steps: 9
        prompts:
          - "{trigger}, front view, neutral expression, studio background"
          - "{trigger}, three-quarter view, surprised expression"
meta:
  name: "[name]"
  version: "1.0"
"""


TRAIN_KAGGLE = '''"""Kernel Kaggle: training LoRA identita' AION (zero spese).

Uso su Kaggle (GPU T4/P100, internet on):
  1. carica questo pacchetto come dataset Kaggle o clona il repo;
  2. python train_kaggle.py --smoke   (20 step: verifica schema/VRAM)
  3. python train_kaggle.py --config config-klein4b.yaml
Output .safetensors copiato in /kaggle/working/aion-lora/.
Niente token in chiaro: HF_TOKEN solo da Kaggle Secrets se serve.
"""
import argparse, glob, os, shutil, subprocess, sys

def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config-klein4b.yaml")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    run(["nvidia-smi", "-L"])
    import torch
    print("cuda", torch.cuda.is_available(),
          torch.cuda.get_device_name(0) if torch.cuda.is_available() else "-",
          "vram_gb", round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1)
          if torch.cuda.is_available() else 0)
    if not torch.cuda.is_available():
        sys.exit("niente GPU: attiva l'accelerator Kaggle (T4) e riprova")
    if not os.path.isdir("ai-toolkit"):
        run(["git", "clone", "--depth", "1",
             "https://github.com/ostris/ai-toolkit.git"])
        run([sys.executable, "-m", "pip", "install", "-q", "-r",
             "ai-toolkit/requirements.txt"])
    config = args.config
    if args.smoke:
        testo = open(config).read()
        import re
        testo = re.sub(r"steps: \\d+", "steps: 20", testo, count=1)
        config = "config-smoke.yaml"
        open(config, "w").write(testo)
        print("SMOKE 20 step: se schema/VRAM reggono, lancia il run vero")
    run([sys.executable, "ai-toolkit/run.py", config])
    os.makedirs("/kaggle/working/aion-lora", exist_ok=True)
    trovati = glob.glob("output/**/*.safetensors", recursive=True)
    for f in trovati:
        shutil.copy(f, "/kaggle/working/aion-lora/")
        print("copiato", f)
    if not trovati:
        sys.exit("nessun .safetensors prodotto: controllare log ai-toolkit")
    print("FATTO: scarica il LoRA da /kaggle/working/aion-lora e "
          "registralo nel motore con trigger e checkpoint scelti dai sample")

if __name__ == "__main__":
    main()
'''


def _quadrato(img: Image.Image, lato: int = 1024) -> Image.Image:
    sfondo = img.convert("RGB").getpixel((2, 2))
    lato0 = max(img.size)
    tela = Image.new("RGB", (lato0, lato0), sfondo)
    tela.paste(img.convert("RGB"),
               ((lato0 - img.width) // 2, (lato0 - img.height) // 2))
    return tela.resize((lato, lato), Image.LANCZOS)


def costruisci_pacchetto(personaggio: str, pannelli: list, out_dir: str,
                         reference_propria: Image.Image,
                         reference_altre: dict | None = None) -> dict:
    """pannelli: [{immagine: PIL, vista, espressione, sorgente}].

    QA identita' su ogni pannello: SBAGLIATA-RIPETUTA fuori dal dataset,
    SOSPETTA dentro solo marcata (decide QA visiva), mai in silenzio.
    """
    if personaggio not in pack.PERSONAGGI:
        raise ValueError(f"personaggio sconosciuto: {personaggio}")
    trigger = pack.PERSONAGGI[personaggio]["trigger"]
    ds_dir = os.path.join(out_dir, "dataset", trigger)
    os.makedirs(ds_dir, exist_ok=True)
    voci, quarantena = [], []
    indice = 0
    for p in pannelli:
        img = p["immagine"].convert("RGB")
        qa = qa_identita(img, reference_propria, reference_altre)
        voce = dict(sorgente=p.get("sorgente", "?"),
                    vista=p.get("vista", ""),
                    espressione=p.get("espressione", ""), qa=qa)
        if p.get("quarantena_visiva"):
            voce["quarantena_visiva"] = p["quarantena_visiva"]
            quarantena.append(voce)
            continue
        if qa["verdetto"] == "SBAGLIATA-RIPETUTA":
            quarantena.append(voce)
            continue
        indice += 1
        nome = f"{trigger}_{indice:03d}"
        _quadrato(img).save(os.path.join(ds_dir, nome + ".png"))
        testo = pack.caption(personaggio, vista=p.get("vista", ""),
                             espressione=p.get("espressione", ""))
        with open(os.path.join(ds_dir, nome + ".txt"), "w") as f:
            f.write(testo + "\n")
        voce.update(nome=nome, caption=testo)
        voci.append(voce)
    avvisi = []
    if len(voci) < TARGET_IMMAGINI[0]:
        avvisi.append(
            f"solo {len(voci)} immagini pulite (target "
            f"{TARGET_IMMAGINI[0]}-{TARGET_IMMAGINI[1]}): LoRA a rischio "
            f"overfit/identita' debole, rigenerare le single sheet "
            f"mancanti prima del training vero")
    if quarantena:
        avvisi.append(f"{len(quarantena)} pannelli in quarantena "
                      f"(faccia ripetuta/personaggio sbagliato) esclusi")
    sospette = [v["nome"] for v in voci if v["qa"]["verdetto"] == "SOSPETTA"]
    if sospette:
        avvisi.append(f"pannelli SOSPETTA da QA visiva: {sospette}")
    with open(os.path.join(out_dir, "config-klein4b.yaml"), "w") as f:
        f.write(config_yaml_klein(trigger, len(voci)))
    with open(os.path.join(out_dir, "config-zimage-turbo.yaml"), "w") as f:
        f.write(config_yaml_zimage(trigger, len(voci)))
    with open(os.path.join(out_dir, "train_kaggle.py"), "w") as f:
        f.write(TRAIN_KAGGLE)
    with open(os.path.join(out_dir, "dataset.jsonl"), "w") as f:
        for v in voci:
            f.write(json.dumps(dict(file=v["nome"] + ".png",
                                    caption=v["caption"],
                                    qa_verdetto=v["qa"]["verdetto"],
                                    qa_punteggio=v["qa"]["punteggio"]),
                               ensure_ascii=False) + "\n")
    manifest = dict(
        personaggio=personaggio, trigger=trigger,
        immagini_dataset=len(voci), quarantena=len(quarantena),
        voci=voci, pannelli_quarantena=quarantena, avvisi=avvisi,
        training=dict(
            stato="pacchetto pronto, training NON lanciato",
            blocco="account Kaggle family troppo nuovi (2027-01-01); "
                   "lanciare quando sbloccati o su PC con GPU",
            primario="FLUX.2-klein-base-4B Apache-2.0, ai-toolkit, "
                     "config-klein4b.yaml",
            alternativo="Z-Image-Turbo + assistant adapter ostris, "
                        "config-zimage-turbo.yaml",
            kaggle="T4 16GB prudente: smoke 20 step, poi run; "
                   "checkpoint ogni 250, scegliere dai sample, "
                   "non dall'ultimo step",
            dopo="QA identita' sui sample (qa_identita) + benchmark "
                 "gate + contact sheet visiva prima di promuovere"),
        licenze="solo modelli Apache-2.0; klein 9B/dev e Hunyuan/MiniMax "
                "bloccati nel router")
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "README.md"), "w") as f:
        f.write(f"# LoRA identita' {trigger}\n\n"
                f"Dataset: {len(voci)} immagini pulite, "
                f"{len(quarantena)} in quarantena.\n\n"
                + "\n".join(f"- {a}" for a in avvisi)
                + "\n\n## Lancio Kaggle\n1. Carica il pacchetto come "
                  "dataset Kaggle (GPU T4, internet on).\n"
                  "2. `python train_kaggle.py --smoke`\n"
                  "3. `python train_kaggle.py --config "
                  "config-klein4b.yaml`\n"
                  "4. Scarica il .safetensors da /kaggle/working/"
                  "aion-lora, QA identita' + gate sui sample.\n")
    return manifest


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) >= 2 and argv[0] == "qa":
        # qa candidato reference_propria [altra=path ...]
        cand = Image.open(argv[1]).convert("RGB")
        propria = Image.open(argv[2]).convert("RGB")
        altre = {}
        for extra in argv[3:]:
            nome, path = extra.split("=", 1)
            altre[nome] = Image.open(path).convert("RGB")
        print(json.dumps(qa_identita(cand, propria, altre),
                         indent=1, ensure_ascii=False))
        return 0
    print("uso: lora_identity_pack_25d.py qa candidato.png reference.png "
          "[nome=altra.png ...]  (pacchetto: via API costruisci_pacchetto)",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
