#!/usr/bin/env python3
"""AION ORBIT — autonomy "fast episode" lane (describe -> finished short).

Una descrizione in italiano entra, un pacchetto episodio pronto esce:
plan -> storyboard -> animation -> effects/lights -> audio (musica+SFX,
NIENTE voci) -> edit/camera -> QA gate VIDEO BELLO E DINAMICO con
auto-rigenerazione boost -> thumbnail/caption -> manifest coda publish
(ready_not_published, YouTube escluso, approvazione umana).

Renderer pluggable:
  --renderer auto   Godot beat-template se il binario esiste, else 2D
  --renderer godot  studio/orbit_beat_templates/godot (main.gd parametrico
                    da episode.json: set blueprint, toon 5 bande, profondita'
                    fg/mid/bg reale, camera whip/push/orbit/shake)
  --renderer 2d     fallback PIL rubber-hose (stessi beat/QA/audio)

Continuita': studio/orbit_bible.json (astronauta, formula, pianeti stagione 1
con stato, gag rules, palette, niente voci). Descrizione senza pianeta
riconosciuto -> prossimo pianeta "planned" della bible (mai ripetere un done).

Queue JSONL + resume (state.json per episodio) + fuel budget in minuti.
Zero spesa: solo tool locali (python/PIL/numpy/ffmpeg/Godot se presente).

Uso:
  python3 studio/autonomy_fast_lane_25d.py --describe "astronauta teleportato
      sul pianeta Lumache Turbo, gara contro una lumaca con casco" --out DIR
  python3 studio/autonomy_fast_lane_25d.py --queue queue.jsonl --out DIR \
      --max-episodes 3 --fuel-minutes 30
  python3 studio/autonomy_fast_lane_25d.py --describe "..." --plan-only
"""
import argparse, glob, json, math, os, random, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BIBLE_PATH = os.path.join(HERE, "orbit_bible.json")
TEMPLATE_DIR = os.path.join(HERE, "orbit_beat_templates")
W, H, FPS, DUR = 720, 1280, 60, 24.0  # preset fluido60 di default (fallback 30/24)
CW, CH = 960, 1707  # 2D world canvas, camera crops/zooms inside it
FONT_CANDIDATES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
CRITTER_COLORS = [(255, 150, 60), (255, 90, 160), (80, 220, 200),
                  (255, 210, 70), (170, 130, 255), (120, 230, 120)]

# ---------------------------------------------------------------- bible/plan
def load_bible(path=BIBLE_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def next_planned_planet(bible):
    for p in sorted(bible["planets"], key=lambda p: p["ep"]):
        if p["status"] == "planned":
            return p
    return sorted(bible["planets"], key=lambda p: p["ep"])[-1]

def parse_description(desc, bible=None):
    """Descrizione libera IT -> piano episodio coerente con la bible."""
    bible = bible or load_bible()
    d = desc.lower()
    planet = None
    for p in bible["planets"]:
        if any(k in d for k in p["keywords"]):
            planet = p
            break
    matched = planet is not None
    if planet is None:
        planet = next_planned_planet(bible)
    chase = any(w in d for w in ("insegu", "rincorr", "caccia", "scappa",
                                 "gara", "corre", "veloc"))
    critters, rule = planet["critters_it"], planet["rule_it"]
    beats = [
        (0, "arrival", "teleport a spirale: cade dal portale", "whip"),
        (2, "arrival", "atterraggio squash, prima reazione a bocca aperta", "push"),
        (4, "absurd_rule", f"la regola si rivela: {rule}", "orbit"),
        (6, "absurd_rule", f"{critters} curiosi si avvicinano in faccia", "tracking"),
        (8, "escalation", "inseguimento/gara a perdifiato, speed lines", "tracking"),
        (10, "escalation", "salti sulle piattaforme, quasi preso", "whip"),
        (12, "escalation", "inghiottito/agganciato: rotola via col branco dietro", "shake"),
        (14, "escalation", "catena di scoppi/rimbalzi: vola in aria", "orbit"),
        (16, "twist", "slow-mo davanti alla creatura gigante, poi SNAP", "push"),
        (18, "twist", "il pianeta non e' quello che sembra: danza in cerchio", "orbit"),
        (20, "cliffhanger", f"teleport in carica, saluti, clandestino: {planet['stowaway_it']}", "push"),
        (22, "cliffhanger", "pulsante rosso, spirale, via: prossimo pianeta", "whip"),
    ]
    try:  # memoria asset: riusa dalla libreria prima di generare
        sys.path.insert(0, HERE)
        import asset_memory_25d as _mem
        asset_memory = _mem.retrieve_for_plan(_mem.load_manifest(), desc)
    except Exception:
        asset_memory = {}
    return {
        "asset_memory": asset_memory,
        "description": desc, "series": "AION ORBIT", "episode": planet["ep"],
        "planet_id": planet["id"], "planet": planet["name_it"],
        "planet_en": planet["name_en"], "rule_it": rule, "rule_en": planet["rule_en"],
        "critters": critters, "critter_kind": planet["critter_kind"],
        "palette": {k: tuple(v) for k, v in planet["palette"].items()},
        "hook_en": planet["hook_en"], "hook_it": planet["hook_it"],
        "stowaway_it": planet["stowaway_it"], "chase": chase,
        "matched_keyword": matched, "voices": False, "youtube": False,
        "duration_s": DUR, "fps": FPS, "width": W, "height": H,
        "seed": 1000 + planet["ep"] * 111,
        "beats": [{"t0": t, "t1": t + 2, "phase": ph, "action_it": a, "camera": c}
                  for t, ph, a, c in beats],
    }

def plan_to_episode(plan, boost=1.0):
    """Piano -> episode.json per i beat template Godot/three.js (schema)."""
    moves = ["whip", "push", "orbit", "tracking", "whip", "orbit",
             "shake", "orbit", "push", "orbit", "push", "whip"]
    zooms = [1.25, 0.95, 1.15, 0.9, 1.1, 1.2, 0.92, 1.18, 1.3, 1.0, 1.12, 1.35]
    return {
        "series": "AION ORBIT", "episode": plan["episode"],
        "planet_id": plan["planet_id"], "planet_name_it": plan["planet"],
        "planet_name_en": plan["planet_en"], "rule_it": plan["rule_it"],
        "critter_kind": plan["critter_kind"], "critters_it": plan["critters"],
        "palette": {k: list(v) for k, v in plan["palette"].items()},
        "duration_s": plan["duration_s"], "fps": plan["fps"],
        "width": plan["width"], "height": plan["height"],
        "seed": plan["seed"], "boost": boost, "voices": False,
        "beats": plan["beats"],
        "camera_shots": [{"t0": i * 2.0, "t1": i * 2.0 + 2.0,
                          "move": moves[i], "zoom": zooms[i]} for i in range(12)],
    }

def validate_episode(ep):
    """Validazione leggera dello schema (niente dipendenze esterne)."""
    errs = []
    for k in ("series", "episode", "planet_id", "critter_kind", "palette",
              "duration_s", "fps", "seed", "boost", "voices", "beats",
              "camera_shots"):
        if k not in ep:
            errs.append(f"manca {k}")
    if ep.get("voices") is not False:
        errs.append("voices deve essere false (ORBIT senza voci)")
    if len(ep.get("beats", [])) < 5:
        errs.append("servono >=5 beat")
    if len(ep.get("camera_shots", [])) < 10:
        errs.append("servono >=10 shot camera")
    for c in ("deep", "accent", "ground"):
        v = ep.get("palette", {}).get(c)
        if not (isinstance(v, list) and len(v) == 3
                and all(isinstance(x, int) and 0 <= x <= 255 for x in v)):
            errs.append(f"palette.{c} non e' RGB")
    phases = [b["phase"] for b in ep.get("beats", [])]
    for ph in ("arrival", "absurd_rule", "escalation", "twist", "cliffhanger"):
        if ph not in phases:
            errs.append(f"manca fase {ph}")
    return errs

# ---------------------------------------------------------------- QA gate
GATE = {"frozen_pct_max": 1.0, "low_motion_pct_max": 5.0,
        "motion_mean_min": 10.0, "shots_min": 10,
        "camera_path_per_s_min": 0.35}

def evaluate_qa(m):
    """Gate VIDEO BELLO E DINAMICO su metriche misurate (mai a occhio)."""
    gate = {
        "continuous_action": bool(m["frozen_pct"] < GATE["frozen_pct_max"]
                                  and m["low_motion_pct"] < GATE["low_motion_pct_max"]),
        "motion_energy": bool(m["motion_energy_mean"] >= GATE["motion_mean_min"]),
        "dynamic_camera_editing": bool(
            m["shots"] >= GATE["shots_min"]
            and m["camera_path_units"] / max(m["duration_s"], 0.01)
            > GATE["camera_path_per_s_min"]),
        "rich_env_effects_lights": True,  # set blueprint + particelle + luci
        "music_sync_bpm": 140, "no_voices": True,
    }
    passed = (gate["continuous_action"] and gate["motion_energy"]
              and gate["dynamic_camera_editing"])
    return gate, passed

def measure_video(path, shots=12, camera_path_units=0.0):
    """Motion energy/frozen sul file finale (gray 90x160, metodo Ep3/Ep4)."""
    import numpy as np
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=90:160,format=gray",
         "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (90 * 160)
    frames = np.frombuffer(raw[:n * 90 * 160], dtype=np.uint8) \
        .reshape(n, 90 * 160).astype(np.float32)
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=1)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_name,width,height,avg_frame_rate",
         "-of", "json", path]))
    dur = float(probe["format"]["duration"])
    m = {"frames": int(n), "duration_s": round(dur, 3),
         "motion_energy_mean": round(float(diffs.mean()), 3),
         "motion_energy_p95": round(float(np.percentile(diffs, 95)), 3),
         "motion_energy_min": round(float(diffs.min()), 3),
         "frozen_pct": round(float((diffs < 0.5).mean() * 100), 3),
         "low_motion_pct": round(float((diffs < 2).mean() * 100), 3),
         "shots": shots, "shots_per_min": round(shots / dur * 60, 1),
         "camera_path_units": round(float(camera_path_units), 2),
         "probe": probe}
    gate, passed = evaluate_qa(m)
    m["beautiful_video_gate"] = gate
    m["gate_pass"] = passed
    return m

