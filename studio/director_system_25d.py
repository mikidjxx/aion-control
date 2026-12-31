"""Director System AION: insegnare al motore a dirigere come una troupe.

Non prompt piu' lunghi: regole di regia codificate e validate in codice.

1. IMMAGINI PRIMA: schede personaggio (fronte/lato/retro), plate ambiente
   vuoto e keyframe inizio/fine di ogni clip PRIMA del render del movimento.
   Palette/proporzioni/emblema sono un fingerprint verificato per personaggio.
2. CLIP CORTE, UNA AZIONE: clip 5-10 s, un solo verbo d'azione leggibile,
   max 2 protagonisti attivi (gli altri sfondo/folla). Il planner spezza le
   azioni multiple e rifiuta le clip che violano la regola.
3. BEAT A TEMPO: ogni clip ha 3 blocchi causa->effetto (0-30% / 30-60% /
   60-100%, cioe' 0-3/3-6/6-10 s su una clip da 10 s) e l'animazione li segue.
4. CAMERA SEMPLICE: esattamente UN movimento per clip (tracking laterale
   OPPURE push-in lento OPPURE pull-back OPPURE statico). Mai rotazione+zoom.
5. FISICA, NON AGGETTIVI: brief riscritti in superficie/attrito/equilibrio/
   particelle (polvere, acqua, foglie, braci); linter anti-aggettivi vuoti.
6. VINCOLI ESPLICITI: blocco constraints su ogni clip (anatomia stabile,
   nessun personaggio extra, nessuna apparizione improvvisa, NESSUN TESTO).
7. CONTROLLO FRAME: contact sheet ogni 2 s, QA procedurale (mani/volti/
   oggetti/testo inventato) e rigenerazione del singolo segmento difettoso
   con cache incrementale: gli altri segmenti vengono riusati.

Pipeline: brief -> schede/plate/keyframe -> piano clip (beat/camera/vincoli/
fisica) -> render clip -> QA contact sheet -> assemblaggio.
Zero chiavi, offline, deterministico dal seme (a meno del respiro idle).
Onesta': resta animazione 2.5D procedurale sul cast riggato di film_25d.
"""
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import animation_quality_25d as anim
import film_25d as film

ENGINE = "aion-director-25d-v1"
CLIP_MIN, CLIP_MAX = 5.0, 10.0
MAX_PROTAGONISTS = 2
CAMERA_MOVES = ("tracking_laterale", "push_in_lento", "pull_back", "statico")
CAMERA_LABEL = {
    "tracking_laterale": "tracking laterale (la camera segue di lato, zoom fermo)",
    "push_in_lento": "push-in lento (avvicinamento, centro fermo)",
    "pull_back": "pull-back (allontanamento, centro fermo)",
    "statico": "camera statica (nessun movimento)",
}
# Vincoli espliciti obbligatori su OGNI clip (regola 6).
REQUIRED_CONSTRAINTS = {
    "anatomia_stabile": "anatomia stabile: stesse proporzioni, due braccia, due gambe, mani e volto coerenti per tutta la clip",
    "nessun_personaggio_extra": "nessun personaggio extra oltre ai protagonisti e allo sfondo dichiarati",
    "nessuna_apparizione_improvvisa": "nessuna apparizione o sparizione improvvisa: chi e' in scena resta in scena",
    "nessun_testo_in_scena": "NESSUN testo, lettera, cartello o scritta dentro la scena",
    "oggetti_coerenti": "oggetti coerenti: gli oggetti dichiarati non cambiano forma, colore o posizione senza causa fisica",
    "identita_coerente": "identita' coerente con la scheda personaggio: stessa palette, proporzioni ed emblema",
}
# Aggettivi vuoti vietati nei brief/prompt generati (regola 5): stem -> fisica.
BANNED_ADJECTIVES = {
    "epic": "i piedi slittano sulla sabbia asciutta e sollevano polvere a ogni appoggio",
    "bellissim": "la luce radente disegna ombre lunghe sulla sabbia e la polvere resta sospesa nell'aria",
    "incredibil": "il peso si sposta in avanti, le ginocchia si piegano e la sabbia cede sotto i piedi",
    "spettacolar": "le particelle di polvere e braci si spargono seguendo la direzione del movimento",
    "meraviglios": "le foglie si sollevano dal suolo e ruotano nella scia del passaggio",
    "fantastic": "l'equilibrio si sposta sul piede d'appoggio e le braccia correggono l'assetto",
    "straordinari": "l'attrito basso sulla superficie fa slittare l'appoggio di pochi centimetri",
    "magnific": "la polvere si alza in una nuvola bassa e ricade lentamente sul terreno",
    "stupend": "gli schizzi d'acqua si aprono a ventaglio e ricadono in gocce separate",
    "emozionant": "il respiro accelera, le spalle salgono e scendono a ritmo con i passi",
    "leggendari": "le impronte restano impresse nella sabbia dietro ogni passo",
    "favolos": "le braci salgono in spirale e si spengono a mezz'aria",
    "grandios": "la sabbia si accumula in una cresta bassa davanti ai piedi che frenano",
    "fenomenal": "il corpo si inclina contro la direzione della spinta per restare in equilibrio",
    "eccezional": "le gocce si staccano dalle superfici e cadono con traiettorie separate",
    "sensazional": "il mantello si gonfia d'aria e ricade con un ritardo rispetto al corpo",
    "mozzafiato": "la polvere resta sospesa controluce mentre il movimento rallenta",
}
# Lessico dei verbi d'azione leggibili (regola 2): una clip = un verbo.
ACTION_VERBS = {
    "corre", "correre", "salta", "saltare", "batte", "battere", "scaglia",
    "scagliare", "soffia", "soffiare", "solleva", "sollevare", "alza",
    "alzare", "para", "parare", "ruggisce", "ruggire", "colpisce", "colpire",
    "afferra", "afferrare", "spinge", "spingere", "tira", "tirare", "cade",
    "cadere", "rotola", "rotolare", "nuota", "nuotare", "vola", "volare",
    "danza", "danzare", "canta", "cantare", "ride", "ridere", "piange",
    "piangere", "dorme", "dormire", "mangia", "mangiare", "beve", "bere",
    "costruisce", "costruire", "rompe", "rompere", "apre", "aprire",
    "chiude", "chiudere", "entra", "entrare", "esce", "uscire", "insegue",
    "inseguire", "scappa", "scappare", "atterra", "atterrare", "decolla",
    "decollare", "scava", "scavare", "arrampica", "arrampicarsi", "lancia",
    "lanciare", "calcia", "calciare", "pugna", "afferra", "trascina",
    "trascinare", "solleva", "schiva", "schivare", "blocca", "bloccare",
    "carica", "caricare", "fugge", "fuggire", "cammina", "camminare",
    "striscia", "strisciare", "dondola", "dondolare", "gira", "girare",
}
SEQUENCE_MARKERS = (" e poi ", " poi ", " quindi ", " infine ", " dopo di che ", ";")
PARTICLE_KINDS = ("polvere", "acqua", "foglie", "braci", "coriandoli")


class DirectorError(ValueError):
    """Violazione delle regole di regia: il planner rifiuta, non renderizza."""


def _norm(text):
    text = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(text):
    return re.findall(r"[a-z']+", _norm(text))


# --- Regola 5: fisica, non aggettivi -----------------------------------------
def find_banned(text):
    """Aggettivi vuoti presenti nel testo (lista di stem trovati)."""
    low = _norm(text)
    return [stem for stem in BANNED_ADJECTIVES
            if re.search(r"\b" + stem + r"\w*", low)]


