"""Voices, music and sound effects of an episode. Without other files everything but the voices is computed here."""
import os
import subprocess
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly

SR = 48000
rng = np.random.default_rng(7)


def band(x, low, high, order=2):
    return sosfilt(butter(order, [low, high], "bandpass", fs=SR, output="sos"), x)


def lowpass(x, cut, order=2):
    return sosfilt(butter(order, cut, "lowpass", fs=SR, output="sos"), x)


def fade(x, start=0.02, end=0.2):
    a, b = min(len(x), int(start * SR)), min(len(x), int(end * SR))
    x = x.copy()
    x[:a] *= np.linspace(0, 1, a)
    x[len(x) - b:] *= np.linspace(1, 0, b)
    return x


def t(seconds):
    return np.arange(int(seconds * SR)) / SR


def reverb(x, seconds=2.4, wet=0.3):
    n = t(seconds)
    ir = lowpass(rng.standard_normal(len(n)) * np.exp(-n * 3.2), 4200)
    ir /= np.sqrt(np.sum(ir ** 2))
    return x + wet * fftconvolve(x, ir)[: len(x)]


# --- Voices ---------------------------------------------------------------------------------------------------------
# Kokoro speaks English with many voices, one for each character (Master's choice of 27 December 2026). In Italian it has one
# woman and one man: everybody else is one of them at another pitch. For each language: the two of the tram, then for women
# and men the voices in the order in which they are given out, with their pitch. The highest pitch is the youngest.
VOICES = {
    "en": {"own": {"Nina": ("af_heart", 1.0), "Lumo": ("af_bella", 1.2)},
           "f": [("af_heart", 1.0), ("af_aoede", 0.98), ("af_bella", 1.05), ("bf_emma", 0.96)],
           "m": [("am_michael", 0.95), ("am_fenrir", 0.9), ("am_puck", 1.05), ("bm_george", 0.95)]},
    "it": {"own": {"Nina": ("if_sara", 1.0), "Lumo": ("if_sara", 1.2)},
           "f": [("if_sara", 1.0), ("if_sara", 0.91), ("if_sara", 1.16), ("if_sara", 0.85)],
           "m": [("im_nicola", 0.98), ("im_nicola", 0.9), ("im_nicola", 1.1), ("im_nicola", 0.84)]},
}


def voices(cast, guest, language="it"):
    """Who speaks with which voice. The cast of a story keeps its order, so each one sounds the same in every episode."""
    known = VOICES[language]
    if not cast:
        return {**known["own"], "Ospite": known[guest][1 if guest == "f" else 0]}
    out, free = {}, {kind: list(known[kind]) for kind in ("f", "m")}
    for name, kind, young in [(c["nome"], c["voce"], c.get("giovane")) for c in cast] + [("Ospite", guest, False)]:
        # A boy or a girl takes the highest voice left, the others the first one in the list.
        if not free[kind]:
            free[kind] = list(known[kind])  # Cast lungo: le voci ricominciano invece di far cadere il render.
        out[name] = max(free[kind], key=lambda v: v[1]) if young else free[kind][0]
        free[kind].remove(out[name])
    return out


