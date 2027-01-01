"""Image-first pipeline AION: immagini professionali prima del video.

Lezione Mirko 2027-01-01: le immagini procedurali "fanno schifo" rispetto
a uno storyboard AI 3D. Il motore ora parte da keyframe di qualita' film
(generati da modelli immagine professionali gratuiti o forniti da Mirko),
li valida con un gate qualita', e li anima con nodi GPU gratuiti
(first/last frame) + finishing/montaggio/audio interni.

Servizi gratuiti verificati online 2027-01-01 (dettagli e fonti in
docs/servizi-gratuiti-2027.md). Regole: niente account creati da noi,
niente spese, niente circonvenzione/multi-account, token solo da env/
secret, quota rispettata con pacing e ledger. ZeroGPU: quota CONDIVISA
tra tutti gli Space (~2 min/giorno anonimo IP, ~5 min account free,
reset ~24h dal primo uso): piu' nodi = piu' affidabilita'/funzioni,
non piu' quota. Il vero aumento potenza e': token HF gratuito di Mirko
(5 min) + Kaggle (~30h GPU/settimana, account suo).
"""
from __future__ import annotations

import hashlib
import math
import os
import time
import urllib.parse

# ---------------------------------------------------------- registro nodi
# status: usable-now | automatable | manual | avoid
NODES = {
    # --- immagini professionali gratuite ---
    "hf-flux-schnell": dict(
        kind="image", task="image-gen", status="automatable",
        space="black-forest-labs/FLUX.1-schnell",
        license="Apache-2.0 (FLUX.1 schnell)",
        quota="ZeroGPU condivisa ~2min/giorno anon, ~5min free token; "
              "immagine pochi secondi GPU",
        automation="api-coda Gradio /infer, pacing+ledger",
        note="ufficiale BFL; veloce 4 step, ottimo per keyframe/sheet"),
    "hf-zimage-turbo": dict(
        kind="image", task="image-gen", status="automatable",
        space="Tongyi-MAI/Z-Image-Turbo",
        license="Apache-2.0", quota="ZeroGPU condivisa, ~12s/immagine",
        automation="api-coda Gradio /generate",
        note="6B, 8 step, qualita' alta; endpoint verificato in doc"),
    "hf-qwen-image": dict(
        kind="image", task="image-gen", status="automatable",
        space="Qwen/Qwen-Image",
        license="Apache-2.0 (linea pre-2026; 2.1 research: EVITARE)",
        quota="ZeroGPU condivisa, piu' lento (20B)",
        automation="api-coda Gradio",
        note="scene complesse/testo leggibile; usare solo versioni Apache"),
    "hf-flux2-klein-4b": dict(
        kind="image", task="image-edit", status="automatable",
        space="black-forest-labs/FLUX.2-klein-4B",
        license="Apache-2.0 (solo 4B; 9B/dev non commerciali: EVITARE)",
        quota="ZeroGPU condivisa",
        automation="api-coda Gradio",
        note="edit da reference: coerenza personaggio tra keyframe"),
    "pollinations-classic": dict(
        kind="image", task="image-gen", status="usable-now",
        space=None, license="modello Sana; termini Pollinations",
        quota="no signup, 1 immagine/45s per IP, max ~768px area, "
              "logo piccolo in angolo, 402 oltre limite",
        automation="HTTP GET image.pollinations.ai/prompt/... pacing 45s",
        note="bozze rapide; logo+size = non per keyframe finali"),
    # --- video GPU gratuiti ---
    "hf-wan-aoti": dict(
        kind="video", task="keyshot-i2v", status="automatable",
        space="zerogpu-aoti/wan2-2-fp8da-aoti-faster",
        license="Apache-2.0 (Wan2.2)",
        quota="ZeroGPU condivisa; clip 480x832 16fps ~3-5s muta",
        automation="api-coda /generate_video (9 input)",
        note="verificato dal vivo Ep.12; quota anon esaurita 2027-01-01"),
    "hf-wan-r3gm": dict(
        kind="video", task="keyshot-i2v", status="automatable",
        space="r3gm/wan2-2-fp8da-aoti-preview",
        license="Apache-2.0 (Wan2.2)",
        quota="ZeroGPU condivisa (stessa quota, non aggiuntiva)",
        automation="api-coda /generate_video (17 input, FIRST+LAST frame)",
        note="first/last frame: collega due pannelli storyboard"),
    "hf-wan-saravutw": dict(
        kind="video", task="keyshot-i2v", status="automatable",
        space="Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom",
        license="Apache-2.0 (Wan2.2)",
        quota="ZeroGPU condivisa (stessa quota)",
        automation="api-coda /generate_video (16 input, FIRST+LAST frame)",
        note="backup con first/last frame e controlli extra"),
    "hf-ltx": dict(
        kind="video", task="keyshot-i2v", status="manual",
        space=None, license="LTX Community (<10M$ ricavo)",
        quota="ZeroGPU condivisa, clip brevi",
        automation="pacchetto+manuale finche' endpoint non verificato",
        note="audio-video congiunto; tecnologie gia' internalizzate CPU"),
    "kaggle": dict(
        kind="gpu", task="render", status="manual",
        space=None, license="modelli Apache/MIT scelti da noi",
        quota="T4x2 ~30h GPU/settimana, sessioni max 12h",
        automation="API kernel ufficiale con token di Mirko in secret",
        note="il vero salto potenza: Wan/LTX/RIFE/upscale pianificabili"),
    # --- audio gratuito ---
    "ace-step": dict(
        kind="audio", task="music", status="automatable",
        space="ACE-Step/ACE-Step",
        license="Apache-2.0 (v1) / MIT (1.5)",
        quota="ZeroGPU condivisa o Kaggle/locale GPU",
        automation="api-coda Space o kernel Kaggle",
        note="musica completa anche vocale, commerciale pulito"),
    "stable-audio-open": dict(
        kind="audio", task="sfx", status="manual",
        space=None, license="Stability Community (<1M$ ricavo, gated)",
        quota="ZeroGPU/Kaggle; max 47s stereo",
        automation="pacchetto; download pesi gated con account",
        note="SFX/foley/loops; accettare licenza prima dell'uso"),
    "kokoro-tts": dict(
        kind="audio", task="tts", status="usable-now",
        space="hexgrad/Kokoro-TTS", license="Apache-2.0 code+pesi",
        quota="CPU locale 82M, nessuna quota; 54 voci 8 lingue",
        automation="locale pip/ONNX o Space",
        note="TTS professionale CPU: sostituisce flite, affianca Piper IT"),
    "qwen3-tts": dict(
        kind="audio", task="tts", status="automatable",
        space=None, license="Apache-2.0",
        quota="GPU/Kaggle o GGUF CPU; cloning 3s, 10 lingue",
        automation="kernel Kaggle/Space",
        note="voci personaggio con cloning legale (voci nostre)"),
    "chatterbox": dict(
        kind="audio", task="tts", status="manual",
        space=None, license="MIT (ritirato 2026, watermark PerTh)",
        quota="GPU/CPU locale",
        automation="locale; non mantenuto",
        note="solo se serve cloning espressivo; preferire Qwen3-TTS"),
    "musicgen": dict(
        kind="audio", task="music", status="avoid",
        space=None, license="CC-BY-NC 4.0 pesi",
        quota="-", automation="-",
        note="EVITARE per pubblicazione commerciale"),
    "mmaudio": dict(
        kind="audio", task="foley", status="avoid",
        space=None, license="CC-BY-NC-4.0",
        quota="-", automation="-",
        note="EVITARE commerciale; foley interno/Kaggle ACE"),
    # --- montaggio ---
    "internal-edit": dict(
        kind="edit", task="montage", status="usable-now",
        space=None, license="originale AION (ffmpeg LGPL/GPL build)",
        quota="CPU VM illimitata",
        automation="piena: timeline beat, tagli, xfade, color, caption, "
                   "loudnorm, contact sheet QA",
        note="CapCut/Clipchamp online: nessuna API ufficiale, termini "
             "vietano automazione script: NON automatizzare; export "
             "draft manuale opzionale per Mirko"),
}

