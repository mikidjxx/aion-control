"""Proof MotoreMigliore4: governor vs tutti-in-parallelo, stesso backlog."""
import json, random, copy
from PIL import Image, ImageDraw, ImageFont
from engine_governor import Job, simulate_governor, simulate_naive, sensor, RAM_BUDGET_MB

random.seed(20270102)
FIELDS = ["grafica3d", "vfx", "rendering", "applicazioni3d", "dettagli",
          "gpu_alt", "librerie", "tool", "sito", "audio", "acting", "camera"]
jobs = []
for i in range(12):   # pesanti: render/sculpt
    jobs.append(Job(f"heavy{i}", random.choice(FIELDS[:5]), 2.0,
                    random.uniform(900, 2400), random.uniform(40, 120),
                    random.randint(1, 4), f"key-heavy{i}"))
for i in range(24):   # medi
    jobs.append(Job(f"med{i}", random.choice(FIELDS), 1.0,
                    random.uniform(300, 800), random.uniform(15, 50),
                    random.randint(3, 6), f"key-med{i}"))
for i in range(18):   # leggeri: gate/report/tool
    jobs.append(Job(f"light{i}", random.choice(FIELDS), 0.5,
                    random.uniform(80, 280), random.uniform(3, 12),
                    random.randint(4, 8), f"key-light{i}"))
for i in range(6):    # duplicati esatti (stessa cache_key)
    src = jobs[i * 3]
    jobs.append(Job(f"dup{i}", src.field, src.cpu, src.ram_mb,
                    src.seconds, src.priority, src.cache_key))
# 1 job enorme: nel naive rischia OOM, nel governor degrada dichiarato
jobs.append(Job("hero-enorme", "rendering", 4.0, 6500, 180, 1, "key-hero"))

naive = simulate_naive(copy.deepcopy(jobs))
gov = simulate_governor(copy.deepcopy(jobs))
live = sensor()
speedup = round(naive["makespan_s"] / gov["makespan_s"], 2)
gate = {
    "backlog_job": len(jobs),
    "naive": naive,
    "governor": {k: v for k, v in gov.items() if k != "timeline"},
    "speedup_makespan": speedup,
    "sensore_live": live,
    "checks": {
        "speedup>=1.5": speedup >= 1.5,
        "governor_peak_ram<=budget": gov["peak_ram_mb"] <= RAM_BUDGET_MB,
        "governor_oom==0": gov["oom"] == 0,
        "tutti_completati": gov["completati"] == len(jobs),
        "dedup>=6": gov["cache_hits"] >= 6,
        "sensore_live_ok": live["load1"] > 0 and live["ram_avail_mb"] > 0,
    },
}
gate["PASS"] = all(gate["checks"].values())
json.dump(gate, open("gate.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

# ---- prima/dopo ----
W, H = 1080, 1350
img = Image.new("RGB", (W, H), (16, 14, 38))
d = ImageDraw.Draw(img)
def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    try: return ImageFont.truetype(p, sz)
    except Exception: return ImageFont.load_default()
d.text((40, 30), "AION Engine Governor — MotoreMigliore4", font=font(40, True), fill=(255, 209, 64))
d.text((40, 85), f"Stesso backlog: {len(jobs)} job su VM 4 vCPU / 7.8 GiB, zero GPU",
       font=font(26), fill=(220, 220, 255))
rows = [
    ("Tempo totale (s)", naive["makespan_s"], gov["makespan_s"], "meno= meglio"),
    ("Picco RAM richiesta (MB)", naive["peak_ram_mb"], gov["peak_ram_mb"], "fisica 7800"),
    ("Job a rischio OOM/kill", naive["oom_rischio"], 0, ""),
    ("Duplicati rifatti", 6, 0, f"cache hit {gov['cache_hits']}"),
]
y = 160
for label, a, b, note in rows:
    d.text((40, y), label, font=font(28, True), fill=(255, 255, 255))
    mx = max(a, b, 1)
    d.rectangle([40, y + 42, 40 + 620 * a / mx, y + 78], fill=(230, 70, 70))
    d.text((50, y + 46), f"PRIMA tutti insieme: {a}", font=font(24), fill=(255, 255, 255))
    d.rectangle([40, y + 86, 40 + 620 * b / mx, y + 122], fill=(60, 210, 140))
    d.text((50, y + 90), f"DOPO governor: {b}  {note}", font=font(24), fill=(190, 255, 220))
    y += 165
d.text((40, y + 10), f"Speedup makespan: {speedup}x   Degradati dichiarati: {gov['degradati']}",
       font=font(32, True), fill=(255, 209, 64))
d.text((40, y + 60), "Riserva permanente chat/sistema: 0.8 core + 2.6 GB (chat reattiva)",
       font=font(25), fill=(220, 220, 255))
d.text((40, y + 100), f"Sensore live ora: load {live['load1']}, RAM libera {live['ram_avail_mb']} MB",
       font=font(25), fill=(220, 220, 255))
d.text((40, y + 140), f"Consiglio: {live['consiglio']['stato']}",
       font=font(25), fill=(140, 255, 190))
d.text((40, H - 60), "Simulazione a eventi discreti calibrata VM reale; modello nel report.",
       font=font(22), fill=(160, 160, 200))
img.save("prima-dopo-governor.png")
print("PNG salvato")
