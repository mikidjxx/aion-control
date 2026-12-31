"""Movimento cartonato geometrico e qualità di render del motore 2.5D AION.

Qui il motore "impara" i 12 principi dell'animazione in forma procedurale:
squash & stretch, anticipazione, staging/silhouette, pose chiave, follow-through
e overlapping action, slow-in/slow-out (easing), archi, azione secondaria,
timing, esagerazione, disegno solido (forme geometriche con contorni spessi
coerenti) e appeal. Più il layer qualità: supersampling/antialiasing, cel
shading, ombre morbide, rim light, parallasse atmosferica, palette armoniche,
composizione e codifica curata. Preset: bozza / standard / premium.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

RENDER_QUALITY = {
    # supersample: disegna più grande e ridimensiona (antialiasing vero).
    "bozza": {"supersample": 1.0, "smear": 0.4, "particles": 0.5, "outline": 0.9,
              "crf": 28, "preset": "veryfast", "audio_kbps": 96},
    "standard": {"supersample": 1.5, "smear": 0.75, "particles": 1.0, "outline": 1.0,
                 "crf": 21, "preset": "medium", "audio_kbps": 128},
    "premium": {"supersample": 2.0, "smear": 1.0, "particles": 1.5, "outline": 1.15,
                "crf": 17, "preset": "slow", "audio_kbps": 192},
}

PRINCIPLES = [
    ("squash_stretch", "Deformazione elastica in accelerazione, atterraggio e impatti: "
                       "il volume si conserva, la forma racconta la forza."),
    ("anticipazione", "Prima del turbo/salto il veicolo si comprime e arretra un filo: "
                      "il pubblico capisce cosa sta per succedere."),
    ("staging", "Silhouette leggibili, gerarchia focale: leader più grande e luminoso, "
                "sfondo più morbido e desaturato con la distanza."),
    ("pose_chiave", "Pose chiave chiare: griglia, sorpasso, schivata, fotofinish, podio."),
    ("follow_through", "Code, cravatte, alettoni, bolle e toast inseguono il movimento "
                       "con ritardo elastico (molla smorzata)."),
    ("easing", "Slow-in/slow-out: niente moto lineare, curve ease-out/ease-in-out ovunque."),
    ("archi", "Traiettorie ad arco: salti, schivate e rimbalzi seguono parabole."),
    ("azione_secondaria", "Ruote, sospensioni, scarichi, espressioni e particelle "
                          "rinforzano l'azione principale."),
    ("timing", "Tagli e cambi sul battito, speed ramping nel replay, impact frame al traguardo."),
    ("esagerazione", "Turbo, fiamme, coriandoli e fotofinish spinti oltre il realismo."),
    ("disegno_solido", "Forme geometriche pulite, contorni spessi coerenti, cel shading, "
                       "ombre morbide e rim light: volume senza fotorealismo."),
    ("appeal", "Palette armoniche per tema, composizione a terzi, personaggi riconoscibili "
               "da silhouette e colori a colpo d'occhio."),
]


def quality_preset(name):
    return RENDER_QUALITY.get(str(name or "standard").lower(), RENDER_QUALITY["standard"])


# --- Curve di timing (slow-in / slow-out) ----------------------------------------------------

def ease_out_cubic(k):
    k = min(1.0, max(0.0, k))
    return 1 - (1 - k) ** 3


def ease_in_out(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def ease_out_back(k, overshoot=1.7):
    k = min(1.0, max(0.0, k))
    return 1 + (overshoot + 1) * (k - 1) ** 3 + overshoot * (k - 1) ** 2


def arc_height(k, height):
    """Parabola 0..height..0: archi per salti/schivate/rimbalzi."""
    k = min(1.0, max(0.0, k))
    return height * 4 * k * (1 - k)


# --- Squash & stretch, anticipazione, follow-through -----------------------------------------

def squash_stretch(speed=1.0, turbo=False, anticipation=0.0, impact=0.0):
    """Fattori (sx, sy) a volume quasi costante.

    Accelerazione/turbo: allunga in avanti e schiaccia in verticale.
    Anticipazione (prima del turbo): comprime e si alza. Impatto: schiaccia.
    """
    stretch = 1.0 + 0.055 * min(1.6, max(0.0, speed)) + (0.10 if turbo else 0.0)
    stretch -= 0.13 * min(1.0, anticipation) + 0.16 * min(1.0, impact)
    sy = 1.0 / max(0.72, stretch) ** 0.72
    sy += 0.08 * min(1.0, anticipation) - 0.10 * min(1.0, impact)
    return stretch, sy


def spring_lag(t, freq=5.0, phase=0.0, amp=1.0):
    """Follow-through: oscillazione smorzata che insegue il movimento principale."""
    return amp * math.sin(t * freq + phase) * (0.65 + 0.35 * math.sin(t * freq * 0.37 + phase))


def anticipation_amount(race_x, turbo_at=0.86, window=0.035):
    """1 appena prima del turbo, 0 altrove: la compressione preparatoria."""
    if turbo_at - window <= race_x < turbo_at:
        return ease_in_out((race_x - (turbo_at - window)) / window)
    return 0.0


# --- Smear frames, motion streaks, ruote ------------------------------------------------------

def smear_offsets(speed, intensity=1.0):
    """Scie fantasma dietro al veicolo: più velocità, più smear."""
    n = int(round(min(4, max(0, (speed - 0.55) * 4)) * intensity))
    return [(-(i + 1) * 26 * (0.6 + speed * 0.35), 70 - i * 16) for i in range(n)]


def wheel_blur_arcs(d, x, y, r, angle, speed):
    """A velocità alta i raggi diventano archi sfocati invece di linee nette."""
    if speed < 0.8:
        return False
    for i in range(3):
        a = math.degrees(angle) + i * 120
        d.arc([x - r * 0.52, y - r * 0.52, x + r * 0.52, y + r * 0.52],
              a, a + 55 + speed * 40, fill=(40, 36, 58, 200),
              width=max(2, int(r * 0.20)))
    return True


# --- Qualità immagine: cel shading, rim light, atmosfera, composizione ------------------------

def cel_shade_sprite(sprite, rim=(255, 240, 200)):
    """Cel shading + rim light su uno sprite RGBA: banda d'ombra in basso,
    filo di luce in alto, senza perdere i contorni spessi."""
    if sprite.mode != "RGBA":
        sprite = sprite.convert("RGBA")
    w, h = sprite.size
    shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for i in range(10):  # gradiente d'ombra morbido verso il basso
        y = int(h * (0.55 + i * 0.045))
        d.rectangle([0, y, w, y + h * 0.05], fill=(30, 20, 70, int(7 + i * 6)))
    alpha = sprite.split()[3]
    shade.putalpha(Image.composite(shade.split()[3], Image.new("L", (w, h), 0), alpha))
    out = Image.alpha_composite(sprite, shade)
    # Rim light: maschera spostata in alto, tenuta solo sul bordo superiore.
    shifted = Image.new("L", (w, h), 0)
    shifted.paste(alpha, (0, -max(2, h // 60)))
    rim_mask = Image.composite(Image.new("L", (w, h), 150), Image.new("L", (w, h), 0),
                               shifted)
    rim_mask = Image.composite(Image.new("L", (w, h), 0), rim_mask, alpha)
    rim_img = Image.new("RGBA", (w, h), rim + (0,))
    rim_img.putalpha(rim_mask.filter(ImageFilter.GaussianBlur(1.2)))
    return Image.alpha_composite(out, rim_img)


def atmospheric(img, depth=0.16, tint=(150, 170, 230)):
    """Prospettiva atmosferica: velo di colore che dà profondità agli strati lontani."""
    if depth <= 0:
        return img
    w, h = img.size
    veil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(veil)
    for i in range(24):
        y = int(h * 0.34 * i / 24)
        d.rectangle([0, y, w, y + h * 0.34 / 24 + 1],
                    fill=tint + (int(255 * depth * (1 - i / 24)),))
    return Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB")


def impact_flash(img, amount):
    """Impact frame: lampo bianco breve al traguardo/impatto."""
    if amount <= 0:
        return img
    white = Image.new("RGBA", img.size, (255, 255, 255, int(150 * min(1.0, amount))))
    return Image.alpha_composite(img.convert("RGBA"), white).convert("RGB")


def supersample_frame(frame_fn, width, height, factor):
    """Disegna a risoluzione maggiore e ridimensiona: antialiasing pulito,
    niente jitter da pixel interi (movimento sub-pixel)."""
    if factor <= 1.01:
        return frame_fn(width, height)
    big = frame_fn(int(width * factor) // 2 * 2, int(height * factor) // 2 * 2)
    return big.resize((width, height), Image.LANCZOS)
