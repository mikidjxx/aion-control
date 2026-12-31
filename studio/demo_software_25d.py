"""Demo minuscola del bridge software: solo tool PRONTI (ffmpeg + Pillow).

Plate + personaggio disegnati con Pillow, overlay in movimento, voce flite
(robotica, dichiarata), musica sine e loudnorm via FFmpegAdapter guardato.
Output piccolo (480x270, ~2s): serve a misurare costi reali, non e' un video
di produzione. Uso: python3 studio/demo_software_25d.py [cartella_out]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw  # noqa: E402
import software_studio_25d as sw  # noqa: E402


def main(out_dir=None):
    out = Path(out_dir or Path.home() / "workspace" / "your_files")
    out.mkdir(parents=True, exist_ok=True)
    work = out / "aion-software-demo-assets"
    work.mkdir(exist_ok=True)
    plate = Image.new("RGB", (480, 270), (90, 160, 220))
    d = ImageDraw.Draw(plate)
    d.rectangle([0, 200, 480, 270], fill=(210, 170, 90))
    d.ellipse([390, 25, 450, 85], fill=(255, 220, 80))
    d.rectangle([30, 120, 110, 200], fill=(120, 90, 160))
    plate.save(work / "plate.png")
    char = Image.new("RGBA", (90, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(char)
    d.ellipse([25, 5, 65, 45], fill=(240, 180, 120, 255))
    d.rectangle([30, 45, 60, 95], fill=(200, 40, 40, 255))
    d.rectangle([32, 95, 44, 118], fill=(40, 40, 90, 255))
    d.rectangle([48, 95, 60, 118], fill=(40, 40, 90, 255))
    char.save(work / "char.png")

    ff = sw.FFmpegAdapter()
    steps = {}
    t0 = time.perf_counter()
    steps["overlay"] = ff.run_command(ff.cmd_overlay_moving(
        work / "plate.png", work / "char.png", work / "muto.mp4",
        duration_s=2, fps=24, x_expr="20+t*140", y=85), timeout_s=60)
    steps["voce_flite"] = ff.run_command(
        ff.cmd_tts_flite("Aion studio software bridge", work / "voce.wav"),
        timeout_s=30)
    steps["musica_sine"] = sw.run_guarded(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "sine=frequency=392:duration=2", "-af", "volume=0.25",
         str(work / "musica.wav")], timeout_s=30, est_ram_mb=100)
    final = out / "aion-software-demo.mp4"
    steps["mix_loudnorm"] = ff.run_command(ff.cmd_mix_loudnorm(
        work / "muto.mp4", work / "musica.wav", final,
        voice=work / "voce.wav"), timeout_s=60)
    steps["contact_sheet"] = ff.run_command(ff.cmd_contact_sheet(
        final, out / "aion-software-demo-sheet.png", every_s=0.5, cols=4),
        timeout_s=30)
    probe = ff.probe(final)
    report = {
        "demo": str(final), "bytes": final.stat().st_size if final.exists() else 0,
        "seconds_total": round(time.perf_counter() - t0, 3),
        "steps": {k: {"ok": v.get("ok"), "seconds": v.get("seconds"),
                      "error": v.get("error") or (v.get("stderr_tail") or "")[-160:]}
                  for k, v in steps.items()},
        "probe_format": (probe.get("probe") or {}).get("format", {}),
        "note_it": "solo ffmpeg+Pillow (tool pronti); voce flite robotica "
                   "inglese, dichiarata fallback; nessun tool pesante usato",
    }
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    return report


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