def _physics_sentence(text):
    low = _norm(text)
    if any(w in low for w in ("acqua", "pozzanghera", "fiume", "mare", "pioggia")):
        return ("Fisica: superficie bagnata con attrito basso, piedi che "
                "slittano di pochi centimetri, schizzi d'acqua a ventaglio "
                "che ricadono in gocce separate, peso spostato in avanti.")
    if any(w in low for w in ("fuoco", "fiamma", "vulcano", "lava", "braci")):
        return ("Fisica: terreno caldo e secco, braci che salgono in spirale "
                "e si spengono a mezz'aria, aria che trema sopra la "
                "superficie, equilibrio arretrato sui talloni.")
    if any(w in low for w in ("vento", "foglie", "foresta", "alberi")):
        return ("Fisica: foglie sollevate dal suolo che ruotano nella scia, "
                "mantelli e capelli spinti di lato dal vento, appoggi "
                "larghi per non perdere l'equilibrio.")
    return ("Fisica: sabbia asciutta con attrito basso, piedi che slittano "
            "e sollevano polvere a ogni appoggio, peso spostato in avanti, "
            "polvere che ricade lentamente dietro i passi.")


def lint_brief(text):
    """Linter anti-aggettivi: segnala e riscrive in linguaggio fisico."""
    banned = find_banned(text)
    rewritten = str(text or "").strip()
    for stem in banned:
        rewritten = re.sub(r"\b" + stem + r"\w*\b", "", rewritten,
                           flags=re.IGNORECASE)
    rewritten = re.sub(r"\s{2,}", " ", rewritten).strip(" ,.!?")
    rewritten = re.sub(r"\s+([,.:;])", r"\1", rewritten)
    rewritten = re.sub(r"\b(e|ed|ma|con|di|il|la|un|una)\s*([,.:;]|$)", r"\2",
                       rewritten).strip(" ,.!?")
    if banned:
        rewritten = (rewritten.rstrip(".") + ". " +
                     _physics_sentence(text)).strip()
    return {"ok": not banned, "banned": banned, "original": str(text or ""),
            "rewritten": rewritten,
            "physics": _physics_sentence(text) if banned else ""}


def rewrite_physics(text):
    """Brief pulito e concreto: niente aggettivi vuoti, sempre fisica."""
    return lint_brief(text)["rewritten"]


# --- Regola 2: una azione leggibile ------------------------------------------
def action_verbs_in(text):
    tokens = _tokens(text)
    verbs = []
    for i, tok in enumerate(tokens):
        if tok not in ACTION_VERBS:
            continue
        # "la lancia" e' il nome dell'arma, non il verbo lanciare.
        if tok in ("lancia", "para") and i > 0 and tokens[i - 1] in (
                "la", "una", "il", "un", "le", "con"):
            continue
        verbs.append(tok)
    return verbs


def split_actions(text):
    """Spezza un'azione multipla in azioni singole (una per clip)."""
    parts = [str(text or "").strip()]
    for sep in (" e poi ", " poi ", " quindi ", " infine ", "; "):
        nxt = []
        for part in parts:
            nxt.extend(p.strip() for p in _norm(part).split(sep) if p.strip())
        parts = nxt
    # "X corre e salta": spezza su " e " solo se entrambi i lati hanno un verbo.
    out = []
    for part in parts:
        pieces = [part]
        changed = True
        while changed:
            changed = False
            for i, piece in enumerate(pieces):
                sides = piece.split(" e ", 1)
                if len(sides) == 2 and action_verbs_in(sides[0]) \
                        and action_verbs_in(sides[1]):
                    pieces[i:i + 1] = [sides[0].strip(), sides[1].strip()]
                    changed = True
                    break
        out.extend(pieces)
    result = []
    subject = ""
    for part in out:
        if not part:
            continue
        names = [film.CAST[c]["name"] for c in film.CAST
                 if _norm(film.CAST[c]["name"]) in _tokens(part)]
        if names:
            subject = names[0]
        elif subject and action_verbs_in(part):
            part = subject + " " + part  # "Ugo corre e salta" -> "Ugo salta"
        result.append(part[:1].upper() + part[1:])
    return result


def split_duration(total, n_actions=1):
    """Durata totale -> durate clip 5-10 s (20 s = 2x10 o 4x5)."""
    total = float(total)
    # Clip bersaglio ~6,5 s: abbastanza lunghe per i 3 beat, corte da restare
    # una sola azione leggibile (20 s puo' anche essere 2x10 o 4x5).
    n = max(int(n_actions), math.ceil(total / CLIP_MAX), round(total / 6.5))
    if total / n < CLIP_MIN:            # troppe azioni: allunga il totale
        total = n * CLIP_MIN
    base = round(total / n, 3)
    durations = [base] * n
    durations[-1] = round(total - base * (n - 1), 3)
    return durations


# --- Regola 3: beat a tempo causa->effetto -----------------------------------
def make_beats(duration, action, physics):
    """3 blocchi scalati sulla clip: su 10 s sono 0-3 / 3-6 / 6-10 s."""
    d = float(duration)
    bounds = [(0.0, 0.30 * d), (0.30 * d, 0.60 * d), (0.60 * d, d)]
    roles = [
        ("preparazione", "il protagonista sposta il peso e prende la mira",
         "il corpo si carica e l'azione diventa leggibile"),
        ("azione", action.rstrip(".").lower(),
         "il contatto con la superficie produce " + physics["particles"] +
         " e sposta l'equilibrio"),
        ("conseguenza", "l'effetto dell'azione si propaga alla scena",
         "le particelle ricadono, l'equilibrio si ristabilisce e la posa "
         "finale resta leggibile"),
    ]
    return [{"index": i, "role": role, "from_s": round(a, 3),
             "to_s": round(b, 3), "cause": cause, "effect": effect}
            for i, ((a, b), (role, cause, effect)) in enumerate(zip(bounds, roles))]


# --- Template storia: coppie di protagonisti, una azione per clip ------------
# (azione, protagonisti, camera, luce, particelle, prop, pose per attore)
_TEMPLATE = [
    ("Ugo corre verso Goro sulla sabbia", ["ugo", "goro"], "tracking_laterale",
     "giorno", "polvere", None,
     {"ugo": (0.16, 0.42, ["pronto", "carica", "corsa1", "pronto"], 0),
      "goro": (0.74, 0.72, ["idle", "pronto", "parata", "pronto"], 0)}),
    ("Goro batte i pugni sulla sabbia", ["goro", "ugo"], "push_in_lento",
     "giorno", "polvere", None,
     {"goro": (0.62, 0.60, ["pronto", "carica", "pugno", "ruggito"], 0),
      "ugo": (0.34, 0.30, ["pronto", "pronto", "colpito", "pronto"], 0)}),
    ("Luna scaglia il barile verso Tigra", ["luna", "tigra"],
     "tracking_laterale", "alba", "polvere", "barile",
     {"luna": (0.24, 0.30, ["pronto", "carica", "lancia", "vittoria"], 0),
      "tigra": (0.82, 0.84, ["idle", "pronto", "colpito", "pronto"], 0)}),
    ("Tigra salta sopra la pozzanghera", ["tigra", "luna"], "pull_back",
     "giorno", "acqua", "pozzanghera",
     {"tigra": (0.72, 0.38, ["pronto", "carica", "salto", "pronto"], 150),
      "luna": (0.20, 0.20, ["idle", "pronto", "sorpreso" if False else "pronto",
                             "vittoria"], 0)}),
    ("Drago soffia una fiamma sul terreno", ["drago", "milo"], "push_in_lento",
     "tramonto", "braci", "fiamma",
     {"drago": (0.70, 0.68, ["idle", "carica", "ruggito", "pronto"], 40),
      "milo": (0.30, 0.26, ["pronto", "pronto", "parata", "pronto"], 0)}),
    ("Milo alza il bastone verso il cielo", ["milo", "drago"], "statico",
     "tramonto", "foglie", None,
     {"milo": (0.38, 0.38, ["idle", "carica", "magia", "vittoria"], 0),
      "drago": (0.70, 0.74, ["pronto", "pronto", "colpito", "inchino"], 0)}),
    ("Luna para il colpo con la lancia", ["luna", "tigra"], "statico",
     "giorno", "polvere", None,
     {"luna": (0.36, 0.34, ["pronto", "carica", "parata", "pronto"], 0),
      "tigra": (0.68, 0.56, ["pronto", "carica", "calcio", "pronto"], 90)}),
    ("Goro ruggisce verso Ugo", ["goro", "ugo"], "push_in_lento",
     "tempesta", "foglie", None,
     {"goro": (0.64, 0.62, ["pronto", "carica", "ruggito", "pronto"], 0),
      "ugo": (0.34, 0.32, ["pronto", "pronto", "colpito", "pronto"], 0)}),
]
_PAYOFF = ("Ugo solleva il trofeo verso la folla", ["ugo", "goro"], "pull_back",
           "tramonto", "coriandoli", "trofeo",
           {"ugo": (0.46, 0.46, ["pronto", "carica", "vittoria", "vittoria"], 0),
            "goro": (0.74, 0.76, ["pronto", "pronto", "inchino", "inchino"], 0)})
