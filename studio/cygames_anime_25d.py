"""Cygames anime-game lessons, rebuilt originally for AION.

Lessons (traits only, no copied assets/IP):
1. Concept-art lighting director: light is designed from the concept painting
   (key direction, colour script, rim, bounce) before any render.
2. Shadow mask painter per shot: shadows are painted shapes per camera shot,
   not only physically computed - readable silhouettes on faces/clothes.
3. Camera-dependent perspective cheat: proportions/props bend per camera
   (heroic low angle, compressed tele, wide distortion) while identity holds.
4. Manual sky/material composition editor: sky gradient, cloud shapes and
   material zones are composed by hand per shot, not left to defaults.
5. 2D->3D adaptation review: score a 2D design for 3D survival (silhouette,
   turnarounds, detail density, colour separation) before modelling.
6. Mocap anime cleanup: smooth mocap, hold key poses, snap to twos/threes,
   exaggerate arcs - anime timing over raw capture.
7. Optional photogrammetry restyle: scan/photo -> stylize (posterize, palette
   lock, outline) as background base; optional, licence-checked inputs only.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
except Exception:  # pragma: no cover
    Image = None


@dataclass
class LightingPlan:
    key_angle_deg: float = 35.0
    key_color: tuple = (255, 214, 160)
    fill_color: tuple = (120, 160, 255)
    rim_color: tuple = (160, 230, 255)
    shadow_color: tuple = (70, 60, 120)
    exposure: float = 1.05
    mood: str = "heroic-dawn"

    def describe_it(self):
        return (f"Luce concept-art '{self.mood}': chiave calda {self.key_angle_deg:.0f}°, "
                f"fill freddo, rim ciano, ombre viola dipinte, esposizione {self.exposure}")


def lighting_director(mood="heroic-dawn", time_of_day="dawn"):
    presets = {
        "heroic-dawn": LightingPlan(35, (255, 214, 160), (120, 160, 255), (160, 230, 255), (70, 60, 120), 1.06, mood),
        "noon-adventure": LightingPlan(65, (255, 244, 214), (150, 200, 255), (255, 255, 255), (80, 90, 140), 1.0, mood),
        "dusk-drama": LightingPlan(20, (255, 150, 110), (90, 80, 160), (255, 190, 140), (50, 40, 90), 1.02, mood),
        "night-neon": LightingPlan(45, (140, 220, 255), (255, 120, 200), (120, 255, 220), (30, 30, 70), 1.08, mood),
    }
    return presets.get(mood, presets["heroic-dawn"])


def shadow_mask_painter(img, plan: LightingPlan, strength=0.45):
    """Paint readable shadow shapes: diagonal key-side falloff + ground band.
    Returns (image, mask) where mask shows the painted shadow shapes."""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    # diagonal shadow wedge from key-opposite side (painted, per shot)
    d.polygon([(0, h), (0, int(h * 0.45)), (int(w * 0.55), h)], fill=int(160 * strength + 60))
    d.rectangle([0, int(h * 0.82), w, h], fill=int(120 * strength + 40))  # ground contact band
    d.ellipse([int(w * 0.18), int(h * 0.72), int(w * 0.82), int(h * 0.92)], fill=int(140 * strength + 40))
    mask = mask.filter(ImageFilter.GaussianBlur(w // 60 + 2))
    shadow = Image.new("RGB", (w, h), plan.shadow_color)
    out = Image.composite(shadow, img, mask.point(lambda v: int(v * strength)))
    return out, mask


def perspective_cheat(img, camera="heroic-low", amount=0.08):
    """Camera-dependent cheat: stretch/compress verticals per shot type."""
    w, h = img.size
    factors = {"heroic-low": 1 + amount, "tele-compress": 1 - amount * 0.6,
               "wide-dynamic": 1 + amount * 0.5, "neutral": 1.0}
    f = factors.get(camera, 1.0)
    stretched = img.resize((w, int(h * f)), Image.LANCZOS)
    if f >= 1:
        top = stretched.height - h
        return stretched.crop((0, top, w, top + h))
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(stretched, (0, h - stretched.height))
    return canvas


def sky_material_editor(img, plan: LightingPlan, sky_top=(70, 110, 200), sky_bottom=(255, 190, 140)):
    """Manual sky gradient + warm material grade composed per shot."""
    w, h = img.size
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        grad.putpixel((0, y), tuple(int(sky_top[i] + (sky_bottom[i] - sky_top[i]) * t) for i in range(3)))
    grad = grad.resize((w, h))
    # sky lives in upper third, fading out (hand-composed, not a filter wash)
    alpha = Image.new("L", (w, h), 0)
    ad = ImageDraw.Draw(alpha)
    for y in range(int(h * 0.42)):
        ad.line([(0, y), (w, y)], fill=int(90 * (1 - y / (h * 0.42))))
    out = Image.composite(grad, img, alpha)
    out = ImageEnhance.Color(out).enhance(1.18)
    out = ImageEnhance.Contrast(out).enhance(1.08)
    out = ImageEnhance.Brightness(out).enhance(plan.exposure)
    return out


def rim_light(img, plan: LightingPlan, strength=0.35):
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2))
    rim = Image.new("RGB", img.size, plan.rim_color)
    return Image.composite(rim, img, edges.point(lambda v: int(min(v, 255) * strength)))


def adaptation_review(design: dict) -> dict:
    """2D->3D adaptation review: score design survival in 3D (0-100)."""
    checks = {
        "silhouette": design.get("silhouette", 0),
        "turnaround_views": min(design.get("views", 0) / 3, 1) * 100,
        "detail_density_ok": 100 if 0.2 <= design.get("detail_density", 0.5) <= 0.8 else 45,
        "colour_separation": design.get("colour_separation", 0),
        "hands_face_readable": design.get("hands_face", 0),
    }
    score = round(sum(checks.values()) / len(checks), 1)
    verdict = "PROMOSSO 3D" if score >= 65 else "RIDISEGNARE prima del 3D"
    return {"score": score, "checks": checks, "verdict_it": verdict}


def mocap_anime_cleanup(frames, hold_every=2, exaggerate=1.15):
    """Anime cleanup: hold key poses (on twos), exaggerate arcs from mean."""
    if not frames:
        return []
    mean = [sum(f[i] for f in frames) / len(frames) for i in range(len(frames[0]))]
    out = []
    for i, f in enumerate(frames):
        src = frames[i - (i % hold_every)] if hold_every > 1 else f
        out.append(tuple(mean[j] + (src[j] - mean[j]) * exaggerate for j in range(len(f))))
    return out


def photogrammetry_restyle(img, palette_levels=6):
    """Optional: photo/scan base -> anime restyle (posterize + outline)."""
    small = img.convert("RGB").quantize(colors=palette_levels * 8).convert("RGB")
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    ink = Image.new("RGB", img.size, (35, 30, 50))
    return Image.composite(ink, small, edges.point(lambda v: int(v * 0.55)))


def flatten_before(img):
    """The 'before': flat neutral lighting, no director (for honest proof)."""
    out = ImageEnhance.Color(img.convert("RGB")).enhance(0.55)
    out = ImageEnhance.Contrast(out).enhance(0.82)
    out = ImageEnhance.Brightness(out).enhance(0.94)
    return out


def direct_shot(img, mood="heroic-dawn", camera="heroic-low"):
    """Full Cygames-lesson pass on one shot. Returns (after, mask, plan)."""
    plan = lighting_director(mood)
    out = sky_material_editor(img.convert("RGB"), plan)
    out, mask = shadow_mask_painter(out, plan)
    out = rim_light(out, plan)
    out = perspective_cheat(out, camera)
    return out, mask, plan
