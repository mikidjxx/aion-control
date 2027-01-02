"""Proof DisneyReplica10: PrestoLike + ShotGridLike + UnrealLike dentro AION.

Genera prima/dopo, video playblast 3s, dashboard tracking, gate JSON, report.
Personaggi stilizzati originali AION (Aion sx 2,6m, rivale dx 4,2m, scala 1,615,
1 dente oro, solo occhio destro anatomico rivale rosso, 1 megalodonte).
"""
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aion_studio_replica import (CameraCut, Channel, Instance, PoseRig,
                                 ProductionTracker, RealtimeScene, Sequencer)

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 540, 960, 24, 3.0
rng = random.Random(20270102)


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# --------------------------------------------------------------- PrestoLike
rig = PoseRig({
    "aion_crouch": Channel("aion_crouch", [(0, 0.0), (0.7, 1.0), (1.1, 0.0), (3, 0.0)]),
    "aion_lunge": Channel("aion_lunge", [(0, 0.0), (1.4, 0.0), (1.9, 1.0), (2.4, 0.25), (3, 0.25)]),
    "aion_jaw": Channel("aion_jaw", [(0, 0.1), (0.9, 1.0), (1.3, 0.4), (1.9, 1.0), (2.15, 0.05), (3, 0.3)]),
    "aion_brow": Channel("aion_brow", [(0, 0.0), (0.8, 1.0), (3, 0.8)]),
    "rival_recoil": Channel("rival_recoil", [(0, 0.0), (2.0, 0.0), (2.35, 1.0), (3, 0.55)]),
    "rival_chest": Channel("rival_chest", [(0, 0.0), (2.4, 0.0), (2.7, 1.0), (3, 0.4)]),
    "mane_lag": Channel("mane_lag", [(0, 0.0), (1.0, 0.7), (1.9, -0.6), (3, 0.2)]),
    "camera_push": Channel("camera_push", [(0, 1.0), (3, 1.14)]),
})
scrub = rig.scrub_benchmark(DUR, FPS, passes=6)
onion = rig.onion_skin(1.9, FPS, span=2)

# ------------------------------------------------------------- ShotGridLike
tracker = ProductionTracker("AION-Arena-1v1")
steps = ["layout", "anim", "vfx", "light", "comp", "qa"]
for shot in ("SH010", "SH020", "SH030"):
    prev = None
    for step in steps:
        tracker.add_task(shot, step, [prev] if prev else [])
        prev = f"{shot}.{step}"
gate_before = tracker.publish_gate("SH010")
illegal = tracker.transition("SH010.qa", "published")       # deve fallire
blocked_dep = tracker.transition("SH010.anim", "wip")       # layout non approvato
for step in steps:                                          # pipeline completa SH010
    tracker.transition(f"SH010.{step}", "wip")
    tracker.publish_version(f"SH010.{step}", f"{step} playblast")
    tracker.transition(f"SH010.{step}", "review")
    tracker.transition(f"SH010.{step}", "approved")
tracker.transition("SH010.layout", "published")
gate_after = tracker.publish_gate("SH010")
tracker.transition("SH020.layout", "wip")
tracker.publish_version("SH020.layout", "blocking camera")
dashboard = tracker.dashboard()

# --------------------------------------------------------------- UnrealLike
instances = []
for i in range(2400):   # pubblico istanziato tribune
    ang = rng.uniform(-1.25, 1.25)
    r = rng.uniform(19, 26)
    instances.append(Instance("crowd", math.sin(ang) * r, rng.uniform(2, 9),
                              math.cos(ang) * r * 0.55 + 6, tris=900))
for i in range(900):
    instances.append(Instance("ember", rng.uniform(-14, 14), rng.uniform(0, 10),
                              rng.uniform(-6, 22), tris=24))
for i in range(700):
    instances.append(Instance("rock", rng.uniform(-22, 22), 0, rng.uniform(-10, 30), tris=1400))