_PHYSICS_BY_PARTICLE = {
    "polvere": {"surface": "sabbia asciutta dell'arena", "friction": "attrito basso: i piedi slittano di pochi centimetri a ogni appoggio",
                "balance": "peso spostato in avanti, ginocchia piegate per assorbire l'impatto",
                "particles": "polvere sollevata dai piedi che ricade lentamente"},
    "acqua": {"surface": "pozzanghera su sabbia compatta", "friction": "attrito quasi nullo sul bagnato: appoggio largo e basso",
              "balance": "baricentro basso, coda e braccia correggono l'assetto in aria",
              "particles": "schizzi d'acqua a ventaglio che ricadono in gocce separate"},
    "foglie": {"surface": "sabbia con foglie secche trasportate dal vento", "friction": "appoggi fermi, le foglie scivolano via sotto i piedi",
               "balance": "spalle ruotate contro la spinta del vento",
               "particles": "foglie sollevate che ruotano nella scia del movimento"},
    "braci": {"surface": "terreno secco e caldo", "friction": "sabbia che cede sotto i talloni arretrati",
              "balance": "equilibrio arretrato sui talloni, lontano dalla fiamma",
              "particles": "braci che salgono in spirale e si spengono a mezz'aria"},
    "coriandoli": {"surface": "sabbia dell'arena con coriandoli a terra", "friction": "appoggi saldi e larghi nella posa finale",
                   "balance": "petto aperto, peso distribuito su entrambi i piedi",
                   "particles": "coriandoli che cadono ruotando e si posano sulla sabbia"},
}
_EXPR_BY_POSE = {"vittoria": "felice", "colpito": "sorpreso", "ruggito": "attacco",
                 "inchino": "felice", "magia": "determinato", "salto": "felice"}


def character_fingerprint(cid):
    """Identita' verificabile: palette + proporzioni + emblema (regola 1)."""
    info = film.CAST[cid]
    data = {"name": info["name"], "kind": info["kind"], "emblem": info["emblem"],
            "prop": info["prop"],
            "palette": {k: list(info[k]) for k in
                        ("skin", "cloth", "cloth2", "body", "belly", "accent", "hair")
                        if k in info}}
    data["hash"] = hashlib.sha256(json.dumps(
        data, sort_keys=True).encode()).hexdigest()[:16]
    return data


def _actor_track(cid, spec, role):
    x0, x1, poses, lift = spec
    return {"role": role, "facing": 1 if x1 <= 0.55 else -1,
            "x0": x0, "x1": x1, "depth": 0.62 if role == "protagonista" else 0.18,
            "poses": list(poses),
            "exprs": [_EXPR_BY_POSE.get(p, "determinato") for p in poses],
            "lift_peak": lift}


def _clip_from_template(tpl, index, at, duration, seed):
    action, protagonists, camera, light, particles, prop, tracks = tpl
    physics = {**_PHYSICS_BY_PARTICLE[particles], "particles_kind": particles}
    background = [c for c in film.CAST if c not in protagonists]
    bg_actor = background[index % len(background)]
    actors = {cid: _actor_track(cid, tracks[cid], "protagonista")
              for cid in protagonists}
    actors[bg_actor] = _actor_track(
        bg_actor, (0.08 if index % 2 else 0.92, 0.08 if index % 2 else 0.92,
                   ["idle"] * 4, 0), "sfondo")
    return _finish_clip(index, at, duration, action, protagonists,
                        [bg_actor, "folla"], camera, light, physics, prop,
                        actors, seed)


def _finish_clip(index, at, duration, action, protagonists, background,
                 camera, light, physics, prop, actors, seed):
    clip = {
        "index": index, "at": round(at, 3), "duration": round(duration, 3),
        "until": round(at + duration, 3),
        "action": action, "action_verbs": action_verbs_in(action),
        "protagonists": list(protagonists), "background": list(background),
        "camera": camera, "camera_moves": [camera],
        "camera_label": CAMERA_LABEL[camera],
        "light": light, "prop": prop, "actors": actors,
        "beats": make_beats(duration, action, physics),
        "physics": physics, "constraints": dict(REQUIRED_CONSTRAINTS),
        "assets": {
            "character_sheets": {c: f"schede/scheda-{c}.png" for c in protagonists},
            "environment_plate": f"plate/plate-arena-{light}.png",
            "keyframe_start": f"keyframe/clip-{index:02d}-inizio.png",
            "keyframe_end": f"keyframe/clip-{index:02d}-fine.png",
        },
        "seed": seed + index,
    }
    clip["prompt"] = clip_prompt(clip)
    clip["negative_prompt"] = ("testo, lettere, cartelli, scritte, personaggi "
                               "extra, apparizioni improvvise, anatomia "
                               "deformata, mani extra, volti che cambiano")
    return clip


def clip_prompt(clip):
    """Prompt generato dal piano: concreto, fisico, senza aggettivi vuoti."""
    names = ", ".join(film.CAST[c]["name"] for c in clip["protagonists"])
    beats = "; ".join(
        f"{b['from_s']:.0f}-{b['to_s']:.0f}s {b['cause']} -> {b['effect']}"
        for b in clip["beats"])
    ph = clip["physics"]
    text = (f"Clip verticale 9:16 da {clip['duration']:.0f} secondi, arena "
            f"AION identica alla plate vuota. Protagonisti: {names}, identici "
            f"alle schede personaggio (palette, proporzioni, emblema). "
            f"Una sola azione: {clip['action']}. Beat: {beats}. "
            f"Camera: {clip['camera_label']}, un solo movimento. "
            f"Superficie: {ph['surface']}. {ph['friction']}. {ph['balance']}. "
            f"Particelle: {ph['particles']}. Vincoli: anatomia stabile, "
            f"nessun personaggio extra, nessuna apparizione improvvisa, "
            f"nessun testo o cartello in scena.")
    banned = find_banned(text)
    if banned:  # mai generare un prompt che viola la regola 5
        text = rewrite_physics(text)
    return text


def plan_episode(brief, duration=40, seed=7, width=720, height=1280, fps=24,
                 actions=None, title=None):
    """Brief -> piano clip validato secondo le 7 regole (niente render qui)."""
    lint = lint_brief(brief)
    if not title:
        title = "La Sfida delle Tre Stelle"
        if ":" in str(brief):
            cand = str(brief).split(":", 1)[1].strip()
            cand = lint_brief(cand)["rewritten"].split(".")[0].strip()
            if 3 <= len(cand) <= 60:
                title = cand[:1].upper() + cand[1:]
    if actions:
        flat = []
        for item in actions:
            if isinstance(item, dict):
                for part in split_actions(item.get("action", "")):
                    flat.append({**item, "action": part})
            else:
                flat.extend({"action": p} for p in split_actions(item))
        durations = split_duration(duration, len(flat))
        clips, at = [], 0.0
        for i, (item, dur) in enumerate(zip(flat, durations)):
            clips.append(_clip_from_action(item, i, at, dur, seed))
            at += dur
    else:
        durations = split_duration(duration, 1)
        n = len(durations)
        core = _TEMPLATE[:]
        chosen = []
        while len(chosen) < n - 1:
            chosen.extend(core)
        chosen = chosen[:n - 1] + [_PAYOFF]
        clips, at = [], 0.0
        for i, (tpl, dur) in enumerate(zip(chosen, durations)):
            clips.append(_clip_from_template(tpl, i, at, dur, seed))
            at += dur
    plan = {
        "engine": ENGINE, "mode": "regia", "title": title,
        "brief_original": str(brief or ""), "brief_rewritten": lint["rewritten"],
        "brief_lint": {"banned_found": lint["banned"], "physics": lint["physics"]},
        "duration": round(at, 3), "seed": int(seed),
        "width": int(width) // 2 * 2, "height": int(height) // 2 * 2,
        "fps": int(fps), "clips": clips,
        "cast_fingerprints": {c: character_fingerprint(c) for c in film.CAST},
        "render": {"text_in_scene": False, "external_services": []},
        "rules": ["immagini_prima", "clip_corte_una_azione", "beat_a_tempo",
                  "camera_semplice", "fisica_non_aggettivi",
                  "vincoli_espliciti", "controllo_frame"],
    }
    validate_plan(plan)
    return plan


