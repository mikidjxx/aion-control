#!/usr/bin/env python3
"""AION Materiali PBR 3 — app/modulo originale, zero dipendenze proprietarie.

Integra in AION un modello materiali moderno compatibile concettualmente con
glTF metallic-roughness + clearcoat/sheen/anisotropy/ior/emissive-strength e
con i parametri principali OpenPBR. Non contiene codice o asset di terzi:
le formule sono implementazioni originali delle equazioni pubbliche GGX,
Smith, Schlick, Burley e Charlie.

Funzioni:
- 9 preset AION/arena con mappe procedurali tileable;
- BRDF a strati: diffuse, GGX anisotropo, clearcoat, sheen, subsurface wrap;
- renderer lookdev CPU NumPy per proof/gate;
- export AION JSON, glTF materials, MaterialX XML, Godot GDScript e Blender
  Python (adapter testuali; le app esterne restano processi separati).
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image

EPS = 1e-7


def clamp(x, lo=0.0, hi=1.0):
    return np.clip(x, lo, hi)


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, dtype=np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1.0 / 2.4) - 0.055)


def aces(x):
    """Approssimazione ACES filmica per lookdev, input lineare HDR."""
    x = np.maximum(np.asarray(x, dtype=np.float64), 0.0)
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))


def normalize(v):
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, EPS)


def dot(a, b):
    return np.sum(np.asarray(a) * np.asarray(b), axis=-1)


@dataclass(frozen=True)
class MaterialPBR:
    name: str
    base_color_srgb: tuple[float, float, float]
    metallic: float
    roughness: float
    pattern: str
    clearcoat: float = 0.0
    clearcoat_roughness: float = 0.25
    sheen: float = 0.0
    sheen_color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0)
    sheen_roughness: float = 0.55
    anisotropy: float = 0.0
    anisotropy_rotation: float = 0.0
    ior: float = 1.5
    specular: float = 1.0
    subsurface: float = 0.0
    subsurface_color_srgb: tuple[float, float, float] = (1.0, 0.45, 0.30)
    emissive_srgb: tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive_strength: float = 0.0
    normal_scale: float = 0.65
    ao_strength: float = 0.75
    pattern_scale: float = 1.0
    transmission: float = 0.0

    def validate(self) -> list[str]:
        errors: list[str] = []
        unit = {
            "metallic": self.metallic,
            "roughness": self.roughness,
            "clearcoat": self.clearcoat,
            "clearcoat_roughness": self.clearcoat_roughness,
            "sheen": self.sheen,
            "sheen_roughness": self.sheen_roughness,
            "anisotropy": self.anisotropy,
            "specular": self.specular,
            "subsurface": self.subsurface,
            "transmission": self.transmission,
        }
        for key, value in unit.items():
            if not (0.0 <= float(value) <= 1.0):
                errors.append(f"{self.name}:{key} fuori [0,1]")
        for key, rgb in {
            "base": self.base_color_srgb,
            "sheen": self.sheen_color_srgb,
            "subsurface": self.subsurface_color_srgb,
            "emissive": self.emissive_srgb,
        }.items():
            if len(rgb) != 3 or any(not (0.0 <= float(v) <= 1.0) for v in rgb):
                errors.append(f"{self.name}:{key} RGB non valido")
        if not (1.0 <= self.ior <= 2.5):
            errors.append(f"{self.name}:ior fuori intervallo")
        if self.emissive_strength < 0:
            errors.append(f"{self.name}:emissive_strength negativo")
        return errors

    @property
    def base_linear(self) -> np.ndarray:
        return srgb_to_linear(np.array(self.base_color_srgb, dtype=np.float64))

    @property
    def f0(self) -> np.ndarray:
        dielectric = ((self.ior - 1.0) / (self.ior + 1.0)) ** 2 * self.specular
        return dielectric * (1.0 - self.metallic) + self.base_linear * self.metallic


PRESETS: tuple[MaterialPBR, ...] = (
    MaterialPBR(
        "pelle-squalo-aion", (0.16, 0.38, 0.46), 0.0, 0.46, "scales",
        clearcoat=0.34, clearcoat_roughness=0.24, sheen=0.10,
        sheen_color_srgb=(0.45, 0.75, 0.85), subsurface=0.24,
        subsurface_color_srgb=(0.25, 0.55, 0.65), normal_scale=0.34,
        pattern_scale=1.15,
    ),
    MaterialPBR(
        "criniera-oro", (0.92, 0.58, 0.10), 0.18, 0.44, "strands",
        sheen=0.78, sheen_color_srgb=(1.0, 0.72, 0.22),
        anisotropy=0.78, normal_scale=0.50, pattern_scale=1.25,
    ),
    MaterialPBR(
        "dente-oro", (1.0, 0.66, 0.16), 1.0, 0.17, "brushed",
        anisotropy=0.42, normal_scale=0.12, pattern_scale=1.0,
    ),
    MaterialPBR(
        "smoking-battaglia", (0.045, 0.052, 0.095), 0.0, 0.72, "weave",
        clearcoat=0.08, clearcoat_roughness=0.42, sheen=0.88,
        sheen_color_srgb=(0.38, 0.42, 0.78), anisotropy=0.24,
        normal_scale=0.30, pattern_scale=1.0,
    ),
    MaterialPBR(
        "pelo-gorilla-rivale", (0.115, 0.095, 0.078), 0.0, 0.90, "fur",
        sheen=0.68, sheen_color_srgb=(0.42, 0.34, 0.26),
        anisotropy=0.58, normal_scale=0.55, pattern_scale=1.2,
    ),
    MaterialPBR(
        "petto-rivale", (0.46, 0.31, 0.21), 0.0, 0.72, "pores",
        clearcoat=0.05, clearcoat_roughness=0.48, sheen=0.18,
        subsurface=0.32, subsurface_color_srgb=(0.72, 0.32, 0.20),
        normal_scale=0.34,
    ),
    MaterialPBR(
        "basalto-lava-arena", (0.070, 0.060, 0.068), 0.02, 0.90, "cracks",
        emissive_srgb=(1.0, 0.24, 0.025), emissive_strength=2.35,
        normal_scale=1.15, ao_strength=0.92, pattern_scale=1.1,
    ),
    MaterialPBR(
        "acqua-turchese-fossato", (0.015, 0.52, 0.56), 0.0, 0.12, "waves",
        clearcoat=1.0, clearcoat_roughness=0.045, ior=1.333,
        emissive_srgb=(0.0, 0.20, 0.22), emissive_strength=0.16,
        normal_scale=0.55, transmission=0.72, pattern_scale=1.2,
    ),
    MaterialPBR(
        "occhio-rosso-rivale", (0.42, 0.012, 0.018), 0.0, 0.16, "iris",
        clearcoat=1.0, clearcoat_roughness=0.035, ior=1.38,
        emissive_srgb=(1.0, 0.025, 0.018), emissive_strength=1.15,
        normal_scale=0.35,
    ),
)


SOFTWARE_REGISTRY = [
    {
        "name": "AION Materiali PBR 3",
        "role": "app interna: preset, mappe, BRDF, lookdev, gate, export",
        "license": "codice originale AION; NumPy BSD-3; Pillow HPND",
        "commercial": True,
        "integration": "modulo Python nel motore",
    },
    {
        "name": "Material Maker",
        "role": "authoring nodale procedurale e painting PBR",
        "license": "MIT (editor); verificare licenza dei singoli materiali community",
        "commercial": True,
        "integration": "import mappe PNG/EXR; processo esterno opzionale",
    },
    {
        "name": "Godot StandardMaterial3D/ORMMaterial3D",
        "role": "materiali realtime metallic-roughness, clearcoat, anisotropy, ORM",
        "license": "MIT",
        "commercial": True,
        "integration": "export GDScript + mappe",
    },
    {
        "name": "Blender Principled BSDF",
        "role": "lookdev/hero Cycles, sheen, coat, anisotropy, subsurface",
        "license": "GPL; processo esterno separato, output libero",
        "commercial": True,
        "integration": "export script Python + mappe",
    },
    {
        "name": "MaterialX / OpenPBR",
        "role": "scambio materiali e modello surface moderno",
        "license": "Apache-2.0 / variante MaterialX da conservare con notice",
        "commercial": True,
        "integration": "export .mtlx semplificato + parametri OpenPBR nel JSON AION",
    },
    {
        "name": "glTF 2.0 PBR + KHR extensions",
        "role": "consegna GLB: metallic-roughness, clearcoat, sheen, anisotropy, ior",
        "license": "specifica Khronos; implementazioni secondo rispettive licenze",
        "commercial": True,
        "integration": "export blocco materials + extensionsUsed",
    },
    {
        "name": "three.js / Babylon.js",
        "role": "preview WebGPU/WebGL e runner PC",
        "license": "MIT / Apache-2.0",
        "commercial": True,
        "integration": "parametri glTF compatibili",
    },
]


# ---------------------------------------------------------------------------
# Mappe procedurali tileable
# ---------------------------------------------------------------------------

def _periodic_noise(u: np.ndarray, v: np.ndarray, seed: int, octaves: int = 4) -> np.ndarray:
    """Value-noise Fourier periodico: frequenze intere, cucitura nulla."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(u, dtype=np.float64)
    amp = 1.0
    total = 0.0
    for octave in range(octaves):
        base = 2 ** octave
        for _ in range(5):
            fx = int(rng.integers(-4 * base, 4 * base + 1))
            fy = int(rng.integers(-4 * base, 4 * base + 1))
            if fx == 0 and fy == 0:
                fx = base
            phase = rng.uniform(0, 2 * math.pi)
            out += amp * np.sin(2 * math.pi * (fx * u + fy * v) + phase)
            total += amp
        amp *= 0.52
    out /= max(total, EPS)
    return clamp(0.5 + 0.72 * out)


