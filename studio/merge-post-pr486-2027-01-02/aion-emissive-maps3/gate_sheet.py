"""Gate + prima/dopo + contact da frame gia' renderizzati (VM contesa)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emissive_maps3 import genera_mappe, applica_emissive, REGISTRO

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-emissive-maps3")
mappe = genera_mappe()
prima = np.asarray(Image.open(os.path.join(
    BASE, "aion-qualita1-shapekey-dettaglio-v009-frames", "f0012.png")
).convert("RGB"), np.float32) / 255
# frame sorgente pingpong idx12 = f0012 (ultimo), t=1.0 picco=1
dopo, em, masch = applica_emissive(prima, mappe, t=1.0, picco=1.0)

def metriche(img):
    mx, mn = img.max(2), img.min(2)
    sat = float(np.mean(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)))
    gray = img.mean(2)
    det = float(np.mean(np.abs(np.gradient(gray, axis=1))) +
                np.mean(np.abs(np.gradient(gray, axis=0))))
    return dict(saturazione=round(sat, 4), dettaglio=round(det, 4),
                contrasto=round(float(gray.std()), 4),
                clipping=round(float(np.mean(img > 0.985)), 4))

mp, md = metriche(prima), metriche(dopo)
small = [np.asarray(Image.open(os.path.join(OUT, "frames", f"f{i:03d}.png"))
                    .resize((90, 160)), np.float32) / 255 for i in range(24)]
diffs = [float(np.abs(small[i+1] - small[i]).mean()) for i in range(23)]
bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
soglie = dict(saturazione=0.30, dettaglio=0.025, contrasto=0.14)
gate = dict(
    prima=mp, dopo=md, benchmark_mecha_cat=bench, soglie_monitor=soglie,
    gate_pixel="PASS" if all(md[k] >= soglie[k] for k in soglie) else "FAIL",
    dettaglio_pct_benchmark=round(md["dettaglio"] / bench["dettaglio"] * 100, 1),
    copertura_maschere={k: round(float(np.mean(v > 0.25)), 4) for k, v in masch.items()},
    emissive_hdr_max=round(float(em.max()), 2),
    emissive_hdr_media=round(float(em.mean()), 4),
    frame_nativi=24, fps_nativi=12,
    output="540x960 24fps duplicazione dichiarata, pingpong sorgente dichiarato (minterpolate timeout VM contesa load>30)",
    motion=round(float(np.mean(diffs)), 5),
    frozen=int(sum(1 for d in diffs if d < 1e-4)),
    audio="synth rumble+swell loudnorm I=-14 LUFS",
    registro={k: dict(colore=v["colore"], intensita=v["intensita"],
                      pulse_hz=v["pulse_hz"], mappa=v["mappa"])
              for k, v in REGISTRO.items()},
    monitor_film3d="FAIL (emissive su plate mesh primitive, forme/acting <85)",
)
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

W, H = 360, 640
sheet = Image.new("RGB", (W * 2, H + 190), (16, 12, 28))
sheet.paste(Image.fromarray((prima * 255).astype(np.uint8)), (0, 0))
sheet.paste(Image.fromarray((dopo * 255).astype(np.uint8)), (W, 0))
sheet.paste(Image.fromarray((np.clip(em / 3, 0, 1) * 255).astype(np.uint8))
            .resize((180, 190)), (0, H))
x = 180
for nome in ["lava_cracks", "gold_sparkle", "water_caustic", "iris_radial"]:
    sheet.paste(Image.fromarray((mappe[nome] * 255).astype(np.uint8))
                .convert("RGB").resize((135, 190)), (x, H)); x += 135
d = ImageDraw.Draw(sheet)
d.text((8, 8), "PRIMA plate v009", fill=(255, 255, 120))
d.text((W + 8, 8), "DOPO emissive+bloom", fill=(255, 255, 120))
d.text((8, H + 6), "emissive HDR", fill=(255, 180, 80))
for i, lab in enumerate(["lava", "oro", "acqua", "iride"]):
    d.text((188 + i * 135, H + 6), lab, fill=(255, 180, 80))
sheet.save(os.path.join(OUT, "prima-dopo.png"))

contact = Image.new("RGB", (180 * 6, 320), (16, 12, 28))
for j, idx in enumerate([0, 5, 9, 12, 16, 23]):
    contact.paste(Image.open(os.path.join(OUT, "frames", f"f{idx:03d}.png"))
                  .resize((180, 320)), (j * 180, 0))
contact.save(os.path.join(OUT, "contact.png"))
print("OK")