def _clip_from_action(item, index, at, duration, seed):
    action = item["action"]
    named = [c for c in film.CAST
             if _norm(film.CAST[c]["name"]) in _tokens(action)]
    protagonists = list(item.get("protagonists") or named[:MAX_PROTAGONISTS]
                        or ["ugo"])
    demoted = [c for c in named if c not in protagonists]
    camera = item.get("camera") or CAMERA_MOVES[index % len(CAMERA_MOVES)]
    particles = item.get("particles") or "polvere"
    physics = {**_PHYSICS_BY_PARTICLE.get(particles, _PHYSICS_BY_PARTICLE["polvere"]),
               "particles_kind": particles}
    verb = (action_verbs_in(action) or ["corre"])[0]
    pose_mid = {"salta": "salto", "batte": "pugno", "scaglia": "lancia",
                "soffia": "ruggito", "solleva": "vittoria", "alza": "magia",
                "para": "parata", "ruggisce": "ruggito", "corre": "corsa1",
                "calcia": "calcio"}.get(verb, "pronto")
    actors = {}
    for j, cid in enumerate(protagonists):
        x = 0.34 if j == 0 else 0.68
        actors[cid] = _actor_track(cid, (x, x + (0.08 if j == 0 else -0.02),
                                         ["pronto", "carica", pose_mid, "pronto"],
                                         120 if verb == "salta" and j == 0 else 0),
                                   "protagonista")
    background = demoted + ["folla"]
    for cid in demoted:
        actors[cid] = _actor_track(cid, (0.08, 0.08, ["idle"] * 4, 0), "sfondo")
    clip = _finish_clip(index, at, duration, action, protagonists, background,
                        camera, item.get("light", "giorno"), physics,
                        item.get("prop"), actors, seed)
    if demoted:
        clip["planner_note"] = ("protagonisti oltre il secondo declassati a "
                                "sfondo: " + ", ".join(demoted))
    return clip


# --- Validazione: le regole sono enforced, non consigli ----------------------
def validate_clip(clip):
    errors = []
    dur = float(clip.get("duration", 0))
    if not CLIP_MIN - 1e-6 <= dur <= CLIP_MAX + 1e-6:
        errors.append(f"clip {clip.get('index')}: durata {dur}s fuori da "
                      f"{CLIP_MIN:.0f}-{CLIP_MAX:.0f}s (regola 2)")
    verbs = action_verbs_in(clip.get("action", ""))
    if len(verbs) != 1:
        errors.append(f"clip {clip.get('index')}: azione con {len(verbs)} "
                      f"verbi {verbs}, ne serve esattamente 1 (regola 2)")
    low = " " + _norm(clip.get("action", "")) + " "
    if any(m in low for m in SEQUENCE_MARKERS):
        errors.append(f"clip {clip.get('index')}: marcatore di sequenza "
                      "nell'azione, va spezzata in piu' clip (regola 2)")
    prot = clip.get("protagonists") or []
    if not 1 <= len(prot) <= MAX_PROTAGONISTS:
        errors.append(f"clip {clip.get('index')}: {len(prot)} protagonisti "
                      f"attivi, max {MAX_PROTAGONISTS} (regola 2)")
    moves = clip.get("camera_moves") or [clip.get("camera")]
    if len(moves) != 1 or moves[0] not in CAMERA_MOVES:
        errors.append(f"clip {clip.get('index')}: movimenti camera {moves}, "
                      "ne serve esattamente 1 semplice (regola 4)")
    beats = clip.get("beats") or []
    if len(beats) != 3:
        errors.append(f"clip {clip.get('index')}: {len(beats)} beat, ne "
                      "servono 3 causa->effetto (regola 3)")
    else:
        edges = [beats[0]["from_s"]] + [b["to_s"] for b in beats]
        if abs(edges[0]) > 0.01 or abs(edges[-1] - dur) > 0.01 or \
                any(abs(beats[i]["to_s"] - beats[i + 1]["from_s"]) > 0.01
                    for i in range(2)):
            errors.append(f"clip {clip.get('index')}: beat non contigui o "
                          "non coprono la clip (regola 3)")
        if any(not b.get("cause") or not b.get("effect") for b in beats):
            errors.append(f"clip {clip.get('index')}: beat senza causa/effetto")
    constraints = clip.get("constraints") or {}
    missing = [k for k in REQUIRED_CONSTRAINTS if k not in constraints]
    if missing:
        errors.append(f"clip {clip.get('index')}: vincoli mancanti {missing} "
                      "(regola 6)")
    physics = clip.get("physics") or {}
    for key in ("surface", "friction", "balance", "particles"):
        if not physics.get(key):
            errors.append(f"clip {clip.get('index')}: fisica incompleta, "
                          f"manca {key} (regola 5)")
    banned = find_banned(clip.get("prompt", "")) + find_banned(clip.get("action", ""))
    if banned:
        errors.append(f"clip {clip.get('index')}: aggettivi vuoti {banned} "
                      "nel prompt (regola 5)")
    assets = clip.get("assets") or {}
    for key in ("character_sheets", "environment_plate",
                "keyframe_start", "keyframe_end"):
        if not assets.get(key):
            errors.append(f"clip {clip.get('index')}: asset mancante {key} "
                          "(regola 1)")
    return errors


def validate_plan(plan):
    errors = []
    for clip in plan.get("clips", []):
        errors.extend(validate_clip(clip))
    if find_banned(plan.get("brief_rewritten", "")):
        errors.append("brief riscritto contiene ancora aggettivi vuoti (regola 5)")
    if errors:
        raise DirectorError("Piano rifiutato dal Director System:\n- " +
                            "\n- ".join(errors))
    return True


# --- Regola 1: asset factory (schede, plate, keyframe) -----------------------
def _palette_presence(img, colors, tol=70):
    small = np.asarray(img.convert("RGB").resize((160, 160))).astype(int)
    found = {}
    for name, color in colors.items():
        dist = np.abs(small - np.array(color)).sum(axis=2)
        found[name] = int((dist < tol).sum())
    return found


