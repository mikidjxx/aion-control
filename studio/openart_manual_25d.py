"""OpenArt: percorso secondario MANUALE per il Director System AION.

OpenArt e' uno studio AI a pagamento (piano Starter circa 14 $/mese secondo
la ricerca consegnata; nuovi account possono ricevere crediti gratuiti di
prova). Offre Characters coerenti, Director multi-shot/storyboard e modelli
video come Veo/Kling/Sora/Wan secondo il piano. NON ha una API REST pubblica
usabile da qui; un server MCP risulta riservato ai piani a pagamento.

Regola AION, senza eccezioni: questo modulo NON crea account, NON si abbona,
NON spende, NON usa chiavi e NON chiama OpenArt. I token Muse non possono
pagare OpenArt. Esporta solo un pacchetto locale (schede/plate/keyframe/
prompt secondo le 7 regole di regia) che Mirko usa a mano in OpenArt, e poi
ricompone localmente le clip restituite ``shot-XX.mp4`` con titoli, audio,
didascalie e QA. Clip mancante o difettosa: fallback procedurale del motore
e segnalazione del singolo segmento da rigenerare in OpenArt.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import director_system_25d as director
import film_25d as film

OPENART_INFO = {
    "id": "openart",
    "name": "OpenArt",
    "manual_only": True,
    "automatic": False,
    "public_rest_api": False,
    "mcp": "server MCP solo per piani a pagamento (non usato da AION)",
    "cost_note": ("Servizio a pagamento: piano Starter circa 14 $/mese; "
                  "nuovi account possono avere crediti gratuiti di prova. "
                  "Verifica sempre prezzo e crediti sul sito prima di "
                  "generare. I token Muse NON possono pagare OpenArt."),
    "features": ["Characters coerenti", "Director multi-shot / storyboard",
                 "modelli video Veo/Kling/Sora/Wan secondo il piano"],
    "spend_by_engine": 0,
}

DIRS = {
    "characters": "01-personaggi",
    "environment": "02-ambiente",
    "keyframes": "03-keyframe",
    "prompts": "04-prompt",
    "returned": "05-clip-restituite",
    "qa": "06-qa",
}


def _fmt_s(value):
    return f"{float(value):.1f}".rstrip("0").rstrip(".")


def aspect_label(plan):
    w, h = int(plan["width"]), int(plan["height"])
    from math import gcd
    g = gcd(w, h) or 1
    return f"{w // g}:{h // g}"


def shot_filename(index):
    return f"shot-{int(index):02d}.mp4"


def openart_prompt(plan, clip):
    """Prompt per UNA clip OpenArt: le 7 regole, fisica, niente aggettivi vuoti."""
    names = ", ".join(film.CAST[c]["name"] for c in clip["protagonists"])
    beats = "\n".join(
        f"  - {_fmt_s(b['from_s'])}-{_fmt_s(b['to_s'])}s "
        f"({b['role']}): {b['cause']} -> {b['effect']}"
        for b in clip["beats"])
    ph = clip["physics"]
    constraints = "\n".join(f"  - {v}" for v in clip["constraints"].values())
    sheets = ", ".join(f"scheda-{c}.png" for c in clip["protagonists"])
    text = (
        f"Cartone animato 2.5D, formato {aspect_label(plan)} "
        f"({plan['width']}x{plan['height']}), clip da "
        f"{_fmt_s(clip['duration'])} secondi, arena AION identica alla "
        f"plate vuota allegata (plate-arena-{clip['light']}.png).\n"
        f"Protagonisti (massimo due attivi): {names}. Usa i Characters "
        f"creati dalle schede {sheets}: stessa palette, proporzioni ed "
        f"emblema in ogni frame. Sfondo: {', '.join(clip['background'])} "
        f"solo come folla/sfondo, senza azioni proprie.\n"
        f"UNA SOLA AZIONE leggibile in tutta la clip: {clip['action']}.\n"
        f"Beat a tempo (schema 0-3s / 3-6s / 6-10s su una clip da 10s, "
        f"qui scalati su {_fmt_s(clip['duration'])}s):\n{beats}\n"
        f"Camera: UN SOLO movimento, {clip['camera_label']}. "
        f"Niente rotazione+zoom insieme, niente tagli dentro la clip.\n"
        f"Fisica concreta, non aggettivi: superficie {ph['surface']}; "
        f"{ph['friction']}; {ph['balance']}; particelle: {ph['particles']}.\n"
        f"Keyframe: parti da clip-{clip['index']:02d}-inizio.png e arriva "
        f"a clip-{clip['index']:02d}-fine.png con continuita' di posa, "
        f"luce ({clip['light']}) e posizione.\n"
        f"Vincoli espliciti obbligatori:\n{constraints}\n"
        f"NO TEXT: nessun testo, nessuna lettera, nessun cartello, "
        f"nessuna scritta o logo dentro la scena.\n"
        f"Negative prompt: {clip['negative_prompt']}, watermark, logo, "
        f"lettere, sottotitoli bruciati nella scena."
    )
    banned = director.find_banned(text)
    if banned:  # mai esportare un prompt che viola la regola 5
        text = director.rewrite_physics(text)
    return text


def _character_card(cid, plan):
    fp = plan["cast_fingerprints"][cid]
    palette = ", ".join(
        f"{k} #{v[0]:02x}{v[1]:02x}{v[2]:02x}"
        for k, v in fp["palette"].items())
    return (
        f"# Character OpenArt: {fp['name']}\n\n"
        f"- Scheda da caricare: `scheda-{cid}.png` "
        f"(fronte / lato / retro nella stessa immagine)\n"
        f"- Tipo: {fp['kind']} · Emblema: {fp['emblem']} · "
        f"Oggetto firma: {fp['prop']}\n"
        f"- Palette (fingerprint `{fp['hash']}`): {palette}\n"
        f"- In OpenArt: crea un Character da questa scheda, chiamalo "
        f"\"{fp['name']}\" e riusalo in ogni shot in cui compare. "
        f"Non ridisegnarlo a parole: identita' dalla scheda, sempre.\n"
        f"- Vincoli: anatomia stabile, stesse proporzioni ed emblema, "
        f"NO TEXT / nessuna lettera o cartello sul personaggio.\n")


def _readme(plan, manifest):
    shots = "\n".join(
        f"| {s['file']} | {_fmt_s(s['duration_s'])}s | {s['action']} | "
        f"{s['camera_label']} | `04-prompt/{s['prompt_file']}` |"
        for s in manifest["shots"])
    return f"""# Pacchetto OpenArt — {plan['title']} (MANUALE, mai automatico)