PREFERENCE = {
    "image-gen": ["hf-zimage-turbo", "hf-flux-schnell", "hf-qwen-image",
                  "pollinations-classic"],
    "image-edit": ["hf-flux2-klein-4b"],
    "keyshot-i2v": ["hf-wan-r3gm", "hf-wan-saravutw", "hf-wan-aoti",
                    "kaggle"],
    "music": ["ace-step"],
    "sfx": ["stable-audio-open"],
    "tts": ["kokoro-tts", "qwen3-tts"],
    "montage": ["internal-edit"],
}


def route(task, quota_exhausted=False):
    """Nodo preferito per task; se ZeroGPU esaurita -> fallback onesto."""
    prefs = PREFERENCE.get(task, [])
    if quota_exhausted:
        prefs = [p for p in prefs if not p.startswith("hf-")] or \
            ["internal-edit" if task == "montage" else "kaggle"]
    return prefs[0] if prefs else None


# ------------------------------------------------------- gate qualita' img
def image_quality(path):
    """Metriche dettaglio/colore: boccia keyframe piatti/procedurali.

    Ritorna score 0-100 da: dettaglio (varianza laplaciano approx via
    differenze), ricchezza colore, contrasto. Soglia film >= 55.
    """
    from PIL import Image
    import numpy as np
    im = Image.open(path).convert("RGB")
    a = np.asarray(im.resize((256, 256))).astype(float)
    gray = a.mean(axis=2)
    detail = float(np.abs(np.diff(gray, axis=0)).mean() +
                   np.abs(np.diff(gray, axis=1)).mean())
    color = float(a.reshape(-1, 3).std(axis=0).mean())
    contrast = float(gray.std())
    score = min(100.0, detail * 6.0 + color * 0.55 + contrast * 0.35)
    return dict(score=round(score, 1), detail=round(detail, 2),
                color=round(color, 1), contrast=round(contrast, 1),
                film_grade=score >= 55,
                size=list(Image.open(path).size))


