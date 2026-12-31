"""Series bible, vault di coerenza, libreria di riferimento e QA frame.

- Bible: identita'/voce/guardaroba/frasi tipiche/relazioni di ogni
  personaggio + continuita' dell'AION ARENA (sempre la stessa). La QA
  controlla parametri/spec contro la bible prima del render.
- Libreria di riferimento: pose, espressioni, movimenti camera e gag
  riutilizzabili che alimentano il director (dati, non testo libero).
- QA frame per segmento: punteggio (nitidezza, esposizione, saturazione,
  contrasto, silhouette) + tassonomia dei difetti + decisione di
  rigenerazione automatica del segmento (max tentativi dichiarati).
Zero chiavi, zero servizi esterni.
"""
import math

import numpy as np
from PIL import Image

# --- Bible ----------------------------------------------------------------------

BIBLE = {
    "series": "AION CARTOONS",
    "arena": {"name": "AION ARENA",
              "continuity": ["stessa arena in ogni episodio: arcate, colonne, "
                             "statue AION, stendardi, torce, emblema centrale",
                             "sabbia chiara, folla animata sugli spalti",
                             "luce calda da alto-sinistra in ogni scena"]},
    "identity_aion": {
        "regola": "lo stile classico animato (appeal/fluidita'/sfondi dipinti "
                  "da film animato) si fonde con l'identita' AION, non la "
                  "cancella mai; personaggi sempre originali nostri",
        "tratti_obbligatori": ["mascotte squalo-leone: dente d'oro, smoking, "
                               "cravatta gazzella",
                               "criceto e papera protagonisti delle gare",
                               "AION ARENA sempre la stessa",
                               "cavernicoli WHO EATS TONIGHT?",
                               "contorni bold, palette rosa/viola/giallo-sole/azzurro",
                               "comicita' assurda, DNA geometrico-cartoon evoluto"]},
    "characters": {
        "cavernicolo": {"voice": "grave, blip bassi, risata a grugniti",
                        "wardrobe": "pelliccia maculata + collana di denti",
                        "catchphrase": "Unga bunga... si mangia!",
                        "relationships": {"gorilla": "rivale storico, rispetto reciproco",
                                          "bufalo": "preda preferita (mai catturata)"}},
        "guerriero": {"voice": "eroica, frasi corte",
                      "wardrobe": "fascia rossa, mantello, spada",
                      "catchphrase": "Per l'arena!",
                      "relationships": {"cavaliere": "compagno d'armi",
                                        "orco": "nemico giurato"}},
        "cavaliere": {"voice": "nobile, leggero eco metallico",
                      "wardrobe": "elmo con cresta rossa, corazza con stemma",
                      "catchphrase": "Onore e lancia!",
                      "relationships": {"drago": "sfida leggendaria",
                                        "guerriero": "compagno d'armi"}},
        "arciere": {"voice": "rapida, spiritosa",
                    "wardrobe": "cappuccio verde con piuma",
                    "catchphrase": "Centro... quasi!",
                    "relationships": {"tigre": "duello di velocita'"}},
        "mago": {"voice": "profonda, pause teatrali",
                 "wardrobe": "cappello a punta, barba bianca, bastone gemma",
                 "catchphrase": "Abracadabra... arena!",
                 "relationships": {"drago": "vecchi conoscenti di magia"}},
        "gorilla": {"voice": "ruggiti bassi, petto che tamburella",
                    "wardrobe": "cresta rosa, muso chiaro",
                    "catchphrase": "(ruggito) GRRR!",
                    "relationships": {"cavernicolo": "rivale storico"}},
        "tigre": {"voice": "versi brevi e veloci",
                  "wardrobe": "strisce nere, muso crema",
                  "catchphrase": "Miao... ruggito!",
                  "relationships": {"arciere": "duello di velocita'"}},
        "bufalo": {"voice": "muggiti comici, sbuffi",
                   "wardrobe": "corna enormi, anello d'oro",
                   "catchphrase": "Muuu... carica!",
                   "relationships": {"cavernicolo": "preda mai catturata"}},
        "orco": {"voice": "roca, risata cattiva",
                 "wardrobe": "pelle verde, orecchie a punta, zanne",
                 "catchphrase": "Orco spacca!",
                 "relationships": {"guerriero": "nemico giurato"}},
        "drago": {"voice": "ruggito con eco, sbuffi di fuoco",
                  "wardrobe": "ali arancio, corna, scaglie dorate",
                  "catchphrase": "Fuoco e gloria!",
                  "relationships": {"cavaliere": "sfida leggendaria",
                                    "mago": "vecchi conoscenti di magia"}},
    },
    "rules": ["max 2 protagonisti attivi per clip",
              "una azione leggibile per clip, beat 0-3/3-6/6-10s",
              "niente testo dentro la scena (solo title card/thumbnail)",
              "anatomia stabile, niente personaggi extra, niente apparizioni",
              "identita' visiva dalla model sheet in ogni scena"],
}