> **Percorso secondario MANUALE.** AION non chiama OpenArt, non crea account,
> non si abbona e non spende nulla. Fai tu ogni passaggio sul sito OpenArt.
> {OPENART_INFO['cost_note']}
> OpenArt non ha una API REST pubblica usabile da AION; il server MCP risulta
> riservato ai piani a pagamento e qui non viene usato.

## Contenuto del pacchetto

- `01-personaggi/` — schede personaggio (fronte/lato/retro) + scheda `.md`
  per creare i **Characters** coerenti in OpenArt.
- `02-ambiente/` — plate dell'arena vuota (stessa arena in ogni clip).
- `03-keyframe/` — keyframe inizio/fine di ogni clip.
- `04-prompt/` — un prompt `.txt` per clip (7 regole di regia) + spec `.json`
  (durata, formato {aspect_label(plan)}, {plan['width']}x{plan['height']},
  {plan['fps']} fps, camera, beat, vincoli).
- `05-clip-restituite/` — qui metti le clip scaricate da OpenArt.
- `06-qa/` — contact sheet e rapporto QA dopo il composite.
- `piano-regia.json` — piano completo del Director System.
- `openart-package.json` — manifest del pacchetto.

## Passo passo in OpenArt

1. **Characters prima di tutto**: per ogni file in `01-personaggi/` crea un
   Character caricando la scheda `.png` e usando il nome indicato nel `.md`.