def speak(engine, voice_pitch, text, pace, language="it"):
    voice, pitch = voice_pitch
    audio, rate = engine.create(text, voice=voice, speed=float(np.clip(pace / pitch, 0.5, 2.0)), lang={"en": "en-us"}.get(language, language))
    up, down = SR * 100, int(round(rate * pitch * 100))
    g = np.gcd(up, down)
    x = resample_poly(np.asarray(audio, np.float64), up // g, down // g)
    return clean(x)


def recorded(path):
    """A line already spoken by another voice AI, in any audio file."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, "<f4").astype(np.float64)
    if not x.size or not np.isfinite(x).all() or np.abs(x).max() < 1e-6:
        raise ValueError("voice_silent")
    return clean(x * 0.5 / np.abs(x).max())


def clean(x):
    """Without the silence at the two ends, and as loud as the other lines."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1 or not x.size or not np.isfinite(x).all():
        raise ValueError("voice_invalid")
    loud = np.flatnonzero(np.abs(x) > 0.012)
    if not loud.size:
        raise ValueError("voice_silent")
    x = x[max(0, loud[0] - 900): loud[-1] + 3500]
    x = sosfilt(butter(2, 85, "highpass", fs=SR, output="sos"), x)
    audible = x[np.abs(x) > 0.02]
    if not audible.size:
        raise ValueError("voice_silent")
    rms = np.sqrt(np.mean(audible ** 2))
    if not np.isfinite(rms) or rms <= 0:
        raise ValueError("voice_invalid")
    return fade(x * 0.12 / rms, 0.004, 0.03)


# --- Music ----------------------------------------------------------------------------------------------------------
# Chords as semitones from the root, one per bar, and how bright and dense each mood is.
MOODS = {
    "malinconica": (57, [(0, 3, 7, 10), (-4, 0, 3, 7), (-9, -5, -2, 2), (-2, 2, 5, 9)], 0.75),
    "misteriosa": (50, [(0, 3, 7, 14), (1, 5, 8, 12), (0, 3, 7, 10), (-2, 2, 5, 12)], 0.55),
    "tenera": (60, [(0, 4, 7, 14), (-3, 0, 4, 7), (-7, -3, 0, 4), (-5, -1, 2, 7)], 0.8),
    "tesa": (52, [(0, 3, 7, 8), (0, 3, 6, 10), (1, 5, 8, 13), (-1, 2, 5, 8)], 0.6),
    "epica": (50, [(0, 7, 12, 15), (-4, 3, 8, 12), (3, 7, 10, 15), (-2, 5, 10, 14)], 0.95),
    "luminosa": (62, [(0, 4, 7, 11), (-5, -1, 2, 6), (-3, 0, 4, 7), (-7, -3, 0, 4)], 1.0),
}


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def piano(note, seconds, strength):
    n, f = t(seconds), hz(note)
    x = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + 0.0004 * k * k) * n) * np.exp(-n * (0.9 + 0.55 * k)) / k ** 1.7 for k in range(1, 8))
    knock = lowpass(rng.standard_normal(len(n)) * np.exp(-n * 90), 900) * 0.25
    return fade((x + knock) * strength, 0.004, 0.15)


def pad(notes, seconds):
    n = t(seconds)
    x = sum(np.sin(2 * np.pi * hz(m) * d * n + p) + 0.35 * np.sin(4 * np.pi * hz(m) * d * n + p) for m in notes for d, p in ((0.997, 0.3), (1.003, 1.9)))
    return fade(x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * n)), min(1.4, seconds / 3), min(1.6, seconds / 3))


def music(mood, tempo, seconds, turn):
    """turn: when the story turns. Before it the melody is sparse, after it an octave opens above."""
    root, chords, bright = MOODS[mood]
    bar, out = 240 / tempo, np.zeros(int((seconds + 6) * SR))

    def put(x, at, level):
        i = max(0, int(at * SR))
        x = x[: max(0, len(out) - i)]
        out[i: i + len(x)] += x * level

    count = int(seconds / bar) + 1
    for b in range(count):
        at, chord = b * bar, chords[b % len(chords)]
        put(pad([root + c - 12 for c in chord], bar * 1.25), at, 0.018)
        put(piano(root + chord[0] - 24, bar * 1.2, 0.8), at, 0.16)
        late, steps = at > turn, 8 if tempo < 90 else 6
        order = [0, 2, 1, 3, 2, 1, 3, 2]
        for s in range(steps):
            if s and rng.random() > (0.75 if late else 0.5):
                continue
            note = root + chord[order[(s + b) % 8] % len(chord)] + (12 if late and s % 3 == 0 else 0)
            put(piano(note, 2.2, 0.5 + 0.5 * rng.random()), at + s * bar / steps + rng.normal(0, 0.008), 0.11 * bright + 0.03)
    return fade(reverb(out, 2.8, 0.45)[: int(seconds * SR)], 0.4, 2.2)