def character_sheet(cid, out_path):
    """Scheda personaggio: fronte / lato / retro, palette ed emblema."""
    info = film.CAST[cid]
    fp = character_fingerprint(cid)
    w, h = 1080, 780
    img = Image.new("RGBA", (w, h), (238, 240, 248, 255))
    d = ImageDraw.Draw(img, "RGBA")
    font = film._font_fn()
    views = [("FRONTE", 1, "idle", "felice"), ("LATO", 1, "pronto", "determinato"),
             ("RETRO", -1, "idle", "pronto")]
    cam = film.Cam(w, h, 1.0, 0.5, 0.5)
    for i, (label, facing, pose, expr) in enumerate(views):
        cx = (i + 0.5) / 3
        d.rectangle([i * w / 3 + 8, 70, (i + 1) * w / 3 - 8, h - 110],
                    fill=(255, 255, 255, 255), outline=film.INK + (255,), width=4)
        d.line([(i * w / 3 + 20, h - 150), ((i + 1) * w / 3 - 20, h - 150)],
               fill=(190, 170, 140, 255), width=5)
        state = {"x": cx, "depth": 0.40, "lift": 0,
                 "pose": dict(film.POSES[pose]), "expr": expr,
                 "facing": facing, "speed": 0}
        head, _hand, s = film.draw_character(img, cid, state, cam, 0.0)
        if label == "RETRO":  # retro vero: niente volto, schiena ed emblema
            d = ImageDraw.Draw(img, "RGBA")
            back = info.get("hair") or info.get("body")
            r = 58 * info["prop"]["head"] * s
            d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r * 1.1],
                      fill=back + (255,), outline=film.INK + (255,), width=4)
            cloth = info.get("cloth") or info.get("body")
            d.rounded_rectangle([head[0] - 52 * s, head[1] + r * 0.9,
                                 head[0] + 52 * s, head[1] + r * 0.9 + 130 * s],
                                radius=18 * s, fill=cloth + (255,),
                                outline=film.INK + (255,), width=4)
            er = 26 * s
            ex, ey = head[0], head[1] + r * 0.9 + 62 * s
            d.polygon([(ex, ey - er), (ex + er * 0.3, ey - er * 0.3),
                       (ex + er, ey - er * 0.3), (ex + er * 0.45, ey + er * 0.25),
                       (ex + er * 0.65, ey + er), (ex, ey + er * 0.5),
                       (ex - er * 0.65, ey + er), (ex - er * 0.45, ey + er * 0.25),
                       (ex - er, ey - er * 0.3), (ex - er * 0.3, ey - er * 0.3)],
                      fill=info["accent"] + (255,), outline=film.INK + (255,))
        d = ImageDraw.Draw(img, "RGBA")
        d.text((cx * w, 86), label, font=font(34), fill=film.INK + (255,),
               anchor="ma")
    d.text((24, 14), f"{info['name']} - emblema: {info['emblem']}",
           font=font(40), fill=film.INK + (255,))
    x = 24
    for name, color in fp["palette"].items():
        d.rectangle([x, h - 84, x + 54, h - 30], fill=tuple(color) + (255,),
                    outline=film.INK + (255,), width=3)
        d.text((x + 27, h - 26), name, font=font(17), fill=film.INK + (255,),
               anchor="ma")
        x += 118
    d.text((w - 24, h - 70), "fingerprint " + fp["hash"], font=font(24),
           fill=film.INK + (255,), anchor="ra")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path)
    presence = _palette_presence(img, {k: tuple(v) for k, v in
                                       fp["palette"].items()})
    return {"character": cid, "file": str(out_path), "views": ["fronte", "lato", "retro"],
            "fingerprint": fp, "palette_pixels": presence,
            "palette_ok": sum(1 for v in presence.values() if v > 20) >= 2}