2. **Director / storyboard**: crea un progetto multi-shot con
   {len(manifest['shots'])} shot, uno per riga della tabella sotto, in ordine.
3. Per ogni shot: imposta formato **{aspect_label(plan)}** e durata indicata;
   scegli un modello video disponibile nel tuo piano (per esempio
   Veo/Kling/Sora/Wan, se inclusi); allega la plate di `02-ambiente/`, i
   keyframe inizio/fine di `03-keyframe/` e i Characters dei protagonisti.
4. Incolla il prompt da `04-prompt/shot-XX.txt` **senza aggiungere aggettivi
   vuoti**: una sola azione, beat a tempo, un solo movimento camera, fisica
   concreta, vincoli espliciti e NO TEXT sono gia' scritti.
5. Genera **una clip alla volta** e controllala: anatomia stabile, nessun
   personaggio extra, nessuna apparizione improvvisa, nessun testo in scena.
   Se una clip e' difettosa rigenera **solo quella**, non tutto l'episodio.
6. Scarica ogni clip approvata e rinominala esattamente come in tabella
   (`shot-00.mp4`, `shot-01.mp4`, ...) dentro `05-clip-restituite/`.

| File da restituire | Durata | Una sola azione | Camera (un movimento) | Prompt |
|---|---|---|---|---|
{shots}

## Re-import e composite (locale, zero spesa)

```bash
python3 studio/openart_manual_25d.py --composite-openart <cartella-pacchetto> --out episodio-openart.mp4
```