def pattern_height(material: MaterialPBR, size: int = 128) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u = xx / size
    v = yy / size
    s = material.pattern_scale
    seed = 20270102 + sum((i + 1) * ord(ch) for i, ch in enumerate(material.name))
    noise = _periodic_noise(u, v, seed, 4)
    fine = _periodic_noise(u, v, seed + 991, 5)
    p = material.pattern
    if p == "scales":
        # File sfalsate di scaglie: distanza periodica da centri su griglia.
        gu = (u * round(28 * s) + 0.5 * np.floor(v * round(34 * s))) % 1.0
        gv = (v * round(34 * s)) % 1.0
        d = np.sqrt(((gu - 0.5) * 1.25) ** 2 + ((gv - 0.42) * 1.55) ** 2)
        h = clamp(0.38 + 0.34 * noise + 0.28 * clamp(1.08 - 1.55 * d))
    elif p in {"strands", "fur"}:
        freq = round(52 * s) if p == "strands" else round(68 * s)
        line_pos = (freq * u + 0.55 * noise + 0.18 * np.sin(2 * math.pi * 2 * v)) % 1.0
        lines = np.exp(-((line_pos - 0.5) * 5.2) ** 2)
        h = clamp(0.30 + 0.52 * lines + 0.18 * fine)
    elif p == "brushed":
        h = clamp(0.48 + 0.34 * np.sin(2 * math.pi * (72 * s * u + 0.35 * noise)) + 0.18 * (fine - 0.5))
    elif p == "weave":
        h = clamp(0.5 + 0.17 * np.sin(2 * math.pi * round(16 * s) * u) * np.sin(2 * math.pi * round(16 * s) * v) + 0.16 * (noise - 0.5))
    elif p == "pores":
        h = clamp(0.34 + 0.40 * noise + 0.26 * fine - 0.42 * np.maximum(0, fine - 0.72))
    elif p == "cracks":
        ridge = 1.0 - np.abs(2 * noise - 1)
        ridge2 = 1.0 - np.abs(2 * fine - 1)
        crack = np.maximum(ridge ** 18, ridge2 ** 24)
        h = clamp(0.24 + 0.62 * noise - 0.55 * crack)
    elif p == "waves":
        h = clamp(0.5 + 0.18 * np.sin(2 * math.pi * (round(5 * s) * u + round(2 * s) * v) + 2.4 * noise)
                  + 0.14 * np.sin(2 * math.pi * (round(11 * s) * v - round(3 * s) * u) - 1.8 * fine))
    elif p == "iris":
        du = (u - 0.5) * 2
        dv = (v - 0.5) * 2
        r = np.sqrt(du * du + dv * dv)
        ang = np.arctan2(dv, du)
        h = clamp(0.52 + 0.10 * np.sin(16 * ang + 7 * r) * np.exp(-1.5 * r) + 0.12 * noise - 0.38 * np.exp(-18 * r * r))
    else:
        h = noise
    return clamp(h)


