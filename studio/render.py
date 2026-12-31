"""Turns a finished script and its drawings into a vertical video: voices, music, camera moves, rain, subtitles.

python3 studio/render.py JOB_DIR OUT_DIR      JOB_DIR holds job.json and the drawings s01, s02, ...
"""
import json, math, os, re, subprocess, sys, wave
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sound  # noqa: E402
from audio_timing import fit_pauses  # noqa: E402

W, H, FPS = 1080, 1920, 24  # As many frames a second as the clips have: none is invented between two others.
TAIL = 2.6  # Seconds of the closing title.
GUEST, FIXED = (160, 220, 255), [(255, 255, 255), (255, 205, 110), (190, 240, 170)]


def colour(job, who):
    names = [c["nome"] for c in job.get("cast") or [{"nome": "Nina"}, {"nome": "Lumo"}]]
    return FIXED[names.index(who) % len(FIXED)] if who in names else GUEST


def run(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(args[0] + ": " + r.stderr[-400:])
    return r.stdout + r.stderr


def font(size, weight=800):
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "Baloo2.ttf"), size)
    f.set_variation_by_axes([weight])
    return f


def engine():
    from kokoro_onnx import Kokoro
    models = os.environ.get("KOKORO", HERE)
    return Kokoro(os.path.join(models, "kokoro-v1.0.onnx"), os.path.join(models, "voices-v1.0.bin"))


# --- Time -----------------------------------------------------------------------------------------------------------
def timeline(job, engine, folder=None):
    """Fit pauses and silent action within measured, bounded pacing before encoding.
    A line without words is a scene of action alone, as long as its "durata".
    A file voices/NN.wav in the folder of the episode, NN being the number of the line from 01, takes the place of Kokoro."""
    rows = job["sound"]["righe"]
    language = job.get("lingua", "it")
    voices = sound.voices(job.get("cast"), job["idea"]["ospite"]["voce"], language)

    def say(number, line, row):
        if not line["testo"]:
            return np.zeros(int(line.get("durata", 1.6) * sound.SR))
        ready = os.path.join(folder or "", "voices", f"{number:02d}.wav")
        if folder and os.path.exists(ready):
            try:
                return sound.recorded(ready)
            except (ValueError, OSError, subprocess.CalledProcessError):
                print(f"Voice recording {number:02d} invalid; using local speech", file=sys.stderr)
        return sound.speak(engine, voices[line["chi"]], line["testo"], row["ritmo"], language)

    said = [say(i, l, r) for i, (l, r) in enumerate(zip(job["lines"], rows), 1)]
    spoken = sum(len(x) for x, l in zip(said, job["lines"]) if l["testo"]) / sound.SR
    pauses = [max(0.05, r["pausa"]) if l["testo"] else len(x) / sound.SR for x, l, r in zip(said, job["lines"], rows)]
    duration = job.get("duration") or {"min": 61, "max": 120}
    pauses = fit_pauses(spoken, pauses, [not l["testo"] for l in job["lines"]], tail=TAIL, minimum=duration["min"], maximum=duration["max"])
    at, voices, scenes = 0.2, [], []
    for i, (x, p) in enumerate(zip(said, pauses)):
        length = len(x) / sound.SR if job["lines"][i]["testo"] else 0.0  # A scene of action is all pause.
        voices.append((at, x))
        scenes.append([0 if i == 0 else at - 0.04, 0, at, at + length])
        at += length + p
    total = at + TAIL
    for a, b in zip(scenes, scenes[1:] + [[total]]):
        a[1] = b[0]
    return voices, scenes, total


def chunks(text, start, end):
    """Two to five words at a time, each shown while it is said."""
    parts, now = [], []
    for w in text.split():
        now.append(w)
        if len(now) >= 5 or len(" ".join(now)) > 24 or (len(now) > 1 and re.search(r"[.,;:!?…]$", w)):
            parts.append(now); now = []
    if now:
        if len(now) == 1 and parts and len(parts[-1]) < 5:
            parts[-1] += now
        else:
            parts.append(now)
    weights = [sum(len(w) for w in p) + 2 * len(p) + (4 if re.search(r"[.,;:!?…]$", p[-1]) else 0) for p in parts]
    out, at = [], start
    for p, k in zip(parts, weights):
        length = (end - start) * k / sum(weights)
        out.append((" ".join(p), at, at + length)); at += length
    return out


