"""Dialoghi doppiati locali per il motore AION: scratch track PRIMA dell'animazione.

Flusso (come in produzione vera):
 1. copione JSON: personaggi con voce/pitch/velocita', battute IT+EN;
 2. sintesi vocale locale (backend gratuito offline) battuta per battuta;
 3. scratch track: le durate MISURATE dell'audio fissano la timeline;
 4. lip-sync dall'inviluppo vocale + visemi approssimati dal testo,
    acting facciale (sopracciglia, occhi, guance, testa) legato a voce/emozione;
 5. mix con musica procedurale che si abbassa sotto la voce (ducking),
    SFX sintetizzati e loudness controllata;
 6. render verticale con bolle/sottotitoli opzionali.

Backend (tutti gratuiti, offline, nessuna chiave):
 piper   voce neurale leggera, italiano vero (binario + voce .onnx locale)
 kokoro  voce neurale migliore, IT (if_sara/im_nicola) + EN, piu' pesante
 espeak  eSpeak-NG: robotico ma italiano vero e leggerissimo
 flite   filtro ffmpeg libflite: gia' nel sistema, SOLO inglese
 blip    fallback procedurale formanti (non sono parole: onesto)

Uso:
 python3 studio/dialogue_tts_25d.py --check
 python3 studio/dialogue_tts_25d.py --sample --out-dir out-dialoghi
 python3 studio/dialogue_tts_25d.py --script copione.json --out-dir out --backend auto
"""
import argparse, importlib.util, json, math, os, re, shutil, subprocess, sys, tempfile, time, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SR = 44100
BACKENDS = ("auto", "piper", "kokoro", "espeak", "flite", "blip")
EMOTIONS = ("neutra", "gioia", "sorpresa", "serio", "triste", "rabbia")
# Preset voce per personaggio: (voce flite, voce kokoro it, voce kokoro en, pitch, base blip Hz)
PRESETS = {
    "criceto": {"kind": "criceto", "flite": "slt", "kokoro_it": "if_sara", "kokoro_en": "af_bella",
                "pitch": 1.38, "speed": 1.05, "blip_hz": 520, "color": (255, 170, 60), "piper_it": "it_IT-paola-medium"},
    "papera": {"kind": "papera", "flite": "kal", "kokoro_it": "if_sara", "kokoro_en": "af_aoede",
               "pitch": 1.42, "speed": 1.0, "blip_hz": 430, "color": (255, 220, 80), "piper_it": "it_IT-paola-medium"},
    "aion": {"kind": "aion", "flite": "awb", "kokoro_it": "im_nicola", "kokoro_en": "am_michael",
             "pitch": 0.92, "speed": 0.98, "blip_hz": 210, "color": (120, 200, 255), "piper_it": "it_IT-riccardo-x_low"},
    "narratore": {"kind": "aion", "flite": "rms", "kokoro_it": "im_nicola", "kokoro_en": "bm_george",
                  "pitch": 0.9, "speed": 0.96, "blip_hz": 180, "color": (190, 170, 255), "piper_it": "it_IT-riccardo-x_low"},
    "femmina": {"kind": "generico", "flite": "slt", "kokoro_it": "if_sara", "kokoro_en": "af_heart",
                "pitch": 1.05, "speed": 1.0, "blip_hz": 330, "color": (255, 150, 190), "piper_it": "it_IT-paola-medium"},
    "maschio": {"kind": "generico", "flite": "kal", "kokoro_it": "im_nicola", "kokoro_en": "am_fenrir",
                "pitch": 0.95, "speed": 1.0, "blip_hz": 220, "color": (140, 220, 160), "piper_it": "it_IT-riccardo-x_low"},
}
# Tema musicale (leitmotiv) per personaggio: 3 note che lo annunciano.
THEMES = {"criceto": [659.3, 784.0, 880.0], "papera": [523.3, 659.3, 784.0],
          "aion": [523.3, 784.0, 1046.5], "narratore": [392.0, 523.3, 659.3],
          "femmina": [587.3, 740.0, 880.0], "maschio": [329.6, 392.0, 493.9]}
SAMPLE_SCRIPT = {
    "title": "Criceto contro Papera: la sfida",
    "language": "en", "subtitle_language": "it",
    "characters": {
        "AION": {"preset": "aion"},
        "Criceto": {"preset": "criceto"},
        "Papera": {"preset": "papera"},
    },
    "options": {"subtitles": True, "bubbles": True, "music": True, "sfx": True},
    "lines": [
        {"chi": "AION", "testo_en": "Welcome to the AION Arena! Today, hamster versus duck!",
         "testo_it": "Benvenuti nell'AION Arena! Oggi criceto contro papera!",
         "pausa": 0.35, "emozione": "gioia", "sfx": "ding"},
        {"chi": "Criceto", "testo_en": "I trained all winter. Those sunflower seeds are mine!",
         "testo_it": "Mi sono allenato tutto l'inverno. Quei semi di girasole sono miei!",
         "pausa": 0.3, "emozione": "serio"},
        {"chi": "Papera", "testo_en": "Ha! I swim, I fly, and I always win the photo finish!",
         "testo_it": "Ah! Nuoto, volo e vinco sempre al fotofinish!",
         "pausa": 0.3, "emozione": "gioia"},
        {"chi": "Criceto", "testo_en": "Then let's race! Three, two, one... go!",
         "testo_it": "Allora corriamo! Tre, due, uno... via!",
         "pausa": 0.25, "emozione": "sorpresa", "sfx": "whoosh"},
        {"chi": "Papera", "testo_en": "Wait! My lucky feather! ... Okay. Now go!",
         "testo_it": "Aspetta! La mia piuma fortunata! ... Ok. Ora via!",
         "pausa": 0.35, "emozione": "sorpresa", "sfx": "boing"},
        {"chi": "AION", "testo_en": "And they are off! Who wins? Tell us in the comments!",
         "testo_it": "E sono partiti! Chi vince? Ditevelo nei commenti!",
         "pausa": 0.4, "emozione": "gioia", "sfx": "ding"},
    ],
}


SAMPLE_SCRIPT_IT = {**SAMPLE_SCRIPT, "language": "it", "subtitle_language": "en",
                    "title": "Criceto contro Papera: la sfida (voci italiane Piper)"}