REFERENCE_LIBRARY = {
    "poses": ["pronto", "attacco", "colpito", "vittoria", "ko"],
    "expressions": ["neutro", "grinta", "colpito", "vittoria", "ko", "sorpresa"],
    "camera_moves": [
        {"name": "push-in lento", "use": "face-off, tensione"},
        {"name": "follow attaccante, cut sull'impatto", "use": "affondi"},
        {"name": "zoom difensore", "use": "impatto/slow-mo"},
        {"name": "basso eroico sul vincitore", "use": "payoff"},
        {"name": "wide establishing", "use": "apertura arena"},
        {"name": "tracking laterale", "use": "inseguimenti/gare"}],
    "gags": [
        {"name": "stelle KO", "beat": "payoff", "desc": "stelle che girano sulla testa"},
        {"name": "sudore a fontana", "beat": "impatto", "desc": "gocce che schizzano"},
        {"name": "smear affondo", "beat": "azione", "desc": "fantasmi di velocita'"},
        {"name": "squash impatto", "beat": "impatto", "desc": "schiacciamento elastico"},
        {"name": "coriandoli folla", "beat": "vittoria", "desc": "festa sugli spalti"},
        {"name": "linguetta KO", "beat": "payoff", "desc": "lingua fuori, occhi a X"}],
}


def check_bible(params):
    """QA di coerenza prima del render: ritorna lista di violazioni."""
    p = params or {}
    problems = []
    chars = BIBLE["characters"]
    for key in ("human", "monster"):
        if p.get(key) and p[key] not in chars:
            problems.append(key + " fuori bible: " + str(p[key]))
    if p.get("human") and p.get("human") == p.get("monster"):
        problems.append("stesso personaggio su entrambi i lati")
    if p.get("title") and len(str(p["title"])) > 60:
        problems.append("titolo troppo lungo per title card leggibile")
    style = p.get("sprite_style", "geometrico")
    if style not in ("geometrico", "dipinto", "dipinto_premium"):
        problems.append("sprite_style fuori bible: " + str(style))
    return problems


def director_reference(beat="azione"):
    """Riferimenti per il director: gag/camera adatti al beat."""
    return {"poses": REFERENCE_LIBRARY["poses"],
            "expressions": REFERENCE_LIBRARY["expressions"],
            "camera_moves": [c for c in REFERENCE_LIBRARY["camera_moves"]],
            "gags": [g for g in REFERENCE_LIBRARY["gags"]
                     if g["beat"] in (beat, "azione", "impatto")]}


# --- QA frame / segmenti ----------------------------------------------------------

DEFECTS = {
    "blur": "frame sfocato (nitidezza bassa)",
    "sottoesposto": "troppo scuro",
    "sovraesposto": "troppo chiaro / bruciato",
    "desaturato": "colori spenti rispetto alla bible",
    "contrasto_basso": "contrasto insufficiente, silhouette debole",
    "vuoto": "frame quasi vuoto / soggetto assente",
    "rumore": "grana/rumore eccessivo",
}


