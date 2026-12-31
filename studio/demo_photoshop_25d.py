"""Demo leggere della suite Photoshop-equivalente: PNG in your_files/.

Uso: python3 studio/demo_photoshop_25d.py [cartella_output]
Personaggio e plate sono disegnati proceduralmente (nessun asset esterno):
servono a mostrare pulizia scheda, compositing con ombra/riflesso,
thumbnail con titolo e varianti di grading del plate.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw

import photoshop_25d as ps
import studio_rack_25d as rack_mod


def hero_sheet_dirty():
    """Scheda su green screen con polvere/graffi da pulire."""
    img = Image.new("RGBA", (360, 480), (0, 200, 0, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([110, 30, 250, 170], fill=(245, 190, 130, 255))       # testa
    d.ellipse([140, 85, 165, 110], fill=(30, 30, 40, 255))          # occhi
    d.ellipse([195, 85, 220, 110], fill=(30, 30, 40, 255))
    d.arc([150, 105, 210, 150], 15, 165, fill=(120, 50, 40, 255), width=6)
    d.rounded_rectangle([115, 175, 245, 340], 40, fill=(205, 45, 45, 255))
    d.ellipse([160, 215, 200, 255], fill=(255, 210, 60, 255))       # emblema
    d.rectangle([75, 190, 115, 300], fill=(245, 190, 130, 255))     # braccia
    d.rectangle([245, 190, 285, 300], fill=(245, 190, 130, 255))
    d.rectangle([130, 340, 170, 450], fill=(45, 60, 140, 255))      # gambe
    d.rectangle([190, 340, 230, 450], fill=(45, 60, 140, 255))
    rng = random.Random(7)
    for _ in range(260):  # polvere
        x, y = rng.randrange(360), rng.randrange(480)
        d.point((x, y), fill=(10, 10, 10, 255))
    for _ in range(14):   # graffi chiari
        x, y = rng.randrange(300), rng.randrange(420)
        d.line([x, y, x + rng.randrange(40), y + rng.randrange(8)],
               fill=(255, 255, 255, 255), width=1)
    return img


def arena_plate():
    img = Image.new("RGBA", (960, 540), (95, 150, 215, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([790, 40, 890, 140], fill=(255, 222, 90, 255))        # sole
    d.polygon([(0, 360), (240, 200), (480, 360)], fill=(120, 105, 150, 255))
    d.polygon([(420, 360), (700, 170), (960, 360)], fill=(95, 85, 130, 255))
    d.rectangle([0, 360, 960, 540], fill=(222, 182, 105, 255))      # sabbia
    for x in range(0, 960, 80):
        d.line([x, 540, x + 160, 360], fill=(200, 160, 85, 255), width=3)
    return img


def checker(size, cell=24):
    img = Image.new("RGBA", size, (235, 235, 235, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, size[1], cell):
        for x in range(0, size[0], cell):
            if (x // cell + y // cell) % 2:
                d.rectangle([x, y, x + cell, y + cell], fill=(190, 190, 190, 255))
    return img


def main(out_dir=None):
    out = Path(out_dir or Path.home() / "workspace" / "your_files")
    out.mkdir(parents=True, exist_ok=True)
    sheet = hero_sheet_dirty()
    cleaned, info = ps.director_clean_sheet(sheet)
    side = Image.new("RGBA", (720, 480), (255, 255, 255, 255))
    side.paste(sheet, (0, 0))
    side.paste(checker((360, 480)), (360, 0))
    side.paste(cleaned, (360, 0), cleaned)
    paths = {}
    paths["sheet_before_after"] = out / "aion-photoshop-scheda-prima-dopo.png"
    side.save(paths["sheet_before_after"])

    plate = arena_plate()
    keyframe = ps.director_composite_keyframe(
        cleaned, ps.director_grade_plate(plate), pos=(300, 55), scale=0.92,
        reflect=False)
    paths["keyframe"] = out / "aion-photoshop-keyframe-su-plate.png"
    keyframe.save(paths["keyframe"])

    thumb = ps.director_thumbnail(keyframe, "MOSTRO vs UMANO!")
    paths["thumbnail"] = out / "aion-photoshop-thumbnail-cover.png"
    thumb.save(paths["thumbnail"])

    variants = Image.new("RGBA", (960, 540), (255, 255, 255, 255))
    small = plate.resize((480, 270), Image.LANCZOS)
    for i, preset in enumerate(("warm", "cold", "teal_orange", "arena")):
        graded = rack_mod.apply_lighting_rig(
            small, {"warm": "tramonto_volcano", "cold": "notte_luna",
                   "teal_orange": "teal_orange_cinema",
                   "arena": "arena_giorno"}[preset])
        variants.paste(graded, ((i % 2) * 480, (i // 2) * 270))
    paths["graded_variants"] = out / "aion-photoshop-plate-grading-varianti.png"
    variants.save(paths["graded_variants"])

    rack = rack_mod.StudioRack(workers=2)
    bench = rack.benchmark_small()
    status = rack.status()
    rack.shutdown()
    report = {"demo": {k: str(v) for k, v in paths.items()},
              "sheet_cleanup": info, "benchmark_ms": bench,
              "rack_status": status,
              "inventory_gaps": rack_mod.needs_inventory()["gaps"]}
    (out / "aion-photoshop-rack-report.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False, default=str))
    print(json.dumps(report, indent=1, ensure_ascii=False, default=str))
    return report


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