# ---------------------------------------------------------------- copione
def _clip(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return min(hi, max(lo, v)) if math.isfinite(v) else default


def normalize_script(raw):
    """Valida e normalizza il copione; chiavi italiane o inglesi equivalenti."""
    if not isinstance(raw, dict):
        raise ValueError("copione non valido: serve un oggetto JSON")
    lang = str(raw.get("language") or raw.get("lingua") or "en")  # Mirko: voci EN default, IT solo esplicito.lower()[:2]
    if lang not in ("it", "en"):
        raise ValueError("lingua non supportata: " + lang + " (it/en)")
    sub_lang = str(raw.get("subtitle_language") or raw.get("lingua_sottotitoli") or lang).lower()[:2]
    if sub_lang not in ("it", "en"):
        raise ValueError("lingua sottotitoli non supportata: " + sub_lang)
    chars_raw = raw.get("characters") or raw.get("personaggi") or {}
    if not isinstance(chars_raw, dict) or not chars_raw:
        raise ValueError("copione senza personaggi")
    characters = {}
    for name, cfg in chars_raw.items():
        cfg = cfg if isinstance(cfg, dict) else {}
        preset_name = str(cfg.get("preset") or name).lower()
        preset = PRESETS.get(preset_name, PRESETS["femmina"])
        color = cfg.get("color") or cfg.get("colore") or preset["color"]
        try:
            color = tuple(int(min(255, max(0, c))) for c in list(color)[:3])
            if len(color) != 3:
                raise ValueError
        except (TypeError, ValueError):
            color = preset["color"]
        characters[str(name)[:40]] = {
            "preset": preset_name if preset_name in PRESETS else "femmina",
            "kind": str(cfg.get("kind") or cfg.get("tipo") or preset["kind"])[:20],
            "voice": cfg.get("voice") or cfg.get("voce"),
            "pitch": _clip(cfg.get("pitch"), 0.5, 2.0, preset["pitch"]),
            "speed": _clip(cfg.get("speed", cfg.get("velocita")), 0.5, 2.0, preset["speed"]),
            "color": color, "theme": cfg.get("theme") or cfg.get("tema") or THEMES[preset_name if preset_name in THEMES else "femmina"],
        }
    lines_raw = raw.get("lines") or raw.get("battute") or []
    if not isinstance(lines_raw, list) or not lines_raw:
        raise ValueError("copione senza battute")
    lines = []
    for i, ln in enumerate(lines_raw[:40]):
        if not isinstance(ln, dict):
            raise ValueError(f"battuta {i + 1} non valida")
        who = str(ln.get("chi") or ln.get("character") or ln.get("personaggio") or "")[:40]
        if who not in characters:
            raise ValueError(f"battuta {i + 1}: personaggio sconosciuto {who!r}")
        text_it = str(ln.get("testo_it") or (ln.get("testo") if lang == "it" else "") or "").strip()[:300]
        text_en = str(ln.get("testo_en") or (ln.get("testo") if lang == "en" else "") or "").strip()[:300]
        spoken = text_it if lang == "it" else text_en
        if not spoken:
            raise ValueError(f"battuta {i + 1}: manca il testo parlato ({lang})")
        emotion = str(ln.get("emozione") or ln.get("emotion") or "neutra").lower()
        lines.append({
            "chi": who, "testo": spoken, "testo_it": text_it, "testo_en": text_en,
            "sottotitolo": (text_it if sub_lang == "it" else text_en) or spoken,
            "pausa": _clip(ln.get("pausa", ln.get("pause")), 0.0, 3.0, 0.3),
            "emozione": emotion if emotion in EMOTIONS else "neutra",
            "sfx": str(ln.get("sfx") or "")[:20] or None,
        })
    opts = raw.get("options") or raw.get("opzioni") or {}
    options = {k: bool(opts.get(k, True)) for k in ("subtitles", "bubbles", "music", "sfx", "sting", "captions_sidecar")}
    if "sottotitoli" in opts:
        options["subtitles"] = bool(opts["sottotitoli"])
    if "bolle" in opts:
        options["bubbles"] = bool(opts["bolle"])
    if "musica" in opts:
        options["music"] = bool(opts["musica"])
    return {"title": str(raw.get("title") or raw.get("titolo") or "Dialogo AION")[:90],
            "language": lang, "subtitle_language": sub_lang,
            "characters": characters, "lines": lines, "options": options}


# ---------------------------------------------------------------- backend
_FILTER_CACHE = {}


def _ffmpeg_has_filter(name):
    if name in _FILTER_CACHE:
        return _FILTER_CACHE[name]
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True,
                             text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    _FILTER_CACHE[name] = bool(re.search(rf"\s{name}\s", out))
    return _FILTER_CACHE[name]


def piper_binary():
    """Binario Piper: PATH, poi workspace (venv piper-tts, poi portable).

    Il venv piper-tts e' preferito: il binario portable 2023.11 crasha con
    la voce it_IT-paola-medium (fonemi multi-codepoint), il venv la legge.
    """
    found = shutil.which("piper")
    if found:
        return found
    home = Path.home() / "workspace"
    for cand in (home / "tools" / "piper-venv" / "bin" / "piper",
                 home / "tools" / "piper" / "piper"):
        if cand.exists():
            return str(cand)
    return None


def piper_voices():
    """Voci Piper locali: $AION_PIPER_VOICES, studio/voices-piper/, ~/workspace/models/piper."""
    found = []
    roots = [os.environ.get("AION_PIPER_VOICES", ""), str(HERE / "voices-piper"),
             str(Path.home() / "workspace" / "models" / "piper")]
    for root in roots:
        if root and Path(root).is_dir():
            found += sorted(str(p) for p in Path(root).glob("*.onnx"))
    return found


def detect_backends():
    """Cosa gira DAVVERO qui, senza fingere: binari/modelli/moduli presenti."""
    kokoro_models = Path(os.environ.get("KOKORO", HERE))
    kokoro_ok = bool(importlib.util.find_spec("kokoro_onnx")) and \
        (kokoro_models / "kokoro-v1.0.onnx").exists() and (kokoro_models / "voices-v1.0.bin").exists()
    voices = piper_voices()
    return {
        "piper": {"available": bool(piper_binary()) and bool(voices),
                  "binary": piper_binary(), "voices": voices,
                  "languages": ["it", "en"], "license": "MIT (voci: licenza per-voce)",
                  "ram_mb": [100, 400], "disk_mb": "binario ~30 + voce 20-65",
                  "note": "binario in ~/workspace/tools (venv piper-tts) + voci in ~/workspace/models/piper; installazione: docs/dialoghi-tts.md"},
        "kokoro": {"available": kokoro_ok,
                   "module": bool(importlib.util.find_spec("kokoro_onnx")),
                   "models_dir": str(kokoro_models),
                   "languages": ["it", "en"], "license": "Apache-2.0 (codice e modello)",
                   "ram_mb": [300, 900], "disk_mb": "~340 (modello+voci)",
                   "note": "hook gia' in sound.speak/render.py; runtime e modello vanno installati in locale"},
        "espeak": {"available": bool(shutil.which("espeak-ng") or shutil.which("espeak")),
                   "binary": shutil.which("espeak-ng") or shutil.which("espeak"),
                   "languages": ["it", "en"], "license": "GPL-3.0",
                   "ram_mb": [20, 80], "disk_mb": "~15",
                   "note": "robotico ma italiano vero; ottimo fallback leggero"},
        "flite": {"available": _ffmpeg_has_filter("flite"),
                  "binary": shutil.which("ffmpeg"), "voices": ["awb", "kal", "kal16", "rms", "slt"],
                  "languages": ["en"], "license": "BSD-style (CMU Flite) via ffmpeg",
                  "ram_mb": [20, 60], "disk_mb": "0 (gia' nel sistema)",
                  "note": "SOLO inglese: mai usarlo per leggere italiano"},
        "blip": {"available": True, "languages": ["it", "en"], "license": "codice AION",
                 "ram_mb": [10, 40], "disk_mb": 0,
                 "note": "blip formanti procedurali: ritmo e labiale, NON parole"},
    }


def choose_backend(language, requested="auto", detected=None):
    """auto: italiano vero prima di tutto; flite mai per l'italiano."""
    detected = detected or detect_backends()
    if requested != "auto":
        if requested not in BACKENDS:
            raise ValueError("backend non valido: " + str(requested))
        if not detected[requested]["available"]:
            raise ValueError(f"backend {requested} non disponibile qui: {detected[requested]['note']}")
        if requested == "flite" and language == "it":
            raise ValueError("flite parla solo inglese: per l'italiano serve piper/kokoro/espeak (o blip onesti)")
        return requested
    order = ["piper", "kokoro", "espeak", "blip"] if language == "it" \
        else ["kokoro", "piper", "flite", "espeak", "blip"]
    for name in order:
        if detected[name]["available"]:
            return name
    return "blip"


def _run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **kw)
    if r.returncode:
        raise RuntimeError(cmd[0] + ": " + (r.stderr or r.stdout)[-400:])
    return r


