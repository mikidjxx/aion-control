"""Demo milestone sprite dipinti: campione arena + prove visive/QA.

    python3 studio/demo_painted_25d.py --out-dir ~/workspace/your_files

Genera (prefisso aion-sprites-): video verticale 16s dipinto_premium,
prima/dopo stesso frame, contact sheet ogni 2s, thumbnail payoff,
model sheet, composite su plate, report JSON con QA segmenti, QA OpenCV,
prova rotoscope, provenienza fuel e tempi misurati. Zero chiavi/spesa.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arena_25d
import autonomous_25d as engine
import motion_acting_25d as acting
import painted_sprites_25d as painted
import series_bible_25d as bible
import software_bridge_25d as software
from PIL import Image, ImageDraw

PARAMS = {"mode": "arena", "sprite_style": "dipinto_premium",
          "human": "cavaliere", "monster": "drago", "winner": "umano",
          "duration": 16, "width": 720, "height": 1280, "fps": 20,
          "seed": 7, "title": "Cavaliere vs Drago", "hud": "completo",
          "render_quality": "standard", "lighting": "giorno"}


def render_sample(out_mp4, params):
    p = engine.validate(params)
    spec = engine.scene_spec(p)
    fps, dur = p["fps"], p["duration"]
    total = int(fps * dur)
    audio = Path("/tmp/aion-sprites-audio.wav")
    arena_25d.arena_audio_wav(str(audio), p)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt",
           "rgb24", "-s", f"{p['width']}x{p['height']}", "-r", str(fps),
           "-i", "-", "-i", str(audio), "-c:v", "libx264", "-pix_fmt",
           "yuv420p", "-crf", "19", "-preset", "medium", "-c:a", "aac",
           "-b:a", "128k", "-shortest", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    contact, qa_frames = [], []
    t0 = time.time()
    for i in range(total):
        t = i / fps
        img = engine.frame(p, spec, t, None)
        proc.stdin.write(img.convert("RGB").tobytes())
        if i % (fps * 2) == 0:
            thumb = img.copy()
            thumb.thumbnail((270, 480), Image.LANCZOS)
            contact.append((round(t, 1), thumb))
        if i % fps == 0:
            small = img.copy()
            small.thumbnail((360, 640), Image.LANCZOS)
            qa_frames.append(small)
        if i % 40 == 0:
            print(f"frame {i}/{total} {time.time() - t0:.0f}s", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg fallito")
    return {"seconds": round(time.time() - t0, 1), "frames": total,
            "contact": contact, "qa_frames": qa_frames, "params": p}


def contact_sheet(contact, path):
    cols = 4
    rows = (len(contact) + cols - 1) // cols
    cw, ch = 270, 480 + 30
    sheet = Image.new("RGB", (cols * cw, rows * ch), (246, 240, 228))
    d = ImageDraw.Draw(sheet)
    for i, (t, thumb) in enumerate(contact):
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(thumb, (x, y + 30))
        d.text((x + 8, y + 8), f"{t:.0f}s", fill=(27, 19, 51))
    sheet.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Demo sprite dipinti AION")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--duration", type=float, default=16)
    ap.add_argument("--proofs-only", action="store_true",
                    help="rigenera solo prove/report senza ri-renderizzare")
    args = ap.parse_args(argv)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    params = {**PARAMS, "duration": args.duration}
    if args.proofs_only:
        p = engine.validate(params)
        spec0 = engine.scene_spec(p)
        contact, qa_frames = [], []
        for i in range(0, int(p["duration"]), 2):
            thumb = engine.frame(p, spec0, float(i), None)
            thumb.thumbnail((270, 480), Image.LANCZOS)
            contact.append((float(i), thumb))
        for i in range(int(p["duration"])):
            small = engine.frame(p, spec0, float(i), None)
            small.thumbnail((360, 640), Image.LANCZOS)
            qa_frames.append(small)
        prev = out / "aion-sprites-report.json"
        prev_seconds = 0
        if prev.exists():
            try:
                prev_seconds = json.loads(prev.read_text())["render_seconds_measured"]
            except Exception:
                pass
        result = {"seconds": prev_seconds, "frames": int(p["fps"] * p["duration"]),
                  "contact": contact, "qa_frames": qa_frames, "params": p}
    else:
        result = render_sample(out / "aion-sprites-arena-dipinta.mp4", params)
        p = result["params"]
    spec = engine.scene_spec(p)
    # Prima/dopo: stesso istante, geometrico vs dipinto_premium.
    before = engine.frame(engine.validate({**params, "sprite_style": "geometrico"}),
                          spec, 5.0, None)
    after = engine.frame(p, spec, 5.0, None)
    ba = Image.new("RGB", (720, 760), (246, 240, 228))
    for col, img in enumerate((before, after)):
        small = img.copy()
        small.thumbnail((356, 680), Image.LANCZOS)
        ba.paste(small, (col * 360 + 2, 60))
    d = ImageDraw.Draw(ba)
    d.text((10, 18), "PRIMA: geometrico (film v3)", fill=(27, 19, 51))
    d.text((370, 18), "DOPO: dipinto premium + acting", fill=(27, 19, 51))
    ba.save(out / "aion-sprites-prima-dopo.png")
    contact_sheet(result["contact"], out / "aion-sprites-contact.png")
    thumb = engine.frame(p, spec, p["duration"] * 0.955, None)
    thumb.save(out / "aion-sprites-thumb.png")
    painted.model_sheet_image("cavaliere", "dipinto_premium").save(
        out / "aion-sprites-model-sheet-cavaliere.png")
    painted.before_after_sheet("drago").save(
        out / "aion-sprites-prima-dopo-drago.png")
    # Composite su plate con Photoshop-equivalente + ombra di contatto.
    plate = Image.new("RGBA", (720, 1280), (92, 190, 250, 255))
    arena_25d.draw_arena(plate, p, 1.0, 0.4)
    plate = plate.convert("RGB")
    sprite = painted.render_painted_sprite("cavaliere", mood="vittoria",
                                           style="dipinto_premium", scale=1.15)
    comp = painted.composite_on_plate(sprite, plate, pos=(90, 455), seed=7,
                                      style="dipinto_premium")
    comp.convert("RGB").save(out / "aion-sprites-composite-plate.png")
    # QA segmenti (4 segmenti) + QA OpenCV + rotoscope di prova.
    qa = result["qa_frames"]
    segments = [{"name": f"segmento-{i + 1}",
                 "frames": qa[i * 4:(i + 1) * 4]} for i in range(4)]
    qa_report = bible.qa_segments(segments)
    ref_frames = []
    for i in range(8):  # riferimento sintetico: sprite che affonda
        canvas = Image.new("RGB", (360, 320), (240, 230, 210))
        spr = painted.render_painted_sprite("cavaliere", mood="attacco",
                                            swing=i / 7, style="dipinto",
                                            scale=0.5)
        canvas.paste(spr, (30 + i * 26, 20), spr)
        ref_frames.append(canvas)
    report = {
        "sample": "aion-sprites-arena-dipinta.mp4",
        "params": {k: p[k] for k in ("mode", "sprite_style", "human",
                                     "monster", "duration", "width",
                                     "height", "fps", "seed")},
        "render_seconds_measured": result["seconds"],
        "frames": result["frames"],
        "bible_violations": bible.check_bible(p),
        "qa_segments": qa_report,
        "opencv_qa": software.opencv_qa(after),
        "rotoscope_proof": acting.motion_curve_from_reference(ref_frames),
        "software": software.status(),
        "blender": software.blender_feasible(),
        "fuel": painted.fuel_report(p),
        "probe": software.ffmpeg_probe(out / "aion-sprites-arena-dipinta.mp4"),
        "honest_limits": [
            "personaggi 2.5D dipinti proceduralmente: piu' volume/dettaglio "
            "del geometrico, non fotorealismo ne' mesh 3D",
            "moto secondario e cloth/hair sono approssimazioni molla-massa",
            "rotoscope: tracking punti OpenCV, non mocap scheletrico",
            "fuel esterno solo manuale/API gratuita con quota, con fallback",
        ],
    }
    (out / "aion-sprites-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"render_seconds": result["seconds"],
                      "qa_mean": qa_report["mean_score"],
                      "opencv": report["opencv_qa"].get("backend"),
                      "rotoscope": report["rotoscope_proof"]["backend"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
