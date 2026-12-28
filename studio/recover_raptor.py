"""Recover the seven existing The Last Escape clips, without generating anything.

The authenticated Worker remains the source of clips. Local mode never uploads.
The Modal workshop may use the assembled file and its own existing upload contract.
"""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request

EPISODE = -2
NAMES = tuple(f"s{i:02}" for i in range(1, 8))
MAX_CLIP_BYTES = 12 * 1048576
URL = "https://aion-control.mikistassi97.workers.dev/api/studio/runner"
WIDTH, HEIGHT = 1080, 1920
MIN_SECONDS, MAX_SECONDS = 15, 25


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ], timeout=30))


def fetch_clip(name, path, token):
    if name not in NAMES:
        raise ValueError("unexpected_clip")
    req = urllib.request.Request(URL, data=json.dumps({
        "action": "clip", "episode": EPISODE, "name": name
    }).encode(), headers={"Authorization": "Bearer " + token,
                           "Content-Type": "application/json", "User-Agent": "AION-Studio/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read(MAX_CLIP_BYTES + 1)
        if response.headers.get_content_type() != "video/mp4" or not 1000 <= len(data) <= MAX_CLIP_BYTES:
            raise RuntimeError("invalid_clip:" + name)
    path.write_bytes(data)


def assemble_clips(sources, output):
    """Reuse the clip order and any existing audio. Never invent or add music."""
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    if len(sources) != len(NAMES):
        raise ValueError("seven_clips_required")
    inputs = []
    for path in sources:
        p = probe(path)
        streams = p.get("streams", [])
        seconds = float(p["format"]["duration"])
        if not math.isfinite(seconds) or not 0.1 <= seconds <= 12.5 or not any(s.get("codec_type") == "video" for s in streams):
            raise ValueError("invalid_clip_duration_or_video")
        inputs.append((path, seconds, any(s.get("codec_type") == "audio" for s in streams)))
    original_audio = any(x[2] for x in inputs)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, (path, seconds, has_audio) in zip(NAMES, inputs):
            cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path)]
            if original_audio and not has_audio:
                # A silent pad preserves timing when a supplied clip has no audio.
                cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            cmd += ["-map", "0:v:0", "-vf",
                    f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30",
                    "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"]
            if original_audio:
                cmd += ["-map", "0:a:0" if has_audio else "1:a:0", "-af", "apad", "-c:a", "aac",
                        "-ar", "48000", "-ac", "2", "-t", f"{seconds:.3f}"]
            else:
                cmd += ["-an"]
            subprocess.run([*cmd, str(root / (name + ".mp4"))], check=True, timeout=150)
        listing = root / "concat.txt"
        listing.write_text("".join(f"file '{name}.mp4'\n" for name in NAMES))
        candidate = root / "montage.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "concat", "-safe", "1",
                        "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(candidate)],
                       check=True, timeout=60)
        p = probe(candidate)
        seconds = float(p["format"]["duration"])
        video = next((x for x in p["streams"] if x.get("codec_type") == "video"), {})
        if not MIN_SECONDS <= seconds <= MAX_SECONDS or (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
            raise RuntimeError("montage_qa_failed")
        if candidate.stat().st_size > 100 * 1048576:
            raise RuntimeError("montage_too_large")
        # Decode the entire candidate before upload, not just its header.
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(candidate),
                        "-f", "null", "-"], check=True, timeout=120)
        with output.open("xb") as f, candidate.open("rb") as src:
            shutil.copyfileobj(src, f)
    return {"file": str(output), "seconds": seconds, "clips": len(NAMES),
            "audio": "original_complete" if all(x[2] for x in inputs) else "original_partial" if original_audio else "silent",
            "status": "technical_pass_owner_review_required"}


def recover(output, token):
    with tempfile.TemporaryDirectory() as tmp:
        sources = []
        for name in NAMES:
            path = Path(tmp) / (name + ".mp4")
            fetch_clip(name, path, token)
            sources.append(path)
        return assemble_clips(sources, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="the-last-escape.mp4")
    args = parser.parse_args()
    print(json.dumps(recover(args.output, os.environ["AION_STUDIO_PASS"])))