def read_wav_any(path):
    """Qualsiasi audio -> mono float32 44.1k via ffmpeg (gia' presente)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
                        "-ac", "1", "-ar", str(SR), "-"], capture_output=True, timeout=120)
    if r.returncode:
        raise RuntimeError("ffmpeg decode: " + r.stderr.decode("utf-8", "replace")[-300:])
    x = np.frombuffer(r.stdout, "<f4").astype(np.float64)
    if not x.size or not np.isfinite(x).all():
        raise ValueError("audio vuoto o non valido: " + str(path))
    return x


def write_wav(path, x, channels=1):
    x = np.asarray(x, dtype=np.float64)
    if channels == 1:
        x = x.reshape(-1, 1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return str(path)


def _pitch_tempo(x, pitch, tempo, tmp):
    """Pitch/tempo indipendenti con rubberband ffmpeg (se presente)."""
    if abs(pitch - 1) < 0.01 and abs(tempo - 1) < 0.01:
        return x
    src, dst = Path(tmp) / "in.wav", Path(tmp) / "out.wav"
    write_wav(src, x)
    if _ffmpeg_has_filter("rubberband"):
        af = f"rubberband=pitch={pitch:.3f}:tempo={tempo:.3f}"
    else:  # ripiego: asetrate cambia pitch+durata, atempo corregge la durata
        af = f"asetrate={SR}*{pitch:.3f},aresample={SR},atempo={tempo / pitch:.3f}"
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", af, str(dst)])
    return read_wav_any(dst)


def _trim_normalize(x, target_rms=0.16):
    loud = np.flatnonzero(np.abs(x) > 0.008)
    if not loud.size:
        raise ValueError("voce silenziosa")
    x = x[max(0, loud[0] - int(0.02 * SR)): loud[-1] + int(0.05 * SR)]
    rms = float(np.sqrt(np.mean(x ** 2))) or 1e-9
    x = x * (target_rms / rms)
    peak = float(np.abs(x).max())
    if peak > 0.92:
        x *= 0.92 / peak
    fade = min(len(x) // 2, int(0.008 * SR))
    if fade:
        x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return x


def blip_line(text, base_hz, speed=1.0):
    """Blip formanti migliorati: una sillaba per gruppo vocalico, intonazione da punteggiatura."""
    syllables = max(2, len(re.findall(r"[aeiouàèéìòù]+", text.lower())) or len(text) // 4)
    question = text.strip().endswith("?")
    out = []
    rng = np.random.default_rng(abs(hash(text)) % 99991)
    for i in range(syllables):
        dur = (0.105 + 0.035 * rng.random()) / speed
        n = int(dur * SR); t = np.arange(n) / SR
        arc = i / max(1, syllables - 1)
        f0 = base_hz * (1.12 - 0.22 * arc + (0.35 * arc ** 2 if question else 0)) \
            * (1 + 0.05 * np.sin(2 * np.pi * 5.5 * t))
        phase = 2 * np.pi * np.cumsum(f0) / SR
        vowel = "aeiou"[i % 5]
        formants = {"a": (730, 1090), "e": (530, 1840), "i": (270, 2290),
                    "o": (570, 840), "u": (300, 870)}[vowel]
        x = np.sin(phase) + 0.55 * np.sin(2 * phase) + 0.3 * np.sin(3 * phase)
        for f, a in zip(formants, (0.35, 0.2)):
            x += a * np.sin(2 * np.pi * f * t + phase * 0.1) * np.exp(-t * 9)
        env = np.sin(np.pi * np.minimum(1, t / dur)) ** 1.4
        out.append(x * env * 0.32)
        out.append(np.zeros(int(0.028 * SR / speed)))
    return _trim_normalize(np.concatenate(out) if out else np.zeros(SR // 4))


def synthesize_line(backend, text, character, language):
    """Una battuta -> (campioni mono 44.1k, voce usata). Solo software locale."""
    preset = PRESETS[character["preset"]]
    pitch, speed = character["pitch"], character["speed"]
    with tempfile.TemporaryDirectory(prefix="aion-tts-") as tmp:
        tmp = Path(tmp); raw = tmp / "line.wav"
        if backend == "blip":
            return blip_line(text, preset["blip_hz"] * pitch, speed), "blip-formanti"
        if backend == "flite":
            voice = character["voice"] if character["voice"] in ("awb", "kal", "kal16", "rms", "slt") \
                else preset["flite"]
            (tmp / "text.txt").write_text(text, encoding="utf-8")
            _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                  "-i", f"flite=textfile=text.txt:voice={voice}", str(raw)], cwd=tmp)
            x = _pitch_tempo(read_wav_any(raw), pitch, speed, tmp)
            return _trim_normalize(x), f"flite:{voice}"
        if backend == "espeak":
            binary = shutil.which("espeak-ng") or shutil.which("espeak")
            voice = character["voice"] or language
            _run([binary, "-v", str(voice), "-p", str(int(min(99, max(0, 50 + (pitch - 1) * 70)))),
                  "-s", str(int(165 * speed)), "-w", str(raw), text])
            return _trim_normalize(read_wav_any(raw)), f"espeak:{voice}"
        if backend == "piper":
            voices = piper_voices()
            wanted = character["voice"]
            cast_voice = preset.get("piper_it") if language == "it" else None
            model = wanted if wanted and Path(str(wanted)).exists() else next(
                (v for v in voices if cast_voice and Path(v).stem == cast_voice),
                next((v for v in voices if Path(v).name.startswith(language + "_")),
                     voices[0] if voices else None))
            if not model:
                raise ValueError("piper: nessuna voce .onnx locale trovata")
            binary = piper_binary()
            if not binary:
                raise ValueError("piper: binario non trovato (docs/dialoghi-tts.md)")
            if "piper-venv" in binary:  # piper-tts pip: flag corti
                cmd = [binary, "-m", str(model), "-f", str(raw),
                       "--length-scale", f"{1 / speed:.3f}"]
            else:  # binario portable rhasspy
                cmd = [binary, "--model", str(model), "--output_file", str(raw),
                       "--length_scale", f"{1 / speed:.3f}"]
            _run(cmd, input=text)
            x = _pitch_tempo(read_wav_any(raw), pitch, 1.0, tmp)
            return _trim_normalize(x), f"piper:{Path(model).stem}"
        if backend == "kokoro":
            from kokoro_onnx import Kokoro  # import pigro: pesante, solo se scelto
            models = Path(os.environ.get("KOKORO", HERE))
            engine = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
            voice = character["voice"] or preset["kokoro_it" if language == "it" else "kokoro_en"]
            audio, rate = engine.create(text, voice=voice, speed=speed,
                                        lang="it" if language == "it" else "en-us")
            write_wav(raw, np.asarray(audio, dtype=np.float64) if rate == SR else
                      np.interp(np.arange(int(len(audio) * SR / rate)),
                                np.arange(len(audio)) * SR / rate, np.asarray(audio, dtype=np.float64)))
            x = _pitch_tempo(read_wav_any(raw), pitch, 1.0, tmp)
            return _trim_normalize(x), f"kokoro:{voice}"
    raise ValueError("backend sconosciuto: " + backend)


# ---------------------------------------------------------------- lip-sync / acting
VISEME_OPEN = {"A": 1.0, "E": 0.55, "I": 0.4, "O": 0.85, "U": 0.6, "M": 0.0,
               "F": 0.18, "S": 0.3, "L": 0.45, "N": 0.25}
_CHAR_VISEME = {**{c: "A" for c in "aà"}, **{c: "E" for c in "eèé"}, **{c: "I" for c in "iìy"},
                **{c: "O" for c in "oò"}, **{c: "U" for c in "uùw"}, **{c: "M" for c in "mbp"},
                **{c: "F" for c in "fv"}, **{c: "S" for c in "szcj"}, **{c: "L" for c in "lntd"}}


def visemes_for_text(text, duration):
    """Visemi approssimati: ogni grafema pesa, le vocali tengono la bocca aperta piu' a lungo."""
    chars = [c.lower() for c in text if c.isalpha() or c in " .,!?"]
    if not chars or duration <= 0:
        return []
    weights = [2.2 if c in "aeiouàèéìòù" else 0.7 if c == " " else 1.4 if c in ".,!?" else 1.0
               for c in chars]
    total, out, t = sum(weights), [], 0.0
    for c, w in zip(chars, weights):
        dur = duration * w / total
        out.append({"t": round(t, 3), "dur": round(dur, 3),
                    "viseme": _CHAR_VISEME.get(c, "N"), "char": c})
        t += dur
    return out


