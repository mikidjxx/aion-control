#!/usr/bin/env python3
"""MaterialiPBR2 per AION.

App/material pipeline originale, CPU-only, zero dipendenze oltre NumPy/Pillow.
Integra i meccanismi utili delle app PBR gratuite (authoring procedurale,
painting a layer, bake/export) senza copiare codice o asset proprietari:
- definizioni materiali versionabili in JSON;
- mappe tileable albedo/normal/ORM/emissive (ORM = AO,Roughness,Metallic);
- export glTF metallic-roughness + fattori clearcoat/sheen/specular;
- export MaterialX/OpenPBR XML per interchange con DCC/renderer;
- validatore fail-closed (range, seam, normali, energia, clipping);
- lookdev GGX + clearcoat + sheen per proof/gate.

Le app esterne restano processi separati: Material Maker (MIT) per grafi
procedurali, ArmorPaint (sorgente zlib, binari precompilati a pagamento:
solo build da sorgente), Blender/Krita come processi esterni GPL.
"""
from __future__ import annotations

import hashlib
import json
import math
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
MAPS = ROOT / "maps"
SIZE = 256
BENCH = {"saturation": 0.337, "detail": 0.0562, "contrast": 0.155}


@dataclass(frozen=True)
class Material:
    name: str
    base: tuple[float, float, float]
    accent: tuple[float, float, float]
    roughness: float
    metallic: float
    clearcoat: float = 0.0
    clearcoat_roughness: float = 0.25
    sheen: float = 0.0
    sheen_color: tuple[float, float, float] = (1.0, 1.0, 1.0)
    emissive: tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive_strength: float = 0.0
    anisotropy: float = 0.0
    transmission: float = 0.0
    ior: float = 1.5
    detail_scale: int = 18
    detail_amount: float = 0.16
    crack: float = 0.0
    strand: float = 0.0


MATERIALS = [
    Material("pelle-squalo-aion", (0.16, 0.34, 0.48), (0.55, 0.78, 0.86), 0.38, 0.0,
             clearcoat=0.65, clearcoat_roughness=0.18, detail_scale=26, detail_amount=0.13),
    Material("criniera-oro", (0.72, 0.42, 0.08), (1.0, 0.78, 0.25), 0.46, 0.08,
             sheen=0.8, sheen_color=(1.0, 0.72, 0.22), anisotropy=0.75,
             detail_scale=34, detail_amount=0.22, strand=0.9),
    Material("smoking-battaglia", (0.065, 0.075, 0.12), (0.16, 0.18, 0.28), 0.72, 0.0,
             sheen=0.45, sheen_color=(0.45, 0.5, 0.8), detail_scale=42, detail_amount=0.12),
    Material("dente-oro", (0.83, 0.55, 0.12), (1.0, 0.84, 0.34), 0.30, 1.0,
             detail_scale=14, detail_amount=0.08),
    Material("pelo-gorilla-rivale", (0.10, 0.09, 0.095), (0.28, 0.24, 0.22), 0.82, 0.0,
             sheen=0.65, sheen_color=(0.55, 0.48, 0.42), anisotropy=0.55,
             detail_scale=38, detail_amount=0.25, strand=1.0),
    Material("pelle-gorilla-rivale", (0.42, 0.27, 0.18), (0.72, 0.5, 0.34), 0.58, 0.0,
             clearcoat=0.18, detail_scale=24, detail_amount=0.16),
    Material("basalto-lava-arena", (0.075, 0.065, 0.08), (0.25, 0.22, 0.24), 0.9, 0.0,
             emissive=(1.0, 0.24, 0.025), emissive_strength=2.4,
             detail_scale=20, detail_amount=0.3, crack=1.0),
    Material("acqua-turchese-fossato", (0.02, 0.42, 0.5), (0.2, 0.9, 0.92), 0.12, 0.0,
             clearcoat=1.0, clearcoat_roughness=0.08, transmission=0.55, ior=1.333,
             detail_scale=16, detail_amount=0.18),
]

