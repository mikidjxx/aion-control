#!/usr/bin/env python3
"""Pipeline AION Batch1: descrivi -> keyframe -> grade programmi -> QA loop
(Gemini pool / gate interno) -> metadati pubblicazione EN pronti.

Uso:
  python3 studio/pipeline_qa_25d.py --brief "gara nel vulcano, il criceto vince" --out /tmp/job
  ... --gemini   (usa il pool Gemini vero; default: gate interno, zero quota)
Il keyframe qui e un provino layout dal piano (pattern/layout), il render
completo resta del motore; QA e metadati sono gli stessi per entrambi.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path
import describe_25d, free_programs_25d as programs, gemini_qa_25d as qa

PALETTES = {"vulcano": ((45, 18, 30), (255, 110, 40)), "arena": ((30, 25, 60), (255, 190, 60)),
            "caramelle": ((255, 170, 210), (120, 220, 255)), "neve": ((170, 210, 240), (255, 255, 255)),
            "neon": ((12, 10, 40), (0, 255, 220)), "fantasy": ((60, 90, 160), (255, 220, 120))}
HASHTAGS = ["#AION", "#cartoon", "#animation", "#shorts", "#funny", "#3danimation",
            "#hamster", "#viral", "#fyp", "#aionstudio"]

def draw_keyframe(plan, path, round_no=1, fix_hint="", width=720, height=1280):
    """Provino layout: cielo, suolo, sole, personaggi come sagome con occhi.
    Round>1 applica il fix: piu contrasto/saturazione/elementi (rigenerazione)."""
    from PIL import Image, ImageDraw
    setting = (plan.get("setting") or {}).get("id", "fantasy")
    sky, accent = PALETTES.get(setting, PALETTES["fantasy"])
    boost = 1.0 + 0.18 * (round_no - 1)
    img = Image.new("RGB", (width, height), sky); d = ImageDraw.Draw(img)
    for y in range(height):  # gradiente cielo
        t = y / height
        d.line([(0, y), (width, y)], fill=tuple(int(sky[i] + (accent[i] - sky[i]) * t * 0.55) for i in range(3)))
    d.ellipse([width - 220, 90, width - 60, 250], fill=(255, 230, 120), outline=(255, 180, 40), width=8)
    for i in range(5 + round_no * 2):  # montagne/pattern paesaggio
        x = i * 150 - 60; h = 260 + (i * 67) % 180
        d.polygon([(x, 900), (x + 110, 900 - h), (x + 220, 900)],
                  fill=tuple(min(255, int(c * 0.55 * boost)) for c in accent))
    if setting == "vulcano":  # cono vulcano + lava
        d.polygon([(60, 900), (360, 300), (660, 900)], fill=(90, 55, 70), outline=(40, 25, 40))
        d.polygon([(300, 400), (360, 300), (425, 400), (385, 430), (340, 415)], fill=(255, 90, 30))
        for lx in (330, 365, 400):
            d.line([(lx, 420), (lx - 60, 900)], fill=(255, 120, 35), width=16)
    d.rectangle([0, 900, width, height], fill=tuple(min(255, int(c * 0.75 * boost)) for c in accent))
    for i in range(8):  # strisce suolo = profondita
        y = 930 + i * 44
        d.line([(0, y), (width, y - 30)], fill=(40, 30, 50), width=5)
    chars = (plan.get("characters") or plan.get("racers") or [{}])[:3] or [{}]
    names = [c.get("name", "AION") if isinstance(c, dict) else str(c) for c in chars]
    for i, name in enumerate(names):
        cx, cy, r = 180 + i * 190, 1010 - (i % 2) * 60, 95
        body = [(255, 170, 60), (120, 220, 255), (255, 120, 170)][i % 3]
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=body, outline=(30, 20, 40), width=9)
        for ex in (-34, 34):  # occhi grandi leggibili (acting)
            d.ellipse([cx + ex - 22, cy - 42, cx + ex + 22, cy + 2], fill=(255, 255, 255), outline=(30, 20, 40), width=5)
            d.ellipse([cx + ex - 9, cy - 30, cx + ex + 9, cy - 12], fill=(20, 15, 30))
        d.arc([cx - 40, cy + 8, cx + 40, cy + 62], 10, 170, fill=(30, 20, 40), width=8)
        if "criceto" in name.lower():  # orecchie + denti criceto
            for ex in (-62, 62):
                d.ellipse([cx + ex - 30, cy - r - 34, cx + ex + 30, cy - r + 26], fill=body, outline=(30, 20, 40), width=7)
                d.ellipse([cx + ex - 14, cy - r - 18, cx + ex + 14, cy - r + 10], fill=(255, 170, 190))
            d.rectangle([cx - 16, cy + 34, cx + 16, cy + 62], fill=(255, 255, 255), outline=(30, 20, 40), width=4)
        if "papera" in name.lower():  # becco papera
            d.ellipse([cx - 52, cy + 18, cx + 52, cy + 66], fill=(255, 150, 30), outline=(30, 20, 40), width=6)
    img.save(path)
    return str(path)

def publish_metadata(plan, brief):
    chars = plan.get("characters") or plan.get("racers") or []
    names = [c.get("name", "") if isinstance(c, dict) else str(c) for c in chars if c]
    title = "AION: " + (" vs ".join(names[:2]) if len(names) > 1 else (names[0] if names else "New Adventure")) + "!"
    return dict(title_en=title,
                caption_en=f"{title} Watch till the end for the twist. New AION cartoon every day!",
                hashtags=HASHTAGS, brief_it=brief, format="9:16",
                duration_s=plan.get("duration_s") or plan.get("duration") or 30,
                status="pronto per import/pubblicazione (nessuna pubblicazione automatica qui)")

def run_pipeline(brief, outdir, use_gemini=False, max_rounds=3, runner=None):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    plan = describe_25d.parse_description(brief)
    def generate(rnd, hint):
        raw = out / f"keyframe_r{rnd}.png"
        draw_keyframe(plan, raw, rnd, hint)
        graded = out / f"keyframe_r{rnd}_grade.png"
        res = programs.darktable_grade(raw, graded, width=720, height=1280)
        return graded if res.get("ok") else raw  # fallback dichiarato nel report
    loop = qa.qa_loop(generate, brief, max_rounds=max_rounds,
                      runner=runner, use_gemini=use_gemini)
    meta = publish_metadata(plan, brief)
    report = dict(brief=brief, plan={k: plan.get(k) for k in
                    ("mode", "template", "setting", "characters", "racers", "winner") if k in plan},
                  programs={n: programs.adapter_for(n)["installed"]
                            for n in ("darktable", "tiled", "krita", "inkscape", "ldtk")},
                  qa=loop, publish=meta)
    (out / "pipeline_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str))
    (out / "publish_metadata.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--brief", required=True)
    p.add_argument("--out", required=True); p.add_argument("--gemini", action="store_true")
    a = p.parse_args()
    r = run_pipeline(a.brief, a.out, use_gemini=a.gemini)
    print(json.dumps(dict(accepted=r["qa"]["accepted"], rounds=r["qa"]["rounds"],
                          source=r["qa"]["history"][-1]["source"],
                          score=r["qa"]["history"][-1]["score"],
                          title=r["publish"]["title_en"]), indent=1, ensure_ascii=False))