def envelope(x, window_s=0.04):
    """Inviluppo RMS normalizzato 0..1: guida apertura bocca e ducking musica."""
    win = max(1, int(window_s * SR))
    n = max(1, len(x) // win)
    rms = np.sqrt(np.mean(x[:n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    ref = np.percentile(rms, 92) if n > 4 else (rms.max() or 1)
    env = np.clip(rms / max(ref, 1e-9), 0, 1)
    if n > 2:  # smoothing: la bocca non deve tremare a ogni campione
        env = np.convolve(np.pad(env, (1, 1), mode="edge"), [0.25, 0.5, 0.25], "valid")
    return [round(float(v), 3) for v in env]


def mouth_at(line, t):
    """(apertura 0..1, visema) al tempo t dentro la battuta: inviluppo x forma del grafema."""
    local = t - line["start"]
    if local < 0 or local > line["duration"]:
        return 0.0, "M"
    env = line["envelope"]
    idx = min(len(env) - 1, int(local / 0.04)) if env else 0
    vis = "N"
    for v in line["visemes"]:
        if v["t"] <= local < v["t"] + v["dur"]:
            vis = v["viseme"]; break
    return float(env[idx] if env else 0) * VISEME_OPEN.get(vis, 0.3), vis


def acting_at(line, t):
    """Acting facciale: emozione + energia vocale + battito palpebre deterministico."""
    open_, vis = mouth_at(line, t)
    emo = line.get("emozione", "neutra") if line else "neutra"
    brow = {"gioia": -0.5, "sorpresa": -1.0, "serio": 0.7, "triste": 0.45,
            "rabbia": 1.0, "neutra": 0.0}[emo]
    eye = {"sorpresa": 1.35, "gioia": 0.8, "triste": 0.7, "rabbia": 0.75}.get(emo, 1.0)
    blink = 1.0 if (t % 3.7) > 0.11 else 0.08
    return {"mouth_open": open_, "viseme": vis, "brow": brow + open_ * -0.25,
            "eye_open": eye * blink, "cheek": 0.6 if emo == "gioia" else 0.15,
            "head_bob": open_ * 7.0, "head_tilt": (open_ - 0.3) * 4.0,
            "energy": open_}


# ---------------------------------------------------------------- scratch + mix
def build_scratch(script, backend="auto", lead=0.35, tail=0.7):
    """PRIMA l'audio: sintetizza, misura, fissa la timeline. Ritorna (timeline, campioni)."""
    script = normalize_script(script)
    backend = choose_backend(script["language"], backend)
    t, timeline, chunks = lead, [], []
    for ln in script["lines"]:
        started = time.perf_counter()
        x, voice = synthesize_line(backend, ln["testo"], script["characters"][ln["chi"]],
                                   script["language"])
        dur = len(x) / SR
        timeline.append({**ln, "start": round(t, 3), "end": round(t + dur, 3),
                         "duration": round(dur, 3), "voice": voice, "backend": backend,
                         "envelope": envelope(x), "visemes": visemes_for_text(ln["testo"], dur),
                         "synth_seconds": round(time.perf_counter() - started, 3)})
        chunks.append((t, x)); t += dur + ln["pausa"]
    total = t - (script["lines"][-1]["pausa"] if script["lines"] else 0) + tail
    audio = np.zeros(int(total * SR))
    for at, x in chunks:
        i = int(at * SR); audio[i:i + len(x)] += x[:len(audio) - i]
    return {"title": script["title"], "language": script["language"],
            "subtitle_language": script["subtitle_language"], "backend": backend,
            "characters": {k: {**v, "color": list(v["color"])} for k, v in script["characters"].items()},
            "options": script["options"], "lines": timeline,
            "duration": round(total, 3), "sample_rate": SR}, audio


def _music(seconds, sr=SR):
    """Musica procedurale leggera: accordi + arpeggio, nessuna libreria campioni."""
    n = int(seconds * sr); t = np.arange(n) / sr; out = np.zeros(n)
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    bar = 1.6
    for b in range(int(seconds / bar) + 1):
        chord = chords[b % len(chords)]; start = int(b * bar * sr)
        for f in chord:
            seg = min(n - start, int(bar * 1.15 * sr))
            if seg <= 0:
                continue
            tt = np.arange(seg) / sr
            out[start:start + seg] += 0.045 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 1.1)
        for s in range(4):
            f = chord[s % 3] * 2; at = start + int(s * bar / 4 * sr)
            seg = min(n - at, int(0.34 * sr))
            if seg <= 0:
                continue
            tt = np.arange(seg) / sr
            out[at:at + seg] += 0.05 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7)
    return out


def _sfx(name):
    if name == "ding":
        t = np.arange(int(0.7 * SR)) / SR
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
                   for f, a, d in ((1318, .16, 5), (1975, .08, 7), (2637, .04, 10)))
    if name == "whoosh":
        rng = np.random.default_rng(3); n = int(0.55 * SR)
        x = np.convolve(rng.standard_normal(n), np.ones(180) / 180, "same")
        return x * np.sin(np.pi * np.arange(n) / n) ** 2 * 1.4
    if name == "boing":
        t = np.arange(int(0.55 * SR)) / SR
        f = 160 + 260 * np.exp(-t * 4) * np.cos(2 * np.pi * 9 * t)
        return 0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)
    if name == "pop":
        t = np.arange(int(0.16 * SR)) / SR
        return 0.25 * np.sin(2 * np.pi * (500 + 900 * t) * t) * np.exp(-t * 26)
    return np.zeros(1)


