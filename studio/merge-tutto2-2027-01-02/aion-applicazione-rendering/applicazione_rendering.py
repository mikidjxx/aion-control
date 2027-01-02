"""AION offscreen renderer basato su wgpu-py (WebGPU nativo).

Uso nel motore:
- nella VM senza GPU usa l'adapter software disponibile (llvmpipe/OpenGL);
- sul PC Windows di Mirko la stessa pipeline WebGPU puo' usare la GPU vera;
- renderizza texture offscreen e restituisce frame RGBA numpy per QA/encode.

wgpu-py e rendercanvas sono BSD-2-Clause. Nessun asset esterno: shader e
scena arena sono originali AION.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

_VENDOR = Path(__file__).resolve().parents[2] / "aion-applicazione-rendering" / "vendor"
if _VENDOR.exists() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

# Bootstrap VM headless: Mesa EGL e' gia' vendorizzata in workspace da
# Tool-Batch1. Senza questo preload wgpu-native non trova libEGL di sistema
# e l'adapter llvmpipe sparisce. Sul PC Windows/GPU vera questi path non
# esistono e WebGPU usa direttamente il driver della scheda.
_WORKSPACE = Path(__file__).resolve().parents[2]
_MESA_DIR = _WORKSPACE / "aion-tool-batch1" / "egl" / "usr" / "lib" / "x86_64-linux-gnu"
_MESA_EGL = _MESA_DIR / "libEGL.so.1.1.0"
_MESA_ICD = _MESA_DIR / "libEGL_mesa.so.0"
if sys.platform.startswith("linux") and _MESA_EGL.exists() and _MESA_ICD.exists():
    _egl_dir = _WORKSPACE / "aion-applicazione-rendering" / "egl"
    _egl_dir.mkdir(parents=True, exist_ok=True)
    _egl_json = _egl_dir / "50_mesa.json"
    _egl_json.write_text(
        json.dumps({"file_format_version": "1.0.0", "ICD": {"library_path": str(_MESA_ICD)}}),
        encoding="utf-8",
    )
    os.environ.setdefault("__EGL_VENDOR_LIBRARY_FILENAMES", str(_egl_json))
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    ctypes.CDLL(str(_MESA_EGL), mode=ctypes.RTLD_GLOBAL)

import wgpu  # noqa: E402

SHADER = r"""
struct Uniforms {
    resolution: vec2f,
    time: f32,
    mode: f32,
}
@group(0) @binding(0) var<uniform> u: Uniforms;

struct VertexOut {
    @builtin(position) position: vec4f,
    @location(0) uv: vec2f,
}

@vertex
fn vs_main(@builtin(vertex_index) index: u32) -> VertexOut {
    var positions = array<vec2f, 3>(
        vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0)
    );
    var out: VertexOut;
    let p = positions[index];
    out.position = vec4f(p, 0.0, 1.0);
    out.uv = p * 0.5 + 0.5;
    return out;
}

fn hash21(p: vec2f) -> f32 {
    let q = fract(p * vec2f(123.34, 456.21));
    let r = q + dot(q, q + 45.32);
    return fract(r.x * r.y);
}

fn noise(p: vec2f) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let v = f * f * (3.0 - 2.0 * f);
    let a = hash21(i);
    let b = hash21(i + vec2f(1.0, 0.0));
    let c = hash21(i + vec2f(0.0, 1.0));
    let d = hash21(i + vec2f(1.0, 1.0));
    return mix(mix(a, b, v.x), mix(c, d, v.x), v.y);
}

fn fbm(p: vec2f) -> f32 {
    var value = 0.0;
    var amp = 0.55;
    var q = p;
    for (var i = 0; i < 4; i++) {
        value += amp * noise(q);
        q = q * 2.03 + vec2f(17.1, 9.2);
        amp *= 0.5;
    }
    return value;
}

fn mask(d: f32, aa: f32) -> f32 {
    return 1.0 - smoothstep(-aa, aa, d);
}

