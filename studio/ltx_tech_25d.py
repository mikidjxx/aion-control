"""Tecnologie LTX/HF-Spaces internalizzate nel motore AION (CPU, originali).

Correzione Mirko: non un catalogo manuale inutile — le *tecnologie* degli
Space gratuiti (LTX-2.5 audio-video congiunto, image+audio-to-video,
IC-LoRA di finishing, alpha matte, upscaler, SDR-HDR, foley, storyboard,
character replacement) vengono ricostruite come componenti originali
eseguibili sulla VM senza GPU e collegate al percorso di render Ep.12.

Onesta': il modello LTX-2.5 completo (22B, pesi decine di GB, GPU) NON gira
in questa VM (8GB RAM, niente GPU) e la sua licenza community ha un tetto
di ricavo; non lo scarichiamo e non fingiamo di eseguirlo. Qui girano gli
equivalenti funzionali piccoli: timing audio-video congiunto, conditioning
immagine+audio (beat/onset), finishing deblur/decompressione/alpha-matte/
upscale/SDR-HDR, foley sincronizzato, QA storyboard/ultimo-frame,
character replacement a rig/pattern, latente di layout PCA su CPU.
Gli Space esterni restano solo un extra manuale opzionale (in fondo).
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ------------------------------------------------- timing audio-video joint
def beat_grid(bpm, duration, offset=0.0):
    step = 60.0 / bpm
    return [offset + i * step for i in range(int(duration / step) + 1)]


def beat_phase(t, bpm=152):
    """Fase del beat 0..1: il movimento respira sul tempo musicale."""
    return (t * bpm / 60.0) % 1.0


def beat_accent(t, bpm=152, sharpness=6.0):
    """Accento visivo sincronizzato: 1 sul beat, decade dopo (joint AV)."""
    return math.exp(-beat_phase(t, bpm) * sharpness)


def av_sync_map(timeline, audio_plan, event_times):
    """Mappa eventi visivi -> cue foley piu' vicino: offset misurato."""
    rows = []
    cues = sorted(c.t for c in audio_plan.cues if c.track == "sfx")
    for ev in event_times:
        nearest = min(cues, key=lambda c: abs(c - ev)) if cues else None
        rows.append(dict(event=ev, cue=nearest,
                         offset_ms=(None if nearest is None else
                                    round(abs(nearest - ev) * 1000, 1))))
    offsets = [r["offset_ms"] for r in rows if r["offset_ms"] is not None]
    return dict(rows=rows, max_offset_ms=max(offsets) if offsets else None,
                mean_offset_ms=(round(float(np.mean(offsets)), 1)
                                if offsets else None))


def detect_onsets(wav_path, hop_ms=12, threshold=2.6):
    """Onset dall'audio (conditioning image+audio): energia per hop."""
    import wave
    with wave.open(wav_path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16)
    sig = raw.reshape(-1, ch).mean(axis=1).astype(np.float32) / 32768
    hop = max(64, int(sr * hop_ms / 1000))
    frames = len(sig) // hop
    energy = np.sqrt((sig[:frames * hop].reshape(frames, hop) ** 2)
                     .mean(axis=1) + 1e-9)
    flux = np.maximum(0, np.diff(np.log(energy + 1e-4)))
    med = np.median(flux) + 1e-6
    onsets, last = [], -1.0
    for i, f in enumerate(flux):
        t = (i + 1) * hop / sr
        if f > threshold * med and t - last > 0.18:
            onsets.append(round(float(t), 3))
            last = t
    return onsets


