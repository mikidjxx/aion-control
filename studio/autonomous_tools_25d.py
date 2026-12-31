"""Strumenti autonomi di creazione/render per il motore 2.5D AION.

Asset factory (personaggi/mostri/props/texture/palette da seme, pacchetti
riusabili JSON+PNG con rig a strati), scene director (da un brief di una riga
a shot list completa), render pipeline (coda job, frame paralleli su più core,
ripresa dopo interruzione, QA contact-sheet, thumbnail/metadata automatici).
Zero chiavi, offline. Blender: check di fattibilità documentato in fondo.
"""
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import arena_25d

INK = arena_25d.INK


# --- Asset factory ---------------------------------------------------------------------------

def palette_from_seed(seed, n=6):
    """Palette armonica deterministica: base + analoghi + accento complementare."""
    rng = random.Random(seed * 7919 + 13)
    base = rng.random()
    cols = []
    for i in range(n):
        h = (base + i * 0.055 + rng.uniform(-0.015, 0.015)) % 1.0
        if i == n - 1:
            h = (base + 0.5) % 1.0
        s_, v = rng.uniform(0.55, 0.9), rng.uniform(0.75, 1.0)
        c = v * s_
        x = c * (1 - abs((h * 6) % 2 - 1))
        m = v - c
        seg = int(h * 6) % 6
        rgb = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][seg]
        cols.append(tuple(int((q + m) * 255) for q in rgb))
    return cols