fn ellipse_d(p: vec2f, c: vec2f, r: vec2f) -> f32 {
    return length((p - c) / r) - 1.0;
}

fn capsule_d(p: vec2f, a: vec2f, b: vec2f, r: f32) -> f32 {
    let pa = p - a;
    let ba = b - a;
    let h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - r;
}

fn tri_mask(p: vec2f, a: vec2f, b: vec2f, c: vec2f) -> f32 {
    let d1 = (p.x - b.x) * (a.y - b.y) - (a.x - b.x) * (p.y - b.y);
    let d2 = (p.x - c.x) * (b.y - c.y) - (b.x - c.x) * (p.y - c.y);
    let d3 = (p.x - a.x) * (c.y - a.y) - (c.x - a.x) * (p.y - a.y);
    let inside = ((d1 >= 0.0) && (d2 >= 0.0) && (d3 >= 0.0)) ||
                 ((d1 <= 0.0) && (d2 <= 0.0) && (d3 <= 0.0));
    return select(0.0, 1.0, inside);
}

fn shade(base: vec3f, p: vec2f, c: vec2f, r: vec2f, detail: f32) -> vec3f {
    let local = clamp((p - c) / r, vec2f(-1.0), vec2f(1.0));
    let light = 0.72 + 0.38 * clamp(0.55 - local.x * 0.55 + local.y * 0.45, 0.0, 1.0);
    let grain = mix(1.0, 0.84 + 0.26 * noise(vec2f(p.x * 260.0, p.y * 42.0)) + 0.14 * noise(p * 90.0), detail);
    return base * light * grain;
}