def branding_sting():
    """Firma sonora AION: tre note ascendenti + ruggito morbido sintetizzato (0,9 s)."""
    out = np.zeros(int(0.95 * SR))
    for i, f in enumerate((523.3, 784.0, 1046.5)):
        n = int(0.55 * SR); t = np.arange(n) / SR; at = int(i * 0.16 * SR)
        out[at:at + n] += (0.16 * np.sin(2 * np.pi * f * t) + 0.06 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 4.5)
    n = int(0.7 * SR); t = np.arange(n) / SR
    out[:n] += 0.05 * np.sin(2 * np.pi * (82 + 26 * np.sin(2 * np.pi * 11 * t)) * t) * np.sin(np.pi * t / 0.7)
    return out


def _leitmotiv(notes):
    out = np.zeros(int(0.62 * SR))
    for i, f in enumerate(notes[:3]):
        n = int(0.34 * SR); t = np.arange(n) / SR; at = int(i * 0.13 * SR)
        out[at:at + n] += 0.055 * np.sin(2 * np.pi * f * t) * np.exp(-t * 6)
    return out


def mix_audio(timeline, voice, music=True, sfx=True):
    """Voce davanti, musica duckata dall'inviluppo, SFX alle battute, limiter morbido."""
    total = len(voice)
    duck_env = np.zeros(total)
    for ln in timeline["lines"]:
        for i, v in enumerate(ln["envelope"]):
            a = int((ln["start"] + i * 0.04) * SR); b = min(total, a + int(0.04 * SR))
            if a < total:
                duck_env[a:b] = np.maximum(duck_env[a:b], v)
    smooth = np.convolve(duck_env, np.ones(int(0.12 * SR)) / int(0.12 * SR), "same")
    tune = np.zeros(total)
    if music:
        m = _music(timeline["duration"])
        tune[:min(total, len(m))] = m[:min(total, len(m))]
    tune = tune * (1 - 0.72 * np.clip(smooth, 0, 1))
    effects = np.zeros(total)
    if sfx:
        for ln in timeline["lines"]:
            if ln.get("sfx"):
                x = _sfx(ln["sfx"]); i = max(0, int((ln["start"] - 0.05) * SR))
                effects[i:i + len(x)] += x[:total - i]
    if timeline["options"].get("sting", True):
        sting = branding_sting()
        effects[:len(sting)] += sting * 0.8
        at = max(0, total - len(sting))
        effects[at:at + len(sting)] += sting * 0.55
    seen = set()
    for ln in timeline["lines"]:  # leitmotiv alla prima entrata di ogni personaggio
        if ln["chi"] in seen:
            continue
        seen.add(ln["chi"])
        motif = _leitmotiv(timeline["characters"][ln["chi"]].get("theme") or THEMES["aion"])
        i = max(0, int((ln["start"] - 0.18) * SR))
        effects[i:i + len(motif)] += motif[:total - i]
    left = voice + tune + effects
    right = voice + np.roll(tune, 300) + np.roll(effects, 180)
    stereo = np.stack([left, right], 1)
    stereo = np.tanh(stereo * 1.15) / 1.15
    peak = float(np.abs(stereo).max()) or 1
    if peak > 0.94:
        stereo *= 0.94 / peak
    rms = float(np.sqrt(np.mean(stereo ** 2)))
    return stereo, {"peak_dbfs": round(20 * math.log10(float(np.abs(stereo).max()) or 1e-9), 2),
                    "rms_dbfs": round(20 * math.log10(rms or 1e-9), 2)}


# ---------------------------------------------------------------- disegno scena
def _font(size, bold=True):
    for path in (HERE / "fonts" / "Baloo2.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if path.exists():
            try:
                f = ImageFont.truetype(str(path), size)
                if path.name == "Baloo2.ttf":
                    f.set_variation_by_axes([800 if bold else 600])
                return f
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for w in text.split():
        if draw.textlength(cur + " " + w, font=font) <= width or not cur:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines[:4]


def _mouth(draw, cx, cy, w, act, beak=False):
    open_, vis = act["mouth_open"], act["viseme"]
    h = 4 + open_ * (30 if not beak else 34)
    if vis == "O" or vis == "U":
        draw.ellipse([cx - w * .32, cy - h / 2, cx + w * .32, cy + h / 2],
                     fill=(120, 40, 45), outline=(60, 30, 30), width=3)
    elif vis == "M" or open_ < 0.05:
        draw.arc([cx - w / 2, cy - 10, cx + w / 2, cy + 14], 15, 165, fill=(60, 30, 30), width=4)
    else:
        draw.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=max(1, int(h / 2) - 2),
                               fill=(130, 45, 50), outline=(60, 30, 30), width=3)
        if open_ > 0.35:  # lingua
            draw.ellipse([cx - w * .28, cy + h * .08, cx + w * .28, cy + h * .48], fill=(240, 120, 140))
        if vis == "F":  # denti su labbro
            draw.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 7], fill=(255, 255, 255))


def _eyes(draw, cx, cy, dx, act, r=13):
    for side in (-1, 1):
        ex = cx + side * dx
        h = max(2.0, r * 1.25 * act["eye_open"])
        draw.ellipse([ex - r, cy - h, ex + r, cy + h], fill=(255, 255, 255), outline=(50, 35, 40), width=3)
        if act["eye_open"] > 0.25:
            draw.ellipse([ex - r * .45, cy - r * .55, ex + r * .45, cy + r * .55], fill=(35, 25, 45))
            draw.ellipse([ex - 3, cy - r * .45, ex + 3, cy - r * .45 + 6], fill=(255, 255, 255))
        brow_y = cy - r * 1.7 + act["brow"] * 7
        tilt = act["brow"] * 6 * side
        draw.line([ex - r, brow_y + tilt, ex + r, brow_y - tilt], fill=(70, 45, 35), width=6)


