"""Consistency pack AION: dataset LoRA-ready da character sheet/keyframe.

La strada benchmark (docs/motore-benchmark.md): prima immagini professionali
coerenti, poi video. Per non rigenerare il personaggio diverso ogni volta
serve un LoRA del cast AION. Questo modulo prepara il dataset, NON allena:

- ritaglia i pannelli di una character sheet (griglia esplicita o rilevata
  dagli spazi vuoti tra i personaggi) o prende keyframe singoli;
- caption .txt per immagine con trigger token stabile (aion_astronaut,
  aion_hamster, ...) + descrizione vista/posa/espressione;
- mappe di controllo per pannello: canny (bordi Sobel, o cv2.Canny se
  OpenCV c'e'), depth proxy onesta (luminanza+blur: NON e' depth vera, va
  sostituita con Depth-Anything sul nodo Kaggle) e template posa (JSON di
  keypoint da compilare, niente finta pose estimation in CPU);
- manifest.json con provenienza, punteggio benchmark gate di ogni pannello
  e avviso se la sorgente e' sotto soglia (dataset da immagini piatte =
  LoRA piatto: il gate boccia anche qui);
- template di config training per Kaggle: FLUX LoRA (immagini) e Wan2.2
  LoRA (video), zero-spese, da lanciare a mano sul kernel Kaggle.

Solo personaggi AION propri: niente IP di terzi nel dataset.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None

try:
    import benchmark_gate_25d as gate
except Exception:  # pragma: no cover - import da pacchetto studio
    from studio import benchmark_gate_25d as gate  # type: ignore

# Trigger token stabili del cast: mai cambiarli dopo il primo training.
PERSONAGGI = {
    "astronauta": dict(trigger="aion_astronaut",
                       descrizione="cute chibi astronaut kid, white and "
                       "orange spacesuit, clear bubble helmet, backpack"),
    "criceto": dict(trigger="aion_hamster",
                    descrizione="chubby orange hamster, cream belly, "
                    "small crown tuft, big cheeks"),
    "aion": dict(trigger="aion_mascot",
                 descrizione="AION mascot character"),
    "alieno": dict(trigger="aion_alien",
                   descrizione="small green alien, big eyes, antennae"),
    "robotino": dict(trigger="aion_robot",
                    descrizione="small round robot, teal and white shell"),
    "carota": dict(trigger="aion_carrot",
                   descrizione="carrot character with leaf hair"),
    "mostro": dict(trigger="aion_monster",
                   descrizione="fluffy round monster, small horns"),
    "triceratopo": dict(trigger="aion_triceratops",
                        descrizione="baby blue triceratops with orange "
                        "aviator goggles"),
    "trex": dict(trigger="aion_trex",
                 descrizione="baby green t-rex with red bandana"),
    "velociraptor": dict(trigger="aion_raptor",
                         descrizione="baby orange velociraptor"),
}

STILE = ("3d animated film render, soft cinematic lighting, subsurface "
         "scattering, detailed materials, clean studio background")
NEGATIVE = ("flat vector, cel shading, hard ink outline, deformed anatomy, "
            "extra characters, text, watermark, logo")


def rileva_pannelli(img: Image.Image, min_quota: float = 0.05) -> list:
    """Riquadri dei personaggi: proiezioni della maschera primo piano.

    Bande di righe/colonne quasi vuote separano i pannelli di una sheet.
    Restituisce [(x0,y0,x1,y1), ...] in ordine di lettura.
    """
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    bordi = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    sfondo = np.median(bordi, axis=0)
    fg = np.sqrt(((a - sfondo) ** 2).sum(2)) > 40

    def bande(proiezione, lunghezza):
        attive = proiezione > min_quota
        out, inizio = [], None
        for i, v in enumerate(attive):
            if v and inizio is None:
                inizio = i
            elif not v and inizio is not None:
                out.append((inizio, i))
                inizio = None
        if inizio is not None:
            out.append((inizio, lunghezza))
        # scarta bande minuscole (rumore/ombre)
        return [(s, e) for s, e in out if e - s > lunghezza * 0.04]

    righe = bande(fg.mean(axis=1), fg.shape[0])
    pannelli = []
    for y0, y1 in righe:
        colonne = bande(fg[y0:y1].mean(axis=0), fg.shape[1])
        for x0, x1 in colonne:
            pannelli.append((x0, y0, x1, y1))
    return pannelli or [(0, 0, img.width, img.height)]


def pannelli_griglia(img: Image.Image, righe: int, colonne: int) -> list:
    w, h = img.size
    return [(c * w // colonne, r * h // righe,
             (c + 1) * w // colonne, (r + 1) * h // righe)
            for r in range(righe) for c in range(colonne)]


def _quadrato(img: Image.Image, lato: int = 1024) -> Image.Image:
    """Pad quadrato col colore d'angolo (sfondo sheet) + resize."""
    sfondo = img.convert("RGB").getpixel((2, 2))
    lato0 = max(img.size)
    tela = Image.new("RGB", (lato0, lato0), sfondo)
    tela.paste(img.convert("RGB"),
               ((lato0 - img.width) // 2, (lato0 - img.height) // 2))
    return tela.resize((lato, lato), Image.LANCZOS)


def mappa_canny(img: Image.Image) -> Image.Image:
    if cv2 is not None:
        grigio = cv2.cvtColor(np.asarray(img.convert("RGB")),
                              cv2.COLOR_RGB2GRAY)
        return Image.fromarray(cv2.Canny(grigio, 80, 200))
    g = np.asarray(img.convert("L")).astype(np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1] = g[2:] - g[:-2]
    bordi = np.clip(np.sqrt(gx ** 2 + gy ** 2) * 1.6, 0, 255)
    return Image.fromarray((bordi > 70).astype(np.uint8) * 255)


def mappa_depth_proxy(img: Image.Image) -> Image.Image:
    """Proxy dichiarata: luminanza sfocata. NON e' depth metrica.

    Serve solo come segnaposto nel pack; sul nodo Kaggle va rigenerata con
    Depth-Anything-V2 prima di usarla come controllo serio.
    """
    return img.convert("L").filter(ImageFilter.GaussianBlur(6))


# Keypoint COCO-17 da compilare a mano o con pose estimator su Kaggle.
KEYPOINTS = ["naso", "occhio_sx", "occhio_dx", "orecchio_sx", "orecchio_dx",
             "spalla_sx", "spalla_dx", "gomito_sx", "gomito_dx",
             "polso_sx", "polso_dx", "anca_sx", "anca_dx", "ginocchio_sx",
             "ginocchio_dx", "caviglia_sx", "caviglia_dx"]


def template_posa() -> dict:
    return dict(formato="coco17-normalizzato", compilato=False,
                nota="coordinate 0..1 da compilare a mano o con pose "
                     "estimator sul nodo Kaggle; mai inventate in CPU",
                keypoints={k: None for k in KEYPOINTS})


def caption(personaggio: str, vista: str = "", posa: str = "",
            espressione: str = "") -> str:
    info = PERSONAGGI[personaggio]
    parti = [info["trigger"], info["descrizione"]]
    for extra in (vista, posa, espressione):
        if extra:
            parti.append(extra)
    parti.append(STILE)
    return ", ".join(parti)


def config_training(personaggio: str, n_immagini: int) -> dict:
    """Template Kaggle (2xT4 16GB): FLUX LoRA immagini + Wan2.2 LoRA video.

    Valori prudenti per T4: rank basso, bf16/fp16, gradient checkpointing.
    Sono template da verificare sul kernel, non un training gia' lanciato.
    """
    trigger = PERSONAGGI[personaggio]["trigger"]
    return dict(
        personaggio=personaggio, trigger=trigger, immagini=n_immagini,
        nodo="kaggle (2x T4 16GB, ~30h/settimana, sessioni max 12h)",
        spesa=0,
        flux_lora=dict(
            strumento="ai-toolkit (ostris) o kohya sd-scripts, da installare "
                      "nel kernel Kaggle",
            modello_base="FLUX.2-klein-base-4B Apache-2.0 (training; "
                         "adapter poi sul distilled FLUX.2-klein-4B). "
                         "Mai klein 9B/dev: licenza non-commerciale. "
                         "Pacchetto completo: lora_identity_pack_25d",
            risoluzione=1024, rank=16, alpha=16, learning_rate=1e-4,
            steps_consigliati=max(800, n_immagini * 60),
            batch=1, gradient_checkpointing=True, precisione="bf16/fp16",
            caption_dropout=0.05, trigger=trigger),
        wan_lora=dict(
            strumento="musubi-tuner / diffusion-pipe su Kaggle",
            modello_base="Wan2.2 I2V A14B (Apache-2.0), quantizzato fp8 "
                         "per stare in 16GB",
            risoluzione="832x480 o 480x832", rank=16, learning_rate=5e-5,
            nota="dataset video: clip 3-5s dai keyframe promossi dal gate; "
                 "prima il LoRA immagini, poi si anima con I2V",
            trigger=trigger),
        avvertenze=[
            "allenare solo su pannelli PROMOSSI dal benchmark gate",
            "tenere trigger e caption identici tra un training e l'altro",
            "verificare licenza del modello base prima di pubblicare",
            "nessun training lanciato da questo modulo: solo preparazione",
        ],
    )


def costruisci(sorgenti: list, out_dir: str, personaggio: str,
               griglia: tuple | None = None, lato: int = 1024,
               viste: list | None = None) -> dict:
    """Costruisce il pack da sheet/keyframe. `sorgenti`: percorsi immagine.

    Con `griglia=(righe,colonne)` ritaglia a griglia fissa, altrimenti
    rileva i pannelli. Ogni sorgente singola senza griglia e con un solo
    pannello rilevato entra intera (keyframe).
    """
    if personaggio not in PERSONAGGI:
        raise ValueError(f"personaggio sconosciuto: {personaggio} "
                         f"(validi: {sorted(PERSONAGGI)})")
    os.makedirs(os.path.join(out_dir, "immagini"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "controlli"), exist_ok=True)
    voci, avvisi = [], []
    indice = 0
    for sorgente in sorgenti:
        with Image.open(sorgente) as img:
            img = img.convert("RGB")
            esito_gate = gate.valuta(img)
            if esito_gate["verdetto"] != "PROMOSSO":
                avvisi.append(
                    f"{os.path.basename(sorgente)}: gate "
                    f"{esito_gate['punteggio']}/100 {esito_gate['verdetto']} "
                    "- dataset da sorgente sotto benchmark, LoRA a rischio "
                    "finitura piatta")
            riquadri = (pannelli_griglia(img, *griglia) if griglia
                        else rileva_pannelli(img))
            for riquadro in riquadri:
                indice += 1
                nome = f"{PERSONAGGI[personaggio]['trigger']}_{indice:03d}"
                pannello = _quadrato(img.crop(riquadro), lato)
                pannello.save(os.path.join(out_dir, "immagini",
                                           nome + ".png"))
                vista = (viste[indice - 1] if viste
                         and indice - 1 < len(viste) else "")
                testo = caption(personaggio, vista=vista)
                with open(os.path.join(out_dir, "immagini",
                                       nome + ".txt"), "w") as f:
                    f.write(testo + "\n")
                mappa_canny(pannello).save(os.path.join(
                    out_dir, "controlli", nome + "_canny.png"))
                mappa_depth_proxy(pannello).save(os.path.join(
                    out_dir, "controlli", nome + "_depth-proxy.png"))
                with open(os.path.join(out_dir, "controlli",
                                       nome + "_posa.json"), "w") as f:
                    json.dump(template_posa(), f, indent=1,
                              ensure_ascii=False)
                voci.append(dict(
                    nome=nome, sorgente=os.path.basename(sorgente),
                    riquadro=list(riquadro), caption=testo,
                    gate_sorgente=esito_gate["punteggio"],
                    gate_verdetto=esito_gate["verdetto"]))
    manifest = dict(
        personaggio=personaggio,
        trigger=PERSONAGGI[personaggio]["trigger"],
        immagini=len(voci), voci=voci, avvisi=avvisi,
        negative_prompt=NEGATIVE,
        config_training=config_training(personaggio, len(voci)),
        nota_depth="depth-proxy = luminanza sfocata, rigenerare con "
                   "Depth-Anything-V2 su Kaggle prima dell'uso serio",
    )
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "config-training-kaggle.json"),
              "w") as f:
        json.dump(manifest["config_training"], f, indent=1,
                  ensure_ascii=False)
    return manifest


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 3:
        print("uso: consistency_pack_25d.py personaggio out_dir "
              "immagine [immagine...] [--griglia R C]", file=sys.stderr)
        return 2
    personaggio, out_dir, resto = argv[0], argv[1], argv[2:]
    griglia = None
    if "--griglia" in resto:
        i = resto.index("--griglia")
        griglia = (int(resto[i + 1]), int(resto[i + 2]))
        resto = resto[:i]
    manifest = costruisci(resto, out_dir, personaggio, griglia=griglia)
    print(json.dumps({k: manifest[k] for k in
                      ("personaggio", "trigger", "immagini", "avvisi")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