def conditioning_sheet(first_frame, wav_path, beats, w=720):
    """Sheet di conditioning image+audio: primo frame + onda + beat."""
    img = first_frame.convert("RGB").resize((w, int(w * 16 / 9)))
    strip_h = 150
    sheet = Image.new("RGB", (w, img.size[1] + strip_h), (18, 20, 34))
    sheet.paste(img, (0, 0))
    d = ImageDraw.Draw(sheet)
    import wave
    with wave.open(wav_path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16)
    sig = raw.reshape(-1, ch).mean(axis=1).astype(np.float32) / 32768
    dur = len(sig) / sr
    cols = w // 3
    peaks = np.abs(sig[:cols * (len(sig) // cols)]
                   .reshape(cols, -1)).max(axis=1)
    y0 = img.size[1] + strip_h // 2
    for i, p in enumerate(peaks):
        x = i * 3
        d.line([x, y0 - p * 62, x, y0 + p * 62], fill=(110, 220, 255))
    for b in beats:
        x = int(b / dur * w)
        d.line([x, img.size[1] + 8, x, img.size[1] + strip_h - 8],
               fill=(255, 205, 80), width=2)
    return sheet


# ------------------------------------------- finishing IC-LoRA-like (CPU)
def sharpness(img):
    g = np.asarray(img.convert("L").resize((360, 640)), dtype=np.float32)
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1]
           + g[1:-1, :-2] + g[1:-1, 2:])
    return float(lap.var())


def deblur(img, radius=2.2, amount=0.85):
    """Unsharp mask: equivalente leggero del deblur IC-LoRA."""
    blur = img.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    b = np.asarray(blur.convert("RGB"), dtype=np.float32)
    out = np.clip(a + (a - b) * amount, 0, 255).astype(np.uint8)
    return Image.fromarray(out).convert(img.mode)


def decompress(img, strength=0.35):
    """Decompressione/deblock: denoise edge-preserving approssimato."""
    smooth = img.filter(ImageFilter.GaussianBlur(1.3))  # veloce su CPU
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    b = np.asarray(smooth.convert("RGB"), dtype=np.float32)
    edge = np.abs(a - b).mean(axis=2, keepdims=True)
    keep = np.clip(edge / 42.0, 0, 1)          # bordi veri: tieni originale
    out = a * (keep + (1 - keep) * (1 - strength)) \
        + b * ((1 - keep) * strength)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)) \
        .convert(img.mode)


def sdr_to_hdr(img, exposure=1.12, saturation=1.08):
    """SDR->HDR display-referred: curva ACES approssimata + rolloff luci."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    x = a * exposure
    aces = np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14),
                   0, 1)
    # rimappa verso l'originale per non stravolgere lo stile Livello 2
    out = a * 0.45 + aces * 0.55
    gray = out.mean(axis=2, keepdims=True)
    out = np.clip(gray + (out - gray) * saturation, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8)).convert(img.mode)


def upscale2x(img):
    """Upscale 2x Lanczos + dettaglio: dichiarato upscale, mai nativo."""
    big = img.resize((img.size[0] * 2, img.size[1] * 2), Image.LANCZOS)
    return deblur(big, radius=1.6, amount=0.5)


def finishing_chain(img, measure=False):
    """Catena finishing Ep.12: decompress -> HDR -> deblur leggero."""
    before = sharpness(img) if measure else None
    out = decompress(img, 0.3)
    out = sdr_to_hdr(out)
    out = deblur(out, radius=1.8, amount=0.55)
    if measure:
        return out, dict(sharpness_before=round(before, 1),
                         sharpness_after=round(sharpness(out), 1))
    return out


# ------------------------------------------------------------ alpha matte
def alpha_matte(sprite_rgba, feather=3, despill=True):
    """Matte da cutout: alpha + feather + despill bordi (Alpha-Gen-like)."""
    alpha = sprite_rgba.split()[3]
    soft = alpha.filter(ImageFilter.GaussianBlur(feather))
    # mantieni il nucleo solido, ammorbidisci solo il bordo
    a = np.asarray(alpha, dtype=np.float32)
    s = np.asarray(soft, dtype=np.float32)
    m = np.where(a > 235, 255, s).astype(np.uint8)
    out = sprite_rgba.copy()
    if despill:
        arr = np.asarray(out.convert("RGB"), dtype=np.float32)
        edge = (m > 8) & (m < 248)
        gray = arr.mean(axis=2, keepdims=True)
        arr[edge] = arr[edge] * 0.55 + gray[edge] * 0.45
        out = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    out.putalpha(Image.fromarray(m))
    return out, dict(coverage=round(float((m > 128).mean()), 4),
                     edge_px=int(((m > 8) & (m < 248)).sum()))


def matte_glow(img, sprite_rgba, cx, ground_y, color=(255, 220, 150),
               width=14, alpha=120):
    """Alone luminoso dal matte del personaggio: separa dal fondo."""
    matte, _ = alpha_matte(sprite_rgba)
    glow = Image.new("RGBA", matte.size, color + (0,))
    glow.putalpha(matte.split()[3].point(lambda a: int(a * alpha / 255)))
    glow = glow.filter(ImageFilter.GaussianBlur(width))
    img.alpha_composite(glow, (int(cx - glow.size[0] / 2),
                               int(ground_y - glow.size[1])))
    return img


def character_replacement(background, sprite_rgba, cx, ground_y,
                          scale=1.0):
    """Character replacement a rig/pattern: stesso layout, cast scambiato
    con matte feather/despill — la posa/posizione resta quella di regia."""
    spr = sprite_rgba
    if scale != 1.0:
        spr = spr.resize((int(spr.size[0] * scale),
                          int(spr.size[1] * scale)), Image.LANCZOS)
    spr, info = alpha_matte(spr)
    out = background.copy()
    out.alpha_composite(spr, (int(cx - spr.size[0] / 2),
                              int(ground_y - spr.size[1])))
    return out, info


# ------------------------------------------- storyboard / ultimo-frame QA
def storyboard_sheet(frames, labels=None, cols=4, thumb=(270, 480)):
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (cols * thumb[0], rows * thumb[1]), (20, 22, 40))
    for i, f in enumerate(frames):
        sheet.paste(f.convert("RGB").resize(thumb),
                    ((i % cols) * thumb[0], (i // cols) * thumb[1]))
    return sheet


def last_frame_compare(frame_a, frame_b):
    """Confronto ultimo-frame/primo-frame: continuita' tra shot misurata."""
    a = np.asarray(frame_a.convert("RGB").resize((90, 160)),
                   dtype=np.float32)
    b = np.asarray(frame_b.convert("RGB").resize((90, 160)),
                   dtype=np.float32)
    diff = float(np.abs(a - b).mean())
    ha = np.histogram(a, bins=16, range=(0, 255))[0].astype(float)
    hb = np.histogram(b, bins=16, range=(0, 255))[0].astype(float)
    hist = float(np.abs(ha / ha.sum() - hb / hb.sum()).sum() / 2)
    return dict(mean_abs_diff=round(diff, 2), hist_distance=round(hist, 3),
                continuity=("alta" if diff < 18 else
                            "media" if diff < 42 else "cut netto"))


