#!/usr/bin/env python3
"""Agente 4: colma buchi dataset identita v2 con ECU nativi dai turnaround.
Crop a pixel nativi (nessun upscale nel dataset), frontale rivale riparato
(occhio sinistro anatomico spento), caption visible-only, guard anti-drift.
Zero spend, niente testo nelle immagini."""
import json, zipfile, hashlib, io, os
from PIL import Image, ImageDraw, ImageFilter

YF = os.path.expanduser("~/workspace/your_files")
AION = Image.open(f"{YF}/aion-fighter-identita-turnaround.webp").convert("RGB")
RIVAL = Image.open(f"{YF}/aion-rivale-gorilla-identita-turnaround.webp").convert("RGB")

def red_count(img, box, glow=False):
    r = img.crop(box); px = r.load(); n = 0
    for y in range(r.height):
        for x in range(r.width):
            R, G, B = px[x, y]
            lim = (110, 1.8) if glow else (60, 1.35)
            if R > lim[0] and R > lim[1] * G and R > lim[1] * B:
                n += 1
    return n

# --- frontale rivale riparato: spegni rosso occhio sinistro anatomico (destra schermo) ---
front_before = RIVAL.crop((0, 110, 400, 840))
front = front_before.copy()
# occhio sinistro anatomico in coord. crop: centro ~(262,115); ellisse di riparazione
px = front.load()
for y in range(88, 148):
    for x in range(232, 296):
        if ((x - 262) / 30) ** 2 + ((y - 116) / 24) ** 2 <= 1:
            R, G, B = px[x, y]
            # desatura e scurisce tutta l'orbita: occhio chiuso in ombra, niente glow
            v = int(0.42 * (0.35 * R + 0.5 * G + 0.15 * B) + 8)
            px[x, y] = (v, int(v * 0.94), int(v * 0.9))
front = front.filter(ImageFilter.GaussianBlur(0.6))
# cicatrice: tratti corti e tenui, tono vicino alla pelliccia (niente linee dritte luminose)
d = ImageDraw.Draw(front, "RGBA")
for off in (0, 8):
    d.line([(250 + off, 74), (264 + off, 112)], fill=(128, 92, 70, 150), width=1)

CROPS = [
    # file, split, categoria, immagine, caption visible-only (solo cio' che si vede)
    ("aion_fighter/25_ecu_dente_oro.jpg", "train", "ecu_gold_tooth",
     AION.crop((100, 270, 380, 550)),
     "aion_fighter, extreme close-up face, turquoise shark skin, pale muzzle, golden lion mane, amber eyes, exactly one gold tooth, 3d cartoon film style, no text"),
    ("aion_fighter/26_ecu_cravatta_gazzelle.jpg", "train", "ecu_gazelle_tie",
     AION.crop((170, 500, 390, 760)),
     "aion_fighter, extreme close-up chest, gold tie with black gazelle silhouettes, white shirt, black tuxedo gold trim, 3d cartoon film style, no text"),
    ("rival_gorilla/24_ecu_occhio.jpg", "train", "ecu_eye_scar",
     RIVAL.crop((0, 880, 288, 1240)),
     "rival_gorilla, extreme close-up face, charcoal fur, exactly one glowing red right eye, left eye scarred shut, ivory fangs, 3d cartoon film style, no text"),
    ("rival_gorilla/25_turn_front_clean.jpg", "val", "turn_front",
     front,
     "rival_gorilla, front view full body, charcoal fur, ash-grey chest, volcanic rock shoulder plates, lava cracks, exactly one glowing red right eye, left eye scarred shut, 3d cartoon film style, no text"),
]

def jpg_bytes(img, q=92):
    b = io.BytesIO(); img.save(b, "JPEG", quality=q); return b.getvalue()