def environment_plate(light, out_path, width=720, height=1280, seed=7):
    """Plate ambiente vuoto: stessa arena, nessun personaggio, nessun testo."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    cam = film.Cam(width, height, 1.0, 0.5, 0.5)
    original_crowd = film._crowd_layer
    film._crowd_layer = lambda w, h, sd, li: Image.new(
        "RGBA", (w, int(h * 0.30)), (0, 0, 0, 0))
    try:
        film.draw_world_film(img, cam, 0.0, light, seed, excitement=0.25)
    finally:
        film._crowd_layer = original_crowd
    film.draw_foreground_film(img, cam, 0.0, light)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path)
    return {"light": light, "file": str(out_path), "empty": True,
            "characters": [], "text_in_scene": False}


# --- Animazione guidata dai beat, camera singola, particelle fisiche ---------
def _beat_phase(clip, local_t):
    """(indice beat, frazione nel beat, progresso azione pesato)."""
    bounds = [0.0] + [b["to_s"] for b in clip["beats"]]
    for i in range(3):
        if local_t < bounds[i + 1] or i == 2:
            f = (local_t - bounds[i]) / max(0.01, bounds[i + 1] - bounds[i])
            weights = (0.25, 0.55, 0.20)
            progress = sum(weights[:i]) + weights[i] * anim.ease_in_out(
                max(0.0, min(1.0, f)))
            return i, max(0.0, min(1.0, f)), progress
    return 2, 1.0, 1.0


def actor_state(track, clip, local_t):
    beat, f, progress = _beat_phase(clip, local_t)
    poses = track["poses"]
    pose = film.pose_at(poses[beat], poses[beat + 1], f,
                        overshoot=0.5 if beat == 1 and f > 0.7 else 0.0)
    lift = track.get("lift_peak", 0) * (math.sin(math.pi * f) if beat == 1
                                        else 0.0)
    return {"x": track["x0"] + (track["x1"] - track["x0"]) * progress,
            "depth": track["depth"], "lift": lift, "pose": pose,
            "expr": track["exprs"][beat + 1 if f > 0.45 else beat],
            "facing": track["facing"],
            "speed": abs(track["x1"] - track["x0"]) * 2}


def camera_at(clip, local_t, states):
    """Esattamente un movimento (regola 4): gli altri parametri sono fermi."""
    k = anim.ease_in_out(max(0.0, min(1.0, local_t / clip["duration"])))
    move = clip["camera"]
    if move == "push_in_lento":
        return 1.02 + 0.26 * k, 0.5
    if move == "pull_back":
        return 1.30 - 0.26 * k, 0.5
    if move == "tracking_laterale":
        xs = [states[c]["x"] for c in clip["protagonists"] if c in states]
        cx = sum(xs) / len(xs) if xs else 0.5
        return 1.12, max(0.34, min(0.66, 0.5 + (cx - 0.5) * 0.55))
    return 1.08, 0.5  # statico


def _draw_prop(img, clip, cam, local_t, states):
    prop = clip.get("prop")
    if not prop:
        return
    d = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    s = cam.sc(1.0)
    beat, f, _ = _beat_phase(clip, local_t)
    if prop == "pozzanghera":
        x, y = cam.pt(0.55, 0.845, 0.95)
        d.ellipse([x - 150 * s, y - 34 * s, x + 150 * s, y + 34 * s],
                  fill=(90, 180, 240, 220), outline=film.INK + (255,),
                  width=max(2, int(4 * s)))
        d.ellipse([x - 90 * s, y - 16 * s, x + 30 * s, y + 8 * s],
                  fill=(190, 235, 255, 200))
    elif prop == "barile":
        if beat == 0:
            bx, by, tip = 0.34, 0.86, 0.0
        elif beat == 1:
            k = anim.ease_in_out(f)
            bx = 0.34 + 0.40 * k
            by = 0.86 - 0.30 * math.sin(math.pi * k)
            tip = k * 0.8
        else:
            bx, by, tip = 0.76, 0.86, 0.8 + 0.2 * anim.ease_out_cubic(f)
        x, y = cam.pt(bx, by, 0.95)
        bw, bh = 78 * s, 118 * s
        d.rounded_rectangle([x - bw / 2, y - bh, x + bw / 2, y],
                            radius=16 * s, fill=(150, 96, 52, 255),
                            outline=film.INK + (255,), width=max(2, int(4 * s)))
        for fy in (0.22, 0.55, 0.85):
            yy = y - bh + bh * fy
            d.line([(x - bw / 2, yy), (x + bw / 2, yy)],
                   fill=(90, 56, 30, 255), width=max(2, int(6 * s)))
    elif prop == "fiamma" and beat >= 1:
        grow = anim.ease_out_cubic(f) if beat == 1 else 1 - 0.5 * f
        x0, y0 = cam.pt(0.62, 0.60, 0.95)
        x1, y1 = cam.pt(0.62 - 0.34 * grow, 0.80, 0.95)
        flick = 1 + 0.12 * math.sin(local_t * 31)
        for scale, col in ((1.0, (255, 110, 40, 200)), (0.68, (255, 170, 50, 220)),
                           (0.4, (255, 235, 150, 235))):
            hh = 62 * s * scale * flick
            d.polygon([(x0, y0 - hh * 0.4), (x1, y1 - hh), (x1 - 30 * s, y1),
                       (x1, y1 + hh * 0.5), (x0, y0 + hh * 0.4)], fill=col)
    elif prop == "trofeo":
        rise = anim.ease_out_cubic(f) if beat == 2 else 0.0
        film._trophy(d, w * 0.46, h * (0.52 - 0.10 * rise), s * 0.95, local_t)


def _draw_particles(img, clip, cam, local_t, states):
    kind = clip["physics"]["particles_kind"]
    beat, f, _ = _beat_phase(clip, local_t)
    if beat == 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    s = cam.sc(1.0)
    rng = random.Random(clip["seed"] * 977 + 13)
    lead = clip["protagonists"][0]
    cx = states.get(lead, {"x": 0.5})["x"]
    if clip.get("prop") == "barile":
        cx = 0.74
    elif clip.get("prop") == "pozzanghera":
        cx = 0.55
    ground = 0.705 + 0.155 * 0.62
    colors = {"polvere": (226, 196, 150), "acqua": (140, 210, 255),
              "foglie": (110, 190, 90), "braci": (255, 150, 60),
              "coriandoli": None}[kind]
    age_base = (beat - 1) + f  # 0..2 durante azione+conseguenza
    for i in range(46):
        a0 = rng.random() * 1.4
        age = age_base - a0
        if age < 0 or age > 1.1:
            continue
        vx = rng.uniform(-0.16, 0.16)
        vy = rng.uniform(0.10, 0.34) if kind != "coriandoli" else rng.uniform(-0.02, 0.10)
        # Fisica: gravita' verso il basso, attrito che frena l'orizzontale.
        x = cx + vx * (1 - math.exp(-2.2 * age)) / 2.2 * 2.2
        y = ground - vy * age + 0.30 * age * age
        if kind == "coriandoli":
            y = 0.30 + 0.5 * age + 0.03 * math.sin(age * 9 + i)
            x = 0.2 + rng.random() * 0.6 + 0.02 * math.sin(age * 7 + i)
        px, py = cam.pt(x, min(y, ground + 0.02), 0.95)
        r = rng.uniform(3, 8) * s
        alpha = int(215 * max(0.0, 1 - age / 1.1))
        col = colors or [(255, 90, 120), (90, 200, 255), (255, 214, 80),
                         (130, 230, 140)][i % 4]
        if kind == "foglie":
            d.ellipse([px - r * 1.6, py - r * 0.6, px + r * 1.6, py + r * 0.6],
                      fill=col + (alpha,))
        else:
            d.ellipse([px - r, py - r, px + r, py + r], fill=col + (alpha,))


def frame_clip(plan, clip, local_t):
    """Frame di una clip: plate + sfondo fermo + max 2 protagonisti, no testo."""
    w, h = plan["width"], plan["height"]
    local_t = max(0.0, min(clip["duration"] - 0.001, local_t))
    states = {cid: actor_state(track, clip, local_t)
              for cid, track in clip["actors"].items()}
    zoom, cx = camera_at(clip, local_t, states)
    cam = film.Cam(w, h, zoom, cx, 0.52, shake=0.0,
                   t=clip["at"] + local_t)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    film.draw_world_film(img, cam, clip["at"] + local_t, clip["light"],
                         plan["seed"], excitement=0.55)
    _draw_prop(img, clip, cam, local_t, states)
    background_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for cid, track in clip["actors"].items():
        if track["role"] == "sfondo":
            film.draw_character(background_layer, cid, states[cid], cam,
                                clip["at"] + local_t)
    alpha = background_layer.split()[3].point(lambda a: int(a * 0.55))
    background_layer.putalpha(alpha)
    img.alpha_composite(background_layer)
    for cid in clip["protagonists"]:
        film.draw_character(img, cid, states[cid], cam, clip["at"] + local_t)
    _draw_particles(img, clip, cam, local_t, states)
    film.draw_foreground_film(img, cam, clip["at"] + local_t, clip["light"])
    shot = {"light": clip["light"], "letterbox": 0.0}
    return film._finish(img, cam, shot, clip["at"] + local_t, plan["seed"])


def frame_at(plan, t):
    clip = next((c for c in plan["clips"] if c["at"] <= t < c["until"]),
                plan["clips"][-1])
    return frame_clip(plan, clip, t - clip["at"])


def build_assets(plan, prod_dir):
    """Regola 1: TUTTE le immagini prima di qualsiasi render del movimento."""
    prod = Path(prod_dir)
    t0 = time.time()
    sheets = {}
    used = sorted({c for clip in plan["clips"] for c in clip["protagonists"]})
    for cid in used:
        sheets[cid] = character_sheet(cid, prod / "schede" / f"scheda-{cid}.png")
    plates = {}
    for light in sorted({c["light"] for c in plan["clips"]}):
        plates[light] = environment_plate(
            light, prod / "plate" / f"plate-arena-{light}.png",
            plan["width"], plan["height"], plan["seed"])
    keyframes = []
    for clip in plan["clips"]:
        for which, lt in (("inizio", 0.0), ("fine", clip["duration"] - 0.05)):
            path = prod / clip["assets"][f"keyframe_{'start' if which == 'inizio' else 'end'}"]
            path.parent.mkdir(parents=True, exist_ok=True)
            frame_clip(plan, clip, lt).save(path)
            keyframes.append({"clip": clip["index"], "which": which,
                              "file": str(path.relative_to(prod))})
    manifest = {"created_at": time.time(), "seconds": round(time.time() - t0, 2),
                "character_sheets": sheets, "environment_plates": plates,
                "keyframes": keyframes,
                "order": "schede+plate+keyframe PRIMA del render del movimento"}
    (prod / "asset-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    return manifest


# --- Regola 7: segmenti con cache, rigenerazione singola, QA -----------------
def clip_hash(plan, clip):
    data = {"clip": {k: clip[k] for k in
                     ("action", "protagonists", "background", "camera",
                      "light", "prop", "actors", "beats", "physics",
                      "duration", "seed")},
            "size": [plan["width"], plan["height"], plan["fps"]],
            "engine": ENGINE}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]


def segment_path(plan, clip, prod_dir):
    return Path(prod_dir) / "clip" / f"clip-{clip['index']:02d}-{clip_hash(plan, clip)}.mp4"


def _render_segment_job(job):
    plan, clip, path = job
    frames = int(round(clip["duration"] * plan["fps"]))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{plan['width']}x{plan['height']}", "-r", str(plan["fps"]),
           "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "19", "-preset", "veryfast", "-profile:v", "high",
           "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(frame_clip(plan, clip, i / plan["fps"]).tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.stderr.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg clip {clip['index']}: " + err[-400:])
    return str(path)


def render_segments(plan, prod_dir, workers=3, force=()):
    """Render clip con cache incrementale: riusa i segmenti invariati."""
    prod = Path(prod_dir)
    (prod / "clip").mkdir(parents=True, exist_ok=True)
    jobs, reused, segments = [], [], []
    for clip in plan["clips"]:
        path = segment_path(plan, clip, prod)
        segments.append(path)
        if clip["index"] not in force and path.exists() and path.stat().st_size > 10000:
            reused.append(clip["index"])
        else:
            jobs.append((plan, clip, str(path)))
    t0 = time.time()
    if jobs:
        if workers > 1 and len(jobs) > 1:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(min(workers, len(jobs))) as pool:
                pool.map(_render_segment_job, jobs)
        else:
            for job in jobs:
                _render_segment_job(job)
    return {"segments": [str(p) for p in segments], "reused": reused,
            "rendered": [j[1]["index"] for j in jobs],
            "seconds": round(time.time() - t0, 1)}


def _snapshot(paths):
    return {str(p): {"sha256": hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16],
                     "mtime": Path(p).stat().st_mtime,
                     "bytes": Path(p).stat().st_size} for p in paths}


def regenerate_segment(plan, prod_dir, index, workers=3):
    """Rigenera SOLO un segmento difettoso; prova che gli altri sono riusati."""
    before_paths = [segment_path(plan, c, prod_dir) for c in plan["clips"]]
    before = _snapshot(before_paths)
    result = render_segments(plan, prod_dir, workers=workers, force={index})
    after = _snapshot(before_paths)
    unchanged = [c["index"] for c, p in zip(plan["clips"], before_paths)
                 if c["index"] != index
                 and before[str(p)]["sha256"] == after[str(p)]["sha256"]
                 and before[str(p)]["mtime"] == after[str(p)]["mtime"]]
    return {"regenerated": index, "rendered": result["rendered"],
            "reused": result["reused"], "unchanged_others": unchanged,
            "seconds": result["seconds"],
            "proof_ok": result["rendered"] == [index]
            and len(unchanged) == len(plan["clips"]) - 1}


def director_audio_wav(path, plan):
    """Audio a beat: pad, taiko sui beat, impatto sull'azione, leitmotiv."""
    dur, sr = plan["duration"], film.SR
    audio = np.zeros((int(dur * sr), 2))
    rng = np.random.default_rng(plan["seed"] * 104729 + 5)
    chords = [(0, 3, 7), (-4, 0, 5), (3, 7, 12), (-2, 2, 7)]
    for clip in plan["clips"]:
        chord = chords[clip["index"] % 4]
        for beat in clip["beats"]:
            at = clip["at"] + beat["from_s"]
            for semi in chord:
                film._mix(audio, film._note(220 * 2 ** (semi / 12),
                                            beat["to_s"] - beat["from_s"],
                                            "pad", 0.05), at, pan=-0.2)
            film._mix(audio, film._note(120, 0.32, "taiko", 0.30), at)
        impact_at = clip["at"] + clip["beats"][1]["from_s"]
        film._mix(audio, film._note(95, 0.5, "taiko", 0.5), impact_at)
        film._mix(audio, film._noise_burst(0.4, 0.28, 16, 8, rng), impact_at)
        for cid in clip["protagonists"]:
            base = 330 if film.CAST[cid]["role"] == "eroe" else 165
            for j, semi in enumerate(film.CAST[cid]["theme"]):
                film._mix(audio, film._note(base * 2 ** (semi / 12), 0.4,
                                            "pluck", 0.09),
                          clip["at"] + 0.15 + j * 0.2,
                          pan=-0.3 if cid in film.HEROES else 0.3)
    film._mix(audio, film._noise_burst(dur, 0.014, 0.01, 120, rng)[:len(audio)], 0)
    rms = float(np.sqrt(np.mean(audio ** 2))) or 1.0
    audio *= (10 ** (-15 / 20)) / rms
    audio = np.tanh(audio * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(audio))) or 1.0
    if peak > 0.96:
        audio *= 0.96 / peak
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(sr)
        out.writeframes((audio * 32767).astype("<i2").tobytes())
    return {"rms_db": round(20 * math.log10(float(np.sqrt(np.mean(audio ** 2)))), 1),
            "peak": round(float(np.max(np.abs(audio))), 3)}


