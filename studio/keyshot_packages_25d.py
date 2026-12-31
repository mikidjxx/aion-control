"""Pacchetti key-shot manuali + dataset LoRA-ready + reference ControlNet/IP-Adapter.

Zero account, zero spese: genera pacchetti pronti da usare a mano su
Kaggle/Colab/HF ZeroGPU (guide incluse) e dataset personaggio per training
futuro quando ci sara' GPU. HunyuanVideo escluso: licenza senza UE.
"""
from __future__ import annotations
import json, os

MANUAL_LANES = {
    "wan": dict(model="Wan 2.2 (Apache 2.0)", where="Kaggle/Colab manuale",
                note="key shot 5s da keyframe AION; 5B ~24GB VRAM, su T4 usare varianti piccole/quantizzate"),
    "tooncrafter": dict(model="ToonCrafter (Apache-2.0, ricerca)", where="Kaggle/Colab manuale",
                        note="in-between generativo tra due keyframe nostri con guida sketch"),
    "hf_zerogpu": dict(model="demo HF ZeroGPU", where="Hugging Face manuale",
                       note="~5 min/giorno free: solo test key shot, non batch"),
    "cogvideox": dict(model="CogVideoX-2B", where="Kaggle/Colab manuale",
                      note="test confronto cieco vs motore"),
}
EXCLUDED = {"hunyuanvideo": "licenza esclude UE/UK/Corea: non usare per Mirko in Italia"}

def keyshot_package(description: str, shots: list) -> dict:
    """Pacchetto per lane manuale: prompt, keyframe richiesti, vincoli, QA reimport."""
    return dict(
        description=description,
        lanes=MANUAL_LANES, excluded=EXCLUDED,
        shots=[dict(t0=s.t0, t1=s.t1, action=s.action, camera=s.camera,
                    prompt=(f"2D cartoon Livello 2 cel shading, {s.action}, camera {s.camera}, "
                            "una azione leggibile, anatomia stabile, niente testo in scena, "
                            "palette rosa viola giallo azzurro, 9:16"),
                    keyframes_needed=["start", "end"],
                    constraints=["max 2 protagonisti", "niente personaggi extra", "niente testo"])
               for s in shots],
        reimport_qa=["contact sheet ogni 2s", "identita' personaggio", "anatomia",
                     "testo inventato", "gate dinamismo", "rigenera solo segmento difettoso"],
        rules=["manuale, mai automazione sprecona", "zero spese/account a pagamento",
               "risultati reimportati nel motore con QA"])

def lora_dataset_manifest(characters: list) -> dict:
    """Dataset LoRA-ready: schede, pose, espressioni, caption. Niente training senza GPU."""
    views = ["fronte", "profilo", "tre_quarti", "retro"]
    exprs = ["neutra", "felice", "sorpresa", "paura", "determinata", "risata"]
    return dict(
        characters=[dict(name=c, trigger=f"aion_{c}",
                         sheets=[f"{c}_{v}.png" for v in views],
                         expressions=[f"{c}_expr_{e}.png" for e in exprs],
                         poses=[f"{c}_pose_{i}.png" for i in range(8)],
                         caption_template=f"aion_{c}, cartoon Livello 2 cel shading, contorno pulito, luce neutra, sfondo semplice")
                    for c in characters],
        training="quando GPU disponibile (Kaggle/Colab/PC Mirko): LoRA per personaggio, validazione coerenza",
        controlnet_ipadapter=dict(
            controlnet=["posa (skeleton)", "depth da Godot/three.js", "lineart da ink outline"],
            ip_adapter=["reference scheda personaggio", "reference plate ambiente"],
            note="pacchetti reference pronti per lane manuali ComfyUI"))

def write_packages(outdir: str, description: str, shots: list, characters: list) -> list:
    os.makedirs(outdir, exist_ok=True); written = []
    for name, data in [("keyshot-package.json", keyshot_package(description, shots)),
                       ("lora-dataset-manifest.json", lora_dataset_manifest(characters))]:
        p = os.path.join(outdir, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        written.append(p)
    return written