@fragment
fn fs_main(in: VertexOut) -> @location(0) vec4f {
    let detail = u.mode;
    let t = u.time;
    // Camera: unico push-in continuo nei 3 secondi.
    let zoom = mix(1.0, 1.055 - 0.035 * clamp(t / 3.0, 0.0, 1.0), detail);
    var p = vec2f((in.uv.x - 0.5) * 0.5625, in.uv.y - 0.5) / zoom * 1.32;
    p.y += 0.105;
    p.x += detail * 0.006 * sin(t * 0.7);

    // Cielo moderno: gradiente, aurora, stelle, luna.
    var col = mix(vec3f(0.035, 0.025, 0.11), vec3f(0.18, 0.08, 0.34),
                  clamp(p.y + 0.5, 0.0, 1.0));
    if (detail < 0.5) {
        col = mix(vec3f(0.08, 0.07, 0.16), vec3f(0.14, 0.11, 0.24),
                  clamp(p.y + 0.5, 0.0, 1.0));
    }
    let aurora = detail * pow(max(0.0, sin(p.x * 13.0 + t * 0.55 + p.y * 5.0)), 3.0)
        * smoothstep(0.12, 0.42, p.y) * 0.20;
    col += vec3f(0.05, 0.75, 0.62) * aurora;
    let star_grid = vec2f(p.x * 80.0, p.y * 130.0);
    let star_cell = floor(star_grid);
    let star_local = fract(star_grid) - 0.5;
    let star = detail * mask(length(star_local) - 0.10, 0.08) * step(0.975, hash21(star_cell)) * smoothstep(0.05, 0.3, p.y);
    col += vec3f(0.9, 0.95, 1.0) * star;
    let moon_d = length(p - vec2f(0.19, 0.39));
    col += detail * vec3f(1.0, 0.82, 0.45) * 0.20 * exp(-moon_d * 11.0);
    col = mix(col, vec3f(0.98, 0.88, 0.62), mask(moon_d - 0.035, 0.004));

    // Vulcani e colate emissive.
    let volcano_l = mask(abs(p.x + 0.20) - (0.34 - p.y) * 0.52, 0.006)
        * step(-0.02, p.y) * step(p.y, 0.34);
    let volcano_r = mask(abs(p.x - 0.22) - (0.38 - p.y) * 0.48, 0.006)
        * step(-0.02, p.y) * step(p.y, 0.38);
    let rock = shade(vec3f(0.16, 0.10, 0.20), p, vec2f(0.0, 0.16),
                     vec2f(0.3, 0.25), detail);
    col = mix(col, rock, max(volcano_l, volcano_r));
    let lava_channel = detail * pow(max(0.0, 1.0 - abs(sin(p.x * 58.0 + fbm(p * 9.0) * 7.0))), 8.0)
        * max(volcano_l, volcano_r) * (0.65 + 0.35 * sin(t * 3.0 + p.y * 18.0));
    col += vec3f(1.0, 0.28, 0.03) * lava_channel * 0.75;

    // Tribune e pubblico mostruoso istanziato nello shader.
    let tribune = mask(abs(p.y - 0.075) - 0.085, 0.004) * mask(abs(p.x) - 0.285, 0.004);
    col = mix(col, shade(vec3f(0.13, 0.08, 0.24), p, vec2f(0.0, 0.08),
                         vec2f(0.3, 0.1), detail), tribune);
    if (detail > 0.5) {
        let grid = vec2f(p.x * 36.0, (p.y + 0.008 * sin(t * 5.0 + p.x * 30.0)) * 58.0);
        let cell = floor(grid);
        let local = fract(grid) - 0.5;
        let dotm = mask(length(local * vec2f(1.0, 1.35)) - 0.24, 0.08) * tribune;
        let h = hash21(cell);
        var crowd = vec3f(0.25 + 0.65 * h, 0.35 + 0.45 * fract(h * 7.0),
                          0.95 - 0.55 * h);
        crowd *= 0.72 + 0.38 * noise(p * 80.0);
        col = mix(col, crowd * 0.58, dotm * 0.36);
    }

    // Fossato turchese con onde e riflessi.
    let moat_d = ellipse_d(p, vec2f(0.0, -0.055), vec2f(0.305, 0.105));
    let waves = 0.5 + 0.5 * sin(p.x * 95.0 + t * 4.0 + sin(p.y * 80.0) * 2.0);
    var water = mix(vec3f(0.0, 0.42, 0.52), vec3f(0.05, 0.95, 0.88),
                    detail * waves * 0.55 + 0.18);
    water += detail * vec3f(0.5, 0.9, 0.8) * pow(waves, 8.0) * 0.35;
    col = mix(col, water, mask(moat_d, 0.012));

    // Esattamente una pinna di megalodonte.
    let fin_x = -0.205 + detail * 0.018 * sin(t * 0.9);
    let fin = tri_mask(p, vec2f(fin_x - 0.035, -0.055),
                       vec2f(fin_x + 0.012, 0.035), vec2f(fin_x + 0.045, -0.055));
    col = mix(col, shade(vec3f(0.08, 0.22, 0.32), p, vec2f(fin_x, -0.02),
                         vec2f(0.05, 0.07), detail), fin);

    // Piattaforma prospettica: anelli, raggi, basalto e crepe lava.
    let platform_d = ellipse_d(p, vec2f(0.0, -0.235), vec2f(0.295, 0.255));
    let platform_m = mask(platform_d, 0.010);
    let radial = length(vec2f(p.x / 0.295, (p.y + 0.235) / 0.255));
    let rings = pow(max(0.0, sin(radial * 34.0)), 12.0);
    let rays = pow(max(0.0, sin(atan2(p.y + 0.235, p.x) * 18.0)), 16.0);
    var floor_col = shade(vec3f(0.13, 0.10, 0.17), p, vec2f(0.0, -0.24),
                          vec2f(0.3, 0.26), detail);
    floor_col += detail * vec3f(0.95, 0.62, 0.12) * rings * 0.10;
    floor_col += detail * vec3f(0.35, 0.22, 0.55) * rays * 0.16;
    let cracks = detail * pow(max(0.0, 1.0 - abs(fbm(p * 15.0 + vec2f(3.0, 8.0)) - 0.52) * 9.0), 5.0);
    floor_col += vec3f(1.0, 0.30, 0.02) * cracks * (0.55 + 0.30 * sin(t * 4.0));
    col = mix(col, floor_col, platform_m);
    let gold_ring = detail * pow(max(0.0, 1.0 - abs(radial - 0.88) * 24.0), 3.0);
    col += vec3f(1.0, 0.68, 0.10) * gold_ring * platform_m * 0.55;

    // Ombre di contatto.
    let shadow_a = mask(ellipse_d(p, vec2f(-0.155, -0.365), vec2f(0.095, 0.025)), 0.25);
    let shadow_r = mask(ellipse_d(p, vec2f(0.155, -0.365), vec2f(0.155, 0.032)), 0.25);
    col *= 1.0 - 0.42 * max(shadow_a, shadow_r);

    let bob_a = detail * 0.008 * sin(t * 5.2);
    let bob_r = detail * 0.006 * sin(t * 4.1 + 1.4);

    // Rivale gorilla gigante originale, destra, altezza design 0.620.
    let rc = vec2f(0.155, -0.035 + bob_r);
    let arm_r1 = mask(capsule_d(p, rc + vec2f(-0.105, 0.10),
                                rc + vec2f(-0.165, -0.20), 0.045), 0.010);
    let arm_r2 = mask(capsule_d(p, rc + vec2f(0.105, 0.10),
                                rc + vec2f(0.170, -0.17), 0.045), 0.010);
    let leg_r1 = mask(capsule_d(p, rc + vec2f(-0.065, -0.20),
                                rc + vec2f(-0.085, -0.335), 0.052), 0.010);
    let leg_r2 = mask(capsule_d(p, rc + vec2f(0.065, -0.20),
                                rc + vec2f(0.090, -0.335), 0.052), 0.010);
    let fur = shade(vec3f(0.30, 0.17, 0.10), p, rc, vec2f(0.16, 0.27), detail);
    col = mix(col, fur, max(max(arm_r1, arm_r2), max(leg_r1, leg_r2)));
    let body_r_d = ellipse_d(p, rc, vec2f(0.145, 0.235));
    col = mix(col, fur, mask(body_r_d, 0.012));
    let chest_d = ellipse_d(p, rc + vec2f(0.0, -0.025), vec2f(0.082, 0.145));
    col = mix(col, shade(vec3f(0.72, 0.48, 0.30), p, rc,
                         vec2f(0.1, 0.16), detail), mask(chest_d, 0.015));
    let head_r_c = rc + vec2f(0.0, 0.275);
    let head_r_d = ellipse_d(p, head_r_c, vec2f(0.112, 0.105));
    col = mix(col, fur, mask(head_r_d, 0.012));
    let muzzle_r_d = ellipse_d(p, head_r_c + vec2f(0.0, -0.045), vec2f(0.070, 0.045));
    col = mix(col, shade(vec3f(0.66, 0.43, 0.28), p, head_r_c,
                         vec2f(0.08, 0.06), detail), mask(muzzle_r_d, 0.015));
    // Occhio anatomico destro = lato sinistro per chi guarda: rosso.
    let eye_red_c = head_r_c + vec2f(-0.038, 0.025);
    let eye_red_d = length(p - eye_red_c) - 0.011;
    col += detail * vec3f(1.0, 0.05, 0.02) * 0.55 *
        exp(-length(p - eye_red_c) * 34.0) * (0.75 + 0.25 * sin(t * 7.0));
    col = mix(col, vec3f(1.0, 0.08, 0.03), mask(eye_red_d, 0.004));
    // Occhio anatomico sinistro mancante: cicatrice chiusa.
    let scar = mask(capsule_d(p, head_r_c + vec2f(0.025, 0.040),
                              head_r_c + vec2f(0.052, 0.012), 0.004), 0.004);
    col = mix(col, vec3f(0.12, 0.05, 0.04), scar);
    let mouth_r = mask(capsule_d(p, head_r_c + vec2f(-0.035, -0.058),
                                 head_r_c + vec2f(0.035, -0.058), 0.005), 0.004);
    col = mix(col, vec3f(0.10, 0.03, 0.03), mouth_r);
    let fang_r = tri_mask(p, head_r_c + vec2f(-0.030, -0.058),
                          head_r_c + vec2f(-0.018, -0.058),
                          head_r_c + vec2f(-0.024, -0.092));
    col = mix(col, vec3f(0.96, 0.92, 0.82), fang_r);
    let brow_r = mask(capsule_d(p, head_r_c + vec2f(-0.062, 0.055),
                                head_r_c + vec2f(0.055, 0.048), 0.009), 0.006);
    col = mix(col, vec3f(0.16, 0.08, 0.05), brow_r);
    let nostril_r = max(mask(length(p - (head_r_c + vec2f(-0.018, -0.030))) - 0.006, 0.003),
                        mask(length(p - (head_r_c + vec2f(0.018, -0.030))) - 0.006, 0.003));
    col = mix(col, vec3f(0.12, 0.05, 0.04), nostril_r);
    let hands_r = max(mask(ellipse_d(p, rc + vec2f(-0.170, -0.215), vec2f(0.045, 0.055)), 0.012),
                      mask(ellipse_d(p, rc + vec2f(0.175, -0.185), vec2f(0.045, 0.055)), 0.012));
    col = mix(col, shade(vec3f(0.42, 0.25, 0.15), p, rc, vec2f(0.2, 0.25), detail), hands_r);

    // Aion sinistra, altezza design 0.384: rapporto 0.620/0.384 = 1.615.
    let ac = vec2f(-0.155, -0.185 + bob_a);
    let arm_a1 = mask(capsule_d(p, ac + vec2f(-0.055, 0.055),
                                ac + vec2f(-0.105, -0.075), 0.026), 0.010);
    let arm_a2 = mask(capsule_d(p, ac + vec2f(0.055, 0.055),
                                ac + vec2f(0.105, -0.045 + detail * 0.025 * sin(t * 5.2)), 0.026), 0.010);
    let leg_a1 = mask(capsule_d(p, ac + vec2f(-0.035, -0.115),
                                ac + vec2f(-0.045, -0.185), 0.030), 0.010);
    let leg_a2 = mask(capsule_d(p, ac + vec2f(0.035, -0.115),
                                ac + vec2f(0.050, -0.185), 0.030), 0.010);
    let tux = shade(vec3f(0.025, 0.035, 0.10), p, ac, vec2f(0.09, 0.15), detail);
    col = mix(col, tux, max(max(arm_a1, arm_a2), max(leg_a1, leg_a2)));
    let body_a_d = ellipse_d(p, ac, vec2f(0.082, 0.128));
    col = mix(col, tux, mask(body_a_d, 0.012));
    let shirt_d = ellipse_d(p, ac + vec2f(0.0, 0.015), vec2f(0.035, 0.075));
    col = mix(col, shade(vec3f(0.92, 0.90, 0.84), p, ac,
                         vec2f(0.05, 0.09), detail), mask(shirt_d, 0.015));
    let tie = tri_mask(p, ac + vec2f(-0.016, 0.075), ac + vec2f(0.016, 0.075),
                       ac + vec2f(0.0, -0.038));
    col = mix(col, vec3f(1.0, 0.66, 0.08), tie);

    let head_a_c = ac + vec2f(0.0, 0.170);
    // Criniera leone dorata a ciocche angolari.
    let mq = (p - head_a_c) / vec2f(1.12, 1.0);
    let ang = atan2(mq.y, mq.x);
    let mane_r = 0.092 + detail * 0.002 * sin(ang * 24.0 + t * 1.5);
    let mane_m = mask(length(mq) - mane_r, 0.008);
    var mane = shade(vec3f(0.82, 0.42, 0.06), p, head_a_c,
                     vec2f(0.11, 0.11), detail);
    mane *= mix(1.0, 0.82 + 0.30 * noise(vec2f(ang * 7.0, length(mq) * 35.0)), detail);
    col = mix(col, mane, mane_m);
    // Testa squalo grigio-blu profondo, via ciano.
    let head_a_d = ellipse_d(p, head_a_c, vec2f(0.068, 0.078));
    col = mix(col, shade(vec3f(0.16, 0.30, 0.42), p, head_a_c,
                         vec2f(0.075, 0.085), detail), mask(head_a_d, 0.012));
    let snout_d = ellipse_d(p, head_a_c + vec2f(0.0, -0.035), vec2f(0.052, 0.034));
    col = mix(col, shade(vec3f(0.42, 0.58, 0.66), p, head_a_c,
                         vec2f(0.06, 0.045), detail), mask(snout_d, 0.015));
    let eye_a1 = mask(length(p - (head_a_c + vec2f(-0.026, 0.018))) - 0.008, 0.003);
    let eye_a2 = mask(length(p - (head_a_c + vec2f(0.026, 0.018))) - 0.008, 0.003);
    col = mix(col, vec3f(1.0, 0.62, 0.08), max(eye_a1, eye_a2));
    let mouth_a = mask(capsule_d(p, head_a_c + vec2f(-0.034, -0.048),
                                 head_a_c + vec2f(0.034, -0.048), 0.004), 0.003);
    col = mix(col, vec3f(0.08, 0.03, 0.05), mouth_a);
    // Esattamente un dente oro.
    let tooth = tri_mask(p, head_a_c + vec2f(0.012, -0.049),
                         head_a_c + vec2f(0.026, -0.049),
                         head_a_c + vec2f(0.019, -0.082));
    col = mix(col, vec3f(1.0, 0.72, 0.05), tooth);
    let gill_a = mask(capsule_d(p, head_a_c + vec2f(-0.052, 0.010),
                                head_a_c + vec2f(-0.046, -0.035), 0.003), 0.003);
    col = mix(col, vec3f(0.05, 0.12, 0.20), gill_a);
    let hands_a = max(mask(length(p - (ac + vec2f(-0.108, -0.082))) - 0.024, 0.006),
                      mask(length(p - (ac + vec2f(0.108, -0.052 + detail * 0.025 * sin(t * 5.2)))) - 0.024, 0.006));
    col = mix(col, shade(vec3f(0.16, 0.30, 0.42), p, ac, vec2f(0.12, 0.12), detail), hands_a);

    // Anelli ruggito dorati e braci salenti.
    if (detail > 0.5) {
        let mouth = head_a_c + vec2f(0.055, -0.045);
        for (var i = 0; i < 3; i++) {
            let phase = fract(t * 0.48 + f32(i) / 3.0);
            let ring = pow(max(0.0, 1.0 - abs(length(p - mouth) - phase * 0.19) * 55.0), 2.0);
            col += vec3f(1.0, 0.62, 0.08) * ring * (1.0 - phase) * 0.55;
        }
        let ember_grid = vec2f(p.x * 24.0, p.y * 17.0 - t * 1.35);
        let ember_cell = floor(ember_grid);
        let ember_local = fract(ember_grid) - 0.5;
        let ember = mask(length(ember_local) - 0.055, 0.05) *
            step(0.82, hash21(ember_cell)) * smoothstep(0.28, -0.35, p.y);
        col += vec3f(1.0, 0.42, 0.05) * ember * 0.85;
    }

    if (detail > 0.5) {
        col *= 0.96 + 0.08 * noise(p * 230.0);
    }
    // Grade cinematografico solo nella versione moderna.
    if (detail > 0.5) {
        let luma = dot(col, vec3f(0.2126, 0.7152, 0.0722));
        col = mix(vec3f(luma), col, 1.28);
        col = pow(clamp(col, vec3f(0.0), vec3f(1.0)), vec3f(0.86));
        let vignette = 1.0 - 0.28 * pow(length(vec2f(p.x * 1.5, p.y)), 2.0);
        col *= vignette;
    }
    return vec4f(clamp(col, vec3f(0.0), vec3f(1.0)), 1.0);
}
"""


class AionWgpuRenderer:
    """Renderer offscreen riutilizzabile dal motore AION."""

    def __init__(self, width: int = 540, height: int = 960):
        self.width = int(width)
        self.height = int(height)
        self.adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        if self.adapter is None:
            raise RuntimeError("Nessun adapter WebGPU disponibile")
        self.adapter_info = dict(self.adapter.info)
        self.device = self.adapter.request_device_sync()
        self.queue = self.device.queue
        self.format = wgpu.TextureFormat.rgba8unorm
        self.texture = self.device.create_texture(
            label="aion-render-target",
            size=(self.width, self.height, 1),
            format=self.format,
            usage=wgpu.TextureUsage.RENDER_ATTACHMENT | wgpu.TextureUsage.COPY_SRC,
        )
        self.bytes_per_row = ((self.width * 4 + 255) // 256) * 256
        self.readback = self.device.create_buffer(
            label="aion-readback",
            size=self.bytes_per_row * self.height,
            usage=wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.MAP_READ,
        )
        self.uniform = self.device.create_buffer(
            label="aion-uniforms",
            size=16,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        bind_layout = self.device.create_bind_group_layout(
            label="aion-bind-layout",
            entries=[{
                "binding": 0,
                "visibility": wgpu.ShaderStage.FRAGMENT,
                "buffer": {"type": wgpu.BufferBindingType.uniform},
            }],
        )
        self.bind_group = self.device.create_bind_group(
            label="aion-bind-group",
            layout=bind_layout,
            entries=[{"binding": 0, "resource": {"buffer": self.uniform, "offset": 0, "size": 16}}],
        )
        shader = self.device.create_shader_module(label="aion-arena-wgsl", code=SHADER)
        self.pipeline = self.device.create_render_pipeline(
            label="aion-arena-pipeline",
            layout=self.device.create_pipeline_layout(bind_group_layouts=[bind_layout]),
            vertex={"module": shader, "entry_point": "vs_main", "buffers": []},
            primitive={
                "topology": wgpu.PrimitiveTopology.triangle_list,
                "front_face": wgpu.FrontFace.ccw,
                "cull_mode": wgpu.CullMode.none,
            },
            fragment={
                "module": shader,
                "entry_point": "fs_main",
                "targets": [{"format": self.format}],
            },
        )

    def render(self, time_s: float, mode: int = 1) -> tuple[np.ndarray, float]:
        """Renderizza un frame; mode 0=flat prima, mode 1=moderno dopo."""
        started = time.perf_counter()
        uniforms = np.array([self.width, self.height, float(time_s), float(mode)], dtype=np.float32)
        self.queue.write_buffer(self.uniform, 0, uniforms, 0, uniforms.nbytes)
        encoder = self.device.create_command_encoder(label="aion-frame")
        render_pass = encoder.begin_render_pass(
            label="aion-arena-pass",
            color_attachments=[{
                "view": self.texture.create_view(),
                "clear_value": (0.02, 0.01, 0.06, 1.0),
                "load_op": wgpu.LoadOp.clear,
                "store_op": wgpu.StoreOp.store,
            }],
        )
        render_pass.set_pipeline(self.pipeline)
        render_pass.set_bind_group(0, self.bind_group)
        render_pass.draw(3, 1, 0, 0)
        render_pass.end()
        encoder.copy_texture_to_buffer(
            {"texture": self.texture, "mip_level": 0, "origin": (0, 0, 0)},
            {
                "buffer": self.readback,
                "offset": 0,
                "bytes_per_row": self.bytes_per_row,
                "rows_per_image": self.height,
            },
            (self.width, self.height, 1),
        )
        self.queue.submit([encoder.finish()])
        self.readback.map_sync(wgpu.MapMode.READ)
        raw = self.readback.read_mapped()
        self.readback.unmap()
        padded = np.frombuffer(raw, dtype=np.uint8).reshape(self.height, self.bytes_per_row)
        frame = padded[:, : self.width * 4].reshape(self.height, self.width, 4).copy()
        return frame, (time.perf_counter() - started) * 1000.0