def _hamster(draw, cx, cy, s, act, t, speaking):
    bounce = abs(math.sin(t * (7 if speaking else 2.2))) * (10 if speaking else 4) + act["head_bob"]
    cy -= bounce
    draw.ellipse([cx - 105 * s, cy + 150 * s, cx + 105 * s, cy + 182 * s], fill=(0, 0, 0, 55))
    for side in (-1, 1):  # orecchie con interno rosa
        ex, ey = cx + side * 72 * s, cy - 118 * s + (4 * s if speaking else 0)
        draw.ellipse([ex - 34 * s, ey - 34 * s, ex + 34 * s, ey + 34 * s],
                     fill=(196, 132, 74), outline=(90, 58, 35), width=max(2, int(4 * s)))
        draw.ellipse([ex - 18 * s, ey - 18 * s, ex + 18 * s, ey + 18 * s], fill=(250, 180, 180))
    squash = 1 + act["energy"] * 0.04
    draw.ellipse([cx - 112 * s * squash, cy - 128 * s / squash, cx + 112 * s * squash, cy + 158 * s],
                 fill=(222, 160, 96), outline=(90, 58, 35), width=max(2, int(5 * s)))
    for i in range(14):  # ciuffi pelo deterministici
        a = math.pi * (0.08 + 0.84 * i / 13)
        x0, y0 = cx + math.cos(a) * 104 * s, cy - 20 * s - math.sin(a) * 104 * s
        draw.line([x0, y0, x0 + math.cos(a) * 16 * s, y0 - math.sin(a) * 16 * s],
                  fill=(170, 112, 62), width=max(2, int(4 * s)))
    draw.ellipse([cx - 72 * s, cy - 62 * s, cx + 72 * s, cy + 128 * s], fill=(255, 238, 205))
    for side in (-1, 1):  # guance piene + blush
        draw.ellipse([cx + side * 78 * s - 34 * s, cy + 6 * s, cx + side * 78 * s + 34 * s, cy + 58 * s],
                     fill=(238, 184, 120))
        if act["cheek"] > 0.2:
            draw.ellipse([cx + side * 66 * s - 20 * s, cy + 22 * s, cx + side * 66 * s + 20 * s, cy + 44 * s],
                         fill=(255, 150, 150))
        arm = math.sin(t * 6 + side) * (26 if speaking else 7) * s
        draw.line([cx + side * 96 * s, cy + 62 * s, cx + side * 138 * s, cy + 26 * s - arm],
                  fill=(196, 132, 74), width=max(3, int(17 * s)))
        draw.ellipse([cx + side * 138 * s - 15 * s, cy + 26 * s - arm - 15 * s,
                      cx + side * 138 * s + 15 * s, cy + 26 * s - arm + 15 * s], fill=(250, 205, 170))
        draw.ellipse([cx + side * 52 * s - 30 * s, cy + 140 * s, cx + side * 52 * s + 30 * s, cy + 166 * s],
                     fill=(196, 132, 74), outline=(90, 58, 35), width=3)
    _eyes(draw, cx, cy - 52 * s, 42 * s, act, 14 * s)
    draw.ellipse([cx - 11 * s, cy - 22 * s, cx + 11 * s, cy - 6 * s], fill=(235, 120, 140))
    for side in (-1, 1):  # baffi
        for k in range(3):
            draw.line([cx + side * 24 * s, cy - 8 * s + k * 8 * s,
                       cx + side * 104 * s, cy - 22 * s + k * 15 * s], fill=(255, 250, 240), width=3)
    _mouth(draw, cx, cy + 30 * s, 56 * s, act)
    if act["mouth_open"] > 0.12:  # dentoni criceto
        draw.rectangle([cx - 13 * s, cy + 30 * s - (4 + act["mouth_open"] * 30 * s) / 2,
                        cx + 13 * s, cy + 38 * s], fill=(255, 255, 255), outline=(180, 170, 160))


def _duck(draw, cx, cy, s, act, t, speaking):
    bounce = abs(math.sin(t * (6 if speaking else 2.0) + 1)) * (9 if speaking else 4) + act["head_bob"]
    cy -= bounce
    draw.ellipse([cx - 105 * s, cy + 150 * s, cx + 105 * s, cy + 182 * s], fill=(0, 0, 0, 55))
    flap = math.sin(t * (9 if speaking else 2.4)) * (30 if speaking else 8) * s
    for side in (-1, 1):  # ali con piume
        wx, wy = cx + side * 92 * s, cy + 58 * s - flap * side
        draw.polygon([(cx + side * 55 * s, cy + 20 * s), (wx + side * 58 * s, wy - 34 * s),
                      (wx + side * 44 * s, wy + 48 * s), (cx + side * 48 * s, cy + 104 * s)],
                     fill=(250, 214, 92), outline=(150, 110, 40))
        for k in range(3):
            draw.arc([wx - 30 * s + side * k * 14 * s, wy - 18 * s + k * 16 * s,
                      wx + 34 * s + side * k * 14 * s, wy + 30 * s + k * 16 * s],
                     0, 180, fill=(220, 178, 70), width=3)
    draw.ellipse([cx - 104 * s, cy - 96 * s, cx + 104 * s, cy + 158 * s],
                 fill=(255, 232, 130), outline=(150, 110, 40), width=max(2, int(5 * s)))
    draw.ellipse([cx - 66 * s, cy - 30 * s, cx + 66 * s, cy + 128 * s], fill=(255, 248, 205))
    for i in range(7):  # ciuffo
        a = -0.7 + i * 0.23 + math.sin(t * 5 + i) * 0.05
        draw.line([cx, cy - 94 * s, cx + math.sin(a) * 58 * s, cy - 94 * s - math.cos(a) * 52 * s],
                  fill=(250, 214, 92), width=max(3, int(9 * s)))
    _eyes(draw, cx, cy - 48 * s, 40 * s, act, 14 * s)
    if act["cheek"] > 0.2:
        for side in (-1, 1):
            draw.ellipse([cx + side * 62 * s - 19 * s, cy + 16 * s, cx + side * 62 * s + 19 * s, cy + 38 * s],
                         fill=(255, 170, 150))
    # becco: meta' superiore fissa, inferiore segue l'apertura (lip-sync papera)
    open_px = act["mouth_open"] * 30 * s
    draw.ellipse([cx - 52 * s, cy - 16 * s, cx + 52 * s, cy + 22 * s],
                 fill=(255, 150, 40), outline=(170, 95, 25), width=3)
    draw.pieslice([cx - 46 * s, cy + 2 * s, cx + 46 * s, cy + 34 * s + open_px * 2], 0, 180,
                  fill=(240, 125, 35), outline=(170, 95, 25))
    if open_px > 5:
        draw.ellipse([cx - 26 * s, cy + 10 * s, cx + 26 * s, cy + 16 * s + open_px], fill=(150, 55, 50))
    for side in (-1, 1):  # zampe palmate
        fx = cx + side * 50 * s
        draw.polygon([(fx - 30 * s, cy + 162 * s), (fx, cy + 138 * s), (fx + 30 * s, cy + 162 * s),
                      (fx + 12 * s, cy + 162 * s), (fx, cy + 150 * s), (fx - 12 * s, cy + 162 * s)],
                     fill=(255, 150, 40), outline=(170, 95, 25))