def normal_from_height(height: np.ndarray, strength: float) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    return normalize(n) * 0.5 + 0.5


def generate_maps(material: MaterialPBR, size: int = 128) -> dict[str, np.ndarray]:
    h = pattern_height(material, size)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u, v = xx / size, yy / size
    seed = 7717 + sum(ord(ch) for ch in material.name)
    noise = _periodic_noise(u, v, seed, 4)
    base = np.array(material.base_color_srgb, dtype=np.float64)
    # Variazione albedo legata ad altezza/noise, senza distruggere identità.
    amp = {"scales":0.30,"strands":0.28,"fur":0.28,"weave":0.28,"pores":0.30,"waves":0.24,"iris":0.20}.get(material.pattern,0.38)
    grain = np.sin(2 * math.pi * 64 * u) * np.sin(2 * math.pi * 64 * v)
    shade = 1.0 - amp * 0.5 + amp * h + 0.18 * (noise - 0.5) + 0.10 * grain
    albedo = clamp(base[None, None, :] * shade[:, :, None])
    if material.pattern == "cracks":
        crack = clamp((0.34 - h) * 4.0)
        albedo = clamp(albedo * (1 - 0.45 * crack[:, :, None]) + np.array([0.45, 0.07, 0.01]) * crack[:, :, None])
        emissive = clamp(np.array(material.emissive_srgb) * (crack ** 1.6)[:, :, None])
    elif material.pattern == "iris":
        r = np.sqrt(((u - 0.5) * 2) ** 2 + ((v - 0.5) * 2) ** 2)
        pupil = clamp((0.24 - r) * 8)
        albedo = clamp(albedo * (1 - pupil[:, :, None]) + np.array([0.01, 0.0, 0.0]) * pupil[:, :, None])
        emissive = clamp(np.array(material.emissive_srgb) * (0.62 + 0.25 * h)[:, :, None] * (1 - pupil[:, :, None]))
    elif material.pattern == "waves":
        emissive = clamp(np.array(material.emissive_srgb) * (0.25 + 0.75 * h)[:, :, None])
    else:
        emissive = clamp(np.array(material.emissive_srgb)[None, None, :] * (0.35 + 0.65 * h)[:, :, None])
    roughness = clamp(material.roughness + (0.5 - h) * 0.20 + (noise - 0.5) * 0.10 + 0.055 * grain, 0.03, 1.0)
    metallic = clamp(material.metallic + (h - 0.5) * (0.08 if material.metallic > 0.5 else 0.015))
    ao = clamp(1.0 - material.ao_strength * (1.0 - h) * 0.72)
    return {
        "albedo": albedo,
        "roughness": roughness[:, :, None].repeat(3, axis=2),
        "metallic": metallic[:, :, None].repeat(3, axis=2),
        "normal": normal_from_height(h, 2.6 * material.normal_scale),
        "ao": ao[:, :, None].repeat(3, axis=2),
        "emissive": emissive,
        "height": h[:, :, None].repeat(3, axis=2),
    }


def save_maps(material: MaterialPBR, root: Path, size: int = 128) -> dict[str, np.ndarray]:
    maps = generate_maps(material, size)
    folder = root / material.name
    folder.mkdir(parents=True, exist_ok=True)
    for key, arr in maps.items():
        Image.fromarray((clamp(arr) * 255 + 0.5).astype(np.uint8)).save(folder / f"{key}.png", optimize=True)
    # ORM Godot/glTF-friendly: R=AO, G=roughness, B=metallic.
    orm = np.dstack([maps["ao"][:, :, 0], maps["roughness"][:, :, 0], maps["metallic"][:, :, 0]])
    Image.fromarray((clamp(orm) * 255 + 0.5).astype(np.uint8)).save(folder / "orm.png", optimize=True)
    return maps