for i in range(240):
    instances.append(Instance("crystal", rng.uniform(-20, 20), rng.uniform(0, 3),
                              rng.uniform(2, 28), tris=320))
for i in range(160):
    instances.append(Instance("torch", rng.uniform(-18, 18), rng.uniform(1, 5),
                              rng.uniform(0, 26), tris=500))
# istanze fuori frustum/dietro camera: devono essere cullate
for i in range(600):
    instances.append(Instance("crowd", rng.uniform(-60, 60), 4, rng.uniform(-40, -16), tris=900))
scene = RealtimeScene(instances)
budget = scene.frame_budget(cam_x=0.0, cam_z=-14.0)
sequencer = Sequencer([
    CameraCut("SH010", 0.0, 1.2, "push-in", 28),
    CameraCut("SH020", 1.2, 2.2, "tracking laterale", 35),
    CameraCut("SH030", 2.2, 3.0, "pullback", 24),
]).validate()


# ------------------------------------------------------------------- render
def background(rich=True):
    y = np.linspace(0, 1, H)[:, None]
    if rich:
        top = np.array([26, 16, 64]); mid = np.array([92, 32, 92]); bot = np.array([38, 20, 34])
        img = np.where(y < 0.55, top + (mid - top) * (y / 0.55),
                       mid + (bot - mid) * ((y - 0.55) / 0.45))
    else:
        img = np.broadcast_to(np.array([70.0, 70, 78]), (H, 3)).copy()
    return Image.fromarray(np.repeat(img[:, None, :], W, axis=1).astype(np.uint8))


def draw_aion(d, cx, ground, h, pose, rich=True):
    squash = 1 - 0.14 * pose["aion_crouch"]
    hh = h * squash
    w = h * 0.42
    body = (24, 26, 54) if rich else (95, 95, 102)
    skin = (86, 128, 150) if rich else (110, 110, 116)      # grigio-blu squalo, via ciano
    mane = (232, 164, 32) if rich else (120, 120, 126)
    # gambe / smoking
    d.polygon([(cx - w * .28, ground), (cx - w * .05, ground - hh * .42),
               (cx + w * .12, ground - hh * .42), (cx + w * .02, ground)], fill=body)
    d.polygon([(cx + w * .10, ground), (cx + w * .22, ground - hh * .42),
               (cx + w * .42, ground - hh * .42), (cx + w * .38, ground)], fill=body)
    # torso
    d.rounded_rectangle([cx - w * .48, ground - hh * .82, cx + w * .48, ground - hh * .36],
                        radius=int(w * .22), fill=body)
    if rich:  # camicia + cravatta oro gazzelle (punti)
        d.polygon([(cx - w * .16, ground - hh * .82), (cx + w * .16, ground - hh * .82),
                   (cx, ground - hh * .48)], fill=(238, 232, 220))
        d.polygon([(cx - w * .07, ground - hh * .80), (cx + w * .07, ground - hh * .80),
                   (cx + w * .05, ground - hh * .50), (cx - w * .05, ground - hh * .50)],
                  fill=(240, 180, 40))
        for k in range(3):
            yy = ground - hh * (0.74 - k * 0.08)
            d.ellipse([cx - 3, yy - 3, cx + 3, yy + 3], fill=(120, 70, 20))
    # braccia
    d.line([(cx - w * .45, ground - hh * .74), (cx - w * .78, ground - hh * .48)],
           fill=body, width=max(6, int(w * .16)))
    d.line([(cx + w * .45, ground - hh * .74), (cx + w * .80, ground - hh * .58)],
           fill=body, width=max(6, int(w * .16)))
    # criniera a ciocche con lag
    hx, hy, hr = cx, ground - hh * .92, w * .46
    lag = pose["mane_lag"] * hr * 0.25
    for k in range(14 if rich else 0):
        a = math.pi * (0.05 + 0.9 * k / 13)
        x2 = hx + math.cos(a) * hr * 1.95 - lag
        y2 = hy - math.sin(a) * hr * 1.70 + hr * .35
        d.polygon([(hx, hy), (x2 - hr * .16, y2 + hr * .3), (x2, y2), (x2 + hr * .16, y2 + hr * .3)],
                  fill=mane if k % 2 else (198, 128, 24))
    # testa squalo
    d.ellipse([hx - hr, hy - hr * .82, hx + hr, hy + hr * .82], fill=skin)
    d.polygon([(hx - hr * .2, hy - hr * .55), (hx + hr * 1.25, hy - hr * .05),
               (hx + hr * .55, hy + hr * .38), (hx - hr * .2, hy + hr * .30)], fill=skin)
    jaw = pose["aion_jaw"] * hr * 0.42
    d.polygon([(hx + hr * .1, hy + hr * .30), (hx + hr * 1.12, hy + hr * .34 + jaw),
               (hx + hr * .35, hy + hr * .62 + jaw)], fill=(70, 104, 126) if rich else skin)
    if rich and pose["aion_jaw"] > 0.25:  # bocca, denti, 1 dente oro
        d.polygon([(hx + hr * .35, hy + hr * .18), (hx + hr * 1.15, hy + hr * .05),
                   (hx + hr * 1.05, hy + hr * .34 + jaw)], fill=(96, 24, 34))
        for k in range(5):
            tx = hx + hr * (0.48 + k * 0.14)
            col = (255, 196, 40) if k == 2 else (245, 245, 240)   # esattamente 1 oro
            d.polygon([(tx, hy + hr * .12), (tx + hr * .09, hy + hr * .12),
                       (tx + hr * .045, hy + hr * .34)], fill=col)
    # occhio + brow rage
    d.ellipse([hx + hr * .18, hy - hr * .38, hx + hr * .48, hy - hr * .10], fill=(250, 244, 230))
    d.ellipse([hx + hr * .30, hy - hr * .30, hx + hr * .44, hy - hr * .16], fill=(30, 24, 20))
    brow = pose["aion_brow"] * hr * 0.16
    d.line([(hx + hr * .10, hy - hr * .48 + brow), (hx + hr * .55, hy - hr * .34 + brow)],
           fill=(40, 30, 24), width=max(3, int(hr * .10)))