def crop_storyboard_panels(path, out_dir, names=None):
    """Ritaglia griglia 3x3 storyboard rimuovendo titolo/badge/caption.

    Rileva separatori bianchi; taglia pill caption in basso e patcha il
    badge numero in alto a sinistra. Nessun testo nei keyframe finali.
    """
    from PIL import Image, ImageFilter
    import numpy as np
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(int)
    white = a.sum(axis=2) > 720

    def ranges(mask, thresh=0.5):
        out, inr, s = [], False, 0
        for i, v in enumerate(mask):
            if v > thresh and not inr:
                s, inr = i, True
            if v <= thresh and inr:
                out.append((s, i - 1)); inr = False
        return out

    cols = ranges(white.mean(axis=0))
    rows = ranges(white.mean(axis=1))
    xs = [(cols[i][1] + 1, cols[i + 1][0] - 1) for i in range(len(cols) - 1)]
    ys = [(rows[i][1] + 1, rows[i + 1][0] - 1) for i in range(len(rows) - 1)]
    xs = [x for x in xs if x[1] - x[0] > 100]
    ys = [y for y in ys if y[1] - y[0] > 100]
    os.makedirs(out_dir, exist_ok=True)
    names = names or [f"panel-{i+1}" for i in range(len(xs) * len(ys))]
    files, n = [], 0
    for (y0, y1) in ys:
        for (x0, x1) in xs:
            p = im.crop((x0 + 4, y0 + 4, x1 - 4, y1 - 4))
            w, h = p.size
            p = p.crop((0, 0, w, h - 100))  # via caption pill
            badge = p.crop((70, 0, 150, 80)).transpose(
                Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(3))
            p.paste(badge, (0, 0))  # via badge numero
            fn = os.path.join(out_dir, f"{n+1:02d}-{names[n]}.png")
            p.save(fn); files.append(fn); n += 1
    return files


# ------------------------------------------------- client Pollinations
class PollinationsClient:
    """Classic API gratuita: 1 img/45s per IP, logo, max ~768px area."""

    def __init__(self, min_interval=46.0, state_path=None):
        self.min_interval = min_interval
        self.state_path = state_path or os.path.expanduser(
            "~/workspace/aion-pollinations-state.json")

    def wait_seconds(self):
        import json
        try:
            last = json.load(open(self.state_path)).get("last", 0)
        except Exception:
            last = 0
        return max(0.0, self.min_interval - (time.time() - last))

    def url(self, prompt, width=576, height=1024, seed=42):
        q = urllib.parse.quote(prompt)
        return (f"https://image.pollinations.ai/prompt/{q}"
                f"?width={width}&height={height}&seed={seed}&safe=true")

    def fetch(self, prompt, dst, width=576, height=1024, seed=42):
        import json
        import requests
        wait = self.wait_seconds()
        if wait > 0:
            raise RuntimeError(f"pacing Pollinations: aspetta {wait:.0f}s")
        r = requests.get(self.url(prompt, width, height, seed), timeout=180)
        if r.status_code in (402, 429):
            raise RuntimeError(f"Pollinations limite {r.status_code} "
                               f"Retry-After={r.headers.get('Retry-After')}")
        r.raise_for_status()
        with open(dst, "wb") as f:
            f.write(r.content)
        with open(self.state_path, "w") as f:
            json.dump({"last": time.time()}, f)
        return dst


def reference_pack(cast, environment, keyframes, style):
    """Reference pack stile Seedance: ancore identita'/ambiente/keyframe."""
    return dict(
        style=style,
        refs=[dict(tag=f"@cast{i+1}", role="identity", file=c)
              for i, c in enumerate(cast)] +
             [dict(tag="@env", role="environment", file=environment)] +
             [dict(tag=f"@kf{i+1}", role="keyframe", file=k)
              for i, k in enumerate(keyframes)],
        constraints=["stable identity/anatomy", "no extra characters",
                     "no text/signs/numbers in scene",
                     "one readable action per beat",
                     "one camera move per beat"])


def qa():
    return dict(ok=True, nodes=len(NODES),
                usable=[k for k, v in NODES.items()
                        if v["status"] == "usable-now"],
                automatable=[k for k, v in NODES.items()
                             if v["status"] == "automatable"],
                manual=[k for k, v in NODES.items()
                        if v["status"] == "manual"],
                avoid=[k for k, v in NODES.items()
                       if v["status"] == "avoid"],
                zerogpu_shared_quota=True)
