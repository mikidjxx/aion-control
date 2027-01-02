"""Proof Particelle2: sistema particellare su base arena SaltoQualita1."""
import glob, hashlib, json, subprocess, time, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from particelle2 import ParticleSystem, BRACE, SCINTILLA, LAVA, FUMO, AURA, ANELLO

HERE = Path(__file__).parent
BASE = sorted(glob.glob(str(HERE.parent / "aion-salto-qualita1/frames_post/*.png")))
FPS, NFRAMES = 12, 36
W, H = 540, 960
FACE_ZONES = [(135, 482, 95, 85), (405, 282, 90, 80)]  # volti Aion / rivale


def metrics(frames):
    sat, det, con, clip = [], [], [], []
    for fr in frames:
        a = fr.astype(np.float64)
        mx, mn = a.max(2), a.min(2)
        sat.append(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean())
        g = a.mean(2)
        # stessa scala monitor/benchmark: media gradienti x,y (verificato:
        # base SaltoQualita1 0.0243 con questa formula)
        det.append((np.abs(np.diff(g, axis=1)).mean() +
                    np.abs(np.diff(g, axis=0)).mean()) / 2 / 255)
        con.append(g.std() / 255)
        clip.append((a > 250).mean())
    diffs = [np.abs(frames[i].astype(float) - frames[i - 1].astype(float)).mean()
             for i in range(1, len(frames))]
    lum = [f.mean() for f in frames]
    flash = sum(1 for i in range(1, len(lum)) if abs(lum[i] - lum[i - 1]) > 25)
    return {"saturazione": round(float(np.mean(sat)), 4),
            "dettaglio_gradiente": round(float(np.mean(det)), 4),
            "contrasto": round(float(np.mean(con)), 4),
            "clipping_alte": round(float(np.mean(clip)), 4),
            "motion_medio": round(float(np.mean(diffs)), 3),
            "frozen": int(sum(d < 0.1 for d in diffs)),
            "flash_eventi": int(flash)}