def _texture(kind, seed, size=256):
    rng = np.random.default_rng(seed)
    base = {"sabbia": (238, 205, 150), "pietra": (205, 180, 150),
            "legno": (150, 102, 62), "metallo": (175, 188, 205)}[kind]
    arr = np.zeros((size, size, 3), dtype=np.float32)
    for i in range(3):
        arr[..., i] = base[i]
    arr += rng.uniform(-14, 14, arr.shape)
    if kind == "legno":
        arr += (np.sin(np.arange(size)[None, :] / 7.0) * 16)[..., None]
    if kind == "pietra":
        arr[::42, :, :] -= 42
        arr[:, ::64, :] -= 30
    if kind == "metallo":
        arr += (np.linspace(-22, 26, size)[None, :])[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _prop(kind, palette, size=256):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, s = size / 2, size / 2, size / 256
    if kind == "torcia":
        arena_25d._torch(img, cx, cy - 30 * s, 1.5 * s, 0.4, 0.0)
    elif kind == "stendardo":
        d.rectangle([cx - 52 * s, 24 * s, cx + 52 * s, 190 * s], fill=palette[0],
                    outline=INK, width=max(2, int(5 * s)))
        d.polygon([(cx - 52 * s, 190 * s), (cx + 52 * s, 190 * s), (cx, 236 * s)],
                  fill=palette[0], outline=INK, width=max(2, int(5 * s)))
        d.ellipse([cx - 30 * s, 62 * s, cx + 30 * s, 122 * s], fill=palette[-1],
                  outline=INK, width=max(2, int(5 * s)))
    elif kind == "stella":
        pts = []
        for j in range(10):
            a = -math.pi / 2 + j * math.pi / 5
            r = (96 if j % 2 == 0 else 42) * s
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        d.polygon(pts, fill=(255, 214, 64), outline=INK, width=max(2, int(6 * s)))
    elif kind == "emblema":
        d.ellipse([cx - 92 * s, cy - 92 * s, cx + 92 * s, cy + 92 * s], fill=palette[1],
                  outline=INK, width=max(3, int(8 * s)))
        d.polygon([(cx - 48 * s, cy - 34 * s), (cx + 48 * s, cy - 34 * s), (cx, cy + 58 * s)],
                  fill=(255, 196, 0), outline=INK, width=max(2, int(6 * s)))
    return img


def _fighter_sprite(kind, fid, mood="pronto", swing=0.35, style="geometrico"):
    if kind == "umano":
        img = Image.new("RGBA", (420, 560), (0, 0, 0, 0))
        arena_25d.draw_human(ImageDraw.Draw(img, "RGBA"), fid, 210, 275, 0.86, 0.8,
                             mood, swing, facing=1)
    else:
        img = Image.new("RGBA", (540, 620), (0, 0, 0, 0))
        arena_25d.draw_monster(ImageDraw.Draw(img, "RGBA"), fid, 270, 300, 0.88, 0.8,
                               mood, swing, facing=-1)
    if style != "geometrico":
        import painted_sprites_25d as painted
        img = painted.apply_painted(img, fid, mood, 0.8, style)
    return img


def rig_for(kind, fid):
    """Rig pupazzo a strati: ancore articolari normalizzate per riuso/animazione."""
    if kind == "umano":
        joints = {"testa": [0.50, 0.16], "spalla_arma": [0.61, 0.44], "gomito_arma": [0.72, 0.52],
                  "mano_arma": [0.80, 0.40], "anca": [0.50, 0.63], "ginocchio": [0.62, 0.76],
                  "piede": [0.66, 0.89]}
    else:
        joints = {"testa": [0.50, 0.20], "spalla_arma": [0.34, 0.42], "gomito_arma": [0.24, 0.52],
                  "mano_arma": [0.16, 0.40], "anca": [0.50, 0.66], "ginocchio": [0.64, 0.79],
                  "piede": [0.68, 0.90]}
    return {"kind": kind, "id": fid, "joints": joints,
            "layers": ["ombra", "arto_posteriore", "mantello_ali", "corpo", "testa",
                       "arto_arma", "effetti"],
            "poses": ["pronto", "attacco", "colpito", "vittoria", "ko"]}


def make_asset_pack(out_dir, seed=7, variants=2, sprite_style="geometrico"):
    """Genera un pacchetto asset riusabile: sprite, rig, props, texture, palette."""
    out = Path(out_dir)
    (out / "sprites").mkdir(parents=True, exist_ok=True)
    (out / "props").mkdir(exist_ok=True)
    (out / "textures").mkdir(exist_ok=True)
    palette = palette_from_seed(seed)
    import painted_sprites_25d as painted
    sprite_style = painted.validate_sprite_style(sprite_style)
    manifest = {"engine": "aion-25d-autonomo", "seed": seed, "palette": palette,
                "sprite_style": sprite_style, "assets": [], "rigs": []}
    def save(img, rel, kind, meta=None):
        path = out / rel
        img.save(path)
        manifest["assets"].append({
            "file": rel, "kind": kind, "size": list(img.size),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:16], **(meta or {})})
    for kind, table in (("umano", arena_25d.HUMANS), ("mostro", arena_25d.MONSTERS)):
        for fid in table:
            for pose in ("pronto", "attacco", "colpito", "vittoria", "ko"):
                save(_fighter_sprite(kind, fid, pose, style=sprite_style),
                     f"sprites/{fid}-{pose}.png",
                     "fighter", {"id": fid, "pose": pose, "style": sprite_style})
            manifest["rigs"].append(rig_for(kind, fid))
            if sprite_style != "geometrico":
                # Espressioni + model sheet: coerenza identità tra scene.
                (out / "expressions").mkdir(exist_ok=True)
                (out / "model-sheets").mkdir(exist_ok=True)
                for expr in painted.EXPRESSIONS:
                    save(painted.render_painted_sprite(fid, style=sprite_style,
                                                       expression=expr),
                         f"expressions/{fid}-{expr}.png", "expression",
                         {"id": fid, "expression": expr, "style": sprite_style})
                sheet = painted.model_sheet(fid)
                (out / "model-sheets" / (fid + ".json")).write_text(
                    json.dumps(sheet, ensure_ascii=False, indent=2),
                    encoding="utf-8")
                save(painted.model_sheet_image(fid, sprite_style),
                     f"model-sheets/{fid}.png", "model_sheet", {"id": fid})
    for v in range(max(1, variants)):
        pal = palette_from_seed(seed + v * 101)
        for prop in ("torcia", "stendardo", "stella", "emblema"):
            save(_prop(prop, pal), f"props/{prop}-v{v}.png", "prop", {"variant": v})
    for tex in ("sabbia", "pietra", "legno", "metallo"):
        save(_texture(tex, seed + len(tex)), f"textures/{tex}.png", "texture")
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    return manifest