def sample_map(arr: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Campionamento bilineare con wrap tileable."""
    h, w = arr.shape[:2]
    x = (u % 1.0) * w - 0.5
    y = (v % 1.0) * h - 0.5
    x0 = np.floor(x).astype(int)
    y0 = np.floor(y).astype(int)
    fx = (x - x0)[:, :, None]
    fy = (y - y0)[:, :, None]
    x0m, x1m = x0 % w, (x0 + 1) % w
    y0m, y1m = y0 % h, (y0 + 1) % h
    top = arr[y0m, x0m] * (1 - fx) + arr[y0m, x1m] * fx
    bottom = arr[y1m, x0m] * (1 - fx) + arr[y1m, x1m] * fx
    return top * (1 - fy) + bottom * fy


# ---------------------------------------------------------------------------
# BRDF a strati
# ---------------------------------------------------------------------------

def fresnel_schlick(cos_theta, f0):
    cos_theta = clamp(cos_theta)
    return f0 + (1.0 - f0) * (1.0 - cos_theta) ** 5


def ggx_distribution(ndoth, roughness):
    alpha = np.maximum(roughness, 0.03) ** 2
    a2 = alpha * alpha
    denom = ndoth * ndoth * (a2 - 1.0) + 1.0
    return a2 / np.maximum(math.pi * denom * denom, EPS)


def ggx_anisotropic_distribution(ndoth, tdoth, bdoth, roughness, anisotropy):
    """GGX ellittico: roughness tangente/bitangente separate."""
    aspect = math.sqrt(max(1.0 - 0.9 * float(anisotropy), 0.05))
    at = np.maximum(roughness, 0.03) ** 2 / aspect
    ab = np.maximum(roughness, 0.03) ** 2 * aspect
    denom = (tdoth / at) ** 2 + (bdoth / ab) ** 2 + ndoth ** 2
    return 1.0 / np.maximum(math.pi * at * ab * denom * denom, EPS)


def smith_g1(ndotx, roughness):
    alpha = np.maximum(roughness, 0.03) ** 2
    return 2.0 * ndotx / np.maximum(ndotx + np.sqrt(alpha + (1 - alpha) * ndotx * ndotx), EPS)


def smith_g1_anisotropic(direction, n, tangent, bitangent, roughness, anisotropy):
    """Smith G1 anisotropo (Heitz): coerente con GGX ellittico, conserva energia."""
    aspect = math.sqrt(max(1.0 - 0.9 * float(anisotropy), 0.05))
    at = np.maximum(roughness, 0.03) ** 2 / aspect
    ab = np.maximum(roughness, 0.03) ** 2 * aspect
    ndotw = clamp(dot(n, direction), 1e-4, 1.0)
    alpha2 = ((dot(tangent, direction) * at) ** 2 + (dot(bitangent, direction) * ab) ** 2) / np.maximum(ndotw * ndotw, EPS)
    lam = 0.5 * (-1.0 + np.sqrt(1.0 + alpha2))
    return 1.0 / (1.0 + lam)


def charlie_sheen(ndoth, roughness):
    """Distribuzione Charlie approssimata per cloth/fur grazing."""
    r = clamp(roughness, 0.05, 1.0)
    inv_alpha = 1.0 / np.maximum(r, 0.05)
    sin2 = clamp(1.0 - ndoth * ndoth)
    return (2.0 + inv_alpha) * np.power(np.maximum(sin2, EPS), inv_alpha * 0.5) / (2.0 * math.pi)


def brdf(material: MaterialPBR, n, l, v, tangent=None, albedo_linear=None,
         roughness_map=None, metallic_map=None):
    """BRDF f(N,L,V), senza fattore NdotL e senza emissive.

    Layering energetico pratico: clearcoat attenua base, sheen attenua base,
    subsurface sostituisce una parte del diffuse (non si somma gratis).
    """
    n = normalize(n)
    l = normalize(l)
    v = normalize(v)
    if tangent is None:
        up = np.array([0.0, 1.0, 0.0])
        tangent = normalize(np.cross(up, n) + np.array([EPS, 0.0, 0.0]))
    else:
        tangent = normalize(tangent - n * dot(n, tangent)[..., None])
    bitangent = normalize(np.cross(n, tangent))
    # Rotazione anisotropia nel piano tangente.
    cr, sr = math.cos(material.anisotropy_rotation), math.sin(material.anisotropy_rotation)
    tangent_r = tangent * cr + bitangent * sr
    bitangent_r = -tangent * sr + bitangent * cr

    ndotl = clamp(dot(n, l))
    ndotv = clamp(dot(n, v), 1e-4, 1.0)
    h = normalize(l + v)
    ndoth = clamp(dot(n, h))
    vdoth = clamp(dot(v, h))
    tdoth = dot(tangent_r, h)
    bdoth = dot(bitangent_r, h)

    albedo = material.base_linear if albedo_linear is None else np.asarray(albedo_linear, dtype=np.float64)
    rough = material.roughness if roughness_map is None else roughness_map
    metal = material.metallic if metallic_map is None else metallic_map
    rough = clamp(rough, 0.03, 1.0)
    metal = clamp(metal)

    dielectric_f0 = ((material.ior - 1.0) / (material.ior + 1.0)) ** 2 * material.specular
    f0 = dielectric_f0 * (1.0 - metal[..., None] if np.ndim(metal) else 1.0 - metal) + albedo * (metal[..., None] if np.ndim(metal) else metal)
    fres = fresnel_schlick(vdoth[..., None], f0)

    if material.anisotropy > 0.001:
        dist = ggx_anisotropic_distribution(ndoth, tdoth, bdoth, rough, material.anisotropy)
    else:
        dist = ggx_distribution(ndoth, rough)
    if material.anisotropy > 0.001:
        geom = (smith_g1_anisotropic(l, n, tangent_r, bitangent_r, rough, material.anisotropy)
                * smith_g1_anisotropic(v, n, tangent_r, bitangent_r, rough, material.anisotropy))
    else:
        geom = smith_g1(ndotl, rough) * smith_g1(ndotv, rough)
    specular = dist[..., None] * geom[..., None] * fres / np.maximum(4.0 * ndotl[..., None] * ndotv[..., None], EPS)

    # Diffuse Burley/Disney semplificato.
    fd90 = 0.5 + 2.0 * rough * vdoth * vdoth
    diffuse_factor = (1.0 + (fd90 - 1.0) * (1.0 - ndotl) ** 5) * (1.0 + (fd90 - 1.0) * (1.0 - ndotv) ** 5)
    diffuse = albedo / math.pi * diffuse_factor[..., None]
    diffuse *= (1.0 - metal[..., None] if np.ndim(metal) else 1.0 - metal)
    diffuse *= (1.0 - fres)

    # Subsurface wrap: sostituisce quota diffuse, utile pelle/petto/occhio.
    if material.subsurface > 0:
        wrap = 0.45
        wrapped = clamp((dot(n, l) + wrap) / (1.0 + wrap)) ** 1.6
        sss_color = srgb_to_linear(np.array(material.subsurface_color_srgb))
        sss = sss_color / math.pi * wrapped[..., None] * (1.0 - fres)
        diffuse = diffuse * (1.0 - material.subsurface) + sss * material.subsurface

    base = diffuse + specular

    # Sheen Charlie con attenuazione conservativa della base.
    if material.sheen > 0:
        sheen_color = srgb_to_linear(np.array(material.sheen_color_srgb)) * material.sheen
        sheen_d = charlie_sheen(ndoth, material.sheen_roughness)
        sheen_g = smith_g1(ndotl, material.sheen_roughness) * smith_g1(ndotv, material.sheen_roughness)
        sheen_term = sheen_color * sheen_d[..., None] * sheen_g[..., None] / np.maximum(4.0 * ndotl[..., None] * ndotv[..., None], EPS)
        # Normalizzazione pratica: evita velo energeticamente eccessivo.
        sheen_term *= 0.38
        base_atten = clamp(1.0 - 0.34 * np.max(sheen_color) * (1.0 - ndotv) ** 2)
        base = base * base_atten[..., None] + sheen_term

    # Clearcoat dielettrico separato, attenua gli strati sotto.
    if material.clearcoat > 0:
        coat_f0 = np.array([0.04, 0.04, 0.04])
        coat_f = fresnel_schlick(vdoth[..., None], coat_f0) * material.clearcoat
        coat_d = ggx_distribution(ndoth, material.clearcoat_roughness)
        coat_g = smith_g1(ndotl, material.clearcoat_roughness) * smith_g1(ndotv, material.clearcoat_roughness)
        coat = coat_d[..., None] * coat_g[..., None] * coat_f / np.maximum(4.0 * ndotl[..., None] * ndotv[..., None], EPS)
        base = base * (1.0 - coat_f) + coat
    return np.maximum(base, 0.0)


def hemispherical_reflectance(material: MaterialPBR, view_angle_deg: float = 0.0,
                              samples_theta: int = 48, samples_phi: int = 96) -> float:
    """Integra f*cos(theta) sull'emisfero: controllo conservazione energia."""
    theta_v = math.radians(view_angle_deg)
    v = np.array([math.sin(theta_v), 0.0, math.cos(theta_v)])
    n = np.array([0.0, 0.0, 1.0])
    tangent = np.array([1.0, 0.0, 0.0])
    total = np.zeros(3)
    dtheta = (math.pi / 2) / samples_theta
    dphi = 2 * math.pi / samples_phi
    for i in range(samples_theta):
        theta = (i + 0.5) * dtheta
        sin_t, cos_t = math.sin(theta), math.cos(theta)
        phi = (np.arange(samples_phi) + 0.5) * dphi
        l = np.stack([sin_t * np.cos(phi), sin_t * np.sin(phi), np.full_like(phi, cos_t)], axis=-1)
        f = brdf(material, np.broadcast_to(n, l.shape), l, np.broadcast_to(v, l.shape),
                 tangent=np.broadcast_to(tangent, l.shape))
        total += np.sum(f, axis=0) * cos_t * sin_t * dtheta * dphi
    return float(np.max(total))


# ---------------------------------------------------------------------------
# Renderer lookdev
# ---------------------------------------------------------------------------

def _background(width: int, height: int, phase: float = 0.0) -> np.ndarray:
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    x = xx / max(width - 1, 1)
    y = yy / max(height - 1, 1)
    top = np.array([0.008, 0.006, 0.030])
    mid = np.array([0.022, 0.008, 0.045])
    bottom = np.array([0.012, 0.005, 0.010])
    img = np.where((y < 0.62)[:, :, None],
                   top + (mid - top) * (y / 0.62)[:, :, None],
                   mid + (bottom - mid) * ((y - 0.62) / 0.38)[:, :, None])
    # Aurora/lava glow e stelle deterministiche: contesto arena, non texture foto.
    img += np.array([0.0, 0.10, 0.13]) * np.exp(-((y - 0.18 - 0.04 * np.sin(phase + x * 5)) ** 2) / 0.006)[:, :, None] * 0.35
    img += np.array([0.45, 0.10, 0.01]) * np.exp(-((y - 0.94) ** 2) / 0.010)[:, :, None] * 0.14
    rng = np.random.default_rng(20270102)
    sx = rng.integers(0, width, 170)
    sy = rng.integers(0, int(height * 0.58), 170)
    img[sy, sx] += np.array([0.55, 0.62, 0.85]) * rng.uniform(0.25, 1.0, (170, 1))
    return img


def _environment(reflect_dir: np.ndarray, phase: float) -> np.ndarray:
    d = normalize(reflect_dir)
    up = clamp(d[..., 1] * 0.5 + 0.5)
    sky = np.array([0.10, 0.075, 0.20]) * (0.35 + 1.25 * up[..., None] ** 2)
    horizon = np.array([0.65, 0.28, 0.08]) * np.exp(-((d[..., 1] + 0.08) ** 2) / 0.035)[..., None]
    turquoise = np.array([0.0, 0.045, 0.055]) * np.exp(-((d[..., 1] + 0.42) ** 2) / 0.08)[..., None]
    sun_dir = normalize(np.array([math.sin(phase) * 0.75, 0.62, 0.72]))
    sun = np.array([1.0, 0.72, 0.38]) * np.power(clamp(dot(d, sun_dir)), 180)[..., None] * 5.0
    return sky + horizon + turquoise + sun


def render_board(materials: Iterable[MaterialPBR], maps_by_name: dict[str, dict[str, np.ndarray]],
                 width: int = 720, height: int = 960, phase: float = 0.0,
                 pbr: bool = True) -> np.ndarray:
    materials = list(materials)
    img = _background(width, height, phase)
    cols, rows = 3, 3
    cell_w, cell_h = width / cols, height / rows
    radius = min(cell_w, cell_h) * 0.44
    view = np.array([0.0, 0.0, 1.0])
    key = normalize(np.array([math.sin(phase) * 0.85, 0.72, 0.88]))
    fill = normalize(np.array([-0.85, 0.18, 0.55]))
    rim = normalize(np.array([0.25, 0.55, -0.82]))
    lava = normalize(np.array([0.0, -0.82, 0.48]))
    lights = [
        (key, np.array([1.0, 0.82, 0.58]) * 4.18),
        (fill, np.array([0.42, 0.46, 1.0]) * 0.62),
        (rim, np.array([0.35, 0.65, 0.95]) * 0.72),
        (lava, np.array([1.0, 0.28, 0.035]) * 0.82),
    ]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    for idx, mat in enumerate(materials):
        cx = (idx % cols + 0.5) * cell_w
        cy = (idx // cols + 0.48) * cell_h
        # Ombra/contatto solo nel bbox: niente exp full-frame per ogni materiale.
        sx0, sx1 = int(max(0, cx - radius * 1.35)), int(min(width, cx + radius * 1.35))
        sy0, sy1 = int(max(0, cy + radius * 0.62)), int(min(height, cy + radius * 1.38))
        shadow = np.exp(-(((xx[sy0:sy1, sx0:sx1] - cx) / (radius * 1.12)) ** 2 + ((yy[sy0:sy1, sx0:sx1] - (cy + radius * 1.02)) / (radius * 0.20)) ** 2))
        img[sy0:sy1, sx0:sx1] *= (1.0 - 0.42 * shadow[:, :, None])
        x0, x1 = int(max(0, cx - radius - 2)), int(min(width, cx + radius + 3))
        y0, y1 = int(max(0, cy - radius - 2)), int(min(height, cy + radius + 3))
        ly, lx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
        nx = (lx - cx) / radius
        ny = -(ly - cy) / radius
        r2 = nx * nx + ny * ny
        mask = r2 <= 1.0
        if not np.any(mask):
            continue
        nz = np.sqrt(clamp(1.0 - r2))
        normal = normalize(np.dstack([nx, ny, nz]))
        tangent = normalize(np.dstack([-ny, nx, np.zeros_like(nx)]) + np.array([EPS, 0, 0]))
        bitangent = normalize(np.cross(normal, tangent))
        u = np.arctan2(nx, nz) / (2 * math.pi) + 0.5
        vcoord = np.arccos(clamp(ny, -1, 1)) / math.pi
        if mat.pattern == "waves":
            u = u + phase * 0.018
        maps = maps_by_name[mat.name]
        albedo_srgb = sample_map(maps["albedo"], u, vcoord)
        albedo = srgb_to_linear(albedo_srgb)
        rough = sample_map(maps["roughness"], u, vcoord)[:, :, 0]
        metal = sample_map(maps["metallic"], u, vcoord)[:, :, 0]
        ao = sample_map(maps["ao"], u, vcoord)[:, :, 0]
        emissive_map = sample_map(maps["emissive"], u, vcoord)
        tangent_normal = sample_map(maps["normal"], u, vcoord) * 2.0 - 1.0
        perturbed = normalize(
            tangent * tangent_normal[:, :, 0:1] * mat.normal_scale
            + bitangent * tangent_normal[:, :, 1:2] * mat.normal_scale
            + normal * np.maximum(tangent_normal[:, :, 2:3], 0.08)
        )
        if not pbr:
            # Prima: Lambert piatto, niente mappe/specular/env/layer.
            ndotl = clamp(dot(normal, key))
            color = mat.base_linear * (0.16 + 0.72 * ndotl[:, :, None])
        else:
            color = np.zeros_like(albedo)
            for light_dir, radiance in lights:
                ndotl = clamp(dot(perturbed, light_dir))
                f = brdf(mat, perturbed, np.broadcast_to(light_dir, perturbed.shape),
                         np.broadcast_to(view, perturbed.shape), tangent=tangent,
                         albedo_linear=albedo, roughness_map=rough, metallic_map=metal)
                color += f * radiance * ndotl[:, :, None]
            # Ambiente approssimato con Fresnel/roughness: riflessi veri sul lookdev.
            reflect_dir = 2.0 * dot(perturbed, view)[:, :, None] * perturbed - view
            env = _environment(reflect_dir, phase)
            ndotv = clamp(dot(perturbed, view))
            f0 = mat.f0
            fres = fresnel_schlick(ndotv[:, :, None], f0)
            env_strength = (0.10 + 0.90 * fres) * (1.0 - rough[:, :, None] * 0.72)
            color += env * env_strength * (0.24 + 0.62 * ao[:, :, None]) * (1.0 + 0.85 * metal[:, :, None])
            # Diffuse ambiente molto basso, occluso.
            color += albedo * np.array([0.035, 0.045, 0.085]) * ao[:, :, None] * (1 - metal[:, :, None])
            pulse = 1.0 + (0.16 * math.sin(phase * 2.0) if mat.pattern == "cracks" else 0.0)
            color += srgb_to_linear(emissive_map) * mat.emissive_strength * pulse
            color *= (0.55 + 0.45 * ao[:, :, None])
        # Antialias bordo 1px tramite alpha radiale.
        alpha = clamp((1.0 - np.sqrt(r2)) * radius + 0.5)
        patch = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = patch * (1 - alpha[:, :, None]) + color * alpha[:, :, None]
    return img


def to_uint8(linear_hdr: np.ndarray, exposure: float = 1.28) -> np.ndarray:
    return (linear_to_srgb(aces(linear_hdr * exposure)) * 255 + 0.5).astype(np.uint8)


def image_metrics(rgb_uint8: np.ndarray) -> dict[str, float]:
    img = rgb_uint8.astype(np.float64) / 255.0
    mx = img.max(axis=2)
    mn = img.min(axis=2)
    saturation = float(np.mean(np.where(mx > EPS, (mx - mn) / np.maximum(mx, EPS), 0.0)))
    gray = img.mean(axis=2)
    detail = float((np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0)))) / 2)
    contrast = float(np.std(gray))
    clipping = float(np.mean(np.any(img >= 0.995, axis=2)))
    return {
        "saturazione": saturation,
        "dettaglio_gradiente": detail,
        "contrasto": contrast,
        "clipping_alte_luci": clipping,
    }