# ------------------------------------------------- latente layout CPU (PCA)
class LayoutLatent:
    """Latente di scena piccolo su CPU: PCA dei layout-thumb (SVD numpy).

    Equivalente onesto e minuscolo del 'scene latent': comprime i layout
    degli shot, li interpola per le transizioni e misura l'errore di
    ricostruzione. Non e' un modello generativo e non lo fingiamo.
    """

    def __init__(self, size=(36, 64), components=10):
        self.size = size
        self.components = components
        self.mean = None
        self.basis = None

    def _vec(self, frame):
        return np.asarray(frame.convert("RGB").resize(self.size),
                          dtype=np.float32).ravel() / 255.0

    def fit(self, frames):
        x = np.stack([self._vec(f) for f in frames])
        self.mean = x.mean(axis=0)
        _, _, vt = np.linalg.svd(x - self.mean, full_matrices=False)
        self.basis = vt[:self.components]
        return self

    def encode(self, frame):
        return (self._vec(frame) - self.mean) @ self.basis.T

    def decode(self, z):
        v = self.mean + z @ self.basis
        img = (np.clip(v, 0, 1) * 255).astype(np.uint8)
        return Image.fromarray(img.reshape(self.size[1], self.size[0], 3))

    def interpolate(self, frame_a, frame_b, u):
        z = self.encode(frame_a) * (1 - u) + self.encode(frame_b) * u
        return self.decode(z)

    def reconstruction_error(self, frame):
        rec = self.decode(self.encode(frame))
        a = np.asarray(frame.convert("RGB").resize(self.size),
                       dtype=np.float32)
        b = np.asarray(rec, dtype=np.float32)
        return round(float(np.abs(a - b).mean()), 2)