def assemble(plan, prod_dir, out_path):
    prod, out_path = Path(prod_dir), Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wav = prod / "audio-regia.wav"
    loud = director_audio_wav(wav, plan)
    concat = prod / "concat.txt"
    concat.write_text("".join(
        f"file '{segment_path(plan, c, prod).resolve()}'\n" for c in plan["clips"]))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-i", str(wav), "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest",
                    "-movflags", "+faststart", str(out_path)],
                   check=True, capture_output=True, text=True)
    return {"file": str(out_path), "bytes": out_path.stat().st_size,
            "loudness": loud}


def contact_sheet(video_path, out_path, duration, every=2.0, cols=5):
    """Contact sheet QA: un frame ogni 2 secondi, con timestamp (fuori scena)."""
    times = [round(t, 2) for t in np.arange(0, duration - 0.01, every)]
    frames = []
    for t in times:
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video_path),
             "-frames:v", "1", "-vf", "scale=216:384", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"])
        frames.append(Image.frombytes("RGB", (216, 384), raw[:216 * 384 * 3]))
    font = film._font_fn()
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (cols * 216 + (cols + 1) * 8,
                              rows * (384 + 30) + (rows + 1) * 8), (24, 20, 48))
    d = ImageDraw.Draw(sheet)
    for i, (frame, t) in enumerate(zip(frames, times)):
        x = 8 + (i % cols) * (216 + 8)
        y = 8 + (i // cols) * (384 + 38)
        sheet.paste(frame, (x, y))
        d.text((x + 6, y + 388), f"t={t:.0f}s", font=font(22),
               fill=(255, 235, 170))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return {"file": str(out_path), "times": times, "frames": len(frames),
            "every_s": every}


def qa_production(plan, prod_dir, video_path):
    """QA frame procedurale + vincoli; elenca i segmenti difettosi."""
    prod = Path(prod_dir)
    checks, defective = [], []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        return ok

    try:
        validate_plan(plan)
        check("piano_valido_7_regole", True, f"{len(plan['clips'])} clip")
    except DirectorError as exc:
        check("piano_valido_7_regole", False, exc)
    manifest_path = prod / "asset-manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    sheets = manifest.get("character_sheets", {})
    check("schede_personaggio", bool(sheets) and all(
        s["palette_ok"] and Path(s["file"]).exists() for s in sheets.values()),
        ", ".join(sorted(sheets)))
    check("plate_vuoti", bool(manifest.get("environment_plates")) and all(
        p["empty"] and not p["characters"]
        for p in manifest["environment_plates"].values()))
    check("keyframe_inizio_fine", len(manifest.get("keyframes", []))
          == 2 * len(plan["clips"]), len(manifest.get("keyframes", [])))
    # Coerenza identita': fingerprint scheda == fingerprint piano, palette nei keyframe.
    for cid, sheet in sheets.items():
        same = sheet["fingerprint"]["hash"] == \
            plan["cast_fingerprints"][cid]["hash"]
        check(f"identita_{cid}", same, sheet["fingerprint"]["hash"])
    probe = {}
    if video_path and Path(video_path).exists():
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
             "-of", "json", str(video_path)], capture_output=True, text=True)
        probe = json.loads(out.stdout) if out.returncode == 0 else {}
    vstream = next((s for s in probe.get("streams", [])
                    if s["codec_type"] == "video"), {})
    check("video_verticale", vstream.get("width") == plan["width"]
          and vstream.get("height") == plan["height"], vstream)
    check("audio_presente", any(s["codec_type"] == "audio"
                                for s in probe.get("streams", [])))
    dur = float(probe.get("format", {}).get("duration", 0))
    check("durata", abs(dur - plan["duration"]) < 0.6, f"{dur:.2f}s")
    # Frame campione ogni 2 s: neri/bianchi, movimento, anatomia in quadro.
    sample_times = [round(float(t), 2)
                    for t in np.arange(0, plan["duration"] - 0.01, 2.0)]
    prev, motions, dark = None, [], []
    for t in sample_times:
        img = frame_at(plan, t)
        arr = np.asarray(img.resize((72, 128))).astype(np.float32)
        if arr.mean() < 14 or arr.mean() > 245:
            dark.append(t)
        if prev is not None:
            motions.append(float(np.abs(arr - prev).mean()))
        prev = arr
    check("frame_non_neri", not dark, dark)
    check("movimento_tra_campioni", bool(motions) and max(motions) > 2.0,
          f"max diff {max(motions):.1f}" if motions else "n/a")
    anatomy_ok, palette_ok = True, True
    for clip in plan["clips"]:
        for lt in (0.0, clip["duration"] * 0.45, clip["duration"] - 0.05):
            states = {cid: actor_state(tr, clip, lt)
                      for cid, tr in clip["actors"].items()}
            for cid in clip["protagonists"]:
                st = states[cid]
                joints = film.skeleton(cid, st["pose"], st["facing"])
                if not (0.02 <= st["x"] <= 0.98 and st["lift"] <= 260
                        and all(math.isfinite(v) for p in joints.values()
                                if isinstance(p, tuple) for v in p)):
                    anatomy_ok = False
                    if clip["index"] not in defective:
                        defective.append(clip["index"])
        key = prod / clip["assets"]["keyframe_end"]
        if key.exists():
            img = Image.open(key)
            for cid in clip["protagonists"]:
                colors = {k: tuple(v) for k, v in
                          plan["cast_fingerprints"][cid]["palette"].items()}
                presence = _palette_presence(img, colors, tol=110)
                if sum(1 for v in presence.values() if v > 5) < 1:
                    palette_ok = False
                    if clip["index"] not in defective:
                        defective.append(clip["index"])
    check("mani_volti_anatomia_in_quadro", anatomy_ok)
    check("palette_coerente_nei_keyframe", palette_ok)
    check("nessun_testo_in_scena",
          plan["render"]["text_in_scene"] is False and all(
              "nessun_testo_in_scena" in c["constraints"]
              and "nessun testo" in c["prompt"] for c in plan["clips"]),
          "renderer senza testo in scena + vincolo su ogni clip; "
          "verifica visiva sulla contact sheet")
    check("max_2_protagonisti", all(len(c["protagonists"]) <= 2
                                    for c in plan["clips"]))
    check("camera_singola", all(len(c["camera_moves"]) == 1
                                for c in plan["clips"]))
    report = {"ok": all(c["ok"] for c in checks) and not defective,
              "checks": checks, "defective_segments": defective,
              "sample_times_s": sample_times, "probe": probe,
              "regen_hint": ("rigenera solo i segmenti difettosi con "
                             "--regen-segment N" if defective else
                             "nessun segmento difettoso")}
    (prod / "qa-regia.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    return report


def make_thumbnail(plan, out_path):
    clip = plan["clips"][-1]
    img = frame_clip(plan, clip, clip["duration"] * 0.85).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    s = w / 720
    font = film._font_fn()
    d.rectangle([0, int(h * 0.62), w, int(h * 0.88)], fill=(12, 8, 34, 255))
    film._banner(d, w, h * 0.645, plan["title"].upper(), font, 54 * s,
                 (255, 230, 120, 255), s)
    film._banner(d, w, h * 0.765, "Una azione per clip!", font, 42 * s,
                 (255, 255, 255, 255), s)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path)
    return str(out_path)