# ---------------------------------------------------------------------------
# Export / adapter app gratuite
# ---------------------------------------------------------------------------

def material_to_aion(mat: MaterialPBR) -> dict:
    data = asdict(mat)
    data["openpbr"] = {
        "base_color": list(mat.base_color_srgb),
        "base_metalness": mat.metallic,
        "specular_roughness": mat.roughness,
        "specular_ior": mat.ior,
        "coat_weight": mat.clearcoat,
        "coat_roughness": mat.clearcoat_roughness,
        "fuzz_weight": mat.sheen,
        "fuzz_color": list(mat.sheen_color_srgb),
        "fuzz_roughness": mat.sheen_roughness,
        "subsurface_weight": mat.subsurface,
        "subsurface_color": list(mat.subsurface_color_srgb),
        "emission_color": list(mat.emissive_srgb),
        "emission_luminance": mat.emissive_strength,
        "transmission_weight": mat.transmission,
    }
    data["maps"] = {
        key: f"maps/{mat.name}/{key}.png"
        for key in ("albedo", "roughness", "metallic", "normal", "ao", "emissive", "height", "orm")
    }
    return data


def material_to_gltf(mat: MaterialPBR) -> dict:
    ext: dict[str, dict] = {}
    if mat.clearcoat > 0:
        ext["KHR_materials_clearcoat"] = {
            "clearcoatFactor": mat.clearcoat,
            "clearcoatRoughnessFactor": mat.clearcoat_roughness,
        }
    if mat.sheen > 0:
        ext["KHR_materials_sheen"] = {
            "sheenColorFactor": [float(x * mat.sheen) for x in mat.sheen_color_srgb],
            "sheenRoughnessFactor": mat.sheen_roughness,
        }
    if mat.anisotropy > 0:
        ext["KHR_materials_anisotropy"] = {
            "anisotropyStrength": mat.anisotropy,
            "anisotropyRotation": mat.anisotropy_rotation,
        }
    if abs(mat.ior - 1.5) > 1e-6:
        ext["KHR_materials_ior"] = {"ior": mat.ior}
    if mat.specular != 1.0:
        ext["KHR_materials_specular"] = {"specularFactor": mat.specular}
    if mat.emissive_strength > 1.0:
        ext["KHR_materials_emissive_strength"] = {"emissiveStrength": mat.emissive_strength}
    if mat.transmission > 0:
        ext["KHR_materials_transmission"] = {"transmissionFactor": mat.transmission}
    return {
        "name": mat.name,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*mat.base_color_srgb, 1.0],
            "metallicFactor": mat.metallic,
            "roughnessFactor": mat.roughness,
        },
        "normalTexture": {"index": -1, "scale": mat.normal_scale, "extras": {"aionMap": f"maps/{mat.name}/normal.png"}},
        "occlusionTexture": {"index": -1, "strength": mat.ao_strength, "extras": {"aionMap": f"maps/{mat.name}/ao.png"}},
        "emissiveFactor": list(mat.emissive_srgb),
        "extensions": ext,
        "extras": {
            "aionMaps": material_to_aion(mat)["maps"],
            "aionSubsurface": mat.subsurface,
            "note": "index -1 va sostituito dal loader GLB quando registra le texture",
        },
    }