# --------------------------------- extra manuale opzionale (NON headline)
# Catalogo deduplicato per categoria degli Space gratuiti: solo extra
# manuale se Mirko vuole, nessuna automazione/quota sprecona/account.
SPACE_CATEGORIES = {
    "ltx25-video-audio": dict(
        representative="Lightricks/LTX-2.5 (ufficiale)",
        status="extra-manuale", license="LTX-2.x Community (<10M$ ricavo)",
        inputs=["primo frame", "prompt con audio descritto"],
        note="clip brevi, quota ZeroGPU giornaliera limitata"),
    "image-audio-to-video": dict(
        representative="Simzy/ltx25-a2v-free (community, verificare)",
        status="extra-manuale-verifica", license="pesi LTX community",
        inputs=["immagine", "audio 1-15s", "prompt"],
        note="audio detta la durata, restituisce ultimo frame"),
    "alpha-matte": dict(
        representative="LTX Alpha Gen / VideoMaMa++ / MatAnyone2",
        status="extra-manuale-verifica", license="LTX community / ricerca",
        inputs=["clip breve"], note="matte senza green screen"),
    "upscaler-restoration": dict(
        representative="ByteDance-Seed/SeedVR2-3B (ufficiale)",
        status="extra-manuale", license="Apache-2.0",
        inputs=["clip breve"], note="deblur/decompressione/upscale"),
    "foley": dict(
        representative="MMAudio (pesi CC-BY-NC: solo temp track)",
        status="evitare-per-finali-monetizzati", license="CC-BY-NC 4.0",
        inputs=["clip", "prompt suono"], note="Hunyuan-Foley: licenza UE no"),
    "storyboard": dict(representative="da lista Mirko, nome da confermare",
                       status="extra-manuale-verifica", license="da verificare",
                       inputs=["beat", "schede"], note="deduplica i cloni"),
    "character-replacement": dict(
        representative="da lista Mirko, nome da confermare",
        status="extra-manuale-verifica", license="da verificare",
        inputs=["clip", "scheda personaggio"], note="solo cast AION proprio"),
    "sdr-hdr-deblur": dict(
        representative="categorie IC-LoRA LTX (da confermare)",
        status="extra-manuale-verifica", license="LTX community",
        inputs=["clip breve"], note="finishing, non rigenerazione"),
    "world-model-duplicati": dict(
        representative="cloni/demo senza readme o con token richiesto",
        status="evitare", license="sconosciuta",
        inputs=[], note="mai dati privati, mai automazione, mai spese"),
}
ZEROGPU = dict(anonymous_min_day=2, free_account_min_day=5,
               note="quota giornaliera ZeroGPU; pochi clip brevi al giorno, "
                    "reset 24h dal primo uso (docs HF, verificare)")


def manual_space_package(category, pack, timeline):
    """Pacchetto per l'extra manuale: input pronti + QA reimport."""
    if category not in SPACE_CATEGORIES:
        raise ValueError(f"categoria sconosciuta: {category}")
    info = SPACE_CATEGORIES[category]
    return dict(category=category, **info, zerogpu=ZEROGPU,
                segments=[dict(t0=s.t0, t1=min(s.t1, s.t0 + 5.0),
                               action=s.action, camera=s.camera,
                               first_frame=s.first_frame,
                               last_frame=s.last_frame, refs=list(s.refs))
                          for s in timeline.shots],
                rules=["manuale soltanto, zero automazione/spese/token",
                       "solo asset AION propri, niente dati privati",
                       "reimport: contact sheet 2s, identita', dinamismo, "
                       "rigenera solo segmento difettoso"])


def qa():
    img = Image.new("RGB", (360, 640), (120, 170, 230))
    out, m = finishing_chain(img, measure=True)
    return dict(ok=True, finishing=m, categories=sorted(SPACE_CATEGORIES),
                zerogpu=ZEROGPU,
                internal=["joint-av-timing", "image-audio-conditioning",
                          "deblur", "decompression", "alpha-matte",
                          "upscale2x", "sdr-hdr", "foley-sync",
                          "storyboard-lastframe-qa",
                          "character-replacement", "layout-latent-pca"],
                full_ltx_internal=False,
                why_not="LTX-2.5 22B richiede GPU e decine di GB: VM "
                        "8GB RAM senza GPU, non eseguibile ne' scaricato")