def main():
    man = json.load(open(f"{YF}/aion-identity-dataset-v2-manifest.json"))
    old_zip = f"{YF}/aion-identity-dataset-v2-clean.zip"
    entries = {}
    with zipfile.ZipFile(old_zip) as z:
        for n in z.namelist():
            if n != "dataset/manifest.json":
                entries[n] = z.read(n)
    existing = {r["file"] for r in man["records"]}
    added = []
    for fname, split, cat, img, cap in CROPS:
        data = jpg_bytes(img)
        path = f"dataset/{split}/{fname}"
        entries[path] = data
        entries[path.rsplit(".", 1)[0] + ".txt"] = (cap + "\n").encode()
        rec = {"file": fname, "split": split, "weight": 1.0, "category": cat,
               "caption": cap, "sha256": hashlib.sha256(data).hexdigest(),
               "native_px": list(img.size), "upscale": "none",
               "source": "turnaround sheet crop" if "25_turn" not in fname else "turnaround front, left-eye red repaired"}
        if fname in existing:
            man["records"] = [rec if r["file"] == fname else r for r in man["records"]]
        else:
            man["records"].append(rec); added.append(fname)
    # conteggi ricalcolati dai record, mai dichiarati a mano
    for ch in ("aion_fighter", "rival_gorilla"):
        man["counts"][ch] = {
            "train": sum(1 for r in man["records"] if r["file"].startswith(ch) and r["split"] == "train"),
            "val": sum(1 for r in man["records"] if r["file"].startswith(ch) and r["split"] == "val")}
    man["counts"]["total_clean"] = len(man["records"])
    man["version"] = "identity-dataset-v2-clean+ecu"
    man["ecu_additions"] = [c[0] for c in CROPS]
    if "rival_gorilla/25_turn_front_clean.jpg" not in man["holdout"]:
        man["holdout"].append("rival_gorilla/25_turn_front_clean.jpg")
    with zipfile.ZipFile(old_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(entries):
            z.writestr(n, entries[n])
        z.writestr("dataset/manifest.json", json.dumps(man, indent=1))
    json.dump(man, open(f"{YF}/aion-identity-dataset-v2-manifest.json", "w"), indent=1)

    # --- guard anti-drift rieseguito ---
    checks = []
    with zipfile.ZipFile(old_zip) as z:
        names = z.namelist()
        checks.append(("zero .pyc", not any(n.endswith(".pyc") for n in names)))
        ok_hash = True
        for r in man["records"]:
            p = f"dataset/{r['split']}/{r['file']}"
            if p not in names or hashlib.sha256(z.read(p)).hexdigest() != r["sha256"]:
                ok_hash = False
            txt = z.read(p.rsplit(".", 1)[0] + ".txt").decode().strip()
            if txt != r["caption"]:
                ok_hash = False
        checks.append(("hash+caption manifest == zip", ok_hash))
        checks.append(("conteggi == record", man["counts"]["total_clean"] == len(man["records"])))
    # caption visible-only: gazzelle dichiarate solo dove il crop le mostra
    gaz = [r["file"] for r in man["records"] if "gazelle" in r["caption"]]
    checks.append(("gazelle solo in ecu_cravatta/frontale aion",
                   all(("26_ecu" in g or "00_turn" in g) for g in gaz)))
    # occhi rivale frontale pulito: rosso solo a sinistra schermo (destro anatomico)
    red_left = red_count(front, (170, 95, 228, 140), glow=True)    # occhio destro anatomico
    red_right = red_count(front, (238, 95, 292, 140), glow=True)   # occhio sinistro anatomico
    red_before_right = red_count(front_before, (238, 95, 292, 140), glow=True)
    dim_before = red_count(front_before, (238, 95, 292, 140))
    dim_after = red_count(front, (238, 95, 292, 140))
    checks.append((f"frontale rivale: rosso destro anatomico presente ({red_left}px)", red_left > 20))
    checks.append((f"frontale rivale: rosso sinistro anatomico spento ({red_before_right}->{red_right}px)", red_right <= 2))
    ecu_rival = CROPS[2][3]
    checks.append((f"ecu occhio rivale: un solo cluster rosso ({red_count(ecu_rival,(20,110,90,160),glow=True)}px)",
                   red_count(ecu_rival, (20, 110, 90, 160), glow=True) > 20 and red_count(ecu_rival, (120, 110, 260, 160), glow=True) <= 5))
    checks.append(("ecu nativi senza upscale", all(c[3].width >= 220 for c in CROPS[:3])))
    checks.append(("hold-out val mai train", all(
        r["split"] == "val" for r in man["records"] if r["file"] in man["holdout"])))
    guard = {"checks": [{"check": c, "pass": bool(p)} for c, p in checks],
             "passed": sum(1 for _, p in checks if p), "total": len(checks),
             "red_px": {"front_right_anatomical": red_left,
                        "front_left_anatomical_before": red_before_right,
                        "front_left_anatomical_after": red_right, "dim_red_left_before": dim_before, "dim_red_left_after": dim_after},
             "added": added, "counts": man["counts"]}
    json.dump(guard, open(f"{YF}/aion-identity-dataset-v2-guard.json", "w"), indent=1)

    # --- proof prima/dopo SENZA testo: riga sopra prima, sotto dopo ---
    tie_chevron = Image.open(f"{YF}/aion-fighter-pose-espressioni-mani.webp").convert("RGB").crop((0, 1180, 150, 1640))
    cells_before = [front_before.crop((120, 40, 340, 300)), tie_chevron]
    cells_after = [front.crop((120, 40, 340, 300)), CROPS[0][3], CROPS[1][3], CROPS[2][3]]
    CW, CH = 330, 390
    sheet = Image.new("RGB", (CW * 4 + 50, CH * 2 + 30), (12, 12, 22))
    dr = ImageDraw.Draw(sheet)
    for i, im in enumerate(cells_before):
        t = im.copy(); t.thumbnail((CW, CH))
        x, y = 10 + i * (CW + 10), 10
        sheet.paste(t, (x + (CW - t.width) // 2, y + (CH - t.height) // 2))
        dr.rectangle([x, y, x + CW, y + CH], outline=(220, 60, 50), width=4)
    for i, im in enumerate(cells_after):
        t = im.copy(); t.thumbnail((CW, CH))
        x, y = 10 + i * (CW + 10), 20 + CH
        sheet.paste(t, (x + (CW - t.width) // 2, y + (CH - t.height) // 2))
        dr.rectangle([x, y, x + CW, y + CH], outline=(60, 220, 120), width=4)
    sheet.save(f"{YF}/aion-identity-ecu-prima-dopo.png")
    print(json.dumps(guard, indent=1))

if __name__ == "__main__":
    main()