def export_json(root: Path, materials: Iterable[MaterialPBR] = PRESETS) -> None:
    materials = list(materials)
    (root / "materiali.json").write_text(json.dumps({
        "schema": "aion-materiali-pbr3/1",
        "colorSpace": {"albedo": "sRGB", "emissive": "sRGB", "dataMaps": "linear"},
        "materials": [material_to_aion(m) for m in materials],
        "software": SOFTWARE_REGISTRY,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    gltf_materials = [material_to_gltf(m) for m in materials]
    used = sorted({name for m in gltf_materials for name in m.get("extensions", {})})
    (root / "materiali.gltf.json").write_text(json.dumps({
        "asset": {"version": "2.0", "generator": "AION Materiali PBR 3"},
        "extensionsUsed": used,
        "materials": gltf_materials,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "registro.json").write_text(json.dumps(SOFTWARE_REGISTRY, ensure_ascii=False, indent=2), encoding="utf-8")


def export_materialx(root: Path, materials: Iterable[MaterialPBR] = PRESETS) -> None:
    mtlx = ET.Element("materialx", {"version": "1.39"})
    for mat in materials:
        node = ET.SubElement(mtlx, "open_pbr_surface", {"name": mat.name.replace("-", "_"), "type": "surfaceshader"})
        values = {
            "base_color": ("color3", mat.base_color_srgb),
            "base_metalness": ("float", (mat.metallic,)),
            "specular_roughness": ("float", (mat.roughness,)),
            "specular_ior": ("float", (mat.ior,)),
            "coat_weight": ("float", (mat.clearcoat,)),
            "coat_roughness": ("float", (mat.clearcoat_roughness,)),
            "fuzz_weight": ("float", (mat.sheen,)),
            "fuzz_color": ("color3", mat.sheen_color_srgb),
            "fuzz_roughness": ("float", (mat.sheen_roughness,)),
            "subsurface_weight": ("float", (mat.subsurface,)),
            "emission_color": ("color3", mat.emissive_srgb),
            "emission_luminance": ("float", (mat.emissive_strength,)),
            "transmission_weight": ("float", (mat.transmission,)),
        }
        for key, (typ, vals) in values.items():
            ET.SubElement(node, "input", {
                "name": key,
                "type": typ,
                "value": ", ".join(f"{float(v):.6g}" for v in vals),
            })
        ET.SubElement(mtlx, "surfacematerial", {"name": f"{mat.name.replace('-', '_')}_material", "type": "material"})
    ET.indent(mtlx, space="  ")
    ET.ElementTree(mtlx).write(root / "materiali.mtlx", encoding="utf-8", xml_declaration=True)


def _gd_color(rgb) -> str:
    return f"Color({rgb[0]:.6g}, {rgb[1]:.6g}, {rgb[2]:.6g}, 1.0)"


def export_godot(root: Path, materials: Iterable[MaterialPBR] = PRESETS) -> None:
    lines = [
        "# Generato da AION Materiali PBR 3 — Godot 4 StandardMaterial3D.",
        "# Le texture vanno importate nel progetto e collegate ai path res://aion_pbr3/maps/...",
        "extends RefCounted",
        "",
        "static func crea_materiali() -> Dictionary:",
        "\tvar out := {}",
    ]
    for mat in materials:
        var = mat.name.replace("-", "_")
        lines += [
            f"\tvar {var} := StandardMaterial3D.new()",
            f"\t{var}.resource_name = \"{mat.name}\"",
            f"\t{var}.albedo_color = {_gd_color(mat.base_color_srgb)}",
            f"\t{var}.metallic = {mat.metallic:.6g}",
            f"\t{var}.roughness = {mat.roughness:.6g}",
            f"\t{var}.normal_enabled = true",
            f"\t{var}.normal_scale = {mat.normal_scale:.6g}",
            f"\t{var}.ao_enabled = true",
            f"\t{var}.ao_light_affect = {mat.ao_strength:.6g}",
        ]
        if mat.clearcoat > 0:
            lines += [
                f"\t{var}.clearcoat_enabled = true",
                f"\t{var}.clearcoat = {mat.clearcoat:.6g}",
                f"\t{var}.clearcoat_roughness = {mat.clearcoat_roughness:.6g}",
            ]
        if mat.anisotropy > 0:
            lines += [
                f"\t{var}.anisotropy_enabled = true",
                f"\t{var}.anisotropy = {mat.anisotropy:.6g}",
            ]
        if mat.emissive_strength > 0:
            lines += [
                f"\t{var}.emission_enabled = true",
                f"\t{var}.emission = {_gd_color(mat.emissive_srgb)}",
                f"\t{var}.emission_energy_multiplier = {mat.emissive_strength:.6g}",
            ]
        if mat.subsurface > 0:
            lines += [
                f"\t{var}.subsurf_scatter_enabled = true",
                f"\t{var}.subsurf_scatter_strength = {mat.subsurface:.6g}",
            ]
        lines.append(f"\tout[\"{mat.name}\"] = {var}")
    lines += ["\treturn out", ""]
    (root / "godot_materiali.gd").write_text("\n".join(lines), encoding="utf-8")


def export_blender(root: Path, materials: Iterable[MaterialPBR] = PRESETS) -> None:
    payload = [asdict(m) for m in materials]
    text = '''# Generato da AION Materiali PBR 3 — eseguire dentro Blender (processo esterno GPL).
# Crea materiali Principled BSDF; le mappe PNG possono essere collegate ai nodi immagine.
import bpy

MATERIALI = ''' + repr(payload) + '''


def _set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


for data in MATERIALI:
    mat = bpy.data.materials.get(data["name"]) or bpy.data.materials.new(data["name"])
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = data["base_color_srgb"]
    _set_input(bsdf, ["Base Color"], (*rgb, 1.0))
    _set_input(bsdf, ["Metallic"], data["metallic"])
    _set_input(bsdf, ["Roughness"], data["roughness"])
    _set_input(bsdf, ["IOR"], data["ior"])
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], data["clearcoat"])
    _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], data["clearcoat_roughness"])
    _set_input(bsdf, ["Sheen Weight", "Sheen"], data["sheen"])
    _set_input(bsdf, ["Sheen Roughness"], data["sheen_roughness"])
    _set_input(bsdf, ["Anisotropic", "Anisotropy"], data["anisotropy"])
    _set_input(bsdf, ["Subsurface Weight", "Subsurface"], data["subsurface"])
    _set_input(bsdf, ["Transmission Weight", "Transmission"], data["transmission"])
    _set_input(bsdf, ["Emission Color", "Emission"], (*data["emissive_srgb"], 1.0))
    _set_input(bsdf, ["Emission Strength"], data["emissive_strength"])
'''
    (root / "blender_materiali.py").write_text(text, encoding="utf-8")


def export_all(root: Path, materials: Iterable[MaterialPBR] = PRESETS) -> None:
    root.mkdir(parents=True, exist_ok=True)
    export_json(root, materials)
    export_materialx(root, materials)
    export_godot(root, materials)
    export_blender(root, materials)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="AION Materiali PBR 3")
    parser.add_argument("--out", default=".")
    parser.add_argument("--map-size", type=int, default=128)
    args = parser.parse_args()
    out = Path(args.out)
    maps = {m.name: save_maps(m, out / "maps", args.map_size) for m in PRESETS}
    export_all(out)
    before = to_uint8(render_board(PRESETS, maps, width=540, height=720, pbr=False))
    after = to_uint8(render_board(PRESETS, maps, width=540, height=720, pbr=True))
    Image.fromarray(np.hstack([before, after])).save(out / "prima-dopo.png", optimize=True)
    print(json.dumps({"materiali": len(PRESETS), "prima": image_metrics(before), "dopo": image_metrics(after)}, indent=2))
