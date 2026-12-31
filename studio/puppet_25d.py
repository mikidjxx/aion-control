"""Moves one cut-out drawing in 2.5D on the processor: python studio/puppet_25d.py scene.json s01.mp4

cut_25d.py makes the layers: "figure" (RGBA), "background" (the place without the figure) and "depth" (white is near).
Everything in the scene is in pixels of the drawing. Times are seconds, and keys are [seconds, x, y, angle], as in multiplane.py.
bends      soft parts that turn about a pivot without cuts at the joints: "area" is a polygon, "soft" how gently it ends,
           "keys" or "motion" (a name of motion_library.PRESETS with its options) how it moves. A calm gesture, not a skeleton.
blinks     "eye" [x, y, half width, half height] around lashes and iris, "times" when it closes, "line" the colour of the shut lid
mouth      "at" and "width" of the closed mouth; it opens with the loudness of the WAV file in "voice", which starts at "from",
           or with "levels" [seconds, 0 to 1]
camera     keys [seconds, x, y, zoom]: near things move more than far ones
glows      a light at "at", which follows the bend named in "follow"
fog, embers  how thick and how many
"""
import json, math, subprocess, sys, wave
from pathlib import Path
import cv2
import numpy as np
from motion_library import motion
from multiplane import pose

FPS, W, H = 24, 1080, 1920
CLOSED = 0.26  # Seconds from open to open.


def read(folder, name, flag=cv2.IMREAD_COLOR):
    path = (folder / name).resolve()
    if not path.is_relative_to(folder):
        raise ValueError("Asset outside scene directory")
    picture = cv2.imread(str(path), flag)
    if picture is None:
        raise ValueError("Unreadable picture: " + name)
    return picture


def eased(keys, t):
    """Between two keys a body starts and stops gently: at one speed it would look like a machine."""
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            return pose([a, b], a[0] + (b[0] - a[0]) * u * u * (3 - 2 * u))
    return pose(keys, t)


def bend_field(bends, t, grid, shape):
    """How far each point of the figure is carried at this moment, on a grid at half size."""
    total = np.zeros((*shape, 2), np.float32)
    for b in bends:
        x, y, angle = eased(b["keys"], t)
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        dx, dy = grid[0] - b["pivot"][0], grid[1] - b["pivot"][1]
        total[..., 0] += b["weight"] * ((c - 1) * dx - s * dy + x)
        total[..., 1] += b["weight"] * (s * dx + (c - 1) * dy + y)
    return total