Il motore ricompone le clip `shot-XX.mp4` con titolo, didascalie e audio del
Director System, crea la contact sheet QA ogni 2 secondi in `06-qa/` e scrive
`06-qa/qa-openart.json`. Clip mancante o illeggibile: viene sostituita dal
fallback procedurale del motore (l'episodio esce comunque completo) e il
segmento viene segnalato in `defective_segments`: rigenera solo quello shot
in OpenArt, sostituisci il file e rilancia il composite.

## Limiti onesti

- Costo e crediti sono tuoi e del tuo piano OpenArt; AION spende 0 e i token
  Muse non possono pagare OpenArt.
- La qualita' dipende dal modello e dal piano che scegli in OpenArt: il
  pacchetto impone regia e coerenza, non garantisce il risultato.
- Nessuna automazione: niente API, niente chiavi, niente invii da AION.
"""


def _copy_assets(plan, package, production_dir):
    """Schede/plate/keyframe: riusa una produzione o li costruisce (regola 1)."""
    staging = None
    needed = ([Path("schede") / f"scheda-{c}.png" for clip in plan["clips"]
               for c in clip["protagonists"]] +
              [Path("plate") / f"plate-arena-{c['light']}.png"
               for c in plan["clips"]] +
              [Path("keyframe") / f"clip-{c['index']:02d}-{w}.png"
               for c in plan["clips"] for w in ("inizio", "fine")])
    if production_dir and all((Path(production_dir) / n).exists()
                              for n in needed):
        src = Path(production_dir)
    else:
        staging = Path(tempfile.mkdtemp(prefix="aion-openart-assets-"))
        director.build_assets(plan, staging)
        src = staging
    try:
        copied = {"characters": [], "environment": [], "keyframes": []}
        used = sorted({c for clip in plan["clips"]
                       for c in clip["protagonists"]})
        for cid in used:
            name = f"scheda-{cid}.png"
            shutil.copy2(src / "schede" / name,
                         package / DIRS["characters"] / name)
            copied["characters"].append(name)
        for light in sorted({c["light"] for c in plan["clips"]}):
            name = f"plate-arena-{light}.png"
            shutil.copy2(src / "plate" / name,
                         package / DIRS["environment"] / name)
            copied["environment"].append(name)
        for clip in plan["clips"]:
            for which in ("inizio", "fine"):
                name = f"clip-{clip['index']:02d}-{which}.png"
                shutil.copy2(src / "keyframe" / name,
                             package / DIRS["keyframes"] / name)
                copied["keyframes"].append(name)
        return copied
    finally:
        if staging:
            shutil.rmtree(staging, ignore_errors=True)


def export_openart_package(plan, package_dir, production_dir=None,
                           make_zip=False):
    """Piano Director -> pacchetto OpenArt pronto da usare a mano (o zippare)."""
    director.validate_plan(plan)
    package = Path(package_dir)
    for sub in DIRS.values():
        (package / sub).mkdir(parents=True, exist_ok=True)
    assets = _copy_assets(plan, package, production_dir)
    for cid in sorted({c for clip in plan["clips"]
                       for c in clip["protagonists"]}):
        (package / DIRS["characters"] / f"personaggio-{cid}.md").write_text(
            _character_card(cid, plan), encoding="utf-8")
    shots = []
    for clip in plan["clips"]:
        prompt = openart_prompt(plan, clip)
        prompt_name = f"shot-{clip['index']:02d}.txt"
        (package / DIRS["prompts"] / prompt_name).write_text(
            prompt + "\n", encoding="utf-8")
        spec = {
            "index": clip["index"], "file": shot_filename(clip["index"]),
            "duration_s": clip["duration"], "aspect": aspect_label(plan),
            "width": plan["width"], "height": plan["height"],
            "fps": plan["fps"], "action": clip["action"],
            "protagonists": clip["protagonists"],
            "background": clip["background"],
            "camera": clip["camera"], "camera_label": clip["camera_label"],
            "camera_moves": clip["camera_moves"], "beats": clip["beats"],
            "physics": clip["physics"], "constraints": clip["constraints"],
            "negative_prompt": clip["negative_prompt"],
            "character_sheets": [f"scheda-{c}.png"
                                 for c in clip["protagonists"]],
            "environment_plate": f"plate-arena-{clip['light']}.png",
            "keyframe_start": f"clip-{clip['index']:02d}-inizio.png",
            "keyframe_end": f"clip-{clip['index']:02d}-fine.png",
            "prompt_file": prompt_name, "prompt": prompt,
            "manual_only": True, "automatic": False,
        }
        (package / DIRS["prompts"] /
         f"shot-{clip['index']:02d}.json").write_text(
            json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        shots.append(spec)
    (package / DIRS["returned"] / "LEGGIMI.txt").write_text(
        "Metti qui le clip scaricate da OpenArt, rinominate shot-00.mp4, "
        "shot-01.mp4, ... (un file per shot, in ordine).\n", encoding="utf-8")
    (package / DIRS["qa"] / "LEGGIMI.txt").write_text(
        "Qui finiscono contact-sheet-2s.png e qa-openart.json dopo il "
        "composite locale.\n", encoding="utf-8")
    (package / "piano-regia.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "engine": director.ENGINE, "provider": OPENART_INFO,
        "manual_only": True, "automatic": False, "title": plan["title"],
        "duration_s": plan["duration"], "aspect": aspect_label(plan),
        "width": plan["width"], "height": plan["height"], "fps": plan["fps"],
        "dirs": DIRS, "assets": assets, "shots": shots,
        "returned_clips_dir": DIRS["returned"],
        "composite_command": ("python3 studio/openart_manual_25d.py "
                              "--composite-openart <cartella-pacchetto> "
                              "--out episodio-openart.mp4"),
    }
    (package / "openart-package.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (package / "README-OPENART.md").write_text(
        _readme(plan, manifest), encoding="utf-8")
    result = {"package_dir": str(package), "shots": len(shots),
              "assets": assets, "manual_only": True, "automatic": False,
              "zip": None}
    if make_zip:
        zip_path = package.with_suffix(".zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(package.parent))
        result["zip"] = str(zip_path)
    return result


# --- Import / composite delle clip restituite --------------------------------
def _probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,width,height",
         "-of", "json", str(path)], capture_output=True, text=True)
    if out.returncode != 0:
        return {}
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return {}


def returned_clip_path(package_dir, index):
    """shot-XX.mp4 in 05-clip-restituite/, oppure nella root (compat --composite)."""
    package = Path(package_dir)
    for cand in (package / DIRS["returned"] / shot_filename(index),
                 package / shot_filename(index)):
        if cand.exists():
            return cand
    return None


def inspect_returned_clips(plan, package_dir):
    """Stato per segmento: ok / mancante / difettosa (da rigenerare da sola)."""
    segments = []
    for clip in plan["clips"]:
        path = returned_clip_path(package_dir, clip["index"])
        entry = {"index": clip["index"], "file": shot_filename(clip["index"]),
                 "expected_duration_s": clip["duration"], "path": None,
                 "status": "missing", "detail": "clip non restituita"}
        if path is not None:
            probe = _probe(path)
            dur = float(probe.get("format", {}).get("duration", 0) or 0)
            has_video = any(s.get("codec_type") == "video"
                            for s in probe.get("streams", []))
            entry.update(path=str(path), duration_s=round(dur, 3))
            if has_video and dur >= max(1.0, clip["duration"] * 0.5):
                entry.update(status="ok", detail="clip utilizzabile")
            else:
                entry.update(status="defective",
                             detail=(f"durata {dur:.2f}s o video illeggibile: "
                                     "rigenera solo questo shot in OpenArt"))
        segments.append(entry)
    return segments


def _captioned_segment(plan, clip, src, seg, work, fallback=False):
    cap = work / f"cap-{clip['index']:02d}.txt"
    cap.write_text(clip["action"], encoding="utf-8")
    font = Path(__file__).parent / "fonts" / "Baloo2.ttf"
    size = max(18, int(plan["width"] * 0.045))
    vf = (f"scale={plan['width']}:{plan['height']}:"
          f"force_original_aspect_ratio=increase,"
          f"crop={plan['width']}:{plan['height']},fps={plan['fps']},"
          f"drawtext=fontfile='{font}':textfile='{cap}':fontsize={size}:"
          f"fontcolor=white:borderw=3:bordercolor=black:"
          f"x=(w-text_w)/2:y=h-{int(plan['height'] * 0.09)}")
    if clip["index"] == 0:  # titolo solo sul primo segmento
        title = work / "titolo.txt"
        title.write_text(plan["title"].upper(), encoding="utf-8")
        vf += (f",drawtext=fontfile='{font}':textfile='{title}':"
               f"fontsize={int(size * 1.5)}:fontcolor=yellow:borderw=4:"
               f"bordercolor=black:x=(w-text_w)/2:y={int(plan['height'] * 0.05)}")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src),
         "-t", str(clip["duration"]), "-vf", vf, "-an", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "veryfast",
         str(seg)], check=True, capture_output=True, text=True)
    return seg


def composite_openart_package(plan, package_dir, out_path):
    """Clip OpenArt restituite + titolo/didascalie/audio/QA; fallback se manca.

    Riusa gli hook esistenti del Director (segmenti procedurali, audio a beat,
    contact sheet ogni 2s) come fa --composite per le shotlist film.
    """
    director.validate_plan(plan)
    package, out_path = Path(package_dir), Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = package / ".composite-work"
    work.mkdir(parents=True, exist_ok=True)
    status = inspect_returned_clips(plan, package)
    segments, used, fallback = [], [], []
    for clip, entry in zip(plan["clips"], status):
        seg = work / f"seg-{clip['index']:02d}.mp4"
        if entry["status"] == "ok":
            _captioned_segment(plan, clip, entry["path"], seg, work)
            used.append(clip["index"])
        else:  # fallback procedurale: l'episodio esce completo comunque
            raw = work / f"fallback-{clip['index']:02d}.mp4"
            director._render_segment_job((plan, clip, str(raw)))
            _captioned_segment(plan, clip, raw, seg, work, fallback=True)
            fallback.append(clip["index"])
        segments.append(seg)
    wav = work / "audio-regia.wav"
    loud = director.director_audio_wav(wav, plan)
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{s.resolve()}'\n" for s in segments))
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(concat), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
         "-b:a", "160k", "-shortest", "-movflags", "+faststart",
         str(out_path)],
        check=True, capture_output=True, text=True)
    qa_dir = package / DIRS["qa"]
    qa_dir.mkdir(parents=True, exist_ok=True)
    sheet = director.contact_sheet(
        out_path, qa_dir / "contact-sheet-2s.png", plan["duration"], every=2.0)
    defective = [e["index"] for e in status if e["status"] != "ok"]
    probe = _probe(out_path)
    report = {
        "ok": not defective, "manual_only": True, "automatic": False,
        "file": str(out_path), "bytes": out_path.stat().st_size,
        "duration_s": float(probe.get("format", {}).get("duration", 0) or 0),
        "openart_shots": used, "fallback_shots": fallback,
        "defective_segments": defective, "segments": status,
        "contact_sheet": sheet, "loudness": loud,
        "regen_hint": (
            "Rigenera in OpenArt SOLO gli shot " +
            ", ".join(shot_filename(i) for i in defective) +
            " (prompt in 04-prompt/), sostituisci i file in " +
            DIRS["returned"] + "/ e rilancia --composite-openart."
            if defective else
            "Nessun segmento difettoso: controlla la contact sheet ogni 2s "
            "per anatomia, personaggi extra e testo inventato."),
    }
    (qa_dir / "qa-openart.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def _load_plan(args):
    if args.plan:
        return json.loads(Path(args.plan).read_text(encoding="utf-8"))
    if args.composite_openart:
        cand = Path(args.composite_openart) / "piano-regia.json"
        if cand.exists():
            return json.loads(cand.read_text(encoding="utf-8"))
    return director.plan_episode(args.brief, duration=args.duration,
                                 seed=args.seed, width=args.width,
                                 height=args.height, fps=args.fps)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="OpenArt MANUALE: esporta pacchetto shot / ricomponi clip "
                    "restituite. Nessuna chiamata a OpenArt, zero spesa.")
    ap.add_argument("--brief", default="La Sfida delle Tre Stelle")
    ap.add_argument("--duration", type=float, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--plan", help="piano-regia.json esistente")
    ap.add_argument("--production-dir",
                    help="produzione Director con schede/plate/keyframe da riusare")
    ap.add_argument("--export-openart", metavar="DIR",
                    help="esporta il pacchetto OpenArt manuale in DIR")
    ap.add_argument("--zip", action="store_true",
                    help="crea anche DIR.zip pronto da portare su OpenArt")
    ap.add_argument("--composite-openart", metavar="DIR",
                    help="ricomponi le clip shot-XX.mp4 restituite in DIR")
    ap.add_argument("--composite", metavar="DIR", dest="composite_openart",
                    help="alias compatibile con l'hook --composite esistente")
    ap.add_argument("--out", default="episodio-openart.mp4")
    args = ap.parse_args(argv)
    plan = _load_plan(args)
    if args.export_openart:
        print(json.dumps(export_openart_package(
            plan, args.export_openart, production_dir=args.production_dir,
            make_zip=args.zip), ensure_ascii=False, indent=2))
        return 0
    if args.composite_openart:
        print(json.dumps(composite_openart_package(
            plan, args.composite_openart, args.out),
            ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