# --- Pictures -------------------------------------------------------------------------------------------------------
def caption(text, colour, size=86, width=940):
    f, lines = font(size), []
    for w in text.split():
        if lines and f.getlength(lines[-1] + " " + w) <= width:
            lines[-1] += " " + w
        else:
            lines.append(w)
    step, pad = int(size * 1.08), 26
    img = Image.new("RGBA", (W, step * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text((W / 2, pad + step * i + step / 2), l, font=f, anchor="mm", fill=colour + (255,), stroke_width=9, stroke_fill=(8, 10, 28, 255))
    return np.array(img)


def paste(frame, rgba, y, alpha=1.0, scale=1.0):
    if scale != 1.0:
        h, w = rgba.shape[:2]
        m = np.float32([[scale, 0, w * (1 - scale) / 2], [0, scale, h * (1 - scale) / 2]])
        rgba = cv2.warpAffine(rgba, m, (w, h))
    y = int(y - rgba.shape[0] / 2)
    part = frame[y: y + rgba.shape[0]]
    a = cv2.merge([rgba[:, :, 3]] * 3)
    if alpha < 1:
        a = cv2.convertScaleAbs(a, alpha=alpha)
    part[:] = cv2.add(cv2.multiply(part, 255 - a, scale=1 / 255), cv2.multiply(rgba[:, :, :3], a, scale=1 / 255))


def weather(kind, seed):
    """A texture taller than the screen that scrolls: drawn once for each scene."""
    r = np.random.default_rng(seed)
    tile = np.zeros((H, W + 200), np.uint8)
    if kind == "rain":
        for _ in range(260):
            x, y, l = r.integers(0, W + 200), r.integers(0, H), int(r.integers(40, 120))
            for dy in (0, -H):
                cv2.line(tile, (int(x), int(y + dy)), (int(x - l * 0.16), int(y + dy + l)), int(r.integers(50, 130)), 1 if l < 80 else 2, cv2.LINE_AA)
    elif kind in ("embers", "dust", "snow"):
        for _ in range({"embers": 70, "dust": 110, "snow": 190}[kind]):
            x, y, q = int(r.integers(0, W + 200)), int(r.integers(12, H - 12)), int(r.integers(2, 8 if kind != "dust" else 5))
            cv2.circle(tile, (x, y), q, int(r.integers(90, 230)), -1, cv2.LINE_AA)
        tile = cv2.GaussianBlur(tile, (0, 0), 2.2)
    elif kind == "fog":
        small = r.random((12, 9)).astype(np.float32)
        # Wrapped on both sides before it is enlarged, so that it scrolls without a visible seam.
        big = cv2.resize(np.pad(small, 2, mode="wrap"), ((W + 200) * 13 // 9, H * 16 // 12), interpolation=cv2.INTER_CUBIC)
        x, y = (big.shape[1] - W - 200) // 2, (big.shape[0] - H) // 2
        big = big[y: y + H, x: x + W + 200]
        tile = np.clip(big * 85 - 12, 0, 70).astype(np.uint8)
    return tile


TINT = {"rain": (205, 225, 255), "embers": (255, 178, 84), "dust": (255, 236, 200), "snow": (245, 248, 255), "fog": (170, 190, 230)}
SPEED = {"rain": (-7, 58), "embers": (0.5, -2.4), "dust": (0.4, -0.7), "snow": (-0.6, 4.2), "fog": (1.0, 0)}


def clip(path):
    info = json.loads(run("ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate", "-select_streams", "v", "-of", "json", path))["streams"][0]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    top, bottom = map(int, info["r_frame_rate"].split("/"))
    return list(np.frombuffer(r.stdout, np.uint8).reshape(-1, info["height"], info["width"], 3)), top / bottom / FPS


def between(frames, at):
    i = int(at)
    q = round((at - i) * 4) / 4
    if q == 0 or i + 1 >= len(frames):
        return frames[min(i + (q == 1), len(frames) - 1)]
    a, b = frames[i], frames[i + 1]
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST).calc(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.cvtColor(b, cv2.COLOR_RGB2GRAY), None)
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    one = cv2.remap(a, x - flow[..., 0] * q, y - flow[..., 1] * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    two = cv2.remap(b, x + flow[..., 0] * (1 - q), y + flow[..., 1] * (1 - q), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(one, 1 - q, two, q, 0)


class Scene:
    def __init__(self, path, edit, index, frames):
        # A clip made by motion.py takes the place of the still drawing.
        # Those of motion.py have 24 frames a second, those of Hugging Face 16: "pace" is how many go by for each of ours.
        self.clip, self.pace = clip(path + ".mp4") if os.path.exists(path + ".mp4") else (None, 1)
        self.frames = frames
        self.show(self.clip[0] if self.clip else cv2.cvtColor(cv2.imread(path, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB))
        self.move, self.kind, self.force = edit["movimento"], edit["effetto"], edit["forza"]
        self.index = index
        self.tile = weather(self.kind, index) if self.kind != "none" else None
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.42 * np.clip(np.hypot((x - W / 2) / (W * 0.75), (y - H * 0.47) / (H * 0.68)) - 0.45, 0, 1)
        v *= 1 - 0.3 * np.clip((y - H * 0.62) / (H * 0.3), 0, 1)
        self.shade = cv2.merge([(v * 255).astype(np.uint8)] * 3)

    def show(self, img):
        h, w = img.shape[:2]
        k = max(W * 1.2 / w, H * 1.2 / h) if not self.clip else max(W * 1.1 / w, H * 1.1 / h)
        img = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_LANCZOS4 if not self.clip else cv2.INTER_CUBIC)
        self.img = cv2.addWeighted(img, 1.25, cv2.GaussianBlur(img, (0, 0), 2), -0.25, 0)
        if self.clip:
            return  # The light is already in the film: more of it burned the faces.
        # Lanterns and windows breathe: only the brightest warm parts, spread out.
        q = cv2.resize(self.img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
        light = cv2.subtract(cv2.max(q[:, :, 0], q[:, :, 1]), np.full(q.shape[:2], 165, np.uint8))
        glow = cv2.GaussianBlur(cv2.multiply(q, cv2.merge([light] * 3), scale=1 / 90), (0, 0), 9)
        self.glow = cv2.resize(glow, (self.img.shape[1], self.img.shape[0]))

    def frame(self, f):
        if self.clip:
            # At its own speed, and cut where the scene ends. Only a clip shorter than its scene is slowed down.
            self.show(between(self.clip, min(f * min(self.pace, (len(self.clip) - 1) / max(1, self.frames - 1)), len(self.clip) - 1)))
        p = f / max(1, self.frames)
        p, f_all = p * p * (3 - 2 * p) * 0.6 + p * 0.4, self.force
        zoom, dx, dy = 1.0 + 0.012 * p, 0.0, 0.0
        room = 0.5 * f_all
        if self.move == "zoom_in": zoom = 1 + f_all * p
        elif self.move == "zoom_out": zoom = 1 + f_all * (1 - p)
        elif self.move == "pan_left": dx = room * (1 - 2 * p)
        elif self.move == "pan_right": dx = room * (2 * p - 1)
        elif self.move == "tilt_up": dy = room * (1 - 2 * p)
        elif self.move == "tilt_down": dy = room * (2 * p - 1)
        s = f / FPS
        dx += 0.0022 * math.sin(s * 1.1 + self.index); dy += 0.0018 * math.sin(s * 0.8 + 2 * self.index)
        h, w = self.img.shape[:2]
        k = zoom * max(W / w, H / h) * (1.09 if not self.clip else 1.03)
        lim_x, lim_y = (w * k - W) / 2, (h * k - H) / 2
        m = np.float32([[k, 0, W / 2 - w * k / 2 - np.clip(dx * W, -lim_x, lim_x)], [0, k, H / 2 - h * k / 2 - np.clip(dy * H, -lim_y, lim_y)]])
        out = cv2.warpAffine(self.img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if self.clip is None:
            breath = 0.35 + 0.18 * math.sin(s * 2.3 + self.index) + 0.07 * math.sin(s * 7.1)
            out = cv2.addWeighted(out, 1, cv2.warpAffine(self.glow, m, (W, H), borderMode=cv2.BORDER_REFLECT), breath, 0)
        if self.tile is not None:
            vx, vy = SPEED[self.kind]
            t = np.roll(self.tile, (int(vy * s * 30) % H, int(vx * s * 30 + (12 * math.sin(s) if self.kind != "rain" else 0)) % (W + 200)), (0, 1))[:, :W]
            out = cv2.add(out, cv2.merge([cv2.convertScaleAbs(t, alpha=c / 255 * 0.75) for c in TINT[self.kind]]))
        return cv2.multiply(out, self.shade, scale=1 / 255)


def segment(task):
    """One scene, encoded alone: from one to the next the cut is clean."""
    cv2.setNumThreads(1)
    i, folder, out, scenes, edits, line, tint, total, label, closing, only = task
    a, b, said, end = scenes[i]
    first, last = round(a * FPS), round((b if i + 1 < len(scenes) else total) * FPS)
    n = last - first
    scene = Scene(os.path.join(folder, "s%02d" % (i + 1)), edits[i], i, n)
    subs = [(caption(x, tint), s, e) for x, s, e in (chunks(line.get("sottotitolo") or line["testo"], said, end) if line["testo"] else [])]
    small = caption(label, (255, 226, 170), 46) if i == 0 else None
    big = caption(closing, (255, 214, 130), 104, 860) if i + 1 == len(scenes) else None
    sink = None
    path = os.path.join(out, "seg%02d.mp4" % i)
    if only is None:
        sink = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-threads", "1",
                                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", "-g", "48", path], stdin=subprocess.PIPE)
    stills = []
    for f in range(n) if only is None else sorted({min(n - 1, int(n * q)) for q in only}):
        now = (first + f) / FPS
        img = scene.frame(f)
        for cap, s, e in subs:
            if s <= now < e + (0.18 if cap is subs[-1][0] else 0):
                p = min(1, (now - s) / 0.12)
                paste(img, cap, 1370, 1, 0.9 + 0.1 * p if p < 1 else 1.0)
        if small is not None and now < 3.2:
            paste(img, small, 300, min(1, now / 0.3, (3.2 - now) / 0.4))
        if big is not None and now > total - TAIL:
            p = min(1, (now - total + TAIL) / 0.7)
            img = cv2.convertScaleAbs(img, alpha=1 - 0.62 * p)
            paste(img, big, 900, p)
        if sink: sink.stdin.write(img.tobytes())
        else: stills.append(cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA))
    if sink:
        sink.stdin.close()
        if sink.wait(): raise RuntimeError("ffmpeg")
        return path
    return stills


def track(folder):
    """The music offered by Master, if workshop.py left it here: two sides at the rate of the mix."""
    path = os.path.join(folder, "track")
    if not os.path.exists(path):
        return None
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(sound.SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, "<f4").reshape(-1, 2).astype(np.float64)


def measure(path):
    info = json.loads(run("ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=width,height", "-select_streams", "v", "-of", "json", path))
    log = run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf", "scale=270:-2,blackdetect=d=0.3:pix_th=0.06", "-af", "silencedetect=n=-48dB:d=0.8,ebur128=peak=true", "-f", "null", "-")
    tail = log[log.rindex("Summary:"):]
    return {"seconds": round(float(info["format"]["duration"]), 2), "width": info["streams"][0]["width"], "height": info["streams"][0]["height"], "megabytes": round(int(info["format"]["size"]) / 1e6, 2),
            "loudness": float(re.search(r"I:\s+(-?[\d.]+)", tail)[1]), "peak": float(re.search(r"Peak:\s+(-?[\d.]+)", tail)[1]),
            "black": round(sum(map(float, re.findall(r"black_duration:([\d.]+)", log))), 2), "silence": round(max([0.0] + [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", log)]), 2)}


def main(folder, out, sheet=False):
    os.makedirs(out, exist_ok=True)
    job = json.load(open(os.path.join(folder, "job.json")))
    voices, scenes, total = timeline(job, engine(), folder)
    edits, rows = job["edit"]["scene"], job["sound"]["righe"]
    label = job["label"]
    tasks = [(i, folder, out, scenes, edits, line, colour(job, line["chi"]), total, label, job["series"], (0.02, 0.5) if sheet else None) for i, line in enumerate(job["lines"])]
    if not sheet:
        wet = [(s[0], s[1]) for s, e in zip(scenes, edits) if e["effetto"] == "rain"]
        audio = sound.mix(voices, job["sound"]["musica"], rows, total, wet, track(folder))
        raw = os.path.join(out, "mix.wav")
        with wave.open(raw, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(sound.SR); w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    with ProcessPoolExecutor(os.cpu_count() or 2) as pool:
        parts = list(pool.map(segment, tasks))
    if sheet:
        flat = [x for p in parts for x in p]
        flat += [np.zeros_like(flat[0])] * (-len(flat) % 7)
        page = np.vstack([np.hstack(flat[k: k + 7]) for k in range(0, len(flat), 7)])
        Image.fromarray(page).save(os.path.join(out, "sheet.jpg"), quality=88)
        return
    target = "loudnorm=I=-14:TP=-1.5:LRA=9"
    found = json.loads(re.search(r"\{[^{}]+\}\s*$", run("ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", target + ":print_format=json", "-f", "null", "-"))[0])
    second = target + ":measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s" % tuple(found[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"))
    with open(os.path.join(out, "list.txt"), "w") as f:
        f.writelines("file '%s'\n" % os.path.basename(p) for p in parts)
    video = os.path.join(out, "episodio.mp4")
    run("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(out, "list.txt"), "-i", raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", second, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", video)
    run("ffmpeg", "-y", "-v", "error", "-i", video, "-vf", "scale=540:-2", "-c:v", "libx264", "-preset", "medium", "-crf", "30", "-c:a", "aac", "-b:a", "80k", "-movflags", "+faststart", os.path.join(out, "anteprima.mp4"))
    report = measure(video)
    json.dump(report, open(os.path.join(out, "report.json"), "w"))
    print(json.dumps(report))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--sheet" in sys.argv)