def main():
    base_imgs = [np.asarray(Image.open(p).convert("RGB")) for p in BASE]
    seq = list(range(18)) + list(range(16, 0, -1)) + [0, 1]  # pingpong 36
    prima = [base_imgs[i] for i in seq]

    ps = ParticleSystem(capacity=9000, seed=20270102)
    rng = ps.rng
    dt = 1.0 / FPS

    def emitters(t):
        # braci continue dalle crepe lava del pavimento
        def braci(m):
            x = rng.uniform(10, 530, m)
            pos = np.stack([x, rng.uniform(800, 905, m)], 1)
            vel = np.stack([rng.normal(-8, 16, m), rng.uniform(-95, -35, m)], 1)
            ps.spawn(BRACE, pos, vel, ttl=3.0, size=2.0)
        ps.emit_rate("braci", 300, dt, braci)
        # fumo ai lati bassi (lava fuori quadro)
        def fumo(m):
            side = rng.choice([35.0, 505.0], m)
            pos = np.stack([side + rng.normal(0, 22, m),
                            rng.uniform(760, 880, m)], 1)
            vel = np.stack([rng.normal(0, 10, m), rng.uniform(-55, -30, m)], 1)
            ps.spawn(FUMO, pos, vel, ttl=3.4, size=13.0)
        ps.emit_rate("fumo", 30, dt, fumo)
        # aura oro a vortice attorno ad Aion
        def aura(m):
            ang = rng.uniform(0, 6.283, m)
            r = rng.uniform(95, 150, m)
            pos = np.stack([140 + np.cos(ang) * r, 620 + np.sin(ang) * r * 1.25], 1)
            vel = np.stack([-np.sin(ang) * 90, np.cos(ang) * 90], 1)
            ps.spawn(AURA, pos, vel, ttl=1.5, size=2.4)
        ps.emit_rate("aura", 200, dt, aura)

    bursts = {6: "ruggito", 15: "impatto", 24: "fontana", 30: "impatto2"}
    # prewarm 1.2 s: braci/fumo/aura gia in scena al frame 0
    for k in range(15):
        emitters(k * dt)
        ps.step(dt, k * dt)

    dopo, alive_hist, t_sim, t_ren = [], [], 0.0, 0.0
    trail = np.zeros((H, W, 3), dtype=np.float32)
    for fi in range(NFRAMES):
        t = fi * dt
        t0 = time.perf_counter()
        emitters(t)
        if fi in bursts:
            b = bursts[fi]
            if b == "ruggito":      # anello shockwave dalla bocca di Aion
                ps.burst_ring(ANELLO, (140, 505), 260, 330, ttl=0.9, size=2.6)
                ps.burst_cone(SCINTILLA, (140, 505), 140, -25, 38, 300, 0.8, 1.8)
            elif b == "impatto":    # scintille sul pugno/petto rivale
                ps.burst_cone(SCINTILLA, (330, 430), 460, 205, 55, 430, 1.1, 1.9)
                ps.burst_ring(ANELLO, (330, 430), 120, 210, ttl=0.7, size=2.2)
            elif b == "fontana":    # fontana lava dal pavimento centro
                ps.burst_cone(LAVA, (272, 848), 300, -90, 24, 520, 1.6, 2.6)
            else:
                ps.burst_cone(SCINTILLA, (215, 640), 300, -35, 60, 380, 1.0, 1.8)
        ps.step(dt, t)
        t_sim += time.perf_counter() - t0
        alive_hist.append(ps.n)
        t0 = time.perf_counter()
        add, smoke, smoke_a = ps.render_layers((H, W), FACE_ZONES)
        trail = trail * 0.70 + add          # scie luminose con decadimento
        base = prima[fi].astype(np.float32)
        frame = base * (1 - smoke_a[:, :, None]) + smoke * smoke_a[:, :, None] + trail
        dopo.append(np.clip(frame, 0, 255).astype(np.uint8))
        t_ren += time.perf_counter() - t0

    # audio synth originale: thump impatti + whoosh ruggito + crepitio braci
    sr, dur = 48000, NFRAMES / FPS
    tt = np.arange(int(sr * dur)) / sr
    audio = np.zeros_like(tt)
    arng = np.random.default_rng(7)
    for f0, amp in [(6, 0.5), (15, 0.9), (24, 0.7), (30, 0.8)]:
        t0 = f0 / FPS
        m = tt >= t0
        env = np.exp(-(tt[m] - t0) * 9)
        audio[m] += amp * env * np.sin(2 * np.pi * (95 - 55 * (1 - env)) * (tt[m] - t0))
    m = (tt >= 0.5) & (tt < 1.3)
    noise = np.diff(arng.normal(0, 1, m.sum() + 1))
    audio[m] += 0.35 * noise * np.sin(np.pi * (tt[m] - 0.5) / 0.8) ** 2
    crackle = (arng.random(len(tt)) < 0.0016) * arng.uniform(0.1, 0.5, len(tt))
    audio += np.convolve(crackle, np.exp(-np.arange(240) / 40), "same") * 0.6
    audio = np.clip(audio / max(np.abs(audio).max(), 1e-9) * 0.89, -1, 1)
    wav = HERE / "audio.wav"
    with wave.open(str(wav), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

    frames_dir = HERE / "frames"
    frames_dir.mkdir(exist_ok=True)
    for i, fr in enumerate(dopo):
        Image.fromarray(fr).save(frames_dir / f"f{i:03d}.png")
    out = HERE / "proof-particelle2-3s.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(frames_dir / "f%03d.png"), "-i", str(wav),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(out)], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "json", str(out)],
                           capture_output=True, text=True)
    durata = float(json.loads(probe.stdout)["format"]["duration"])
    loud = subprocess.run(["ffmpeg", "-i", str(out), "-af",
                           "loudnorm=print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    lufs = float(json.loads(loud[loud.rindex("{"):loud.rindex("}") + 1])["input_i"])

    # prima/dopo + contact
    idx = 17
    sheet = Image.new("RGB", (720, 690), (18, 14, 32))
    for j, fr in enumerate([prima[idx], dopo[idx]]):
        sheet.paste(Image.fromarray(fr).resize((360, 640)), (j * 360, 50))
    d = ImageDraw.Draw(sheet)
    d.text((12, 16), "PRIMA - base arena", fill=(255, 220, 120))
    d.text((372, 16), "DOPO - Particelle2 (braci/aura/scintille/fumo)", fill=(255, 220, 120))
    sheet.save(HERE / "prima-dopo.png")
    contact = Image.new("RGB", (810, 960), (18, 14, 32))
    for j, fi in enumerate([0, 7, 16, 25, 31, 35]):
        contact.paste(Image.fromarray(dopo[fi]).resize((270, 480)),
                      ((j % 3) * 270, (j // 3) * 480))
    contact.save(HERE / "contact.png")

    mp, md = metrics(prima), metrics(dopo)
    gate = {
        "agente": "Particelle2",
        "base": "aion-salto-qualita1/frames_post (18 frame, pingpong dichiarato)",
        "proof": str(out), "frame_nativi": NFRAMES, "fps_nativi": FPS,
        "durata_s": round(durata, 2), "lufs_misurati": lufs,
        "tecnologie": ["pool SoA compattazione", "emettitori rate+burst ring/cone",
                       "gravita/buoyancy/drag/vento", "turbolenza curl-like",
                       "vortice aura", "collisione pavimento rimbalzo+attrito",
                       "curve vita size/alpha/rampa blackbody",
                       "profondita z parallasse", "streak di moto",
                       "scie framebuffer decay", "fumo blending normale",
                       "protezione volti acting"],
        "particelle": {"vive_medie": int(np.mean(alive_hist)),
                       "vive_max": int(np.max(alive_hist)),
                       "spawn_totali": ps.spawned_total,
                       "sim_ms_frame": round(t_sim / NFRAMES * 1000, 2),
                       "render_ms_frame": round(t_ren / NFRAMES * 1000, 2)},
        "prima": mp, "dopo": md,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562,
                                "contrasto": 0.155},
        "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025,
                           "contrasto": 0.14},
        "gate_pixel_pass": bool(md["saturazione"] >= 0.30 and
                                md["dettaglio_gradiente"] >= 0.025 and
                                md["contrasto"] >= 0.14 and md["frozen"] == 0),
        "monitor_film3d": "FAIL onesto: particelle 2.5D su base primitiva, "
                          "non sculpt/acting film-3D",
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    (HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