def _aion_head(draw, cx, cy, s, act, t, speaking):
    cy -= abs(math.sin(t * 3.2)) * 5 * s + act["head_bob"] * 0.6
    for side in (-1, 1):  # orecchie leone
        draw.ellipse([cx + side * 58 * s - 24 * s, cy - 66 * s, cx + side * 58 * s + 24 * s, cy - 18 * s],
                     fill=(214, 150, 70), outline=(110, 72, 35), width=3)
    for i in range(16):  # criniera
        a = 2 * math.pi * i / 16 + math.sin(t * 2 + i) * 0.03
        x, y = cx + math.cos(a) * 76 * s, cy + math.sin(a) * 72 * s
        draw.ellipse([x - 24 * s, y - 24 * s, x + 24 * s, y + 24 * s], fill=(176, 105, 45))
    draw.ellipse([cx - 66 * s, cy - 64 * s, cx + 66 * s, cy + 66 * s],
                 fill=(240, 190, 120), outline=(110, 72, 35), width=max(2, int(4 * s)))
    _eyes(draw, cx, cy - 16 * s, 28 * s, act, 10 * s)
    draw.polygon([(cx - 13 * s, cy + 4 * s), (cx + 13 * s, cy + 4 * s), (cx, cy + 18 * s)], fill=(150, 80, 70))
    _mouth(draw, cx, cy + 38 * s, 44 * s, act)
    if act["mouth_open"] > 0.25:  # dente d'oro AION
        draw.rectangle([cx + 6 * s, cy + 38 * s - (4 + act["mouth_open"] * 30 * s) / 2,
                        cx + 18 * s, cy + 46 * s], fill=(255, 205, 40), outline=(170, 130, 20))


_BG_CACHE = {}


def _background(timeline, w, h):
    key = (w, h, timeline["title"])
    if key in _BG_CACHE:
        return _BG_CACHE[key].copy()
    img = Image.new("RGB", (w, h), (96, 196, 252))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, h, 8):  # cielo a gradiente + pista
        k = y / h
        col = (int(90 + 90 * k), int(190 - 40 * k), int(250 - 60 * k)) if k < 0.62 else (232, 170, 105)
        d.rectangle([0, y, w, y + 8], fill=col)
    d.ellipse([w - 150, 40, w - 50, 140], fill=(255, 226, 90), outline=(240, 190, 50), width=5)
    for i in range(90):  # folla arena
        x = (i * 83) % w; y = 205 + (i * 37) % 95
        d.ellipse([x, y, x + 16, y + 16], fill=[(255, 120, 120), (120, 200, 255),
                                                 (255, 220, 120), (170, 240, 170)][i % 4])
    d.rectangle([0, 300, w, 330], fill=(90, 55, 130))
    d.text((w / 2, 315), "AION ARENA", font=_font(30), anchor="mm", fill=(255, 235, 160))
    for lane_y in (880, 1010):  # corsie
        d.rectangle([0, lane_y, w, lane_y + 108], fill=(198, 110, 80))
        for x in range(0, w, 72):
            d.rectangle([x, lane_y + 50, x + 38, lane_y + 58], fill=(255, 245, 230))
    d.text((w / 2, 44), timeline["title"].upper()[:42], font=_font(30), anchor="mm",
           fill=(255, 255, 255), stroke_width=4, stroke_fill=(45, 35, 90))
    _BG_CACHE[key] = img
    return img.copy()


def draw_frame(timeline, t, w=720, h=1280):
    img = _background(timeline, w, h)
    d = ImageDraw.Draw(img, "RGBA")
    line = next((ln for ln in timeline["lines"] if ln["start"] <= t <= ln["end"]), None)
    idle = {"mouth_open": 0.0, "viseme": "M", "brow": 0.0, "eye_open": 1.0 if (t % 3.7) > 0.11 else 0.08,
            "cheek": 0.15, "head_bob": 0.0, "head_tilt": 0.0, "energy": 0.0}
    acts = {}
    for name in timeline["characters"]:
        acts[name] = acting_at(line, t) if line and line["chi"] == name else idle
    kinds = {name: cfg["kind"] for name, cfg in timeline["characters"].items()}
    # AION narratore in alto, protagonisti in pista (criceto prominente a sinistra)
    for name, kind in kinds.items():
        if kind == "aion":
            _aion_head(d, w / 2, 150, 0.92, acts[name], t, bool(line and line["chi"] == name))
    positions = {}
    others = [n for n, k in kinds.items() if k != "aion"]
    for i, name in enumerate(others[:2]):
        cx = w * (0.28 if i == 0 else 0.74); cy = 760
        positions[name] = (cx, cy)
        speaking = bool(line and line["chi"] == name)
        if kinds[name] == "papera":
            _duck(d, cx, cy, 1.12, acts[name], t, speaking)
        else:
            _hamster(d, cx, cy, 1.12, acts[name], t, speaking)
        d.rounded_rectangle([cx - 86, cy + 196, cx + 86, cy + 240], radius=18,
                            fill=tuple(timeline["characters"][name]["color"]) + (255,),
                            outline=(40, 30, 60), width=3)
        d.text((cx, cy + 218), name.upper(), font=_font(28), anchor="mm", fill=(35, 25, 55))
    if line and timeline["options"].get("bubbles", True):
        who = line["chi"]
        bx, by = positions.get(who, (w / 2, 300))
        bubble_w = 560
        text_lines = _wrap(d, line["sottotitolo"], _font(31), bubble_w - 44)
        bh = 34 + len(text_lines) * 38
        x0 = min(max(18, bx - bubble_w / 2), w - bubble_w - 18); y0 = 352 if who in positions else 300
        d.polygon([(bx - 16, y0 + bh), (bx + 22, y0 + bh), (bx, y0 + bh + 44)],
                  fill=(255, 255, 255), outline=(40, 30, 60))
        d.rounded_rectangle([x0, y0, x0 + bubble_w, y0 + bh], radius=26,
                            fill=(255, 255, 255), outline=(40, 30, 60), width=4)
        d.text((x0 + 22, y0 + 8), who.upper(), font=_font(22),
               fill=tuple(timeline["characters"][who]["color"]))
        for i, txt in enumerate(text_lines):
            d.text((x0 + bubble_w / 2, y0 + 48 + i * 38), txt, font=_font(31),
                   anchor="mm", fill=(35, 28, 55))
    if line and timeline["options"].get("subtitles", True):
        sub = _wrap(d, line["sottotitolo"], _font(34), w - 70)
        bh = 26 + len(sub) * 42
        d.rounded_rectangle([24, h - bh - 26, w - 24, h - 26], radius=20, fill=(10, 10, 30, 205))
        for i, txt in enumerate(sub):
            d.text((w / 2, h - bh - 8 + i * 42), txt, font=_font(34), anchor="ma",
                   fill=(255, 244, 190), stroke_width=2, stroke_fill=(0, 0, 0))
    return img


