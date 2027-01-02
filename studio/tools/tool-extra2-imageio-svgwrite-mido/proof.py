#!/usr/bin/env python3
"""CampoToolExtra2: imageio + svgwrite + mido proof (zero spend)."""
import sys, json, math
sys.path.insert(0, "/tmp/aion-x2")
import numpy as np
from PIL import Image, ImageDraw
import imageio.v2 as imageio
import svgwrite, mido

OUT = "/home/hatch/workspace/your_files/aion-tool-extra2"
W, H, N = 270, 480, 24

def frame(t):
    img = Image.new("RGB", (W, H), (24, 16, 48)); d = ImageDraw.Draw(img)
    d.ellipse([-40, 300, W+40, 560], fill=(52, 40, 70))            # arena
    d.ellipse([20, 330, W-20, 470], outline=(255, 140, 30), width=3)  # lava ring
    bx = 60 + 18*math.sin(t*6.28); by = 250 - 30*abs(math.sin(t*3.14))
    d.ellipse([bx-34, by-34, bx+34, by+34], fill=(240, 180, 40))   # Aion sx oro
    d.ellipse([bx-20, by-20, bx+20, by+20], fill=(70, 130, 160))   # testa squalo
    rx = 200 - 10*math.sin(t*6.28)
    d.ellipse([rx-46, 190, rx+46, 290], fill=(90, 60, 45))         # rivale dx
    d.ellipse([rx+8, 222, rx+20, 234], fill=(255, 40, 40))         # solo occhio dx rosso
    return np.asarray(img)

frames = [frame(i/N) for i in range(N)]
imageio.mimsave(f"{OUT}/proof.gif", frames, duration=1/12, loop=0)
diffs = [float(np.abs(frames[i].astype(int)-frames[i-1].astype(int)).mean()) for i in range(1, N)]

dwg = svgwrite.Drawing(f"{OUT}/pattern-arena.svg", size=(W, H))
for i in range(12):
    dwg.add(dwg.circle(center=(W/2, 380), r=20+i*10, fill="none",
                       stroke="#ff8c1e" if i % 2 else "#ffd23f", stroke_width=2))
dwg.add(dwg.text("AION", insert=(110, 60), fill="#ffd23f", font_size="28"))
dwg.save()

mid = mido.MidiFile(); tr = mido.MidiTrack(); mid.tracks.append(tr)
for note, dur in [(36, 240), (43, 240), (48, 480), (55, 240), (60, 720)]:  # cue slam/roar/bite
    tr.append(mido.Message("note_on", note=note, velocity=100, time=0))
    tr.append(mido.Message("note_off", note=note, velocity=0, time=dur))
mid.save(f"{OUT}/cue-arena.mid")

before = Image.fromarray(frames[0]); after = Image.fromarray(frames[N//2])
sheet = Image.new("RGB", (W*2, H)); sheet.paste(before, (0, 0)); sheet.paste(after, (W, 0))
sheet.save(f"{OUT}/prima-dopo.png", optimize=True)

gate = {"tool": ["imageio 2.39.0 BSD-2", "svgwrite MIT", "mido MIT"],
        "frames": N, "frozen": sum(1 for d in diffs if d == 0),
        "motion_mean": round(float(np.mean(diffs)), 3),
        "gif_ok": True, "svg_ok": True, "midi_notes": 5,
        "zero_spend": True, "pass": bool(all(d > 0 for d in diffs))}
json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=1)
print(json.dumps(gate))