def score_frame(img):
    """Punteggio 0..100 + difetti rilevati (tassonomia DEFECTS)."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    gray = a.sum(axis=2) / 3.0
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    sharpness = float(gx + gy)
    exposure = float(gray.mean())
    contrast = float(gray.std())
    saturation = float((a.max(axis=2) - a.min(axis=2)).mean())
    # Rumore: energia ad alta frequenza in zone piatte (approssimazione).
    lap = np.abs(gray[1:-1, 1:-1] * 4 - gray[:-2, 1:-1] - gray[2:, 1:-1]
                 - gray[1:-1, :-2] - gray[1:-1, 2:]).mean()
    defects = []
    if sharpness < 6:
        defects.append("blur")
    if exposure < 55:
        defects.append("sottoesposto")
    if exposure > 225:
        defects.append("sovraesposto")
    if saturation < 28:
        defects.append("desaturato")
    if contrast < 32:
        defects.append("contrasto_basso")
    if contrast < 14 and sharpness < 4:
        defects.append("vuoto")
    if lap > 42:
        defects.append("rumore")
    score = 100.0
    score -= max(0.0, 14 - sharpness) * 2.6
    score -= max(0.0, abs(exposure - 138) - 62) * 0.32
    score -= max(0.0, 52 - contrast) * 0.55
    score -= max(0.0, 46 - saturation) * 0.5
    score -= max(0.0, lap - 34) * 0.8
    return {"score": round(max(0.0, min(100.0, score)), 1),
            "sharpness": round(sharpness, 2), "exposure": round(exposure, 1),
            "contrast": round(contrast, 1), "saturation": round(saturation, 1),
            "defects": defects,
            "defect_labels": [DEFECTS[d] for d in defects]}


def qa_segments(segments, threshold=62.0):
    """segments: [{name, frames:[img,...]}] -> report per segmento con
    decisione di rigenerazione automatica."""
    report = []
    for seg in segments:
        scores = [score_frame(f) for f in seg["frames"]]
        mean = float(np.mean([s["score"] for s in scores])) if scores else 0.0
        worst = min(scores, key=lambda s: s["score"]) if scores else None
        defects = sorted({d for s in scores for d in s["defects"]})
        report.append({"name": seg["name"], "frames_checked": len(scores),
                       "mean_score": round(mean, 1),
                       "worst_score": worst["score"] if worst else 0.0,
                       "defects": defects,
                       "regenerate": bool(mean < threshold or
                                          (worst and worst["score"] < threshold - 22)),
                       "threshold": threshold})
    return {"segments": report,
            "ok": all(not r["regenerate"] for r in report),
            "mean_score": round(float(np.mean(
                [r["mean_score"] for r in report])) if report else 0.0, 1)}


def regenerate_until_ok(render_segment, name="segmento", threshold=62.0,
                        max_attempts=3):
    """Rigenerazione automatica: render_segment(attempt)->[frame,...];
    si ferma al primo segmento che passa la QA o a max_attempts."""
    history = []
    for attempt in range(1, max_attempts + 1):
        frames = render_segment(attempt)
        qa = qa_segments([{"name": name, "frames": frames}], threshold)
        history.append({"attempt": attempt, **qa["segments"][0]})
        if qa["ok"]:
            return {"ok": True, "attempts": attempt, "history": history,
                    "frames": frames}
    return {"ok": False, "attempts": max_attempts, "history": history,
            "frames": frames}


def capabilities():
    return {"bible_characters": list(BIBLE["characters"]),
            "reference_library": {k: len(v) for k, v in REFERENCE_LIBRARY.items()},
            "defect_taxonomy": list(DEFECTS),
            "external_services": [], "keys_required": False}