def _stamp(seconds, comma=True):
    ms = int(round(seconds * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d}{',' if comma else '.'}{ms:03d}"


def subtitle_sidecars(timeline, out_dir, prefix):
    """Sottotitoli IT+EN (SRT) e captions accessibili (VTT: chi parla, emozioni, SFX)."""
    out = Path(out_dir); files = {}
    for lang in ("it", "en"):
        rows = []
        for i, ln in enumerate(timeline["lines"], 1):
            text = ln["testo_it"] if lang == "it" else ln["testo_en"]
            if text:
                rows.append(f"{i}\n{_stamp(ln['start'])} --> {_stamp(ln['end'])}\n{text}\n")
        path = out / f"{prefix}.{lang}.srt"
        path.write_text("\n".join(rows), encoding="utf-8"); files[f"srt_{lang}"] = str(path)
    rows = ["WEBVTT - AION captions accessibili\n"]
    for ln in timeline["lines"]:
        cues = []
        if ln.get("sfx"):
            cues.append(f"[suono: {ln['sfx']}]")
        if ln.get("emozione") not in (None, "neutra"):
            cues.append(f"[{ln['emozione']}]")
        rows.append(f"{_stamp(ln['start'], False)} --> {_stamp(ln['end'], False)}\n"
                    f"<v {ln['chi']}>{' '.join(cues + [ln['sottotitolo']])}\n")
    path = out / f"{prefix}.captions.vtt"
    path.write_text("\n".join(rows), encoding="utf-8"); files["captions_vtt"] = str(path)
    return files


def voice_cast(timeline):
    """Scheda cast: chi parla con quale voce/pitch/velocita'/tema (per credits e coerenza episodi)."""
    cast = {}
    for name, cfg in timeline["characters"].items():
        voices = sorted({ln["voice"] for ln in timeline["lines"] if ln["chi"] == name})
        cast[name] = {"preset": cfg["preset"], "kind": cfg["kind"], "voices_used": voices,
                      "pitch": cfg["pitch"], "speed": cfg["speed"], "theme_notes_hz": cfg.get("theme"),
                      "color": cfg["color"],
                      "lines": sum(1 for ln in timeline["lines"] if ln["chi"] == name)}
    return cast


def render_dialogue(script, out_dir, backend="auto", video=True, fps=24, prefix="aion-dialogo"):
    """Scratch-first completo: wav voci, wav mix, timeline JSON, mp4 verticale."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    timeline, voice = build_scratch(script, backend)
    scratch_wav = write_wav(out / f"{prefix}-scratch-voci.wav", voice)
    stereo, levels = mix_audio(timeline, voice, music=timeline["options"].get("music", True),
                               sfx=timeline["options"].get("sfx", True))
    mix_wav = write_wav(out / f"{prefix}-audio.wav", stereo, channels=2)
    timeline["levels"] = levels
    timeline["cast"] = voice_cast(timeline)
    timeline["branding"] = {"sting": "AION 3 note (Do-Sol-Do) inizio/fine" if timeline["options"].get("sting", True) else None,
                            "leitmotiv": "tema 3 note alla prima entrata di ogni personaggio"}
    timeline["files"] = {"scratch_wav": scratch_wav, "mix_wav": mix_wav}
    result = {"timeline": timeline, "scratch_wav": scratch_wav, "mix_wav": mix_wav,
              "duration": timeline["duration"], "backend": timeline["backend"], "levels": levels}
    if video:
        mp4 = out / f"{prefix}.mp4"
        frames = int(timeline["duration"] * fps)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "720x1280", "-r", str(fps), "-i", "-", "-i", mix_wav,
               "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-x264-params", "rc-lookahead=10:bframes=2",
               "-crf", "20", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
               "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(mp4)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        mids = {int(((ln["start"] + ln["end"]) / 2) * fps): i for i, ln in enumerate(timeline["lines"])}
        thumbs = []
        try:
            for f in range(frames):
                img = draw_frame(timeline, f / fps)
                if f in mids:
                    thumbs.append(img.resize((270, 480)))
                proc.stdin.write(img.tobytes())
            proc.stdin.close()
            err = proc.stderr.read().decode("utf-8", "replace")
            if proc.wait(timeout=300):
                raise RuntimeError("ffmpeg render: " + err[-500:])
        except Exception:
            proc.kill(); raise
        if thumbs:
            sheet = Image.new("RGB", (270 * len(thumbs), 480), (20, 20, 40))
            for i, th in enumerate(thumbs):
                sheet.paste(th, (i * 270, 0))
            contact = out / f"{prefix}.contact.png"; sheet.save(contact)
            result["contact_sheet"] = str(contact)
        result["video"] = str(mp4); timeline["files"]["video"] = str(mp4)
    if timeline["options"].get("captions_sidecar", True):
        result.update(subtitle_sidecars(timeline, out, prefix))
        timeline["files"].update({k: result[k] for k in ("srt_it", "srt_en", "captions_vtt") if k in result})
    script_path = out / f"{prefix}-copione.json"
    script_path.write_text(json.dumps({"script": normalize_script(script), "timeline": timeline},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    result["script_json"] = str(script_path)
    result["render_seconds"] = round(time.perf_counter() - started, 2)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="Dialoghi doppiati locali AION (TTS offline, scratch-first)")
    ap.add_argument("--check", action="store_true", help="quali backend TTS girano davvero qui (JSON)")
    ap.add_argument("--script", help="copione JSON (personaggi + battute IT/EN)")
    ap.add_argument("--sample", action="store_true", help="scena campione criceto/papera/AION")
    ap.add_argument("--out-dir", default="out-dialoghi")
    ap.add_argument("--backend", choices=BACKENDS, default="auto")
    ap.add_argument("--no-video", action="store_true", help="solo audio scratch+mix+JSON")
    ap.add_argument("--no-subtitles", action="store_true", help="niente sottotitoli bruciati (restano i sidecar SRT/VTT)")
    ap.add_argument("--no-bubbles", action="store_true", help="niente bolle di dialogo")
    ap.add_argument("--no-music", action="store_true", help="niente musica (voci+SFX+sting)")
    ap.add_argument("--prefix", default="aion-dialogo")
    args = ap.parse_args(argv)
    if args.check:
        print(json.dumps(detect_backends(), ensure_ascii=False, indent=2)); return 0
    if args.sample:
        script = SAMPLE_SCRIPT
    elif args.script:
        script = json.loads(Path(args.script).read_text(encoding="utf-8"))
        script = script.get("script", script)
    else:
        ap.error("serve --check, --sample oppure --script copione.json")
    if args.no_subtitles or args.no_bubbles or args.no_music:
        script = {**script, "options": {**(script.get("options") or {}),
                  **({"subtitles": False} if args.no_subtitles else {}),
                  **({"bubbles": False} if args.no_bubbles else {}),
                  **({"music": False} if args.no_music else {})}}
    result = render_dialogue(script, args.out_dir, backend=args.backend,
                             video=not args.no_video, prefix=args.prefix)
    print(json.dumps({k: v for k, v in result.items() if k != "timeline"},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