def backwards(field, grid):
    """Where each point of the frame comes from: the field is read at the source, so that limbs keep their thickness."""
    x, y = grid
    sx, sy = x - field[..., 0], y - field[..., 1]
    for _ in range(4):
        moved = cv2.remap(field, sx / 2, sy / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sx, sy = x - moved[..., 0], y - moved[..., 1]
    return sx, sy


def lidded(figure, blink):
    """The figure with this eye shut, as a cut-out cartoon does it: skin, and one curved line."""
    x, y, rx, ry = blink["eye"]
    hole = np.zeros(figure.shape[:2], np.uint8)
    cv2.ellipse(hole, (round(x), round(y)), (round(rx), round(ry)), 0, 0, 360, 255, -1)
    # The flat colour of the cheek, just under the eye: a cartoon has no shades there.
    below = figure[max(0, round(y + ry * 1.15)):round(y + ry * 1.8), max(0, round(x - rx * .5)):round(x + rx * .5), :3]
    if below.size == 0:
        below = figure[max(0, round(y)):round(y) + 1, max(0, round(x)):round(x) + 1, :3]
    a = cv2.GaussianBlur(hole, (0, 0), 1)[..., None] / 255
    skin = (figure[..., :3] * (1 - a) + np.median(below.reshape(-1, 3), 0) * a).astype(np.uint8)
    x0, x1, y0, y1, k = max(0, int(x - rx - 4)), min(figure.shape[1], int(x + rx + 5)), max(0, int(y - ry - 4)), min(figure.shape[0], int(y + ry + 5)), 6
    big = cv2.resize(skin[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    cv2.ellipse(big, (round((x - x0) * k), round((y - y0 + ry * .1) * k)), (round(rx * .82 * k), round(ry * .5 * k)), 0, 12, 168,
                blink.get("line", [24, 14, 18])[::-1], max(4, round(ry * .2 * k)), cv2.LINE_AA)
    skin[y0:y1, x0:x1] = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return np.dstack([skin, figure[..., 3]])


def shut(figure, closed, blink, t):
    """Open, half (the lid comes down over the eye), shut, half, open."""
    part = next(((t - at) / CLOSED for at in blink["times"] if at <= t < at + CLOSED), None)
    if part is None:
        return
    x, y, rx, ry = blink["eye"]
    x0, x1, y0, y1 = int(x - rx - 4), int(x + rx + 5), int(y - ry - 4), int(y + ry + 5)
    if .2 < part < .8:
        figure[y0:y1, x0:x1] = closed[y0:y1, x0:x1]
    else:
        # Half shut: the lashes slide to the middle of the eye, over a skin without them.
        now, down = figure[y0:y1, x0:x1].copy(), round(ry * .5)
        top = int(y - y0)
        now[down:top, :] = figure[y0:y0 + top - down, x0:x1]
        now[:down] = closed[y0:y0 + down, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        inside = (((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1)[..., None]
        figure[y0:y1, x0:x1] = np.where(inside, now, figure[y0:y1, x0:x1])


def loudness(path, start):
    """How open the mouth is while a line is spoken, twelve times a second: faster looks like chattering."""
    with wave.open(str(path)) as f:
        if f.getsampwidth() != 2:
            raise ValueError("The voice must be a 16-bit WAV file")
        rate, sound = f.getframerate(), np.frombuffer(f.readframes(f.getnframes()), np.int16).reshape(-1, f.getnchannels()).mean(1)
    step = rate // 12
    loud = np.array([np.sqrt(np.mean(sound[i:i + step] ** 2)) for i in range(0, len(sound), step)])
    top = np.percentile(loud, 90) if len(loud) else 0
    level = np.clip(loud / top, 0, 1) if top else loud
    return [[start - .05, 0], *[[start + (i + .5) / 12, float(v) if v > .18 else 0] for i, v in enumerate(level)], [start + (len(loud) + 1) / 12, 0]]


def without_mouth(figure, mouth):
    x, y, r = *mouth["at"], mouth["width"] / 2
    hole = np.zeros(figure.shape[:2], np.uint8)
    cv2.ellipse(hole, (round(x), round(y)), (round(r * 1.2), round(r * .42)), 0, 0, 360, 255, -1)
    return np.dstack([cv2.inpaint(figure[..., :3].copy(), hole, 5, cv2.INPAINT_TELEA), figure[..., 3]])


def speak(figure, clean, mouth, level):
    """A mouth of a cut-out cartoon: the drawn one when shut, one flat shape with a clear outline when open."""
    if level < .12:
        return
    x, y, r = *mouth["at"], mouth["width"] / 2
    x0, x1, y0, y1 = int(x - r * 1.7), int(x + r * 1.7), int(y - r * .8), int(y + r * 1.9)
    k, part = 6, clean[y0:y1, x0:x1, :3]
    big = cv2.resize(part, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    at = (round((x - x0) * k), round((y - y0 + r * .42 * level) * k))
    size = (round(r * (.95 - .25 * level) * k), round(r * (.14 + .62 * level) * k))
    inside = np.zeros(big.shape[:2], np.uint8)
    cv2.ellipse(inside, at, size, 0, 0, 360, 255, -1, cv2.LINE_AA)
    flat = np.full_like(big, (38, 22, 74))
    cv2.ellipse(flat, (at[0], at[1] + size[1]), (round(size[0] * .75), round(size[1] * .8)), 0, 0, 360, (104, 92, 205), -1, cv2.LINE_AA)
    a = inside[..., None] / 255
    big = (big * (1 - a) + flat * a).astype(np.uint8)
    cv2.ellipse(big, at, size, 0, 0, 360, (18, 14, 24), max(2, round(r * .1 * k)), cv2.LINE_AA)
    figure[y0:y1, x0:x1, :3] = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)


def mist(seed, w=512, h=512):
    """A cloud that repeats at its edges, so that it can drift for ever."""
    noise = np.random.default_rng(seed).standard_normal((h, w))
    fy, fx = np.meshgrid(np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w, indexing="ij")
    cloud = np.real(np.fft.ifft2(np.fft.fft2(noise) / np.maximum(np.hypot(fx * 1.0, fy * 2.2), 1.5) ** 1.9))
    return np.clip((cloud - cloud.mean()) / cloud.std() * .5 + .2, 0, 1).astype(np.float32)


def frames(scene_path):
    scene_path = Path(scene_path).resolve()
    folder, cfg = scene_path.parent, json.loads(scene_path.read_text())
    duration = float(cfg["duration"])
    if not 0 < duration <= 30:
        raise ValueError("Invalid duration")
    place, figure = read(folder, cfg["background"]), read(folder, cfg["figure"], cv2.IMREAD_UNCHANGED)
    if figure.ndim != 3 or figure.shape[2] != 4 or place.shape[:2] != figure.shape[:2]:
        raise ValueError("The figure needs transparency and the size of the background")
    h, w = figure.shape[:2]
    scale = max(W / w, H / h)
    depth = read(folder, cfg["depth"], cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255 if cfg.get("depth") else np.full((h, w), .5, np.float32)
    depth = cv2.GaussianBlur(cv2.resize(depth, (w // 2, h // 2)), (0, 0), 5)
    stands = float(cfg.get("figure_depth", 1))
    solid = figure[..., 3:].astype(np.float32) / 255
    figure = np.dstack([figure[..., :3] * solid, figure[..., 3]]).astype(np.uint8)
    grid = tuple(a.astype(np.float32) for a in np.meshgrid(np.arange(w // 2) * 2, np.arange(h // 2) * 2))
    bends = []
    for b in cfg.get("bends", []):
        area = np.zeros((h // 2, w // 2), np.float32)
        cv2.fillPoly(area, [np.int32(np.array(b["area"]) / 2)], 1)
        area = cv2.GaussianBlur(area, (0, 0), max(.5, b.get("soft", 12) / 2))
        keys = motion(duration=duration, **b["motion"]) if "motion" in b else b["keys"]
        bends.append({"name": b.get("name"), "pivot": b["pivot"], "weight": area, "keys": keys})
    for b in cfg.get("blinks", []):
        b["shut"] = lidded(figure, b)
    mouth = cfg.get("mouth")
    if mouth:
        clean = without_mouth(figure, mouth)
        if mouth.get("voice"):
            voice = (folder / mouth["voice"]).resolve()
            if not voice.is_relative_to(folder):
                raise ValueError("Voice outside scene directory")
            levels = loudness(voice, float(mouth.get("from", 0)))
        else:
            levels = mouth["levels"]
    camera = cfg.get("camera", [[0, 0, 0, 1]])
    # Points of the finished frame, in pixels of the drawing, on the half-size grid of the frame.
    fx, fy = (a.astype(np.float32) for a in np.meshgrid((np.arange(W // 2) * 2 - W / 2) / scale, (np.arange(H // 2) * 2 - H / 2) / scale))
    big = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    clouds, rng = [mist(7), mist(11)], np.random.default_rng(cfg.get("seed", 1))
    sparks = rng.uniform(size=(int(cfg.get("embers", 0)), 5))
    fog = float(cfg.get("fog", 0))
    height = np.linspace(0, 1, H // 4, dtype=np.float32)[:, None]
    for i in range(round(duration * FPS)):
        t = i / FPS
        px, py, zoom = eased(camera, t)
        near = zoom - 1
        # The place: each point moves with its own depth, which is read where the point comes from.
        d = np.full_like(fx, .5)
        for _ in range(4):
            sx, sy = fx / (1 + near * d) + w / 2 + px * d, fy / (1 + near * d) + h / 2 + py * d
            d = cv2.remap(depth, sx / 2, sy / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = cv2.remap(place, big(sx), big(sy), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        def cloud(k, speed, share):
            a = np.roll(clouds[k], (0, int(t * speed)), (0, 1))
            a = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_LINEAR) * share
            return cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * fog
        def veil(out, a):
            return (out + (np.array(cfg.get("fog_colour", [196, 186, 172])[::-1], np.float32) - out) * a)
        out = out.astype(np.float32)
        if fog:
            out = veil(out, cloud(0, 14, np.clip(height * 1.6 - .5, 0, .8)))
        # The figure: blinking first, then bending.
        now = figure.copy()
        if mouth:
            speak(now, clean, mouth, float(np.interp(t, [k[0] for k in levels], [k[1] for k in levels])))
        for b in cfg.get("blinks", []):
            shut(now, b["shut"], b, t)
        field = bend_field(bends, t, grid, grid[0].shape)
        bx, by = backwards(field, grid)
        gx, gy = fx / (1 + near * stands) + w / 2 + px * stands, fy / (1 + near * stands) + h / 2 + py * stands
        # Only the shift is read here: outside the drawing the point stays outside, or the camera would stretch a figure at the edge.
        sx, sy = (g + cv2.remap(b - at, gx / 2, gy / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for g, b, at in ((gx, bx, grid[0]), (gy, by, grid[1])))
        lit = cv2.remap(now, big(sx), big(sy), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).astype(np.float32)
        out = out * (1 - lit[..., 3:] / 255) + lit[..., :3]
        if fog:
            out = veil(out, cloud(1, 32, np.clip(height * 3 - 2.35, 0, .75)))
        light = np.zeros((H // 4, W // 4, 3), np.float32)
        def shine(x, y, radius, colour, strength):
            r = max(2, radius * scale / 4)
            x, y = (x * scale + W / 2) / 4, (y * scale + H / 2) / 4
            x0, x1, y0, y1 = max(0, int(x - 3 * r)), min(W // 4, int(x + 3 * r) + 1), max(0, int(y - 3 * r)), min(H // 4, int(y + 3 * r) + 1)
            if x0 < x1 and y0 < y1:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                light[y0:y1, x0:x1] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * (r / 1.6) ** 2))[..., None].astype(np.float32) * np.array(colour[::-1], np.float32) * strength
        on_screen = lambda x, y: ((x - w / 2 - px * stands) * (1 + near * stands), (y - h / 2 - py * stands) * (1 + near * stands))
        for g in cfg.get("glows", []):
            x, y = g["at"]
            if g.get("follow"):
                jx, jy = field[min(h // 2 - 1, int(y // 2)), min(w // 2 - 1, int(x // 2))]
                x, y = x + jx, y + jy
            beat = 1 + g.get("beat", .25) * math.sin(2 * math.pi * g.get("hz", .6) * t + g.get("phase", 0))
            shine(*on_screen(x, y), g["radius"], g.get("colour", [255, 205, 90]), g.get("strength", .4) * beat)
        for a, b, c, d1, e in sparks:
            life = (c + t * (.12 + .15 * d1)) % 1
            x = (a - .5) * w * 1.1 + 18 * math.sin(6 * b + t * (1 + e))
            shine(x, (.55 - life) * h, 2.5 + 3 * e, [255, 130, 50], .9 * math.sin(math.pi * life))
        light = cv2.resize(light, (W, H), interpolation=cv2.INTER_LINEAR)
        out = 255 - (255 - out) * (1 - np.clip(light / 255, 0, 1))
        yield np.clip(out, 0, 255).astype(np.uint8)[..., ::-1]


def render(scene, target):
    target = Path(target)
    part = target.with_suffix(".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
                          "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(part)], stdin=subprocess.PIPE)
    try:
        for f in frames(scene):
            p.stdin.write(np.ascontiguousarray(f).tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg failed")
        part.replace(target)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        part.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    render(sys.argv[1], sys.argv[2])