# --- Effects --------------------------------------------------------------------------------------------------------
RECORDED = os.environ.get("EFFECTS", "")  # Folder of effects made by MOSS-SoundEffect v2.0 (Apache 2.0), one file for each name.


def effect(name):
    path = os.path.join(RECORDED, name + ".wav")
    if RECORDED and os.path.exists(path):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
        x = np.frombuffer(r.stdout, "<f4").astype(np.float64)[: 4 * SR]
        return fade(x * 0.05 / max(1e-6, np.sqrt(np.mean(x[np.abs(x) > 0.01] ** 2) if (np.abs(x) > 0.01).any() else 1)), 0.01, 0.8)
    if name in ("impact", "explosion", "thunder", "roar", "sword"):
        n = t({"impact": 0.9, "sword": 0.8}.get(name, 2.6))
        noise = rng.standard_normal(len(n))
        if name == "sword":
            ring = sum(np.sin(2 * np.pi * f * n) * a for f, a in ((2900, 1), (4350, .6), (6120, .4)))
            return reverb((ring * np.exp(-n * 7) * 0.5 + band(noise, 3000, 9000) * np.exp(-n * 16)) * 0.09, 0.9, 0.3)
        low = {"impact": 220, "explosion": 420, "thunder": 160, "roar": 380}[name]
        shape = np.exp(-n * (9 if name == "impact" else 1.6)) if name != "roar" else np.sin(np.pi * n / n[-1]) ** 0.7 * (1 + 0.5 * np.sin(2 * np.pi * 27 * n))
        x = lowpass(noise, low) * shape
        return reverb(fade(x * 0.06 / np.sqrt(np.mean(x ** 2)), 0.005, 0.5), 1.6, 0.35)
    if name == "tram_bell":
        x = np.zeros(int(2.4 * SR))
        for at in (0, 0.42):
            n = t(1.9)
            ding = sum(np.sin(2 * np.pi * f * n) * np.exp(-n * d) * a for f, d, a in ((1180, 2.6, 1), (2360, 4, .5), (3190, 5, .35), (4720, 8, .2)))
            x[int(at * SR): int(at * SR) + len(ding)] += ding
        return reverb(x * 0.1, 1.6, 0.25)
    if name == "tram_run":
        n = t(3.2)
        x = lowpass(rng.standard_normal(len(n)), 190) * 1.6
        for at in np.arange(0.1, 3.0, 0.62):
            for d in (0, 0.13):
                i = int((at + d) * SR)
                k = t(0.09)
                x[i: i + len(k)] += band(rng.standard_normal(len(k)), 250, 1400) * np.exp(-k * 50) * 0.9
        return fade(x * 0.22, 0.6, 1.0)
    if name == "rain":
        n = t(4)
        x = band(rng.standard_normal(len(n)), 900, 7500) * 0.35
        return fade(x * 0.09, 0.7, 1.4)
    if name == "wind":
        n = t(3.6)
        x = band(rng.standard_normal(len(n)), 180, 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.33 * n - 1))
        return fade(x * 0.2, 0.9, 1.3)
    if name == "footsteps":
        x = np.zeros(int(2 * SR))
        for at in (0.05, 0.55, 1.05, 1.5):
            k = t(0.14)
            step = band(rng.standard_normal(len(k)), 90, 1100) * np.exp(-k * 38)
            x[int(at * SR): int(at * SR) + len(k)] += step
        return reverb(x * 0.32, 0.8, 0.2)
    if name == "door":
        n = t(1.3)
        hiss = band(rng.standard_normal(len(n)), 1500, 6000) * np.exp(-n * 4) * 0.35
        clunk = np.zeros(len(n))
        k = t(0.3)
        clunk[int(0.75 * SR): int(0.75 * SR) + len(k)] = np.sin(2 * np.pi * 85 * k) * np.exp(-k * 18) * 1.4
        return reverb((hiss + clunk) * 0.16, 0.9, 0.2)
    if name == "magic":
        x = np.zeros(int(2.6 * SR))
        for i, m in enumerate((84, 88, 91, 95, 98, 103)):
            p = t(1.4)
            x[int(i * 0.09 * SR): int(i * 0.09 * SR) + len(p)] += np.sin(2 * np.pi * hz(m) * p) * np.exp(-p * 3.2)
        return reverb(x * 0.035, 2.2, 0.7)
    if name == "heartbeat":
        x = np.zeros(int(2.4 * SR))
        for at in (0.05, 0.33, 1.1, 1.38):
            k = t(0.22)
            x[int(at * SR): int(at * SR) + len(k)] += np.sin(2 * np.pi * 56 * k) * np.exp(-k * 17)
        return x * 0.45
    if name == "water":
        x = np.zeros(int(2.6 * SR))
        for at, f in ((0.05, 700), (0.7, 950), (1.25, 610), (1.8, 1100)):
            k = t(0.35)
            x[int(at * SR): int(at * SR) + len(k)] += np.sin(2 * np.pi * f * k * (1 + 0.9 * k)) * np.exp(-k * 15)
        return reverb(x * 0.11, 2.2, 0.6)
    return np.zeros(1)