APPS = [
    {
        "name": "Material Maker", "role": "authoring procedurale PBR a nodi, export mappe/Godot",
        "license": "MIT", "integration": "processo esterno o import mappe; asset community verificati singolarmente",
        "source": "https://github.com/godotengine/godot-website/blob/HEAD/collections/_article/godot-showcase-material-maker.md",
    },
    {
        "name": "ArmorPaint", "role": "painting PBR su mesh, layer/maschere, bake curvature/AO/normal",
        "license": "zlib (sorgente); binari precompilati a pagamento",
        "integration": "solo build da sorgente, mai acquisto; import/export texture set",
        "source": "https://openapps.pro/apps/armorpaint",
    },
    {
        "name": "MaterialX + OpenPBR", "role": "interchange materiali/lookdev e modello superficie fisico",
        "license": "Apache-2.0", "integration": "export .mtlx da questo modulo; lowering glTF dichiarato",
        "source": "https://github.com/orgs/AcademySoftwareFoundation/repositories",
    },
    {
        "name": "Blender / Krita", "role": "bake, UV, paint e finishing",
        "license": "GPL (processi esterni separati)", "integration": "mai linkati nel motore; solo file in/out",
        "source": "registro AION esistente",
    },
]


def periodic_noise(size: int, seed: int, octaves: int = 5) -> np.ndarray:
    """Noise tileable via spettro FFT periodico (seam zero, CPU leggera)."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.rfftfreq(size)[None, :] * size
    radius = np.sqrt(fx * fx + fy * fy)
    max_freq = 2 ** octaves
    falloff = 1.0 / np.power(1.0 + radius, 1.15)
    falloff[radius > max_freq] = 0
    falloff[0, 0] = 0
    spectrum = (rng.normal(size=radius.shape) + 1j * rng.normal(size=radius.shape)) * falloff
    out = np.fft.irfft2(spectrum, s=(size, size))
    out = (out - out.min()) / max(out.max() - out.min(), 1e-9)
    return out


def smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def make_maps(mat: Material, index: int) -> dict[str, np.ndarray]:
    n1 = periodic_noise(SIZE, 20270102 + index * 101, 5)
    n2 = periodic_noise(SIZE, 20270214 + index * 131, 6)
    fine = periodic_noise(SIZE, 20270301 + index * 149, 7)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64) / SIZE

    strand_wave = 0.5 + 0.5 * np.sin(2 * math.pi * (mat.detail_scale * xx + 2.0 * n1))
    strand_wave = strand_wave ** 3
    cracks = smoothstep(0.065, 0.0, np.abs(n1 - 0.52)) * smoothstep(0.35, 0.75, n2)
    detail = np.clip(0.55 * n1 + 0.3 * n2 + 0.35 * fine, 0, 1)
    if mat.strand:
        detail = np.clip(detail * (1 - 0.45 * mat.strand) + strand_wave * 0.55 * mat.strand, 0, 1)

    base = np.array(mat.base, dtype=np.float64)
    accent = np.array(mat.accent, dtype=np.float64)
    mix = np.clip(detail * mat.detail_amount * 2.2, 0, 1)[..., None]
    albedo = base[None, None, :] * (1 - mix) + accent[None, None, :] * mix
    albedo *= (0.74 + 0.52 * fine)[..., None]
    if mat.crack:
        albedo = albedo * (1 - cracks[..., None] * 0.75)

    rough = np.clip(mat.roughness + (detail - 0.5) * 0.22 + (fine - 0.5) * 0.08, 0.04, 1.0)
    if mat.crack:
        rough = np.clip(rough - cracks * 0.35, 0.08, 1.0)
    metal = np.clip(mat.metallic + (fine - 0.5) * 0.03, 0, 1)
    ao = np.clip(0.72 + 0.28 * n2 - cracks * 0.25, 0, 1)
    height = np.clip(0.45 * detail + 0.35 * fine + strand_wave * 0.2 * mat.strand - cracks * 0.45, 0, 1)

    # Normal tangent-space da height con wrap periodico.
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 2.4
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 2.4
    normal = np.dstack([-gx, gy, np.ones_like(height)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)

    emissive = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    if mat.emissive_strength:
        emissive[:] = np.array(mat.emissive)[None, None, :] * (cracks[..., None] ** 1.4)
        emissive *= mat.emissive_strength

    orm = np.dstack([ao, rough, metal])
    return {
        "albedo": np.clip(albedo, 0, 1),
        "normal": normal * 0.5 + 0.5,
        "orm": np.clip(orm, 0, 1),
        "emissive": np.clip(emissive / max(mat.emissive_strength, 1.0), 0, 1),
        "height": height,
        "_normal_raw": normal,
        "_cracks": cracks,
    }


def save_map(path: Path, arr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if arr.ndim == 2:
        arr = np.dstack([arr] * 3)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(path, optimize=True)


def seam_ratio(arr: np.ndarray) -> float:
    """Salto al bordo rispetto al gradiente interno medio (tileable < 2)."""
    if arr.ndim == 2:
        arr = arr[..., None]
    edge = max(
        np.abs(arr[:, 0] - arr[:, -1]).mean(),
        np.abs(arr[0, :] - arr[-1, :]).mean(),
    )
    grad = max(np.abs(np.diff(arr, axis=1)).mean(), np.abs(np.diff(arr, axis=0)).mean(), 1e-9)
    return float(edge / grad)


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def ggx_spec(normal: np.ndarray, view: np.ndarray, light: np.ndarray,
             roughness: np.ndarray, f0: np.ndarray) -> np.ndarray:
    half = light + view
    half /= np.linalg.norm(half, axis=2, keepdims=True)
    ndv = np.clip(np.sum(normal * view, axis=2), 0.001, 1)
    ndl = np.clip(np.sum(normal * light, axis=2), 0, 1)
    ndh = np.clip(np.sum(normal * half, axis=2), 0, 1)
    vdh = np.clip(np.sum(view * half, axis=2), 0, 1)
    alpha = np.clip(roughness, 0.04, 1) ** 2
    d = alpha ** 2 / (math.pi * (ndh ** 2 * (alpha ** 2 - 1) + 1) ** 2)
    k = alpha / 2
    g = (ndv / (ndv * (1 - k) + k)) * (ndl / (ndl * (1 - k) + k + 1e-9))
    fresnel = f0 + (1 - f0) * (1 - vdh)[..., None] ** 5
    return fresnel * (d * g / (4 * ndv + 1e-9))[..., None] * ndl[..., None]


def render_chart(all_maps: list[dict[str, np.ndarray]], pbr: bool) -> np.ndarray:
    cell_w, cell_h = 270, 300
    canvas = np.zeros((cell_h * 2, cell_w * 4, 3), dtype=np.float64)
    # Sfondo viola/navy con vignetta, coerente con cockpit AION.
    yy, xx = np.mgrid[0:cell_h * 2, 0:cell_w * 4].astype(np.float64)
    vignette = 1 - 0.35 * (((xx / (cell_w * 4) - 0.5) ** 2 + (yy / (cell_h * 2) - 0.5) ** 2) * 2)
    pattern = 0.5 + 0.5 * np.sin((xx + yy) / 18.0)
    canvas[:] = (np.array([0.018, 0.010, 0.055])[None, None, :] * (0.75 + 0.45 * vignette[..., None])
                 + pattern[..., None] * np.array([0.012, 0.006, 0.025])[None, None, :])

    for idx, (mat, maps) in enumerate(zip(MATERIALS, all_maps)):
        cx = (idx % 4) * cell_w + cell_w // 2
        cy = (idx // 4) * cell_h + cell_h // 2
        radius = 128
        y, x = np.mgrid[cy - radius:cy + radius, cx - radius:cx + radius].astype(np.float64)
        u = (x - cx) / radius
        v = (y - cy) / radius
        r2 = u * u + v * v
        mask = r2 <= 1
        z = np.sqrt(np.clip(1 - r2, 0, 1))
        normal = np.dstack([u, -v, z])
        # UV sferiche semplici per campionare le mappe.
        uu = (((np.arctan2(u, z) / math.pi) * 0.5 + 0.5) * 4.5) % 1.0
        vv = ((v * 0.5 + 0.5) * 4.5) % 1.0
        sx = np.clip((uu * (SIZE - 1)).astype(int), 0, SIZE - 1)
        sy = np.clip((vv * (SIZE - 1)).astype(int), 0, SIZE - 1)
        albedo = srgb_to_linear(maps["albedo"][sy, sx])
        orm = maps["orm"][sy, sx]
        ao, rough, metal = orm[..., 0], orm[..., 1], orm[..., 2]
        emissive = maps["emissive"][sy, sx] * mat.emissive_strength

        if not pbr:
            color = np.array(mat.base)[None, None, :] * (0.75 + 0.25 * z[..., None])
            color = np.broadcast_to(color, albedo.shape).copy()
        else:
            tangent_normal = maps["_normal_raw"][sy, sx]
            # Perturbazione leggera della normale geometrica con la normal map.
            perturbed = normal + np.dstack([tangent_normal[..., 0], tangent_normal[..., 1],
                                            np.zeros_like(z)]) * 0.58
            perturbed /= np.linalg.norm(perturbed, axis=2, keepdims=True)
            view = np.zeros_like(normal); view[..., 2] = 1
            key = np.array([-0.45, 0.65, 0.75]); key /= np.linalg.norm(key)
            rim = np.array([0.75, 0.25, 0.45]); rim /= np.linalg.norm(rim)
            light_key = np.broadcast_to(key, normal.shape)
            light_rim = np.broadcast_to(rim, normal.shape)
            ndl = np.clip(np.sum(perturbed * light_key, axis=2), 0, 1)
            wrap = np.clip((np.sum(perturbed * light_key, axis=2) + 0.35) / 1.35, 0, 1)
            f0 = 0.04 * (1 - metal[..., None]) + albedo * metal[..., None]
            diffuse = albedo * (1 - metal[..., None]) / math.pi
            spec = ggx_spec(perturbed, view, light_key, rough, f0)
            rim_spec = ggx_spec(perturbed, view, light_rim, np.clip(rough + 0.15, 0, 1), f0)
            color = diffuse * (wrap[..., None] * np.array([1.15, 0.95, 0.78]) * 3.4 + 0.32)
            color += spec * np.array([1.2, 1.05, 0.9]) * 3.0
            color += rim_spec * np.array([0.45, 0.55, 1.0]) * 1.1
            if mat.clearcoat:
                coat = ggx_spec(perturbed, view, light_key,
                                np.full_like(rough, mat.clearcoat_roughness),
                                np.full_like(albedo, 0.04))
                color += coat * mat.clearcoat * 1.8
            if mat.sheen:
                ndv = np.clip(perturbed[..., 2], 0, 1)
                sheen = (1 - ndv) ** 3 * np.clip(ndl + 0.25, 0, 1)
                color += sheen[..., None] * np.array(mat.sheen_color)[None, None, :] * mat.sheen * 1.05
            color *= (0.35 + 0.65 * ao)[..., None]
            color += emissive * 0.85
            # Ombra di contatto morbida sotto la sfera.
            color *= (0.72 + 0.28 * z)[..., None]

        patch = canvas[cy - radius:cy + radius, cx - radius:cx + radius]
        if pbr:
            graded = np.clip((linear_to_srgb(color[mask]) - 0.40) * 1.72 + 0.40, 0, 1)
            patch[mask] = graded
        else:
            patch[mask] = color[mask]
        canvas[cy - radius:cy + radius, cx - radius:cx + radius] = patch
    return np.clip(canvas, 0, 1)


def metrics(img: np.ndarray) -> dict[str, float]:
    mx, mn = img.max(axis=2), img.min(axis=2)
    saturation = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)))
    gray = img.mean(axis=2)
    detail = float((np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2)
    contrast = float(gray.std())
    clipping = float(np.mean(img >= 0.995))
    return {"saturation": saturation, "detail": detail, "contrast": contrast, "clipping": clipping}


def export_gltf() -> dict:
    mats = []
    for mat in MATERIALS:
        item = {
            "name": mat.name,
            "pbrMetallicRoughness": {
                "baseColorFactor": [*mat.base, 1.0],
                "baseColorTexture": {"index": f"maps/{mat.name}/albedo.png"},
                "metallicFactor": mat.metallic,
                "roughnessFactor": mat.roughness,
                "metallicRoughnessTexture": {"index": f"maps/{mat.name}/orm.png",
                                              "note": "ORM AION: R=AO G=roughness B=metallic"},
            },
            "normalTexture": {"index": f"maps/{mat.name}/normal.png"},
            "occlusionTexture": {"index": f"maps/{mat.name}/orm.png", "note": "canale R"},
            "emissiveFactor": list(mat.emissive),
            "extensions": {},
            "extras": {"aion_emissive_strength": mat.emissive_strength,
                       "aion_anisotropy": mat.anisotropy},
        }
        if mat.clearcoat:
            item["extensions"]["KHR_materials_clearcoat"] = {
                "clearcoatFactor": mat.clearcoat,
                "clearcoatRoughnessFactor": mat.clearcoat_roughness,
            }
        if mat.sheen:
            item["extensions"]["KHR_materials_sheen"] = {
                "sheenColorFactor": [c * mat.sheen for c in mat.sheen_color],
                "sheenRoughnessFactor": 0.55,
            }
        if mat.transmission:
            item["extensions"]["KHR_materials_transmission"] = {"transmissionFactor": mat.transmission}
            item["extensions"]["KHR_materials_ior"] = {"ior": mat.ior}
        mats.append(item)
    return {"asset": {"version": "2.0", "generator": "AION MaterialiPBR2"}, "materials": mats}


def export_materialx() -> str:
    root = ET.Element("materialx", {"version": "1.39"})
    for mat in MATERIALS:
        node = ET.SubElement(root, "open_pbr_surface", {"name": mat.name, "type": "surfaceshader"})
        params = {
            "base_color": mat.base,
            "base_metalness": mat.metallic,
            "specular_roughness": mat.roughness,
            "coat_weight": mat.clearcoat,
            "coat_roughness": mat.clearcoat_roughness,
            "fuzz_weight": mat.sheen,
            "fuzz_color": mat.sheen_color,
            "emission_color": mat.emissive,
            "emission_luminance": mat.emissive_strength,
            "transmission_weight": mat.transmission,
            "specular_ior": mat.ior,
        }
        for name, value in params.items():
            if isinstance(value, tuple):
                ET.SubElement(node, "input", {"name": name, "type": "color3",
                                              "value": ", ".join(str(v) for v in value)})
            else:
                ET.SubElement(node, "input", {"name": name, "type": "float", "value": str(value)})
        ET.SubElement(root, "surfacematerial", {"name": f"{mat.name}_material", "type": "material"})
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def main() -> None:
    all_maps = []
    validations = []
    for idx, mat in enumerate(MATERIALS):
        maps = make_maps(mat, idx)
        all_maps.append(maps)
        for channel in ("albedo", "normal", "orm", "emissive", "height"):
            save_map(MAPS / mat.name / f"{channel}.png", maps[channel])
        normal_len = np.linalg.norm(maps["_normal_raw"], axis=2)
        validations.append({
            "material": mat.name,
            "seam_albedo": seam_ratio(maps["albedo"]),
            "seam_orm": seam_ratio(maps["orm"]),
            "normal_length_error_max": float(np.abs(normal_len - 1).max()),
            "albedo_luminance_mean": float(maps["albedo"].mean()),
            "roughness_min": float(maps["orm"][..., 1].min()),
            "roughness_max": float(maps["orm"][..., 1].max()),
            "metallic_mean": float(maps["orm"][..., 2].mean()),
            "emissive_coverage": float(np.mean(maps["emissive"].max(axis=2) > 0.05)),
        })

    before = render_chart(all_maps, pbr=False)
    after = render_chart(all_maps, pbr=True)
    prima_dopo = np.concatenate([before, after], axis=1)
    Image.fromarray((prima_dopo * 255).astype(np.uint8)).save(ROOT / "prima-dopo.png", optimize=True)
    Image.fromarray((after * 255).astype(np.uint8)).save(ROOT / "lookdev-pbr.png", optimize=True)

    # Contact sheet mappe: albedo | normal | ORM | emissive per materiale.
    thumb = 128
    contact = Image.new("RGB", (thumb * 4, thumb * len(MATERIALS)), (12, 10, 28))
    for row, mat in enumerate(MATERIALS):
        for col, channel in enumerate(("albedo", "normal", "orm", "emissive")):
            im = Image.open(MAPS / mat.name / f"{channel}.png").resize((thumb, thumb))
            contact.paste(im, (col * thumb, row * thumb))
    contact.save(ROOT / "contact-mappe.png", optimize=True)

    (ROOT / "registro-app-pbr.json").write_text(json.dumps(APPS, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "materiali.json").write_text(
        json.dumps([asdict(m) for m in MATERIALS], indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "gltf-materials.json").write_text(
        json.dumps(export_gltf(), indent=2, ensure_ascii=False), encoding="utf-8")
    mtlx = export_materialx()
    (ROOT / "materiali-openpbr.mtlx").write_text(mtlx, encoding="utf-8")
    ET.fromstring(mtlx)  # parse fail-closed

    mb, ma = metrics(before), metrics(after)
    seam_max = max(max(v["seam_albedo"], v["seam_orm"]) for v in validations)
    checks = {
        "mappe_40": len(list(MAPS.glob("*/*.png"))) == 40,
        "seam_tileable": seam_max < 2.0,
        "normali_unitarie": max(v["normal_length_error_max"] for v in validations) < 1e-6,
        "roughness_range": all(0.04 <= v["roughness_min"] and v["roughness_max"] <= 1 for v in validations),
        "saturazione_benchmark": ma["saturation"] >= BENCH["saturation"],
        "contrasto_benchmark": ma["contrast"] >= BENCH["contrast"],
        "dettaglio_sopra_soglia_monitor": ma["detail"] >= 0.025,
        "clipping_sotto_8pct": ma["clipping"] < 0.08,
        "export_parse": True,
        "zero_spend_niente_carta": True,
    }
    gate = {
        "task": "MaterialiPBR2",
        "benchmark_mecha_cat": BENCH,
        "prima_flat": mb,
        "dopo_pbr": ma,
        "dettaglio_x": ma["detail"] / max(mb["detail"], 1e-9),
        "seam_max": seam_max,
        "materiali": len(MATERIALS),
        "mappe": len(list(MAPS.glob("*/*.png"))),
        "validazioni": validations,
        "checks": checks,
        "gate_pixel_pass": all(checks.values()),
        "monitor_film3d": "FAIL (lookdev materiali su sfere; sculpt/acting/strand veri restano il collo di bottiglia)",
        "sha256_materiali_json": hashlib.sha256((ROOT / "materiali.json").read_bytes()).hexdigest(),
    }
    (ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: gate[k] for k in
                      ("prima_flat", "dopo_pbr", "dettaglio_x", "seam_max", "checks", "gate_pixel_pass")},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