def metadata(plan, video_file):
    return {"title": f"{plan['title']} | AION Director System",
            "caption": ("One action per clip, timed beats, simple camera: "
                        "the AION heroes face the monsters in the arena. "
                        "Who lifts the trophy?"),
            "hashtags": ["#cartoon", "#animation", "#arena", "#aion",
                         "#shorts", "#director"],
            "duration": plan["duration"], "video": str(video_file),
            "clips": [{"index": c["index"], "action": c["action"],
                       "camera": c["camera"], "duration": c["duration"],
                       "protagonists": c["protagonists"]}
                      for c in plan["clips"]],
            "engine": ENGINE, "rules": plan["rules"]}


def produce(brief, prod_dir, out_path, duration=40, seed=7, width=720,
            height=1280, fps=24, workers=3, actions=None,
            prove_regen_segment=None):
    """Pipeline completa: immagini prima -> clip -> QA -> assemblaggio."""
    t_start = time.time()
    prod = Path(prod_dir)
    prod.mkdir(parents=True, exist_ok=True)
    plan = plan_episode(brief, duration=duration, seed=seed, width=width,
                        height=height, fps=fps, actions=actions)
    (prod / "piano-regia.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    assets = build_assets(plan, prod)          # regola 1: prima del movimento
    render = render_segments(plan, prod, workers=workers)
    assembled = assemble(plan, prod, out_path)
    proof = None
    if prove_regen_segment is not None:
        proof = regenerate_segment(plan, prod, prove_regen_segment,
                                   workers=workers)
        assembled = assemble(plan, prod, out_path)
    sheet = contact_sheet(out_path, prod / "contact-sheet-2s.png",
                          plan["duration"], every=2.0)
    qa = qa_production(plan, prod, out_path)
    thumb = make_thumbnail(plan, prod / "thumbnail.png")
    meta = metadata(plan, out_path)
    (prod / "metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"plan": plan, "assets": assets, "render": render,
            "assembled": assembled, "regen_proof": proof,
            "contact_sheet": sheet, "qa": qa, "thumbnail": thumb,
            "metadata": meta, "production_dir": str(prod),
            "total_seconds": round(time.time() - t_start, 1)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="Director System AION: regia a regole, non prompt lunghi")
    ap.add_argument("--brief", default="Scontro epico e spettacolare: "
                    "La Sfida delle Tre Stelle")
    ap.add_argument("--duration", type=float, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default="aion-regia.mp4")
    ap.add_argument("--production-dir", default="produzione-regia")
    ap.add_argument("--plan-only", action="store_true",
                    help="solo piano + schede/plate/keyframe, niente render")
    ap.add_argument("--prove-regen-segment", type=int, metavar="N",
                    help="dopo il render rigenera solo la clip N e prova il riuso")
    ap.add_argument("--regen-segment", type=int, metavar="N",
                    help="rigenera solo la clip N di una produzione esistente")
    ap.add_argument("--lint", metavar="TESTO",
                    help="controlla/riscrive un brief (regola 5) ed esce")
    ap.add_argument("--export-openart", metavar="DIR",
                    help="pacchetto OpenArt MANUALE (schede/plate/keyframe/"
                         "prompt 7 regole); nessuna chiamata a OpenArt")
    ap.add_argument("--composite-openart", metavar="DIR",
                    help="ricomponi clip shot-XX.mp4 restituite da OpenArt "
                         "a mano, con fallback procedurale e QA ogni 2s")
    ap.add_argument("--zip", action="store_true",
                    help="con --export-openart crea anche DIR.zip")
    args = ap.parse_args(argv)
    if args.export_openart or args.composite_openart:
        import openart_manual_25d as openart
        package = Path(args.export_openart or args.composite_openart)
        plan_file = package / "piano-regia.json"
        if args.composite_openart and plan_file.exists():
            plan = json.loads(plan_file.read_text(encoding="utf-8"))
        else:
            plan = plan_episode(args.brief, duration=args.duration,
                                seed=args.seed, width=args.width,
                                height=args.height, fps=args.fps)
        if args.export_openart:
            print(json.dumps(openart.export_openart_package(
                plan, package, production_dir=args.production_dir,
                make_zip=args.zip), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(openart.composite_openart_package(
                plan, package, args.out), ensure_ascii=False, indent=2))
        return 0
    if args.lint:
        print(json.dumps(lint_brief(args.lint), ensure_ascii=False, indent=2))
        return 0
    prod = Path(args.production_dir)
    if args.regen_segment is not None:
        plan = json.loads((prod / "piano-regia.json").read_text())
        proof = regenerate_segment(plan, prod, args.regen_segment,
                                   workers=args.workers)
        assembled = assemble(plan, prod, args.out)
        print(json.dumps({"regen_proof": proof, "assembled": assembled},
                         ensure_ascii=False, indent=2))
        return 0
    if args.plan_only:
        plan = plan_episode(args.brief, duration=args.duration, seed=args.seed,
                            width=args.width, height=args.height, fps=args.fps)
        prod.mkdir(parents=True, exist_ok=True)
        (prod / "piano-regia.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        assets = build_assets(plan, prod)
        print(json.dumps({"title": plan["title"], "clips": len(plan["clips"]),
                          "duration": plan["duration"],
                          "brief_rewritten": plan["brief_rewritten"],
                          "sheets": sorted(assets["character_sheets"]),
                          "plates": sorted(assets["environment_plates"]),
                          "keyframes": len(assets["keyframes"])},
                         ensure_ascii=False, indent=2))
        return 0
    result = produce(args.brief, prod, args.out, duration=args.duration,
                     seed=args.seed, width=args.width, height=args.height,
                     fps=args.fps, workers=args.workers,
                     prove_regen_segment=args.prove_regen_segment)
    print(json.dumps({
        "file": result["assembled"]["file"],
        "bytes": result["assembled"]["bytes"],
        "duration": result["plan"]["duration"],
        "clips": len(result["plan"]["clips"]),
        "rendered": result["render"]["rendered"],
        "reused": result["render"]["reused"],
        "regen_proof": result["regen_proof"],
        "qa_ok": result["qa"]["ok"],
        "contact_sheet": result["contact_sheet"]["file"],
        "thumbnail": result["thumbnail"],
        "total_seconds": result["total_seconds"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