def load_asset_pack(pack_dir):
    out = Path(pack_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    missing = [a["file"] for a in manifest["assets"] if not (out / a["file"]).exists()]
    if missing:
        raise ValueError("asset pack incompleto: " + ", ".join(missing[:5]))
    return manifest


# --- Scene director ----------------------------------------------------------------------------

def direct(brief):
    """Da un brief breve (testo o dict) a parametri + shot list completa."""
    if isinstance(brief, str):
        text = brief.lower()
        b = {}
        tpl = next((k for k, words in {
            "caccia": ("caccia", "who eats", "bufalo", "cavernicol"),
            "inseguimento": ("inseguimento", "tesoro", "ruba"),
            "salvataggio": ("salvataggio", "salva", "aiuto"),
            "contest": ("contest", "concorso", "prova"),
            "arena": ("arena", "scontro", "mostr", " vs "),
            "gara": ("gara", "corsa", "gran premio")}.items()
            if any(w in text for w in words)), None)
        if tpl and any(k in text for k in ("episodio", "cartone", "serie", "caccia", "inseguimento", "salvataggio", "contest")):
            b["mode"] = "cartone"; b["story_template"] = tpl
        elif tpl:
            b["mode"] = tpl if tpl in ("arena", "gara") else "cartone"
            if b["mode"] == "cartone":
                b["story_template"] = tpl
        else:
            b["mode"] = "presentazione"
        for fid in list(arena_25d.HUMANS) + list(arena_25d.MONSTERS):
            if fid in text:
                b["human" if fid in arena_25d.HUMANS else "monster"] = fid
        if "vince il mostro" in text or "vince mostro" in text:
            b["winner"] = "mostro"
        elif "vince" in text:
            b["winner"] = "umano" if b["mode"] == "arena" else "criceto"
        for mood in ("notte", "tramonto", "giorno"):
            if mood in text:
                b["lighting"] = mood
        m = re.search(r"(\d{1,2})\s*(?:secondi|s\b)", text)
        if m:
            b["duration"] = float(m.group(1))
        if b["mode"] in ("arena", "cartone"):
            b["title"] = (arena_25d.HUMANS[b.get("human", "cavernicolo")]["name"] + " vs " +
                          arena_25d.MONSTERS[b.get("monster", "gorilla")]["name"])
        else:
            b["title"] = brief.strip()[:60]
        brief = b
    p = {"mode": "arena", "human": "cavernicolo", "monster": "gorilla", "winner": "umano",
         "duration": 22, "render_quality": "standard", "hud": "completo",
         "cinematography": True, "depth_of_field": True, "thumbnail": True,
         "metadata": True, "contact_sheet": True, **brief}
    dur = float(p["duration"])
    if p["mode"] == "arena":
        plan = arena_25d.battle_plan({**p, "seed": int(p.get("seed", 7))})
        shots = []
        for frac, label in [(0.0, "wide_establishing"), (0.07, "face_off_closeup")]:
            shots.append({"at": round(frac * dur, 2), "shot": label, "camera": "push-in lento",
                          "effects": ["pulviscolo", "folla"], "audio": "tamburi lontani"})
        fight0, fight1 = 0.12 * dur, 0.84 * dur
        for ex in plan["exchanges"]:
            at = fight0 + ex["at"] * (fight1 - fight0)
            shots.append({"at": round(at, 2),
                          "shot": "special_closeup" if ex["special"] else "medium_action",
                          "camera": "follow attaccante, cut sull'impatto",
                          "effects": ["smear", "scia arma"] + (["proiettile speciale"] if ex["special"] else []),
                          "audio": "whoosh + colpo" + (" + ruggito" if ex["attacker"] == "mostro" else "")})
            shots.append({"at": round(at + 0.45, 2), "shot": "impact_slowmo",
                          "camera": "zoom difensore", "effects": ["shockwave", "detriti", "sudore"],
                          "audio": "impatto + folla"})
        shots.append({"at": round(0.84 * dur, 2), "shot": "ko_slowmo", "camera": "zoom perdente",
                      "effects": ["stelle KO", "letterbox"], "audio": "boato folla"})
        shots.append({"at": round(0.92 * dur, 2), "shot": "winner_low_angle",
                      "camera": "basso eroico sul vincitore", "effects": ["coriandoli"],
                      "audio": "festa finale"})
    elif p["mode"] == "cartone":
        import cartoon_25d
        plan = cartoon_25d.episode_plan({**p, "seed": int(p.get("seed", 7))})
        shots = [{"at": sc["at"], "shot": sc["kind"], "camera": "transizione " + sc["transition"],
                  "effects": [sc["gag"]] if sc.get("gag") else [], "audio": "blip vocali + musica",
                  "line": sc["line"]} for sc in plan["scenes"]]
    elif p["mode"] == "gara":
        shots = [{"at": round(f * dur, 2), "shot": name, "camera": cam,
                  "effects": fx, "audio": au} for f, name, cam, fx, au in [
            (0.0, "intro piloti", "montaggio rapido", ["titoli"], "motori"),
            (0.12, "griglia", "basso sui veicoli", ["semaforo"], "bip + partenza"),
            (0.35, "sorpassi", "tracking laterale", ["smear", "scie"], "motori in salita"),
            (0.62, "ostacoli", "aerea", ["polvere"], "schivate"),
            (0.86, "turbo finale", "zoom leader", ["fiamme turbo"], "sweep turbo"),
            (0.95, "fotofinish/podio", "slow-motion", ["coriandoli"], "pubblico")]]
    else:
        shots = [{"at": 0.0, "shot": "presentazione AION", "camera": "parallasse lenta",
                  "effects": ["particelle"], "audio": "musichetta"}]
    return {"params": p, "shot_list": shots,
            "brief": brief if isinstance(brief, dict) else str(brief)}


# --- Render pipeline: parallelo, ripresa, QA, coda ---------------------------------------------

def _frame_job(args):
    params, index, path = args
    if Path(path).exists():
        try:
            with Image.open(path) as im:
                im.verify()
            return index, True
        except Exception:
            pass
    import autonomous_25d as engine
    import animation_quality_25d as anim
    import random as _random
    p = engine.validate(params)
    spec = engine.scene_spec(p)
    t = index / p["fps"]
    factor = anim.quality_preset(p["render_quality"])["supersample"]
    img = anim.supersample_frame(
        lambda w, h: engine.frame({**p, "width": w, "height": h}, spec, t, _random.Random(p["seed"])),
        p["width"], p["height"], factor)
    img.save(path)
    return index, False


def qa_frames(frame_paths):
    """QA: frame vuoti/rotti/quasi monocromatici segnalati, non nascosti."""
    report = {"checked": 0, "blank": [], "broken": [], "ok": True}
    for path in frame_paths:
        report["checked"] += 1
        try:
            with Image.open(path) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            if arr.std() < 6.0:
                report["blank"].append(str(path))
        except Exception:
            report["broken"].append(str(path))
    report["ok"] = not report["blank"] and not report["broken"]
    return report


def render_pipeline(params, out_path, workers=2, resume=True, work_dir=None):
    """Render completo da parametri: frame paralleli, ripresa, QA, encode, extra."""
    import autonomous_25d as engine
    import animation_quality_25d as anim
    import engine_tools_25d as tools
    p = engine.validate({**params, "thumbnail": True, "metadata": True, "contact_sheet": True})
    spec = engine.scene_spec(p)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames_n = int(round(p["duration"] * p["fps"]))
    work = Path(work_dir) if work_dir else out.with_suffix("").parent / (out.stem + ".frames")
    work.mkdir(parents=True, exist_ok=True)
    job_hash = hashlib.sha256(json.dumps(p, sort_keys=True, default=str).encode()).hexdigest()[:16]
    marker = work / "job.json"
    if marker.exists() and json.loads(marker.read_text()).get("hash") != job_hash and not resume:
        shutil.rmtree(work); work.mkdir(parents=True)
    marker.write_text(json.dumps({"hash": job_hash, "params": p}, default=str), encoding="utf-8")
    paths = [str(work / f"frame-{i:05d}.png") for i in range(frames_n)]
    started = time.time()
    jobs = [(p, i, paths[i]) for i in range(frames_n)]
    reused = 0
    if workers and workers > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(min(int(workers), os.cpu_count() or 1)) as pool:
            for _idx, was_reused in pool.imap_unordered(_frame_job, jobs, chunksize=4):
                reused += 1 if was_reused else 0
    else:
        for job in jobs:
            reused += 1 if _frame_job(job)[1] else 0
    frame_seconds = time.time() - started
    qa = qa_frames(paths[::max(1, frames_n // 24)])
    wav = work / "audio.wav"
    if p["mode"] == "arena":
        arena_25d.arena_audio_wav(wav, p)
    elif p["mode"] == "cartone":
        import cartoon_25d
        cartoon_25d.cartoon_audio_wav(wav, p)
    elif p["mode"] == "cartone":
        import cartoon_25d
        plan = cartoon_25d.episode_plan({**p, "seed": int(p.get("seed", 7))})
        shots = [{"at": sc["at"], "shot": sc["kind"], "camera": "transizione " + sc["transition"],
                  "effects": [sc["gag"]] if sc.get("gag") else [], "audio": "blip vocali + musica",
                  "line": sc["line"]} for sc in plan["scenes"]]
    elif p["mode"] == "gara":
        import race_25d
        race_25d.race_audio_wav(wav, p)
    else:
        engine.music_wav(wav, p["duration"], p["mood"])
    preset = anim.quality_preset(p["render_quality"])
    cmd = ["ffmpeg", "-y", "-framerate", str(p["fps"]), "-i", str(work / "frame-%05d.png"),
           "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", str(preset["crf"]), "-preset", preset["preset"], "-profile:v", "high",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", str(preset["audio_kbps"]) + "k", "-shortest",
           "-movflags", "+faststart", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg: " + proc.stderr[-500:])
    stem = out.with_suffix("")
    picks = [Image.open(paths[min(frames_n - 1, int(frames_n * f))]) for f in
             (0.05, 0.16, 0.38, 0.58, 0.80, 0.95)]
    extras = {"contact_sheet": tools.make_contact_sheet(picks, str(stem) + ".contact.png"),
              "metadata": tools.write_metadata(p, spec, out, str(stem) + ".json")}
    winner = spec.get("arena", {}).get("winner_id") or spec.get("race", {}).get("winner", "aion")
    wname = arena_25d.HUMANS.get(winner, {}).get("name") or \
        arena_25d.MONSTERS.get(winner, {}).get("name", winner)
    extras["thumbnail"] = tools.make_thumbnail(picks[-1], p["title"], wname, engine.font,
                                               str(stem) + ".thumb.png")
    return {"file": str(out), "bytes": out.stat().st_size, "frames": frames_n,
            "workers": workers, "reused_frames": reused, "frame_seconds": round(frame_seconds, 2),
            "qa": qa, "extras": extras, "spec": spec}


def run_queue(queue_path, workers=2):
    """Coda job JSON: [{brief|params, out}] eseguiti in ordine, stato salvato."""
    queue_file = Path(queue_path)
    jobs = json.loads(queue_file.read_text(encoding="utf-8"))
    results = []
    for job in jobs:
        params = direct(job["brief"])["params"] if "brief" in job else job.get("params", {})
        try:
            res = render_pipeline(params, job["out"], workers=workers)
            results.append({"out": job["out"], "state": "done", "bytes": res["bytes"],
                            "qa_ok": res["qa"]["ok"]})
        except Exception as exc:
            results.append({"out": job.get("out"), "state": "failed", "error": str(exc)[:300]})
        queue_file.with_suffix(".status.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def benchmark(params, frames=24):
    """Misura seriale vs parallelo sugli stessi frame (onesto, stessa macchina)."""
    import autonomous_25d as engine
    p = engine.validate(params)
    jobs = [(p, i, f"/tmp/aion-bench-{os.getpid()}-{i}.png") for i in range(frames)]
    for _p, _i, path in jobs:
        Path(path).unlink(missing_ok=True)
    t0 = time.time()
    for job in jobs:
        _frame_job(job)
    serial = time.time() - t0
    for _p, _i, path in jobs:
        Path(path).unlink(missing_ok=True)
    import multiprocessing as mp
    t0 = time.time()
    with mp.get_context("fork").Pool(2) as pool:
        list(pool.imap_unordered(_frame_job, jobs, chunksize=2))
    parallel = time.time() - t0
    for _p, _i, path in jobs:
        Path(path).unlink(missing_ok=True)
    return {"frames": frames, "serial_s": round(serial, 2), "parallel2_s": round(parallel, 2),
            "speedup": round(serial / max(0.01, parallel), 2)}


def blender_status():
    """Fattibilità Blender headless in questo ambiente, senza fingere."""
    exe = shutil.which("blender")
    mem = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(("MemTotal", "MemAvailable")):
                k, v = line.split(":")
                mem[k] = int(v.split()[0]) // 1024
    except Exception:
        pass
    disk = shutil.disk_usage(Path.home() / "workspace")
    return {"installed": bool(exe), "path": exe, "cpu": os.cpu_count(),
            "ram_mb": mem, "disk_free_gb": round(disk.free / 1e9, 1),
            "note": "Eevee headless richiede contesto OpenGL/GPU; Cycles CPU low-poly è "
                    "possibile ma lento e pesante in RAM. Con poca RAM libera conviene "
                    "il percorso pupazzi 2.5D + asset factory."}
