"""AION SSR - Screen Space Reflection originale (CPU, numpy/Pillow).

Meccanismo generico ricostruito originalmente, nessun codice copiato:
- depth proxy dalla plate (piano suolo + sagome in primo piano)
- normali da gradiente depth + perturbazione ondosa sull'acqua
- ray marching in screen space contro la depth: il raggio riflesso
  sale sullo schermo finche' la sua profondita' incrocia la scena
- Fresnel (Schlick) per intensita' a incidenza radente
- roughness: miscela tra riflessione nitida e mip sfocata
- fade ai bordi schermo e fallback ambiente sui miss (limite SSR vero:
  cio' che e' fuori schermo non puo' riflettersi)
Pronto da portare in GLSL/WGSL per Godot/WebGPU: stessa matematica.
"""
import numpy as np
from PIL import Image, ImageFilter


def depth_proxy(rgb):
    """Profondita' proxy 0..1 (0 vicino, 1 lontano) da una plate 2.5D."""
    h, w, _ = rgb.shape
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    lum = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    # cielo lontano in alto, suolo che si avvicina verso il basso
    depth = np.clip(1.15 - yy * 1.25, 0.05, 1.0)
    # sagome sature/scure nella meta' bassa = personaggi vicini
    fg = ((sat > 0.18) | (lum < 0.22)) & (yy > 0.28)
    depth = np.where(fg, np.minimum(depth, 0.32), depth)
    return depth.astype(np.float32), yy.astype(np.float32)


def reflective_mask(rgb, yy):
    """Acqua turchese del fossato + basalto lucido del suolo."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    acqua = (g > r + 0.04) & (b > r + 0.02) & (yy > 0.45)
    suolo = (yy > 0.72) & (rgb.mean(axis=2) < 0.45)
    mask = acqua | suolo
    rough = np.where(acqua, 0.25, 0.7).astype(np.float32)  # acqua liscia, basalto ruvido
    return mask, rough


def ssr(rgb_u8, phase=0.0, steps=44, strength=0.9):
    rgb = rgb_u8.astype(np.float32) / 255.0
    h, w, _ = rgb.shape
    depth, yy = depth_proxy(rgb)
    mask, rough = reflective_mask(rgb, yy)

    # normali: gradiente depth + onde animate sull'acqua
    gy, gx = np.gradient(depth)
    xs = np.linspace(0, 1, w)[None, :]
    wave = 0.004 * np.sin((xs * 46.0) + phase * 6.283) * np.cos((yy * 60.0) - phase * 4.0)
    nx = -gx * 2.0 + wave
    ny = -gy * 2.0 - 1.0  # suolo rivolto in alto
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx * inv, ny * inv, nz * inv

    # vista approssimata: camera frontale, incidenza piu' radente vicino all'orizzonte
    # radente vicino all'orizzonte (yy~0.55), ripido in primo piano (yy->1)
    cos_theta = np.clip((yy - 0.42) * 1.55, 0.04, 1.0)
    # Schlick stilizzato cartoon: F0 alzato, esponente morbido (leggibilita' > fisica pura)
    fresnel = 0.28 + 0.72 * (1.0 - cos_theta) ** 2

    # direzione riflessa in screen space: sale (dy negativo), deriva laterale da nx
    dir_x = nx * 1.6
    dir_y = -np.abs(ny) - 0.25
    norm = np.sqrt(dir_x ** 2 + dir_y ** 2) + 1e-6
    dir_x, dir_y = dir_x / norm, dir_y / norm

    # mip sfocata per roughness
    blur = np.asarray(Image.fromarray(rgb_u8).filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0

    ys, xs_grid = np.mgrid[0:h, 0:w].astype(np.float32)
    hit_color = np.zeros_like(rgb)
    hit = np.zeros((h, w), dtype=bool)
    step_px = max(h, w) / 64.0
    # ray marching sparso: solo pixel riflettenti (veloce anche su VM contesa)
    my, mx = np.nonzero(mask)
    px, py = mx.astype(np.float32), my.astype(np.float32)
    dx, dy = dir_x[my, mx], dir_y[my, mx]
    ray_depth = depth[my, mx] - 0.12
    alive = np.ones(len(my), dtype=bool)
    for _ in range(steps):
        if not alive.any():
            break
        idx = np.nonzero(alive)[0]
        px[idx] += dx[idx] * step_px
        py[idx] += dy[idx] * step_px
        ray_depth[idx] += 0.02  # il raggio si allontana salendo
        xi = np.clip(px[idx].astype(np.int32), 0, w - 1)
        yi = np.clip(py[idx].astype(np.int32), 0, h - 1)
        inside = (px[idx] >= 0) & (px[idx] < w) & (py[idx] >= 0) & (py[idx] < h)
        crossed_local = inside & (ray_depth[idx] >= depth[yi, xi]) & (yi < my[idx] - 4)
        if crossed_local.any():
            cidx = idx[crossed_local]
            rr = rough[my[cidx], mx[cidx]][:, None]
            hit_color[my[cidx], mx[cidx]] = rgb[yi[crossed_local], xi[crossed_local]] * (1 - rr) \
                + blur[yi[crossed_local], xi[crossed_local]] * rr
            hit[my[cidx], mx[cidx]] = True
            alive[cidx] = False
        alive[idx[~inside]] = False

    # fallback ambiente sui miss: gradiente viola/turchese (limite SSR dichiarato)
    env = np.zeros_like(rgb)
    env[..., 0] = 0.16 + 0.10 * (1 - yy)
    env[..., 1] = 0.10 + 0.22 * yy
    env[..., 2] = 0.34 + 0.10 * yy
    refl = np.where(hit[..., None], hit_color, env)

    # fade vicino ai bordi laterali (artefatti SSR classici)
    edge = np.clip(np.minimum(xs_grid, w - 1 - xs_grid) / (0.08 * w), 0, 1)
    alpha = (mask * fresnel * edge * strength)[..., None]
    out = rgb * (1 - alpha) + refl * alpha
    stats = {
        "pixel_riflettenti_pct": float(mask.mean() * 100),
        "hit_rate_pct": float(hit[mask].mean() * 100) if mask.any() else 0.0,
        "fresnel_medio": float(fresnel[mask].mean()) if mask.any() else 0.0,
    }
    return (np.clip(out, 0, 1) * 255).astype(np.uint8), stats