def draw_rival(d, cx, ground, h, pose, rich=True):
    recoil = pose["rival_recoil"]
    cx += recoil * h * 0.05
    lean = recoil * h * 0.03
    fur = (86, 62, 48) if rich else (100, 100, 106)
    fur2 = (64, 46, 36) if rich else (92, 92, 98)
    chest = (196, 158, 120) if rich else (118, 118, 124)
    w = h * 0.52
    d.polygon([(cx - w * .34, ground), (cx - w * .18, ground - h * .34),
               (cx + w * .02, ground - h * .34), (cx - w * .02, ground)], fill=fur2)
    d.polygon([(cx + w * .08, ground), (cx + w * .24, ground - h * .34),
               (cx + w * .44, ground - h * .34), (cx + w * .40, ground)], fill=fur2)
    d.rounded_rectangle([cx - w * .55 + lean, ground - h * .80, cx + w * .55 + lean, ground - h * .28],
                        radius=int(w * .30), fill=fur)
    d.ellipse([cx - w * .34 + lean, ground - h * .74, cx + w * .34 + lean, ground - h * .36], fill=chest)
    # braccia lunghe, pugni petto al beat
    beat = pose["rival_chest"]
    for s in (-1, 1):
        hand = (cx + s * w * (0.72 - 0.42 * beat) + lean,
                ground - h * (0.30 + 0.34 * beat))
        d.line([(cx + s * w * .50 + lean, ground - h * .72), hand], fill=fur,
               width=max(8, int(w * .20)))
        d.ellipse([hand[0] - w * .13, hand[1] - w * .13, hand[0] + w * .13, hand[1] + w * .13],
                  fill=fur2)
    # testa: cresta, brow, muso prognato
    hx, hy, hr = cx + lean, ground - h * .90, w * .34
    if rich:
        for k in range(9):
            a = math.pi * (0.08 + 0.84 * k / 8)
            d.polygon([(hx, hy), (hx + math.cos(a) * hr * 1.45, hy - math.sin(a) * hr * 1.5),
                       (hx + math.cos(a) * hr * 1.1, hy - math.sin(a) * hr * .8)],
                      fill=fur2)
    d.ellipse([hx - hr, hy - hr * .95, hx + hr, hy + hr * .95], fill=fur)
    d.rounded_rectangle([hx - hr * .92, hy - hr * .52, hx + hr * .92, hy - hr * .08],
                        radius=int(hr * .3), fill=fur2)          # brow ridge
    d.ellipse([hx - hr * .62, hy + hr * .12, hx + hr * .62, hy + hr * .92], fill=chest)  # muso
    d.ellipse([hx - hr * .20, hy + hr * .28, hx - hr * .02, hy + hr * .46], fill=(60, 42, 34))
    d.ellipse([hx + hr * .02, hy + hr * .28, hx + hr * .20, hy + hr * .46], fill=(60, 42, 34))
    if rich:  # zanne
        for s in (-1, 1):
            d.polygon([(hx + s * hr * .42, hy + hr * .78), (hx + s * hr * .56, hy + hr * .78),
                       (hx + s * hr * .49, hy + hr * .48)], fill=(242, 236, 220))
    # occhi: destro anatomico = lato sinistro schermo (frontale) ROSSO, sinistro cicatrice
    d.ellipse([hx - hr * .62, hy - hr * .42, hx - hr * .26, hy - hr * .10],
              fill=(255, 42, 30) if rich else (130, 130, 136))
    if rich:
        d.ellipse([hx - hr * .52, hy - hr * .34, hx - hr * .36, hy - hr * .18], fill=(255, 170, 120))
    d.line([(hx + hr * .28, hy - hr * .40), (hx + hr * .60, hy - hr * .14)],
           fill=(40, 28, 22), width=max(3, int(hr * .09)))       # cicatrice occhio sinistro