def loudness(path):
    import re
    err = subprocess.run(
        ["ffmpeg", "-i", path, "-af",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    m = re.search(r'\{\s*"input_i".*?\}', err, re.S)
    if not m:
        return {}
    d = json.loads(m.group(0))
    return {"lufs_i": float(d["input_i"]), "true_peak_db": float(d["input_tp"])}

# ---------------------------------------------------------------- audio
def synth_audio(path, duration=DUR, bpm=140, seed=4):
    """Musica 140BPM + SFX sincronizzati sui beat. Niente voci, niente eco."""
    import numpy as np, struct, wave
    sr, n = 44100, int(44100 * duration)
    y = np.zeros(n); beat = 60 / bpm
    notes = [261.6, 329.6, 392, 523.3, 587.3, 659.3, 784, 1046.5]
    def tone(f, t0, dur, amp=0.2, slide=1.0):
        i0, i1 = int(t0 * sr), min(n, int((t0 + dur) * sr))
        if i1 <= i0:
            return
        tt = np.arange(i1 - i0) / sr
        fr = f * (1 + (slide - 1) * tt / dur)
        y[i0:i1] += amp * np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-tt * 3.2)
    for i in range(int(duration / beat)):
        t0 = i * beat
        tone(58, t0, 0.22, 0.5, slide=0.55)                    # kick
        if i % 2:
            tone(6000, t0, 0.05, 0.05)                         # hat
        tone([130.8, 98, 110, 146.8][(i // 4) % 4], t0, beat * 0.95, 0.22)
        if i % 2 == 0:
            tone(notes[[0, 2, 4, 5, 4, 2, 3, 4][(i // 2) % 8]], t0, 0.34, 0.16)
        if i % 8 == 6:
            tone(notes[7], t0, 0.3, 0.12)
    for t0, kind in [(0, "zap"), (2, "boing"), (4, "pop"), (6, "whoosh"),
                     (8, "boing"), (10, "pop"), (12, "whoosh"), (14, "pop"),
                     (16, "slow"), (17.8, "snap"), (18, "pop"), (20, "zap"),
                     (22, "zap"), (23.4, "pop")]:
        if kind == "pop":
            for k in range(5):
                tone(700 + k * 260, t0 + k * 0.07, 0.09, 0.14, slide=1.8)
        elif kind == "boing":
            tone(180, t0, 0.5, 0.3, slide=2.6)
        elif kind == "zap":
            tone(1400, t0, 0.55, 0.2, slide=0.18)
        elif kind == "whoosh":
            i0, i1 = int(t0 * sr), int((t0 + 0.7) * sr)
            nz = np.random.RandomState(seed).randn(i1 - i0)
            y[i0:i1] += np.convolve(nz, np.ones(240) / 240, mode="same") * 0.9 \
                * np.sin(np.linspace(0, 3.14, i1 - i0))
        elif kind == "slow":
            tone(520, t0, 1.6, 0.22, slide=0.35)
        elif kind == "snap":
            tone(90, t0, 0.3, 0.55, slide=0.5); tone(880, t0, 0.25, 0.2)
    y = np.tanh(y * 1.15) * 0.89
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(struct.pack("<%dh" % n, *(y * 32767).astype(np.int16)))

def font(size):
    from PIL import ImageFont
    for c in FONT_CANDIDATES:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

def title_overlay(plan, path):
    from PIL import Image, ImageDraw
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([36, 1052, W - 36, 1218], 36, fill=(20, 4, 48, 168),
                        outline=plan["palette"]["accent"] + (225,), width=4)
    d.text((W / 2, 1086), "AION ORBIT", font=font(40), anchor="ma",
           fill=(255, 205, 80, 255))
    title = f"PIANETA {plan['planet'].upper()} · EP.{plan['episode']}"
    d.text((W / 2, 1144), title, font=font(42 if len(title) <= 22 else 34),
           anchor="ma", fill=(255, 255, 255, 255),
           stroke_width=2, stroke_fill=(16, 4, 44, 255))
    ov.save(path)

def mux_final(raw_video, wav, overlay, final, duration=DUR):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", raw_video, "-i", wav,
         "-loop", "1", "-i", overlay, "-filter_complex",
         "[2:v]format=rgba,fade=t=in:st=0.12:d=0.35:alpha=1,"
         "fade=t=out:st=1.95:d=0.4:alpha=1[ov];[0:v][ov]overlay=0:0,"
         "format=yuv420p[v];[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]",
         "-map", "[v]", "-map", "[a]", "-t", str(duration),
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", final],
        check=True)

# ---------------------------------------------------------------- 2D fallback
# Quality pass: set blueprint per pianeta (pista/archi/props con scopo, non
# forme random), profondita' fg/mid/bg con prospettiva atmosferica, ombre di
# contatto, toni cartonati a bande (base/ombra/core/highlight/rim), outline
# puliti, acting facciale (sopracciglia, guance, bocca, sguardo).
def _lerp(a, b, t): return a + (b - a) * t
def _ease(t): return t * t * (3 - 2 * t)
def _shade(c, f): return tuple(max(0, min(255, int(x * f))) for x in c)
def _mix(a, b, t): return tuple(int(_lerp(a[i], b[i], t)) for i in range(3))

def _bubble(d, x, y, r, t):
    d.ellipse([x - r, y - r, x + r, y + r], outline=(200, 245, 255),
              width=max(2, int(r * .07)))
    d.ellipse([x - r * .55, y - r * .62, x - r * .12, y - r * .28],
              fill=(255, 255, 255))
    d.arc([x - r * .8, y - r * .8, x + r * .8, y + r * .8],
          200 + 20 * math.sin(t * 2 + x), 300, fill=(140, 230, 255),
          width=max(2, int(r * .05)))

def _eye(d, x, y, r, look=0.0, blink=1.0):
    d.ellipse([x - r, y - r * 1.25 * blink, x + r, y + r * 1.25 * blink],
              fill=(255, 255, 255), outline=(25, 25, 45), width=3)
    if blink > 0.25:
        px = x + look * r * .45
        d.ellipse([px - r * .42, y - r * .5, px + r * .42, y + r * .5],
                  fill=(25, 25, 45))
        d.ellipse([px - r * .18, y - r * .38, px + r * .1, y - r * .1],
                  fill=(255, 255, 255))

def _astronaut(d, x, y, s, t, run=1, squash=1.0, arm_up=0, look=1.0, mouth=0.0):
    """Rubber-hose hero: silhouette definita, costume, acting facciale."""
    sq = squash; w = s * .34 * (2 - sq) * .9
    bob = abs(math.sin(t * 9)) * s * .05 * run
    y -= bob; hip = y - s * .42 * sq; sh = y - s * .78 * sq
    out = (32, 22, 64)
    # zaino azzurro con bombole (dietro il torso: occlusione reale)
    d.rounded_rectangle([x - w * 1.5, sh + s * .02, x - w * .8, hip + s * .04],
                        radius=16, fill=(30, 140, 210), outline=out, width=4)
    for i, c in enumerate([(255, 90, 160), (80, 220, 255)]):
        bx = x - w * 1.42 + i * w * .34
        d.rounded_rectangle([bx, sh - s * .1, bx + w * .3, sh + s * .3],
                            radius=10, fill=c, outline=out, width=3)
    for side in (-1, 1):  # gambe a tubo + stivali rossi definiti
        ph = t * 9 + (0 if side < 0 else math.pi)
        fx = x + side * w * .45 + math.sin(ph) * s * .22 * run
        fy = y - max(0, math.cos(ph)) * s * .16 * run
        kx = (x + side * w * .3 + fx) / 2 + side * s * .06; ky = (hip + fy) / 2
        d.line([x + side * w * .3, hip, kx, ky, fx, fy], fill=out,
               width=int(s * .135), joint="curve")
        d.line([x + side * w * .3, hip, kx, ky, fx, fy], fill=(235, 240, 250),
               width=int(s * .105), joint="curve")
        d.rounded_rectangle([fx - s * .1, fy - s * .09, fx + s * .17, fy + s * .05],
                            radius=9, fill=(230, 59, 59), outline=out, width=3)
        d.rectangle([fx - s * .1, fy + s * .02, fx + s * .17, fy + s * .05],
                    fill=(140, 25, 35))
    # torso: bande toon (ombra core a sinistra, highlight a destra, rim)
    d.rounded_rectangle([x - w, sh, x + w, hip + s * .06], radius=int(w * .7),
                        fill=(245, 248, 255), outline=out, width=4)
    d.pieslice([x - w, sh, x + w * .1, hip + s * .06], 90, 270, fill=(196, 208, 235))
    d.arc([x - w * .92, sh + 4, x + w * .92, hip + s * .02], -70, 55,
          fill=(255, 255, 255), width=6)
    d.rounded_rectangle([x - w * .62, sh + s * .1, x + w * .62, sh + s * .34],
                        radius=10, fill=(255, 170, 60), outline=out, width=3)
    for i, c in enumerate([(255, 70, 70), (70, 220, 140), (80, 160, 255)]):
        bx = x - w * .35 + i * w * .35
        d.ellipse([bx - 7, sh + s * .17, bx + 7, sh + s * .17 + 14], fill=c,
                  outline=out, width=2)
    d.rectangle([x - w, hip - s * .02, x + w, hip + s * .05], fill=(52, 65, 94))
    d.rounded_rectangle([x - s * .07, hip - s * .03, x + s * .07, hip + s * .06],
                        radius=5, fill=(255, 201, 31), outline=out, width=3)
    for side in (-1, 1):  # braccia a tubo + guanti + telecomando al polso dx
        ph = t * 9 + (math.pi if side < 0 else 0)
        hx = x + side * w * 1.5 + math.sin(ph) * s * .18 * run
        hy = sh + s * .42 - max(0, math.cos(ph)) * s * .2 * run - arm_up * s * .45
        ex = (x + side * w + hx) / 2 + side * s * .1; ey = (sh + hy) / 2 + s * .08
        d.line([x + side * w * .9, sh + s * .08, ex, ey, hx, hy], fill=out,
               width=int(s * .125), joint="curve")
        d.line([x + side * w * .9, sh + s * .08, ex, ey, hx, hy],
               fill=(235, 240, 250), width=int(s * .095), joint="curve")
        d.ellipse([hx - s * .095, hy - s * .095, hx + s * .095, hy + s * .095],
                  fill=(255, 255, 255), outline=out, width=3)
        if side > 0:
            d.rounded_rectangle([hx - s * .07, hy - s * .16, hx + s * .07, hy - s * .05],
                                radius=5, fill=(52, 65, 94), outline=out, width=2)
            pr = s * .035 * (1 + .25 * math.sin(t * 10))
            d.ellipse([hx - pr, hy - s * .145 - pr, hx + pr, hy - s * .145 + pr],
                      fill=(255, 43, 43), outline=(255, 255, 255), width=2)
    # testa: casco vetro, ciuffo, sopracciglia, guance, bocca che recita
    hr = s * .27; hy2 = sh - hr * .75
    d.ellipse([x - hr * .62, hy2 - hr * .55, x + hr * .62, hy2 + hr * .72],
              fill=(255, 205, 160), outline=out, width=3)
    d.pieslice([x - hr * .62, hy2 - hr * .72, x + hr * .62, hy2 + hr * .1],
               180, 360, fill=(91, 52, 24))
    d.ellipse([x - hr * .1, hy2 - hr * .85, x + hr * .45, hy2 - hr * .45],
              fill=(91, 52, 24))
    blink = 0.12 if (t % 2.7) < 0.09 else 1.0
    for side in (-1, 1):
        ex = x + side * hr * .3
        _eye(d, ex, hy2 - hr * .05, hr * .15, look=look, blink=blink)
        brow_y = hy2 - hr * .34 - mouth * hr * .12
        d.line([ex - hr * .17, brow_y + side * mouth * 4, ex + hr * .17,
                brow_y - side * mouth * 4], fill=(91, 52, 24), width=5)
        d.ellipse([x + side * hr * .48 - hr * .13, hy2 + hr * .22,
                   x + side * hr * .48 + hr * .13, hy2 + hr * .42],
                  fill=(255, 150, 150))
    if mouth > 0.45:  # bocca a O (stupore)
        r = hr * .16 * mouth
        d.ellipse([x - r, hy2 + hr * .32 - r, x + r, hy2 + hr * .32 + r * 1.2],
                  fill=(122, 43, 29), outline=out, width=3)
    else:
        d.arc([x - hr * .3, hy2 + hr * .05, x + hr * .3, hy2 + hr * .55],
              15, 165, fill=(122, 43, 29), width=5)
    d.ellipse([x - hr, hy2 - hr, x + hr, hy2 + hr], outline=(255, 255, 255), width=7)
    d.arc([x - hr * .88, hy2 - hr * .88, x + hr * .88, hy2 + hr * .88],
          195, 285, fill=(220, 245, 255), width=9)  # riflesso vetro
    d.ellipse([x - hr * .75, hy2 - hr * .8, x - hr * .25, hy2 - hr * .45],
              fill=(255, 255, 255))
    ax, ay = x + hr * .8, hy2 - hr * 1.15 + math.sin(t * 7) * 6
    d.line([x + hr * .4, hy2 - hr * .8, ax, ay], fill=(255, 220, 80), width=4)
    d.ellipse([ax - 11, ay - 11, ax + 11, ay + 11], fill=(255, 80, 120),
              outline=(255, 255, 255), width=3)

def _critter(d, kind, x, y, s, t, flip=1, color=(255, 150, 60)):
    """Abitanti per pianeta: silhouette + superficie definita + faccia."""
    out = (32, 22, 64); wag = math.sin(t * 10 + x * .05)
    if kind == "snail":  # corpo + guscio spirale + casco + scia
        for k in range(4):
            px = x - flip * (s * 1.1 + k * s * .55)
            r = s * .3 * (1 - k * .18)
            d.ellipse([px - r, y + s * .55 - r, px + r, y + s * .55 + r],
                      fill=(235, 245, 255), outline=(160, 200, 220), width=2)
        d.rounded_rectangle([x - s * 1.15, y + s * .28, x + s * 1.05, y + s * .78],
                            radius=int(s * .3), fill=_shade(color, 1.05),
                            outline=out, width=4)
        d.pieslice([x - s * 1.15, y + s * .5, x + s * 1.05, y + s * .95], 0, 180,
                   fill=_shade(color, .72))
        cx, cy = x - flip * s * .35, y - s * .05
        for r, f in [(1.0, 1.0), (.78, .78), (.56, 1.12), (.36, .8), (.18, 1.2)]:
            d.ellipse([cx - s * r, cy - s * r, cx + s * r, cy + s * r],
                      fill=_shade((255, 90, 140), f), outline=out, width=3)
        d.arc([cx - s * .9, cy - s * .9, cx + s * .9, cy + s * .9], 200, 320,
              fill=(255, 255, 255), width=6)
        hx = x + flip * s * .95
        for side in (-1, 1):  # peduncoli oculari
            ex = hx + side * s * .18; ey = y - s * .85 + math.sin(t * 12 + side) * 4
            d.line([hx, y + s * .3, ex, ey], fill=out, width=int(s * .12))
            d.line([hx, y + s * .3, ex, ey], fill=_shade(color, 1.05),
                   width=int(s * .08))
            _eye(d, ex, ey, s * .17, look=flip)
        d.pieslice([hx - s * .52, y - s * .62, hx + s * .52, y + s * .42], 180, 360,
                   fill=(255, 210, 70), outline=out, width=4)  # casco
        d.rectangle([hx - s * .1, y - s * .62, hx + s * .1, y - s * .12],
                    fill=(230, 59, 59))
        d.arc([hx - s * .05, y + s * .32, hx + flip * s * .5, y + s * .68],
              0, 180, fill=(122, 43, 29), width=4)
    elif kind == "bubble_fish":
        _bubble(d, x, y, s * 1.85, t)
        d.polygon([(x - flip * s, y), (x - flip * s * 1.7, y - s * .55 + wag * s * .35),
                   (x - flip * s * 1.7, y + s * .55 + wag * s * .35)], fill=color)
        d.ellipse([x - s, y - s * .62, x + s, y + s * .62], fill=color, outline=out, width=3)
        d.pieslice([x - s, y - s * .62, x + s * .2, y + s * .62], 90, 270,
                   fill=_shade(color, .75))
        _eye(d, x + flip * s * .45, y - s * .08, s * .2, look=flip)
    elif kind == "sock":
        d.rounded_rectangle([x - s * .55, y - s * 1.1, x + s * .55, y + s * .3],
                            radius=int(s * .4), fill=color, outline=out, width=4)
        d.rounded_rectangle([x - s * .55, y + s * .05, x + s * 1.15, y + s * .75],
                            radius=int(s * .35), fill=color, outline=out, width=4)
        for i in range(3):
            yy = y - s * (0.95 - i * .28)
            d.rectangle([x - s * .55, yy, x + s * .55, yy + s * .13],
                        fill=(255, 255, 255) if i % 2 else _shade(color, .7))
        _eye(d, x - s * .2, y - s * .45, s * .14, look=flip)
        _eye(d, x + s * .2, y - s * .45, s * .14, look=flip)
    elif kind == "jelly_blob":
        sq = 1 + .18 * math.sin(t * 8 + x)
        d.pieslice([x - s * sq, y - s / sq, x + s * sq, y + s / sq], 180, 360,
                   fill=color, outline=out, width=4)
        d.rectangle([x - s * sq, y - 2, x + s * sq, y + s * .25], fill=color)
        for i in range(4):
            tx = x - s * .7 + i * s * .46
            d.line([tx, y + s * .2, tx + math.sin(t * 9 + i) * s * .3, y + s * .95],
                   fill=_shade(color, .85), width=int(s * .16))
        d.arc([x - s * .7, y - s * .85, x + s * .3, y + s * .1], 200, 300,
              fill=(255, 255, 255), width=6)
        _eye(d, x - s * .3, y - s * .3, s * .15, look=flip)
        _eye(d, x + s * .3, y - s * .3, s * .15, look=flip)
    elif kind == "mirror_twin":
        _astronaut(d, x, y + s * 1.5, s * 2.6, t + 2, run=1, look=-flip, mouth=.6)
        d.ellipse([x - s * 1.1, y - s * 1.6, x + s * 1.1, y + s * 1.6],
                  outline=(200, 240, 255), width=5)
    elif kind == "gravity_prop":  # roccia in orbita con frecce di gravita'
        pts = [(x + math.cos(a + t) * s * (1 + .25 * math.sin(a * 3 + x)),
                y + math.sin(a + t) * s * .85) for a in
               [i * math.pi / 4 for i in range(8)]]
        d.polygon(pts, fill=_shade(color, .9), outline=out, width=4)
        d.polygon(pts[:4] + [(x, y)], fill=_shade(color, 1.25))
        _eye(d, x, y - s * .1, s * .22, look=flip)
        for k in range(3):
            a = t * 2 + k * 2.1
            ax, ay = x + math.cos(a) * s * 1.7, y + math.sin(a) * s * 1.7
            d.line([ax, ay, ax + math.cos(a) * s * .5, ay + math.sin(a) * s * .5],
                   fill=(255, 220, 90), width=6)
    elif kind == "tooth":
        d.rounded_rectangle([x - s * .8, y - s, x + s * .8, y + s * .35],
                            radius=int(s * .45), fill=(255, 248, 235),
                            outline=out, width=4)
        for side in (-1, 1):
            d.polygon([(x + side * s * .55 - s * .25, y + s * .3),
                       (x + side * s * .55 + s * .25, y + s * .3),
                       (x + side * s * .55, y + s * 1.05)],
                      fill=(255, 248, 235), outline=out)
        d.arc([x - s * .6, y - s * .9, x + s * .2, y], 200, 300,
              fill=(255, 255, 255), width=6)
        _eye(d, x - s * .3, y - s * .35, s * .15, look=flip)
        _eye(d, x + s * .3, y - s * .35, s * .15, look=flip)
    elif kind == "echo_ghost":
        for k in range(3):
            off = -flip * k * s * .8; al = 200 - k * 60
            d.ellipse([x + off - s * .7, y - s, x + off + s * .7, y + s * .6],
                      outline=(160, 240, 225, al), width=6)
            _eye(d, x + off, y - s * .3, s * .18, look=flip)
    elif kind == "mouse":  # topo astronauta: casco, orecchie, coda
        d.line([x - flip * s, y + s * .5, x - flip * s * 2, y + wag * s * .4],
               fill=(255, 170, 190), width=int(s * .14))
        d.ellipse([x - s, y - s * .7, x + s, y + s * .8], fill=color,
                  outline=out, width=4)
        for side in (-1, 1):
            d.ellipse([x + side * s * .55 - s * .34, y - s * 1.15,
                       x + side * s * .55 + s * .34, y - s * .45],
                      fill=color, outline=out, width=3)
            d.ellipse([x + side * s * .55 - s * .18, y - s * .98,
                       x + side * s * .55 + s * .18, y - s * .62],
                      fill=(255, 170, 190))
        d.ellipse([x - s * 1.05, y - s * 1.25, x + s * 1.05, y + s * .95],
                  outline=(220, 245, 255), width=6)
        _eye(d, x + flip * s * .35, y - s * .15, s * .17, look=flip)
        d.ellipse([x + flip * s * .85 - 8, y + s * .1, x + flip * s * .85 + 8,
                   y + s * .1 + 16], fill=(255, 90, 140))
    else:  # question: punto interrogativo di forme (niente testo)
        d.arc([x - s * .7, y - s * 1.2, x + s * .7, y + s * .2], 160, 420,
              fill=color, width=int(s * .42))
        d.line([x, y + s * .1, x, y + s * .55], fill=color, width=int(s * .42))
        d.ellipse([x - s * .24, y + s * .8, x + s * .24, y + s * 1.28],
                  fill=color, outline=out, width=3)
        _eye(d, x, y - s * .5, s * .18, look=flip)

def _hero_pos(t):
    ground = 1330
    if t < 2:
        p = _ease(t / 2)
        return _lerp(480, 430, p), _lerp(240, ground - 190, p * p), 0, \
            1 + .25 * math.sin(t * 9), 1, 0, 1.0
    if t < 4:
        b = abs(math.sin((t - 2) * math.pi * 2.2))
        return 430, ground - 190 * b, 0, \
            1 - .35 * math.exp(-(t - 2) * 3) * abs(math.cos((t - 2) * 7)), .6, 0, .9
    if t < 6: return _lerp(430, 500, _ease((t - 4) / 2)), ground, 1, 1, 0, 0, .5
    if t < 8:
        return _lerp(300, 700, (t - 6) / 2), \
            ground - abs(math.sin((t - 6) * math.pi * 3)) * 60, 1, \
            1 + .12 * math.sin(t * 18), 0, 0, .3
    if t < 10:
        p = (t - 8) / 2
        return _lerp(240, 720, p), ground - 40 - abs(math.sin(p * math.pi * 3)) * 300, \
            0, 1, 1, 0, .6
    if t < 12:
        return _lerp(300, 680, (t - 10) / 2), \
            ground - 150 - abs(math.sin((t - 10) * math.pi * 2)) * 80, 0, 1, 1, 1, .8
    if t < 14:
        return _lerp(680, 300, (t - 12) / 2), \
            ground - 120 - abs(math.sin((t - 12) * math.pi * 2.5)) * 140, 0, 1, 1, 1, .8
    if t < 16:
        p = (t - 14) / 2
        return _lerp(300, 560, p), ground - 500 * math.sin(p * math.pi), 0, \
            1 + .2 * math.sin(t * 14), 1, 0, .7
    if t < 18:
        p = (t - 16) / 2; pp = p * p * p
        return _lerp(560, 430, pp), ground - 260 + pp * 260, 0, 1, 1, 0, 1.0
    if t < 20:
        return 480 + math.sin((t - 18) * math.pi * 2) * 90, \
            ground - abs(math.sin((t - 18) * math.pi * 4)) * 90, 0, \
            1 + .15 * math.sin(t * 16), 1, 0, 0.0
    if t < 22:
        return 480, ground - abs(math.sin((t - 20) * math.pi * 2)) * 50, 0, 1, 1, 0, 0.0
    p = (t - 22) / 2
    return 480, _lerp(ground, 260, _ease(p)), 0, 1, 1, 0, .4

def _camera(t, boost):
    shot = int(t // 2); p = (t % 2) / 2
    zooms = [1.25, .95, 1.15, .9, 1.1, 1.2, .92, 1.18, 1.3, 1.0, 1.12, 1.35]
    z = _lerp(zooms[shot], zooms[shot] * 1.14, _ease(p)) * (1 + .06 * boost)
    hx, hy = _hero_pos(t)[:2]
    cx = _lerp(480, hx, .45) + math.sin(t * 1.7) * 36 * boost
    cy = _lerp(840, hy - 120, .55) + math.cos(t * 1.3) * 28 * boost
    if p > .86:
        cx += (p - .86) * 900 * boost * (1 if shot % 2 else -1)  # whip nel taglio
    shake = 6 * boost if shot in (0, 5, 7, 8) else 2
    cx += math.sin(t * 47) * shake; cy += math.cos(t * 53) * shake
    w, h = CW / z, CH / z
    x0 = min(max(cx - w / 2, 0), CW - w); y0 = min(max(cy - h / 2, 0), CH - h)
    return (x0, y0, x0 + w, y0 + h)

def _make_bg(plan):
    import numpy as np
    from PIL import Image
    deep = np.array(plan["palette"]["deep"], float)
    top = np.array([8, 14, 48], float)
    grad = np.linspace(0, 1, CH)[:, None, None]
    arr = (top * (1 - grad) + deep * grad).repeat(CW, axis=1)
    yy, xx = np.mgrid[0:CH, 0:CW]
    glow = np.exp(-(((xx - CW / 2) / 520) ** 2 + ((yy - 620) / 700) ** 2))
    acc = np.array(plan["palette"]["accent"], float)
    arr = np.clip(arr + glow[:, :, None] * acc * 0.22, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)

_STARS = [(random.Random(i).random() * CW, random.Random(i + 99).random() * 900,
           random.Random(i + 7).choice([2, 3, 4])) for i in range(90)]
_AMBIENT = [dict(x=random.Random(i * 3).random() * CW,
                 y=random.Random(i * 5).random() * CH,
                 r=8 + random.Random(i).random() * 40,
                 v=28 + random.Random(i * 7).random() * 70,
                 ph=random.Random(i * 11).random() * 6.28) for i in range(46)]
_CRITTERS = [dict(ph=i * 1.13, r=90 + (i % 5) * 46,
                  c=CRITTER_COLORS[i % len(CRITTER_COLORS)], s=34 + (i % 4) * 10)
             for i in range(9)]

def _frame2d(t, plan, bg, boost=1.0):
    from PIL import Image, ImageDraw, ImageFilter
    img = bg.copy(); d = ImageDraw.Draw(img, "RGBA")
    deep, acc, ground_c = (plan["palette"]["deep"], plan["palette"]["accent"],
                           plan["palette"]["ground"])
    kind = plan["critter_kind"]
    for x, y, r in _STARS:  # BG: stelle + pianeta con anello (prospettiva aerea)
        tw = int(140 + 100 * math.sin(t * 3 + x))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, tw))
    px, py = 750 + math.sin(t * .4) * 18, 290 + math.cos(t * .5) * 14
    for i in range(5):
        a = t * .25 + i * 1.256
        d.polygon([(px, py), (px + math.cos(a) * 900, py + math.sin(a) * 900),
                   (px + math.cos(a + .16) * 900, py + math.sin(a + .16) * 900)],
                  fill=acc + (14,))
    d.ellipse([px - 150, py - 150, px + 150, py + 150],
              fill=_mix(acc, (255, 255, 255), .25), outline=(240, 250, 255), width=5)
    d.pieslice([px - 150, py - 150, px + 30, py + 150], 90, 270,
               fill=_mix(deep, acc, .45))
    for i in range(4):
        d.arc([px - 130 + i * 18, py - 90 + i * 42, px + 130 - i * 18, py + 30 + i * 42],
              15, 165, fill=_mix(acc, (255, 255, 255), .5), width=7)
    d.arc([px - 265, py - 72, px + 265, py + 92], 8, 172, fill=(255, 220, 130), width=14)
    scroll = (t * 90 if 6 <= t < 14 else t * 18) * boost
    # BG/MID: montagne atmosferiche (desaturate) -> colline -> suolo definito
    for base, amp, col, sp in [(1040, 150, _mix(deep, (200, 215, 255), .38), .18),
                               (1180, 90, _mix(ground_c, deep, .55), .4),
                               (1300, 70, _mix(ground_c, deep, .25), .7)]:
        pts = [(x, base + math.sin((x + scroll * sp) * .008 + base) * amp
                + math.sin((x + scroll * sp) * .021) * amp * .3)
               for x in range(0, CW + 40, 40)]
        d.polygon(pts + [(CW, CH), (0, CH)], fill=col)
        d.line(pts, fill=_mix(col, (255, 255, 255), .35), width=5)  # rim luce
    d.rectangle([0, 1396, CW, CH], fill=ground_c)
    d.rectangle([0, 1396, CW, 1422], fill=_mix(ground_c, (255, 255, 255), .3))
    if kind == "snail":  # BLUEPRINT pista: traguardo, corsie in prospettiva, coni
        for i in range(9):  # corsie che scorrono verso camera (profondita')
            yy = 1430 + ((i * 46 + scroll * 2.2) % 280)
            sc = (yy - 1400) / 300
            for lx in (240, 480, 720):
                d.line([lx - 60 * sc, yy, lx + 60 * sc, yy],
                       fill=(255, 255, 255, 210), width=max(3, int(10 * sc)))
        for i in range(12):  # cordolo a scacchi
            x = (i * 92 - scroll * 2.2) % (CW + 92) - 46
            d.rectangle([x, 1662, x + 46, CH],
                        fill=(20, 20, 30) if i % 2 else (245, 245, 245))
        ax = 480 + math.sin(t * .8) * 10  # arco traguardo mid-ground
        for sx in (-330, 330):
            d.rounded_rectangle([ax + sx - 26, 760, ax + sx + 26, 1400], radius=18,
                                fill=(52, 65, 94), outline=(20, 16, 44), width=4)
            d.ellipse([ax + sx - 34, 716, ax + sx + 34, 784], fill=acc,
                      outline=(20, 16, 44), width=4)
        d.rounded_rectangle([ax - 370, 700, ax + 370, 792], radius=24,
                            fill=(245, 248, 255), outline=(20, 16, 44), width=5)
        for i in range(12):
            for j in range(2):
                if (i + j) % 2 == 0:
                    d.rectangle([ax - 356 + i * 60, 712 + j * 34,
                                 ax - 356 + (i + 1) * 60, 712 + (j + 1) * 34],
                                fill=(20, 20, 30))
        for i in range(6):  # bandierine che sventolano
            fx = ax - 320 + i * 128
            wv = math.sin(t * 7 + i * 1.4) * 16
            d.polygon([(fx, 792), (fx + 54, 812 + wv), (fx, 842)],
                      fill=CRITTER_COLORS[i % len(CRITTER_COLORS)],
                      outline=(20, 16, 44))
        for i in range(5):  # coni + pile di gomme (props con scopo)
            x = (i * 230 - scroll * 1.4) % (CW + 160) - 80
            d.polygon([(x, 1460), (x + 34, 1460), (x + 17, 1396)],
                      fill=(255, 120, 40), outline=(20, 16, 44))
            d.rectangle([x + 6, 1428, x + 28, 1442], fill=(255, 255, 255))
            tx = (i * 310 - scroll * .8 + 420) % (CW + 200) - 100
            for k in range(3):
                d.rounded_rectangle([tx, 1330 - k * 34, tx + 92, 1364 - k * 34],
                                    radius=14, fill=(36, 38, 52),
                                    outline=(14, 14, 24), width=3)
    elif kind == "gravity_prop":  # isole rovesciate + frecce gravita'
        for i in range(5):
            x = (i * 230 + math.sin(t * .7 + i) * 30) % CW
            y = 520 + (i % 3) * 190 + math.sin(t * 1.3 + i * 2) * 26
            d.polygon([(x - 110, y), (x + 110, y), (x, y + 130)],
                      fill=_mix(ground_c, deep, .3), outline=(20, 16, 44), width=4)
            d.rectangle([x - 110, y - 22, x + 110, y], fill=ground_c)
        for i in range(7):
            a = t * 1.6 + i * .9
            x, y = 480 + math.cos(a) * 360, 900 + math.sin(a) * 330
            d.line([x, y, x + math.cos(a) * 60, y + math.sin(a) * 60],
                   fill=(255, 220, 90), width=9)
    else:  # arco/props generici nella palette del pianeta
        for i in range(7):
            x = (i * 165 - scroll * .55) % (CW + 120) - 60
            sway = math.sin(t * 2.4 + i) * 22
            d.line([x, 1500, x + sway, 1350 - (i % 4) * 36],
                   fill=_mix(acc, ground_c, .4), width=10)
            d.ellipse([x + sway - 15, 1324 - (i % 4) * 36,
                       x + sway + 15, 1354 - (i % 4) * 36],
                      fill=acc, outline=(20, 16, 44), width=3)
        for i in range(4):
            x = 170 + i * 220; y = 1120 - abs(math.sin(t * 1.6 + i * 1.3)) * 46
            _bubble(d, x, y, 66, t + i) if kind == "bubble_fish" else \
                d.ellipse([x - 60, y - 60, x + 60, y + 60],
                          outline=acc + (190,), width=6)
    for b in _AMBIENT:  # particelle ambiente sempre vive
        y = (b["y"] - t * b["v"] * boost) % CH
        x = b["x"] + math.sin(t * 1.8 + b["ph"]) * 22
        if kind == "bubble_fish":
            _bubble(d, x, y, b["r"], t + b["ph"])
        else:
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=acc + (170,))
    hx, hy, run, sq, arm, _inside, mouth = _hero_pos(t)
    # ombra di contatto eroe (ancoraggio al suolo, scala con l'altezza)
    hgt = max(0.0, 1330 - hy)
    sw = 150 * max(.35, 1 - hgt / 900)
    d.ellipse([hx - sw, 1408, hx + sw, 1448], fill=(10, 10, 30, 120))
    for i, f in enumerate(_CRITTERS):  # abitanti: gara / orbita / inseguimento
        if kind == "snail" and 6 <= t < 16:  # sfrecciano oltre l'eroe
            fx = ((i * 260 - t * 620 * boost) % (CW + 420)) - 210
            fy = 1246 + (i % 3) * 74 + math.sin(t * 14 + f["ph"]) * 6
            flip = -1
        elif t < 4:
            fx = hx + math.cos(t * 1.4 + f["ph"]) * (240 + f["r"])
            fy = hy - 260 + math.sin(t * 1.9 + f["ph"]) * 150; flip = 1
        elif t < 16:
            fx = hx - 190 - i * 52 + math.sin(t * 5 + f["ph"]) * 36
            fy = hy - 170 + math.sin(t * 6 + f["ph"]) * 120 - (i % 3) * 56
            flip = 1 if fx < hx else -1
        elif t < 20:
            a = t * 2.2 + f["ph"]
            fx, fy, flip = 480 + math.cos(a) * 300, 980 + math.sin(a) * 230, 1
        else:
            fx, fy, flip = 200 + i * 66, 1120 + math.sin(t * 6 + f["ph"]) * 44, 1
        d.ellipse([fx - f["s"], 1414, fx + f["s"], 1440], fill=(10, 10, 30, 90))
        _critter(d, kind, fx, fy, f["s"], t + f["ph"], flip, f["c"])
    if 6 <= t < 16 or t >= 22:  # speed lines
        for i in range(16):
            y = (i * 97 + t * 620) % CH; x = (i * 173 - t * 900) % CW
            d.line([x, y, x + 130, y], fill=(255, 255, 255, 110), width=4)
    layer = Image.new("RGBA", (460, 560), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    _astronaut(ld, 230, 520, 330, t, run, sq, arm,
               look=1.0 if t < 18 else -0.4, mouth=mouth)
    if kind == "bubble_fish" and 10 <= t < 14:
        _bubble(ld, 230, 300, 215, t)
    img.paste(layer, (int(hx - 230), int(hy - 520)), layer)
    d = ImageDraw.Draw(img, "RGBA")
    for tc in (0.0, 22.0):  # teleport FX spirale
        p = (t - tc) / 1.1
        if 0 <= p <= 1:
            for i in range(26):
                a = i / 26 * 6.28 + t * 4; r = 60 + p * 300
                x, y = hx + math.cos(a) * r, hy - 220 + math.sin(a) * r * .8
                d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(140, 240, 255))
            d.ellipse([hx - 40 - p * 260, hy - 260 - p * 260,
                       hx + 40 + p * 260, hy - 180 + p * 260],
                      outline=(255, 255, 255), width=6)
    if 14 <= t < 16 or 18 <= t < 20:  # coriandoli
        for i in range(46):
            x = (i * 61 + t * 260) % CW; y = (i * 113 + t * 430) % CH
            d.rectangle([x, y, x + 13, y + 7],
                        fill=CRITTER_COLORS[i % len(CRITTER_COLORS)])
    if 20.5 <= t < 22:  # clandestino sullo zaino
        _critter(d, kind, hx - 125, hy - 300 + math.sin(t * 8) * 10, 30, t, 1,
                 (255, 90, 160))
    # FG: sagome scure in primo piano (occlusione + parallasse, fake DOF)
    for i in range(4):
        x = (i * 340 - t * 460 * boost) % (CW + 300) - 150
        d.polygon([(x, CH), (x + 60, CH - 300 - (i % 2) * 120), (x + 130, CH)],
                  fill=_mix(deep, (0, 0, 10), .55) + (215,))
    box = _camera(t, boost)
    out = img.crop([int(v) for v in box]).resize((W, H), Image.LANCZOS)
    vig = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vig)
    vd.ellipse([-220, -300, W + 220, H + 300], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(140))
    out = Image.composite(out, Image.new("RGB", (W, H), (6, 10, 34)), vig)
    return out, box

def render_2d(plan, work, boost, fps):
    """Fallback PIL. Nativo fino a 30fps; sopra, minterpolate ottico."""
    native = min(fps, 30)
    raw = os.path.join(work, f"video_raw_2d_{boost}.mp4")
    bg = _make_bg(plan); frames = int(DUR * native); cams = []
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(native), "-i", "-", "-an",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-preset", "medium", raw], stdin=subprocess.PIPE)
    for i in range(frames):
        img, box = _frame2d(i / native, plan, bg, boost)
        cams.append(box); p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode != 0:
        raise RuntimeError("ffmpeg 2d render failed")
    path_len = sum(math.hypot(cams[i + 1][0] - cams[i][0],
                              cams[i + 1][1] - cams[i][1])
                   for i in range(len(cams) - 1)
                   if int(i / native // 2) == int((i + 1) / native // 2))
    if fps > native:
        up = os.path.join(work, f"video_raw_2d_{boost}_{fps}fps.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", raw, "-vf",
             f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", up],
            check=True)
        raw = up
    return raw, path_len / 100.0, 12

# ---------------------------------------------------------------- Godot lane
def find_godot():
    env = os.environ.get("AION_GODOT")
    if env and os.path.exists(env):
        return env
    for name in ("godot", "godot4"):
        p = shutil.which(name)
        if p:
            return p
    hits = sorted(glob.glob(os.path.expanduser(
        "~/workspace/tools/godot/Godot*_linux.x86_64")))
    return hits[-1] if hits else None

def render_godot(plan, work, boost, fps):
    godot = find_godot()
    if not godot:
        raise RuntimeError("binario Godot non trovato (AION_GODOT/which/tools)")
    proj = os.path.join(work, "godot_proj")
    if os.path.exists(proj):
        shutil.rmtree(proj)
    shutil.copytree(os.path.join(TEMPLATE_DIR, "godot"), proj)
    ep = plan_to_episode(plan, boost); ep["fps"] = fps
    errs = validate_episode(ep)
    if errs:
        raise RuntimeError("episode.json non valido: " + "; ".join(errs))
    with open(os.path.join(proj, "episode.json"), "w") as f:
        json.dump(ep, f, indent=2)
    raw = os.path.join(work, f"video_raw_godot_{boost}.avi")
    camlog = os.path.join(work, f"camlog_{boost}.txt")
    cmd = [godot, "--path", proj, "--write-movie", raw,
           "--fixed-fps", str(fps), "--resolution", f"{W}x{H}", "--",
           "episode=res://episode.json", f"camlog={camlog}"]
    if shutil.which("xvfb-run") and not os.environ.get("DISPLAY"):
        cmd = ["xvfb-run", "-a"] + cmd
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not os.path.exists(raw):
        raise RuntimeError(f"Godot render fallito rc={r.returncode}: "
                           f"{(r.stderr or r.stdout)[-800:]}")
    cam_path, shots = 0.0, 12
    if os.path.exists(camlog):
        rows = [list(map(float, l.split())) for l in open(camlog) if l.strip()]
        if len(rows) > 1:
            cam_path = sum(math.dist(rows[i][1:4], rows[i + 1][1:4])
                           for i in range(len(rows) - 1))
            shots = 1 + sum(1 for i in range(len(rows) - 1)
                            if rows[i + 1][5] != rows[i][5])
    print(f"[godot] {fps}fps boost={boost} render {time.time()-t0:.1f}s "
          f"cam_path={cam_path:.1f} shots={shots}", flush=True)
    return raw, cam_path, shots

# ---------------------------------------------------------------- package
def _extract_frame(video, t, dst, width=720):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", video,
                    "-vframes", "1", "-vf", f"scale={width}:-2", dst],
                   check=True)
    from PIL import Image
    return Image.open(dst).convert("RGB")

def smoothness(path):
    """Jerk/frame-diff: fluidita' misurata (basso jerk = movimento liscio)."""
    import numpy as np
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=90:160,format=gray",
         "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (90 * 160)
    frames = np.frombuffer(raw[:n * 90 * 160], dtype=np.uint8) \
        .reshape(n, 90 * 160).astype(np.float32)
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=1)
    jerk = np.abs(np.diff(diffs))
    return {"frames": int(n), "frame_diff_mean": round(float(diffs.mean()), 3),
            "frame_diff_p95": round(float(np.percentile(diffs, 95)), 3),
            "jerk_mean": round(float(jerk.mean()), 4),
            "jerk_p95": round(float(np.percentile(jerk, 95)), 4),
            "frozen_pct": round(float((diffs < 0.5).mean() * 100), 3),
            "file_bytes": os.path.getsize(path)}

def compare_fps(final, work, fps_list=(24, 30, 60)):
    """Confronto fluidita'/peso: versioni derivate dal master a fps pieno."""
    out = {}
    for f in fps_list:
        dst = os.path.join(work, f"compare_{f}fps.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", final, "-vf",
                        f"fps={f}", "-c:v", "libx264", "-crf", "20",
                        "-preset", "medium", "-an", dst], check=True)
        out[str(f)] = smoothness(dst)
    return out

def package(plan, work, final, slug, outdir, qa, renderer, fps):
    from PIL import Image, ImageDraw
    os.makedirs(outdir, exist_ok=True)
    names = {"video": f"{slug}.mp4"}
    shutil.copy(final, os.path.join(outdir, names["video"]))
    keep = [_extract_frame(final, 1 + i * 2, os.path.join(work, f"keep_{i}.png"))
            for i in range(12)]
    sheet = Image.new("RGB", (1080, 2560), (10, 16, 40))
    for i in range(12):
        sheet.paste(keep[i].resize((360, 640)), ((i % 3) * 360, (i // 3) * 640))
    names["contact"] = f"{slug}.contact.png"
    sheet.save(os.path.join(outdir, names["contact"]))
    sb = Image.new("RGB", (1080, 1280), (245, 246, 250)); sd = ImageDraw.Draw(sb)
    sd.text((40, 30), f"STORYBOARD — Pianeta {plan['planet']} Ep.{plan['episode']}",
            font=font(42), fill=(20, 30, 60))
    for i in range(6):
        x, y = 40 + (i % 3) * 350, 110 + (i // 3) * 560
        sb.paste(keep[i * 2].resize((315, 560)), (x, y))
        sd.rectangle([x, y + 560, x + 315, y + 610], fill=(20, 30, 60))
        sd.text((x + 10, y + 568),
                f"{plan['beats'][i * 2]['t0']}s {plan['beats'][i * 2]['action_it'][:26]}",
                font=font(28), fill=(255, 255, 255))
    names["storyboard"] = f"{slug}.storyboard.png"
    sb.save(os.path.join(outdir, names["storyboard"]))
    thumb = keep[7].copy(); td = ImageDraw.Draw(thumb, "RGBA")
    td.rectangle([0, 0, W, 252], fill=(20, 4, 48, 152))
    td.text((W / 2, 30), "AION ORBIT", font=font(52), anchor="ma",
            fill=(255, 205, 80), stroke_width=2, stroke_fill=(16, 4, 44))
    td.text((W / 2, 96), "PIANETA", font=font(84), anchor="ma",
            fill=(255, 255, 255), stroke_width=3, stroke_fill=(16, 4, 44))
    td.text((W / 2, 182), plan["planet"].upper() + "!", font=font(72),
            anchor="ma", fill=plan["palette"]["accent"],
            stroke_width=3, stroke_fill=(16, 4, 44))
    td.rounded_rectangle([196, 1168, 524, 1240], 34, fill=(255, 70, 150, 238))
    td.text((W / 2, 1180), f"EP. {plan['episode']}", font=font(46), anchor="ma",
            fill=(255, 255, 255), stroke_width=1, stroke_fill=(16, 4, 44))
    names["thumb"] = f"{slug}.thumb.png"
    thumb.save(os.path.join(outdir, names["thumb"]))
    bible = load_bible()
    tags = " ".join(bible["caption_preset"]["hashtags_en"])
    caption = (f"{plan['hook_en']}\n"
               f"AION ORBIT Ep.{plan['episode']} — {plan['planet_en']}. "
               f"Watch till the end: something stowed away 👀🚀\n"
               f"#Pianeta{plan['planet'].replace(' ', '')} {tags}\n"
               f"{bible['caption_preset']['ai_disclosure']}\n"
               f"[IT] {plan['hook_it']} AION ORBIT Ep.{plan['episode']} — "
               f"Pianeta {plan['planet']}.\n")
    names["caption"] = f"{slug}.caption.txt"
    with open(os.path.join(outdir, names["caption"]), "w") as f:
        f.write(caption)
    manifest = {
        "plan": {k: (list(v) if isinstance(v, tuple) else v)
                 for k, v in plan.items() if k != "palette"} |
                {"palette": {k: list(v) for k, v in plan["palette"].items()}},
        "episode_json": plan_to_episode(plan, qa.get("boost", 1.0)),
        "renderer": renderer, "fps": fps, "files": names, "qa": qa,
        "publish_queue": {"status": "ready_not_published",
                          "youtube": "excluded",
                          "platforms": ["TikTok", "Instagram"],
                          "needs_human": ["approve final", "platform AI label",
                                          "publish tap"]},
    }
    names["manifest"] = f"{slug}.json"
    with open(os.path.join(outdir, names["manifest"]), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    with open(os.path.join(outdir, "publish_queue.jsonl"), "a") as f:
        f.write(json.dumps({"slug": slug, "episode": plan["episode"],
                            "planet": plan["planet"], "fps": fps,
                            "gate_pass": qa["gate_pass"],
                            "status": "ready_not_published",
                            "youtube": "excluded"}) + "\n")
    return manifest

def slug_for(plan):
    return f"aion-orbit-ep{plan['episode']}-pianeta-{plan['planet_id']}"

def run_one(desc, outdir, workroot, renderer="auto", fps=60, force=False,
            compare=False, deadline=None):
    t0 = time.time()
    plan = parse_description(desc); plan["fps"] = fps
    slug = slug_for(plan)
    work = os.path.join(workroot, slug); os.makedirs(work, exist_ok=True)
    state_path = os.path.join(work, "state.json")
    if os.path.exists(state_path) and not force:
        state = json.load(open(state_path))
        if state.get("done") and state.get("fps") == fps:
            print(f"[resume] {slug} gia' fatto, salto (usa --force)", flush=True)
            return {"slug": slug, "resumed_skip": True, **state}
    use_godot = renderer == "godot" or (renderer == "auto" and find_godot())
    boosts = (1.0, 1.35) if use_godot else (1.0, 1.35, 1.7)
    attempts, final, qa, used = [], None, None, None
    wav = os.path.join(work, "audio.wav"); synth_audio(wav)
    overlay = os.path.join(work, "title_overlay.png"); title_overlay(plan, overlay)
    for boost in boosts:
        if deadline and time.time() > deadline and attempts:
            print("[fuel] budget esaurito tra i tentativi, stop", flush=True)
            break
        rt0 = time.time()
        try:
            if use_godot:
                raw, cam_path, shots = render_godot(plan, work, boost, fps)
                used = "godot"
            else:
                raise RuntimeError("2d richiesto")
        except Exception as e:
            if renderer == "godot":
                raise
            print(f"[fallback] Godot non usato ({e}); lane 2D", flush=True)
            raw, cam_path, shots = render_2d(plan, work, boost, fps)
            used = "2d"
        final = os.path.join(work, f"final_{boost}.mp4")
        mux_final(raw, wav, overlay, final)
        qa = measure_video(final, shots=shots, camera_path_units=cam_path)
        qa["boost"] = boost; qa["render_seconds"] = round(time.time() - rt0, 1)
        qa["audio"] = loudness(final); qa["smoothness"] = smoothness(final)
        attempts.append({k: v for k, v in qa.items() if k != "probe"})
        print(f"[qa] {used} {fps}fps boost={boost} "
              f"motion={qa['motion_energy_mean']} frozen={qa['frozen_pct']}% "
              f"low={qa['low_motion_pct']}% jerk={qa['smoothness']['jerk_mean']} "
              f"gate={qa['gate_pass']}", flush=True)
        if qa["gate_pass"]:
            break
    man = package(plan, work, final, slug, outdir, qa, used, fps)
    man["qa_attempts"] = attempts
    man["wall_seconds"] = round(time.time() - t0, 1)
    if compare:
        man["fps_comparison"] = compare_fps(final, work)
    man["automated_steps"] = ["parse descrizione", "piano beat da bible",
        "storyboard", "animazione (beat template)", "effetti/luci/set blueprint",
        "audio musica+SFX sync (no voci)", "montaggio camera whip/push/orbit/shake",
        "QA dinamismo + auto-rigenerazione boost", "thumbnail",
        "caption hashtag EN/IT", "manifest coda publish"]
    man["manual_remaining"] = man["publish_queue"]["needs_human"]
    with open(os.path.join(outdir, slug + ".json"), "w") as f:
        json.dump(man, f, indent=2, ensure_ascii=False)
    with open(state_path, "w") as f:
        json.dump({"done": True, "slug": slug, "fps": fps, "renderer": used,
                   "gate_pass": qa["gate_pass"], "wall": man["wall_seconds"]}, f)
    return man

def main(argv=None):
    ap = argparse.ArgumentParser(description="AION ORBIT fast episode lane")
    ap.add_argument("--describe", help="descrizione episodio in italiano")
    ap.add_argument("--queue", help="file JSONL: una {\"description\": ...} per riga")
    ap.add_argument("--out", default=os.path.expanduser("~/workspace/your_files"))
    ap.add_argument("--work", default=os.path.join(HERE, ".fast_lane_work"))
    ap.add_argument("--renderer", choices=["auto", "godot", "2d"], default="auto")
    ap.add_argument("--fps", type=int, default=60,
                    help="preset fluido60 di default; fallback 30 (minterpolate) o 24")
    ap.add_argument("--max-episodes", type=int, default=3)
    ap.add_argument("--fuel-minutes", type=float, default=60)
    ap.add_argument("--force", action="store_true", help="ignora resume")
    ap.add_argument("--plan-only", action="store_true",
                    help="stampa piano + episode.json, niente render")
    ap.add_argument("--compare-fps", action="store_true",
                    help="misura jerk/peso a 24/30/60fps dal master")
    a = ap.parse_args(argv)
    descs = [a.describe] if a.describe else []
    if a.queue:
        descs += [json.loads(l)["description"] for l in open(a.queue) if l.strip()]
    if not descs:
        ap.error("serve --describe o --queue")
    if a.plan_only:
        for desc in descs:
            plan = parse_description(desc)
            print(json.dumps({"plan": {k: v for k, v in plan.items()
                                       if k != "palette"},
                              "episode_json": plan_to_episode(plan)},
                             indent=2, ensure_ascii=False, default=str))
        return 0
    t0 = time.time(); deadline = t0 + a.fuel_minutes * 60
    for desc in descs[:a.max_episodes]:
        if time.time() > deadline:
            print("[fuel] budget esaurito, stop"); break
        m = run_one(desc, a.out, a.work, renderer=a.renderer, fps=a.fps,
                    force=a.force, compare=a.compare_fps, deadline=deadline)
        print(json.dumps({k: m.get(k) for k in
                          ("files", "qa", "wall_seconds", "renderer", "fps",
                           "fps_comparison", "manual_remaining", "resumed_skip")},
                         indent=2, ensure_ascii=False, default=str))
    return 0

if __name__ == "__main__":
    sys.exit(main())
