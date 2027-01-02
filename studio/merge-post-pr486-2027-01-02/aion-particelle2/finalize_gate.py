"""Gate Particelle2 dai frame gia renderizzati (proof.py timeout VM contesa
dopo aver prodotto video/prima-dopo/contact; qui solo metriche+gate)."""
import glob, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np
from PIL import Image
from particelle2 import ParticleSystem, BRACE, SCINTILLA, LAVA, FUMO, AURA, ANELLO
from proof import metrics, FACE_ZONES

HERE = Path(__file__).parent
BASE = sorted(glob.glob(str(HERE.parent / "aion-salto-qualita1/frames_post/*.png")))
seq = list(range(18)) + list(range(16, 0, -1)) + [0, 1]
prima = [np.asarray(Image.open(BASE[i]).convert("RGB")) for i in seq]
dopo = [np.asarray(Image.open(p).convert("RGB"))
        for p in sorted(glob.glob(str(HERE / "frames/*.png")))]
assert len(dopo) == 36, len(dopo)

# rerun sola simulazione (stesso seed/schedule): alive/spawn esatti + perf
ps = ParticleSystem(capacity=9000, seed=20270102)
rng, dt = ps.rng, 1 / 12

def emitters():
    def braci(m):
        pos = np.stack([rng.uniform(10, 530, m), rng.uniform(800, 905, m)], 1)
        vel = np.stack([rng.normal(-8, 16, m), rng.uniform(-95, -35, m)], 1)
        ps.spawn(BRACE, pos, vel, ttl=3.0, size=2.0)
    ps.emit_rate("braci", 300, dt, braci)
    def fumo(m):
        side = rng.choice([35.0, 505.0], m)
        pos = np.stack([side + rng.normal(0, 22, m), rng.uniform(760, 880, m)], 1)
        vel = np.stack([rng.normal(0, 10, m), rng.uniform(-55, -30, m)], 1)
        ps.spawn(FUMO, pos, vel, ttl=3.4, size=13.0)
    ps.emit_rate("fumo", 30, dt, fumo)
    def aura(m):
        ang = rng.uniform(0, 6.283, m); r = rng.uniform(95, 150, m)
        pos = np.stack([140 + np.cos(ang) * r, 620 + np.sin(ang) * r * 1.25], 1)
        vel = np.stack([-np.sin(ang) * 90, np.cos(ang) * 90], 1)
        ps.spawn(AURA, pos, vel, ttl=1.5, size=2.4)
    ps.emit_rate("aura", 200, dt, aura)

bursts = {6: "ruggito", 15: "impatto", 24: "fontana", 30: "impatto2"}
t0 = time.perf_counter()
for k in range(15):
    emitters(); ps.step(dt, k * dt)
alive = []
for fi in range(36):
    emitters()
    b = bursts.get(fi)
    if b == "ruggito":
        ps.burst_ring(ANELLO, (140, 505), 260, 330, ttl=0.9, size=2.6)
        ps.burst_cone(SCINTILLA, (140, 505), 140, -25, 38, 300, 0.8, 1.8)
    elif b == "impatto":
        ps.burst_cone(SCINTILLA, (330, 430), 460, 205, 55, 430, 1.1, 1.9)
        ps.burst_ring(ANELLO, (330, 430), 120, 210, ttl=0.7, size=2.2)
    elif b == "fontana":
        ps.burst_cone(LAVA, (272, 848), 300, -90, 24, 520, 1.6, 2.6)
    elif b == "impatto2":
        ps.burst_cone(SCINTILLA, (215, 640), 300, -35, 60, 380, 1.0, 1.8)
    ps.step(dt, fi * dt)
    alive.append(ps.n)
sim_ms = (time.perf_counter() - t0) / 51 * 1000
t0 = time.perf_counter()
ps.render_layers((960, 540), FACE_ZONES)
ren_ms = (time.perf_counter() - t0) * 1000

out = HERE / "proof-particelle2-3s.mp4"
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "json", str(out)],
                       capture_output=True, text=True)
durata = float(json.loads(probe.stdout)["format"]["duration"])
loud = subprocess.run(["ffmpeg", "-v", "info", "-i", str(out), "-af",
                       "loudnorm=print_format=json", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
lufs = float(json.loads(loud[loud.rindex("{"):loud.rindex("}") + 1])["input_i"])

mp, md = metrics(prima), metrics(dopo)
gate = {
    "agente": "Particelle2",
    "base": "aion-salto-qualita1/frames_post (18 frame, pingpong dichiarato)",
    "proof": str(out), "frame_nativi": 36, "fps_nativi": 12,
    "durata_s": round(durata, 2), "lufs_misurati": lufs,
    "tecnologie": ["pool SoA compattazione", "emettitori rate+burst ring/cone",
                   "gravita/buoyancy/drag/vento", "turbolenza curl-like",
                   "vortice aura", "collisione pavimento rimbalzo+attrito",
                   "curve vita size/alpha/rampa blackbody",
                   "profondita z parallasse", "streak di moto",
                   "scie framebuffer decay", "fumo blending normale",
                   "protezione volti acting"],
    "particelle": {"vive_medie": int(np.mean(alive)),
                   "vive_max": int(np.max(alive)),
                   "spawn_totali": ps.spawned_total,
                   "sim_ms_frame": round(sim_ms, 2),
                   "render_ms_frame": round(ren_ms, 2),
                   "nota_perf": "misurata su rerun sim/render singolo, VM contesa"},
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
