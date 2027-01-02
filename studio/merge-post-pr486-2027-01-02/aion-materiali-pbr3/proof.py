#!/usr/bin/env python3
"""Proof + gate Materiali PBR 3. Genera immagini, video, export e report."""
from __future__ import annotations

import json
import math
import subprocess
import wave
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from materiali_pbr3 import (
    PRESETS,
    SOFTWARE_REGISTRY,
    brdf,
    export_all,
    fresnel_schlick,
    hemispherical_reflectance,
    image_metrics,
    render_board,
    save_maps,
    to_uint8,
)

ROOT = Path(__file__).resolve().parent
BENCH = {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155}
MONITOR_DETAIL = 0.025


def luminance(rgb) -> float:
    return float(np.dot(np.asarray(rgb, dtype=float), [0.2126, 0.7152, 0.0722]))


def seam_ratio(arr: np.ndarray) -> float:
    gray = arr.mean(axis=2) if arr.ndim == 3 else arr
    internal = (np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0)))) / 2
    seam = (np.mean(np.abs(gray[:, 0] - gray[:, -1])) + np.mean(np.abs(gray[0, :] - gray[-1, :]))) / 2
    return float(seam / max(internal, 1e-9))


def make_audio(path: Path, seconds: float = 2.0, rate: int = 48000) -> None:
    t = np.arange(int(seconds * rate)) / rate
    sweep = np.sin(2 * math.pi * (180 + 520 * t / seconds) * t)
    chime = np.sin(2 * math.pi * 880 * t) * np.exp(-2.2 * t) + np.sin(2 * math.pi * 1320 * t) * np.exp(-3.0 * t)
    rng = np.random.default_rng(20270102)
    noise = rng.normal(0, 1, len(t))
    noise = np.convolve(noise, np.ones(96) / 96, mode="same")
    env = np.sin(math.pi * t / seconds) ** 1.5
    mono = (0.34 * sweep + 0.30 * chime + 0.55 * noise) * env
    mono /= max(np.max(np.abs(mono)), 1e-9)
    stereo = np.stack([mono * 0.92, mono], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm.tobytes())


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    maps = {m.name: save_maps(m, ROOT / "maps", 128) for m in PRESETS}
    export_all(ROOT)

    before = to_uint8(render_board(PRESETS, maps, width=540, height=720, pbr=False))
    after = to_uint8(render_board(PRESETS, maps, width=540, height=720, pbr=True))
    Image.fromarray(np.hstack([before, after])).save(ROOT / "prima-dopo.png", optimize=True)
    metrics_before = image_metrics(before)
    metrics_after = image_metrics(after)

    # Video: luce orbitale, acqua/lava animate dai parametri di fase.
    frames: list[np.ndarray] = []
    for i in range(18):
        phase = i / 17 * 2.4
        frames.append(to_uint8(render_board(PRESETS, maps, width=360, height=480, phase=phase, pbr=True)))
    contact = np.vstack([
        np.hstack([frames[0], frames[6]]),
        np.hstack([frames[12], frames[17]]),
    ])
    Image.fromarray(contact).save(ROOT / "contact.png", optimize=True)
    motion = [float(np.mean(np.abs(frames[i].astype(float) - frames[i - 1].astype(float)))) for i in range(1, len(frames))]
    frozen = int(sum(1 for value in motion if value < 0.05))

    raw_video = ROOT / "proof-senza-audio.mp4"
    audio = ROOT / "proof-audio.wav"
    make_audio(audio)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "360x480", "-r", "12",
            "-i", "-", "-i", str(audio),
            "-filter:a", "loudnorm=I=-14:TP=-1.5:LRA=7",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(raw_video),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None
    for frame in frames:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg encode fallito")
    final_video = ROOT / "proof-1_5s.mp4"
    raw_video.replace(final_video)
    audio.unlink(missing_ok=True)

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,avg_frame_rate,nb_frames:format=duration",
        "-of", "json", str(final_video),
    ], text=True))
    video_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in probe["streams"])

    # Fisica BRDF.
    dielectric = next(m for m in PRESETS if m.name == "pelle-squalo-aion")
    f_normal = float(fresnel_schlick(1.0, np.array([0.04]))[0])
    f_grazing = float(fresnel_schlick(0.03, np.array([0.04]))[0])
    energy = {
        m.name: {
            "vista_0": hemispherical_reflectance(m, 0, 128, 128),
            "vista_60": hemispherical_reflectance(m, 60, 128, 128),
        }
        for m in PRESETS
    }
    max_energy = max(max(v.values()) for v in energy.values())

    n = np.array([0.0, 0.0, 1.0])
    tangent = np.array([1.0, 0.0, 0.0])
    view = np.array([0.45, 0.0, math.sqrt(1 - 0.45 ** 2)])
    light = np.array([-0.45, 0.0, math.sqrt(1 - 0.45 ** 2)])
    gold = next(m for m in PRESETS if m.name == "dente-oro")
    rough_peak = luminance(brdf(replace(gold, roughness=0.08, anisotropy=0), n, light, view, tangent))
    rough_broad = luminance(brdf(replace(gold, roughness=0.85, anisotropy=0), n, light, view, tangent))
    # Larghezza lobo: risposta fuori specchio rispetto al picco.
    off_light = np.array([-0.10, 0.35, math.sqrt(1 - 0.10 ** 2 - 0.35 ** 2)])
    off_light /= np.linalg.norm(off_light)
    sharp_ratio = luminance(brdf(replace(gold, roughness=0.08, anisotropy=0), n, off_light, view, tangent)) / max(rough_peak, 1e-9)
    broad_ratio = luminance(brdf(replace(gold, roughness=0.85, anisotropy=0), n, off_light, view, tangent)) / max(rough_broad, 1e-9)

    # Clearcoat si misura su base rugosa: su acqua liscia il lobo base maschera il coat.
    coat_mat = next(m for m in PRESETS if m.name == "pelle-squalo-aion")
    coat_on = luminance(brdf(coat_mat, n, light, view, tangent))
    coat_off = luminance(brdf(replace(coat_mat, clearcoat=0), n, light, view, tangent))
    smoking = next(m for m in PRESETS if m.name == "smoking-battaglia")
    # Charlie sheen picca con half-vector obliquo (fibre grazing), non H=N.
    grazing_view = np.array([0.92, 0.0, math.sqrt(1 - 0.92 ** 2)])
    grazing_light = np.array([0.72, 0.38, math.sqrt(1 - 0.72 ** 2 - 0.38 ** 2)])
    sheen_on = luminance(brdf(smoking, n, grazing_light, grazing_view, tangent))
    sheen_off = luminance(brdf(replace(smoking, sheen=0), n, grazing_light, grazing_view, tangent))
    mane = next(m for m in PRESETS if m.name == "criniera-oro")
    # Half-vector con componente tangente: ruotare la tangente deve cambiare il lobo.
    aniso_view = np.array([0.20, 0.0, math.sqrt(1 - 0.20 ** 2)])
    aniso_light = np.array([0.72, 0.0, math.sqrt(1 - 0.72 ** 2)])
    aniso_a = luminance(brdf(mane, n, aniso_light, aniso_view, np.array([1.0, 0.0, 0.0])))
    aniso_b = luminance(brdf(mane, n, aniso_light, aniso_view, np.array([0.0, 1.0, 0.0])))
    aniso_delta = abs(aniso_a - aniso_b) / max(aniso_a, aniso_b, 1e-9)

    # Mappe/export.
    map_files = sorted((ROOT / "maps").glob("*/*.png"))
    map_ranges_ok = all(
        np.isfinite(arr).all() and float(arr.min()) >= 0 and float(arr.max()) <= 1
        for material_maps in maps.values() for arr in material_maps.values()
    )
    seam_values = {
        m.name: seam_ratio(maps[m.name]["height"])
        for m in PRESETS if m.name != "occhio-rosso-rivale"  # iride centrata, non tile
    }
    aion_json = json.loads((ROOT / "materiali.json").read_text(encoding="utf-8"))
    gltf_json = json.loads((ROOT / "materiali.gltf.json").read_text(encoding="utf-8"))
    ET.parse(ROOT / "materiali.mtlx")
    compile((ROOT / "blender_materiali.py").read_text(encoding="utf-8"), "blender_materiali.py", "exec")
    godot_text = (ROOT / "godot_materiali.gd").read_text(encoding="utf-8")
    validation_errors = [error for m in PRESETS for error in m.validate()]

    criteria = {
        "preset_validi_9": len(PRESETS) == 9 and not validation_errors,
        "mappe_72_range_ok": len(map_files) == 72 and map_ranges_ok,
        "seam_tileable_max_le_1_50": max(seam_values.values()) <= 1.50,
        "fresnel_dielettrico": abs(f_normal - 0.04) < 0.002 and f_grazing > 0.80,
        "energia_emisferica_le_1_05": max_energy <= 1.05,
        "roughness_picco_e_larghezza": rough_peak > rough_broad and broad_ratio > sharp_ratio,
        "clearcoat_secondo_lobo": coat_on > coat_off * 1.03,
        "sheen_grazing": sheen_on > sheen_off * 1.03,
        "anisotropia_direzionale": aniso_delta > 0.03,
        "export_json_gltf_materialx": (
            len(aion_json["materials"]) == 9
            and len(gltf_json["materials"]) == 9
            and "KHR_materials_clearcoat" in gltf_json["extensionsUsed"]
            and "KHR_materials_sheen" in gltf_json["extensionsUsed"]
            and "KHR_materials_anisotropy" in gltf_json["extensionsUsed"]
        ),
        "adapter_godot_blender": godot_text.count("StandardMaterial3D.new()") == 9,
        "dettaglio_migliora_4x": metrics_after["dettaglio_gradiente"] >= metrics_before["dettaglio_gradiente"] * 4,
        "saturazione_benchmark": metrics_after["saturazione"] >= BENCH["saturazione"],
        "clipping_sotto_8pct": metrics_after["clipping_alte_luci"] < 0.08,
        "video_18_frame_audio_frozen0": (
            int(video_stream.get("nb_frames", 0)) == 18 and has_audio and frozen == 0
        ),
    }
    benchmark = {
        "saturazione": metrics_after["saturazione"] >= BENCH["saturazione"],
        "contrasto": metrics_after["contrasto"] >= BENCH["contrasto"],
        "dettaglio_soglia_monitor": metrics_after["dettaglio_gradiente"] >= MONITOR_DETAIL,
        "dettaglio_benchmark_pieno": metrics_after["dettaglio_gradiente"] >= BENCH["dettaglio_gradiente"],
    }
    gate = {
        "task": "MaterialiPBR3",
        "stato_integrazione": "PASS" if all(criteria.values()) else "FAIL",
        "criteri": criteria,
        "benchmark_mecha_cat": benchmark,
        "metriche_prima": metrics_before,
        "metriche_dopo": metrics_after,
        "benchmark_valori": BENCH,
        "dettaglio_ratio": metrics_after["dettaglio_gradiente"] / max(metrics_before["dettaglio_gradiente"], 1e-9),
        "fisica": {
            "fresnel_normale": f_normal,
            "fresnel_grazing": f_grazing,
            "energia_max": max_energy,
            "energia_per_materiale": energy,
            "roughness_picco_liscio": rough_peak,
            "roughness_picco_rugoso": rough_broad,
            "lobo_ratio_liscio": sharp_ratio,
            "lobo_ratio_rugoso": broad_ratio,
            "clearcoat_on_off": [coat_on, coat_off],
            "sheen_on_off_grazing": [sheen_on, sheen_off],
            "anisotropia_delta_relativo": aniso_delta,
        },
        "mappe": {"file_png": len(map_files), "seam_ratio": seam_values, "seam_max": max(seam_values.values())},
        "video": {
            "durata_s": float(probe["format"]["duration"]),
            "width": video_stream["width"],
            "height": video_stream["height"],
            "fps": video_stream["avg_frame_rate"],
            "frame": int(video_stream.get("nb_frames", 0)),
            "audio": has_audio,
            "motion_medio": float(np.mean(motion)),
            "frozen": frozen,
            "audio_target": "loudnorm -14 LUFS / TP -1.5 dB (target ffmpeg, non misura indipendente)",
        },
        "software": SOFTWARE_REGISTRY,
        "gap": [
            "lookdev su sfere, non ancora applicato a sculpt/GLB v004 in Godot/Blender",
            "trasmissione acqua solo parametro export + riflesso lookdev, niente rifrazione volumetrica nel renderer CPU",
            "dettaglio pixel sotto benchmark pieno finché geometria/acting non salgono",
        ],
    }
    (ROOT / "gate.json").write_text(json.dumps(gate, ensure_ascii=False, indent=2), encoding="utf-8")

    report = f"""# Materiali PBR 3 — software/app materiali dentro AION

## Cosa è stato aggiunto
Modulo originale `materiali_pbr3.py`: app interna materiali con 9 preset
AION/arena, BRDF a strati (diffuse Burley, GGX anisotropo, clearcoat, sheen
Charlie, subsurface wrap), mappe procedurali tileable, renderer lookdev CPU,
validazione fisica ed exporter.

Ordine griglia prima/dopo: pelle squalo Aion, criniera oro, dente oro;
smoking battaglia, pelo gorilla rivale, petto rivale; basalto/lava, acqua
turchese, occhio rosso rivale.

## Software/app gratuiti integrati come adapter
- AION Materiali PBR 3: modulo interno, NumPy BSD-3 + Pillow HPND.
- Material Maker: MIT editor, import mappe; licenza singoli materiali community da verificare.
- Godot StandardMaterial3D/ORM: MIT, export `godot_materiali.gd`.
- Blender Principled BSDF: GPL processo esterno separato, export `blender_materiali.py`.
- MaterialX/OpenPBR: Apache-2.0/variante con notice, export `materiali.mtlx` + parametri JSON.
- glTF 2.0 + KHR clearcoat/sheen/anisotropy/ior/specular/emissive-strength/transmission: export `materiali.gltf.json`.
- three.js MIT / Babylon.js Apache-2.0: parametri glTF per preview/runner PC.

Nessun codice/asset proprietario copiato, niente carta, zero spend, nessun merge.

## Misure
- Dettaglio gradiente {metrics_before['dettaglio_gradiente']:.4f} → {metrics_after['dettaglio_gradiente']:.4f} (**{gate['dettaglio_ratio']:.2f}×**)
- Saturazione {metrics_after['saturazione']:.3f} (benchmark Mecha Cat {BENCH['saturazione']})
- Contrasto {metrics_after['contrasto']:.3f} (benchmark {BENCH['contrasto']})
- Clipping alte luci {metrics_after['clipping_alte_luci'] * 100:.2f}%
- Mappe: {len(map_files)} PNG (9 materiali × albedo/roughness/metallic/normal/AO/emissive/height/ORM), seam max {max(seam_values.values()):.3f}
- Energia emisferica max {max_energy:.3f} (gate ≤1.05)
- Fresnel dielettrico normale {f_normal:.3f}, grazing {f_grazing:.3f}
- Video proof {gate['video']['durata_s']:.2f}s, {gate['video']['frame']} frame nativi 12fps, frozen {frozen}, audio loudnorm target -14 LUFS

## Gate
Integrazione/fisica/export: **{gate['stato_integrazione']}** ({sum(criteria.values())}/{len(criteria)} criteri).
Benchmark pixel: saturazione {'PASS' if benchmark['saturazione'] else 'FAIL'},
contrasto {'PASS' if benchmark['contrasto'] else 'FAIL'},
dettaglio soglia monitor {'PASS' if benchmark['dettaglio_soglia_monitor'] else 'FAIL'},
dettaglio benchmark pieno {'PASS' if benchmark['dettaglio_benchmark_pieno'] else 'FAIL'}.

## Gap onesto
Lookdev su sfere: prova materiali veri e misurati, non sculpt/acting film-3D.
Monitor semantico resta FAIL finché questi materiali non sono applicati a
GLB sculpt/strand in Godot/Blender e dettaglio in scena non sale.
Trasmissione acqua è parametro export + riflesso lookdev; rifrazione/volume
veri vanno nel renderer Godot/Blender/hero. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report + export testuali;
mappe PNG rigenerabili o fuori repo.
"""
    (ROOT / "report.md").write_text(report, encoding="utf-8")
    (ROOT / "requirements.txt").write_text("numpy\nPillow\n", encoding="utf-8")
    print(json.dumps({
        "stato": gate["stato_integrazione"],
        "criteri": f"{sum(criteria.values())}/{len(criteria)}",
        "benchmark": benchmark,
        "prima": metrics_before,
        "dopo": metrics_after,
        "energia_max": max_energy,
        "video": gate["video"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