def own(x, seconds):
    """Master's track (samples, 2 sides), as long as the episode: a shorter one starts again under its own end, and the level is that of music()."""
    x = x * 0.065 / max(1e-6, np.sqrt(np.mean(x ** 2)))
    loud = np.flatnonzero(np.abs(x).max(1) > 0.01)
    if len(loud) == 0:
        return np.zeros((int(seconds * SR), 2))
    x = x[loud[0]: loud[-1] + 1]  # Silence at the ends would leave a hole where the track starts again.
    total, over = int(seconds * SR), min(int(1.5 * SR), len(x) // 4)
    out = x[:total]
    while len(out) < total:
        k = np.linspace(0, 1, over)[:, None]
        out = np.concatenate([out[:-over], out[-over:] * np.sqrt(1 - k) + x[:over] * np.sqrt(k), x[over:]])[:total]
    return np.stack([fade(out[:, c], 0.4, 2.2) for c in (0, 1)], 1)


def mix(voices, sound, rows, seconds, wet, track=None):
    """voices: (start, samples). rows: effect of each line. wet: seconds in which it rains on screen."""
    total = int(seconds * SR)
    voice, other = np.zeros(total), np.zeros(total)

    def put(track, x, at, level=1.0):
        i = max(0, int(at * SR))
        x = x[: max(0, total - i)]
        track[i: i + len(x)] += x * level

    for (at, x), row in zip(voices, rows):
        put(voice, x, at)
        if row["suono"] != "none":
            put(other, effect(row["suono"]), at - 0.15)
    for start, end in wet:
        n = t(max(0.5, end - start))
        put(other, fade(band(rng.standard_normal(len(n)), 700, 6500), 0.8, 0.8), start, 0.012)
    turn = voices[int(len(voices) * 0.66)][0]
    tune = music(sound["atmosfera"], sound["tempo"], seconds, turn) if track is None else None
    sides = (tune, np.roll(tune, 420)) if track is None else own(track, seconds).T
    # The music steps back while somebody speaks.
    level = np.convolve(np.abs(voice)[::480], np.ones(35) / 35, "same")
    duck = np.interp(np.arange(total), np.arange(len(level)) * 480, 1 - 0.62 * np.clip(level / 0.03, 0, 1))
    voice = voice + 0.07 * (reverb(voice, 0.7, 1.0) - voice)
    left = voice + other + sides[0] * 0.75 * duck
    # A few milliseconds between the two sides give the music and the effects some width.
    right = voice + np.roll(other, 260) + sides[1] * 0.75 * duck
    out = np.stack([left, right], 1)
    return np.tanh(out * 1.1) / 1.1