def render_frame(t, rich=True):
    pose = rig.pose(t, FPS) if rich else {k: 0.0 for k in rig.channels}
    img = background(rich)
    d = ImageDraw.Draw(img, "RGBA")
    push = pose["camera_push"] if rich else 1.0
    ground = int(H * 0.86)
    if rich:
        for i in range(46):  # stelle
            x = (i * 97) % W; y = (i * 53) % int(H * .34)
            d.ellipse([x, y, x + 2, y + 2], fill=(255, 240, 200, 200))
        d.ellipse([W - 118, 52, W - 58, 112], fill=(246, 226, 170))          # luna
        d.polygon([(0, 430), (120, 240), (250, 430)], fill=(52, 34, 66))    # vulcano
        d.polygon([(96, 292), (120, 240), (146, 292), (128, 330), (112, 330)], fill=(255, 106, 26))
        d.polygon([(330, 440), (452, 268), (540, 440)], fill=(46, 30, 60))
        # tribune + pubblico istanziato (campione visivo degli instance)
        for row in range(4):
            yy = 438 + row * 34
            d.rectangle([0, yy, W, yy + 30], fill=(40, 28, 62))
            for i in range(26):
                x = 12 + i * 20 + (row % 2) * 9
                bounce = abs(math.sin(t * 5 + i * 1.7 + row)) * 6
                col = [(232, 120, 90), (90, 200, 210), (240, 196, 70), (170, 120, 240)][(i + row) % 4]
                d.ellipse([x, yy + 4 - bounce, x + 13, yy + 20 - bounce], fill=col)
                d.ellipse([x + 3, yy + 8 - bounce, x + 6, yy + 12 - bounce], fill=(24, 20, 30))
                d.ellipse([x + 8, yy + 8 - bounce, x + 11, yy + 12 - bounce], fill=(24, 20, 30))
        # fossato turchese + esattamente 1 megalodonte (pinna)
        d.rectangle([0, 596, W, 652], fill=(24, 168, 178))
        for i in range(9):
            yy = 604 + i * 6
            d.arc([-40 + (i % 3) * 60, yy, 180 + (i % 3) * 60, yy + 22], 0, 180,
                  fill=(120, 230, 235), width=2)
        fin_x = 70 + int(46 * (0.5 + 0.5 * math.sin(t * 1.4)))
        d.polygon([(fin_x, 640), (fin_x + 26, 592), (fin_x + 52, 640)], fill=(52, 74, 92))
        # piattaforma basalto + crepe lava + anello oro
        d.polygon([(0, H), (60, 652), (480, 652), (W, H)], fill=(44, 36, 52))
        d.ellipse([70, 700, 470, 880], outline=(240, 180, 40), width=5)
        for i in range(14):
            x0 = 40 + (i * 67) % 460; y0 = 680 + (i * 41) % 240
            d.line([(x0, y0), (x0 + 34, y0 + 16), (x0 + 58, y0 + 8)],
                   fill=(255, 110, 24), width=3)
    else:
        d.rectangle([0, 596, W, 652], fill=(88, 88, 96))
        d.polygon([(0, H), (60, 652), (480, 652), (W, H)], fill=(80, 80, 88))
    # ombre contatto
    aion_h = 300 * push
    rival_h = aion_h * (4.2 / 2.6)
    aion_x = 150 + pose["aion_lunge"] * 58
    rival_x = 370
    if rich:
        d.ellipse([aion_x - 62, ground - 12, aion_x + 62, ground + 14], fill=(0, 0, 0, 110))
        d.ellipse([rival_x - 92, ground - 14, rival_x + 92, ground + 16], fill=(0, 0, 0, 120))
    draw_rival(d, rival_x, ground, rival_h, pose, rich)
    draw_aion(d, aion_x, ground, aion_h, pose, rich)
    if rich:
        # anelli ruggito oro (beat 0.9-1.5s) + scintille morso (1.9-2.3s)
        if 0.85 < t < 1.55:
            for k in range(3):
                r = 34 + (t - 0.85) * 190 - k * 30
                if r > 8:
                    d.ellipse([aion_x + 66 - r, ground - aion_h * .92 - r * .62,
                               aion_x + 66 + r, ground - aion_h * .92 + r * .62],
                              outline=(255, 196, 48, 220 - k * 60), width=5)
        if 1.88 < t < 2.35:
            for i in range(26):
                a = rng.uniform(0, 6.28); rr = rng.uniform(14, 74)
                x = rival_x - 96 + math.cos(a) * rr; y = ground - rival_h * .68 + math.sin(a) * rr
                d.line([(x, y), (x + math.cos(a) * 12, y + math.sin(a) * 12)],
                       fill=(255, 214, 80), width=3)
        for i in range(70):  # braci
            x = (i * 83 + int(t * 36 * (1 + i % 3))) % W
            y = H - ((i * 61 + int(t * 90)) % 620)
            d.ellipse([x, y, x + 4, y + 4], fill=(255, 140, 40, 210))
    if rich:
        # micro-texture materiali multi-scala + grana fine + contrasto filmico
        arr = np.asarray(img).astype(float)
        nrng = np.random.default_rng(777)
        blotch = np.asarray(Image.fromarray(
            nrng.integers(0, 255, (240, 135)).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(float)
        arr += ((blotch - 127.5) / 127.5 * 15)[:, :, None]
        arr += nrng.integers(-8, 9, (H, W, 1)).astype(float)
        arr = (arr - 122) * 1.12 + 122
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return img, aion_h, rival_h


frames, diffs = [], []
prev = None
for f in range(int(DUR * FPS)):
    img, ah, rh = render_frame(f / FPS, rich=True)
    arr = np.asarray(img).astype(float)
    if prev is not None:
        diffs.append(float(np.abs(arr - prev).mean()))
    prev = arr
    frames.append(img)
before, _, _ = render_frame(0.0, rich=False)
after = frames[int(2.05 * FPS)]

# prima/dopo con etichette fuori scena
sheet = Image.new("RGB", (W * 2 + 24, H + 64), (16, 14, 30))
sheet.paste(before, (0, 64)); sheet.paste(after, (W + 24, 64))
sd = ImageDraw.Draw(sheet)
sd.text((16, 18), "PRIMA: statico", fill=(240, 240, 245), font=font(26))
sd.text((W + 40, 18), "DOPO: sistemi studio in AION", fill=(255, 205, 70), font=font(26))
sheet_path = os.path.join(HERE, "prima-dopo.png")
sheet.save(sheet_path)

video_path = os.path.join(HERE, "proof-playblast-3s.mp4")
proc = subprocess.run(
    ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
     "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
     "-crf", "19", video_path],
    input=b"".join(np.asarray(f).tobytes() for f in frames),
    capture_output=True)
assert proc.returncode == 0, proc.stderr.decode()[-800:]


def metrics(img):
    a = np.asarray(img).astype(float) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(2)
    grad = float((np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2)
    return {"saturation": round(sat, 4), "gradient_detail": round(grad, 4),
            "contrast_std": round(float(gray.std()), 4)}


m_before, m_after = metrics(before), metrics(after)
frozen = sum(1 for x in diffs if x < 0.05)
gate = {
    "benchmark_mechacat": {"saturation": 0.337, "gradient_detail": 0.0562, "contrast": 0.155},
    "before": m_before, "after": m_after,
    "motion_mean_diff": round(float(np.mean(diffs)), 3),
    "frozen_frames": frozen,
    "scale_rival_over_aion": round(rh / ah, 4),
    "invariants": {"aion_left_m": 2.6, "rival_right_m": 4.2, "gold_teeth": 1,
                   "rival_red_eye": "destro anatomico", "megalodon": 1, "text_in_scene": 0},
    "presto_like": {**scrub, "onion_skin_poses": len(onion),
                    "channels": sorted(rig.channels)},
    "shotgrid_like": {
        "gate_before_pipeline": gate_before,
        "illegal_transition_rejected": not illegal["ok"],
        "dependency_block_rejected": not blocked_dep["ok"],
        "gate_after_pipeline": gate_after,
        "dashboard": dashboard,
    },
    "unreal_like": {**budget, "sequencer": sequencer},
    "video": {"path": "proof-playblast-3s.mp4", "size": [W, H], "fps": FPS,
              "frames": len(frames), "duration_s": DUR, "native": True},
}
checks = {
    "saturation_above_benchmark": m_after["saturation"] >= 0.337,
    "contrast_above_benchmark": m_after["contrast_std"] >= 0.155,
    "detail_above_monitor_floor_0.025": m_after["gradient_detail"] >= 0.025,
    "frozen_zero": frozen == 0,
    "scale_1_615": abs(rh / ah - 1.615) < 0.01,
    "presto_cache_reduction_x>=4": scrub["eval_reduction_x"] >= 4,
    "shotgrid_gate_blocks_then_passes": (not gate_before["publishable"]
                                         and gate_after["publishable"]
                                         and not illegal["ok"] and not blocked_dep["ok"]),
    "unreal_draw_calls_collapsed": budget["instanced_draw_calls"] <= 8,
    "unreal_tris_reduction_x>=3": budget["tris_reduction_x"] >= 3,
    "sequencer_valid_1_move_per_shot": sequencer["ok"],
}
gate["checks"] = checks
gate["gate_pass"] = all(checks.values())
gate["monitor_film3d"] = "FAIL onesto: proof playblast stilizzata 2.5D, non sculpt/rig film-3D"
with open(os.path.join(HERE, "gate.json"), "w") as fh:
    json.dump(gate, fh, indent=2, ensure_ascii=False)
with open(os.path.join(HERE, "dashboard-tracking.json"), "w") as fh:
    json.dump(dashboard, fh, indent=2, ensure_ascii=False)

report = f"""# DisneyReplica10 — Presto / ShotGrid / Unreal replicati gratis dentro AION

Meccanismi originali riimplementati da zero (nessun codice/asset proprietario,
zero spend, niente carta). Modulo: `aion_studio_replica.py` (stdlib pura).

## 1. Presto-like (viewport animazione realtime Pixar)
- Canali posa con keyframe + ease, scrub con cache dirty-channel, onion skin.
- Scrub {scrub['frames_scrubbed']} frame: valutazioni canale {scrub['channel_evaluations']}
  contro {scrub['naive_evaluations']} naive = **{scrub['eval_reduction_x']}x meno lavoro**,
  {scrub['cache_hits']} cache hit, scrub equivalente {scrub['scrub_fps_equiv']} fps.
- Onion skin: {len(onion)} pose fantasma attorno al picco morso.

## 2. ShotGrid-like (tracking produzione)
- Shot/task/versioni/stati con transizioni validate e dipendenze tra step.
- Gate pubblicazione fail-closed: prima blockers {gate_before['blockers']},
  dopo pipeline completa SH010 publishable={gate_after['publishable']}.
- Transizione illegale QA->published respinta: {not illegal['ok']};
  anim prima di layout approvato respinta: {not blocked_dep['ok']}.
- Dashboard: {dashboard['tasks_total']} task, {dashboard['versions_total']} versioni,
  stati {dashboard['by_status']} (`dashboard-tracking.json`).

## 3. Unreal-like (previs realtime)
- Scene graph istanziato: {budget['instances_total']} istanze, visibili {budget['instances_visible']},
  cullate {budget['culled']} (frustum/dietro camera).
- Draw call {budget['naive_draw_calls']} -> **{budget['instanced_draw_calls']}** (instancing per tipo);
  triangoli {budget['naive_tris']} -> {budget['budget_tris']} (**{budget['tris_reduction_x']}x**, LOD {budget['lod_counts']}).
- Sequencer: 3 tagli camera, 1 movimento per shot, validazione ok={sequencer['ok']}.

## Proof visiva
- Playblast 3s 540x960 24fps nativi, frozen {frozen}, motion medio {gate['motion_mean_diff']}.
- Saturazione {m_before['saturation']} -> {m_after['saturation']} (benchmark Mecha Cat 0,337);
  dettaglio {m_before['gradient_detail']} -> {m_after['gradient_detail']} (benchmark 0,0562);
  contrasto {m_before['contrast_std']} -> {m_after['contrast_std']} (benchmark 0,155).
- Invarianti: Aion sx 2,6m, rivale dx 4,2m, scala {round(rh/ah,3)}, 1 dente oro,
  solo occhio destro anatomico rivale rosso, 1 megalodonte, niente testo in scena.

## Gap onesto
Gate sistemi **{'PASS' if gate['gate_pass'] else 'FAIL'}** {checks}.
Monitor film-3D resta **FAIL**: e' un playblast stilizzato 2.5D che prova i tre
sistemi di studio, non sculpt/acting film-3D. Prossimo passo: agganciare
PrestoLike ai rig GLB v004, ShotGridLike alla coda engine-live/#gestione,
UnrealLike (culling/LOD/sequencer) alla scena Godot arena; merge raggruppato
con approvazione Mirko (modulo + proof + gate + report, PNG/MP4 fuori repo).
"""
with open(os.path.join(HERE, "report.md"), "w") as fh:
    fh.write(report)
print(json.dumps({"gate_pass": gate["gate_pass"], "checks": checks,
                  "after": m_after, "scrub": scrub, "budget": budget}, indent=2))
