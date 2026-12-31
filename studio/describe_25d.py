#!/usr/bin/env python3
"""Descrivi il video che vuoi: parser italiano a regole, zero chiavi, zero spesa.

Mirko descrive il video in parole sue; qui capiamo modo/template, personaggi,
ambientazione, vincitore/esito, mossa speciale, umore, stile, durata e formato,
e produciamo un piano leggibile + i parametri motore pronti da rendere/accodare.
Mai bloccante: default sensati dichiarati nel piano, al massimo UNA domanda
semplice con due/tre opzioni. Specchio JS: src/describe-plan.mjs (sito).

Uso:
    python3 studio/describe_25d.py --brief "gara nel vulcano, il criceto vince al fotofinish"
    python3 studio/describe_25d.py --brief "..." --json      # piano+params JSON
    python3 studio/autonomous_25d.py --brief "..." --plan-only
"""
import argparse
import json
import re
import sys
import unicodedata

EXAMPLES = [
    "Cavernicolo contro gorilla nell'arena, vince il cavernicolo con una mossa speciale, 25 secondi",
    "Gara nel vulcano, il criceto vince al fotofinish",
    "Episodio caccia: due cavernicoli, bufalo, tigre che guarda, scimmie che rubano la preda",
    "Cavaliere contro drago di notte, vince il drago, 30 secondi",
    "Gara nelle caramelle, la papera vince con lo scatto finale, divertente",
    "Episodio salvataggio sulla spiaggia al tramonto, 40 secondi",
]

HUMANS = {"cavernicolo": "Cavernicolo", "guerriero": "Guerriero",
          "cavaliere": "Cavaliere", "arciere": "Arciere", "mago": "Mago"}
MONSTERS = {"gorilla": "Gorilla", "tigre": "Tigre", "bufalo": "Bufalo",
            "orco": "Orco", "drago": "Drago"}
RACERS = {"banana": "Banana", "criceto": "Criceto", "fragola": "Fragola",
          "gorilla": "Gorilla", "pinguino": "Pinguino", "cipolla": "Cipolla",
          "papera": "Papera", "aion": "AION"}
ALL_RACERS = list(RACERS)
LEX = {
    "cavernicolo": ["cavernicol", "primitiv", "uomo delle caverne"],
    "guerriero": ["guerrier", "soldato", "barbaro", "vichingo"],
    "cavaliere": ["cavalier", "knight", "paladino"],
    "arciere": ["arcier", "con l arco", "con arco"],
    "mago": ["mago", "stregone", "wizard", "incantatore"],
    "gorilla": ["gorilla"],  # niente "scimmione": confonde con le scimmie
    "tigre": ["tigre", "tigri"], "bufalo": ["bufalo", "bufali", "bisonte"],
    "orco": ["orco", "orchi", "ogre"], "drago": ["drago", "draghi", "dragon"],
    "banana": ["banana"], "criceto": ["criceto", "criceti", "hamster"],
    "fragola": ["fragola", "fragole"], "pinguino": ["pinguino", "pinguini"],
    "cipolla": ["cipolla", "cipolle"],
    "papera": ["papera", "papere", "anatra", "anatre", "duck"],
    "aion": ["aion"], "scimmie": ["scimmia", "scimmie", "scimmiette"],
}
NAMES = {**HUMANS, **MONSTERS, **RACERS, "scimmie": "Scimmie"}
NUM_WORDS = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4,
             "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9,
             "dieci": 10, "undici": 11, "dodici": 12, "quindici": 15,
             "venti": 20, "venticinque": 25, "trenta": 30, "quaranta": 40,
             "quarantacinque": 45, "cinquanta": 50, "sessanta": 60}
SETTINGS = [
    ("arena", "AION ARENA (colosseo, folla, torce)", ["arena", "colosseo", "anfiteatro", "ring"]),
    ("vulcano", "Circuito del vulcano (lava e cenere)", ["vulcano", "lava", "eruzione"]),
    ("savana", "Savana all'alba", ["savana", "prateria"]),
    ("foresta", "Foresta fitta", ["foresta", "bosco", "giungla", "alberi"]),
    ("spiaggia", "Spiaggia sul mare", ["spiaggia", "mare", "isola"]),
    ("neve", "Pista di neve e ghiaccio", ["neve", "ghiaccio", "inverno", "polo"]),
    ("deserto", "Deserto con cactus", ["deserto", "sabbia", "dune"]),
    ("caramelle", "Mondo di caramelle", ["caramelle", "caramella", "dolci", "zucchero"]),
    ("neon", "Città neon di notte", ["neon", "citta", "metropoli"]),
    ("fantasy", "Regno fantasy col castello", ["fantasy", "castello", "regno magico", "fiaba"]),
]
THEME_OF = {"vulcano": "vulcano", "neve": "neve", "deserto": "deserto",
            "caramelle": "caramelle", "neon": "neon", "fantasy": "fantasy",
            "foresta": "fantasy", "spiaggia": "fantasy", "savana": "deserto"}
SPECIAL_MOVES = [("mossa speciale", "mossa speciale"), ("colpo speciale", "colpo speciale"),
                 ("super colpo", "super colpo"), ("salto mortale", "salto mortale"),
                 ("pugno di fuoco", "pugno di fuoco"), ("clava rotante", "clava rotante"),
                 ("tornado", "tornado rotante"), ("turbo", "turbo finale"),
                 ("scatto finale", "scatto finale"), ("ruggito", "ruggito finale"),
                 ("fulmine", "fulmine dal cielo"), ("meteora", "meteora")]


def normalize_text(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"['’`]", " ", s)
    s = re.sub(r"[^a-z0-9: ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _edit(a, b):
    if abs(len(a) - len(b)) > 2:
        return 99
    dp = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, len(b) + 1):
            t = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (a[i - 1] != b[j - 1]))
            prev = t
    return dp[len(b)]


def _has(text, tokens, stems):
    """Presenza con tolleranza ai refusi (distanza 1 da 5 lettere, 2 da 8)."""
    for stem in stems:
        if " " in stem:
            if stem in text:
                return True
            continue
        if stem in text:
            return True
        tol = 2 if len(stem) >= 8 else 1 if len(stem) >= 5 else 0
        if tol and any(abs(len(t) - len(stem)) <= tol and _edit(t, stem) <= tol
                       for t in tokens):
            return True
    return False


def _num(w):
    return int(w) if w.isdigit() else NUM_WORDS.get(w)


def _count_before(tokens, stems):
    for i, tok in enumerate(tokens):
        if not any(" " not in s and (tok.startswith(s) or
                   (len(s) >= 5 and _edit(tok, s) <= 1)) for s in stems):
            continue
        n = _num(tokens[i - 1]) if i > 0 else None
        if n and 1 <= n <= 20:
            return n
    return 1


def _duration(text, tokens, H):
    m = re.search(r"(\d{1,3})\s*(secondi|secondo|sec|s)\b", text)
    if m:
        return int(m.group(1)), True
    for i in range(len(tokens) - 1):
        n = _num(tokens[i])
        if n and tokens[i + 1] in ("secondi", "secondo", "sec"):
            return n, True
    for stems, secs in [(["mezzo minuto"], 30), (["un minuto", "1 minuto"], 60),
                        (["cortissimo", "molto corto"], 10),
                        (["corto", "breve", "short"], 15),
                        (["lunghissimo", "molto lungo", "epico"], 50),
                        (["lungo"], 45)]:
        if H(stems):
            return secs, True
    return None, False


def parse_description(raw, overrides=None):
    description = re.sub(r"\s+", " ", str(raw or "")).strip()[:600]
    text = normalize_text(description)
    tokens = [t for t in text.split(" ") if t]
    H = lambda stems: _has(text, tokens, stems)  # noqa: E731
    understood, defaults = [], []

    found = []
    for cid, stems in LEX.items():
        if not H(stems):
            continue
        at = min((text.find(s.split(" ")[0]) if text.find(s.split(" ")[0]) >= 0
                  else 10 ** 9) for s in stems)
        found.append({"id": cid, "name": NAMES[cid], "at": at,
                      "count": _count_before(tokens, stems)})
    found.sort(key=lambda f: f["at"])
    ids = [f["id"] for f in found]
    human = next((i for i in ids if i in HUMANS), None)
    monster = next((i for i in ids if i in MONSTERS), None)
    racers_found = [i for i in ids if i in RACERS]

    episode_said = H(["episodio", "puntata", "serie", "cartone", "cartoon"])
    score = {
        "gara": (3 if H(["gara", "corsa", "gran premio", "circuito", "piloti",
                         "pilota", "fotofinish", "foto finish", "podio",
                         "sorpasso", "sorpassi"]) else 0)
                + (1 if len(racers_found) >= 2 else 0),
        "caccia": (3 if H(["caccia", "cacciare", "preda", "chi mangia",
                           "pascola"]) else 0)
                  + (2 if "bufalo" in ids and "scimmie" in ids else 0),
        "inseguimento": 3 if H(["inseguimento", "insegue", "inseguono",
                                "fugge", "fuga", "tesoro"]) else 0,
        "salvataggio": 3 if H(["salvataggio", "salva", "salvare", "aiuto",
                               "soccorso"]) else 0,
        "contest": 3 if H(["contest", "concorso", "talent", "prova di ballo",
                           "gara di ballo", "gara di canto"]) else 0,
        "arena": (2 if H(["arena", "contro", "vs", "scontro", "combatte",
                          "combattono", "lotta", "battaglia", "duello",
                          "sfida"]) else 0) + (2 if human and monster else 0),
        "film": 3 if H(["film", "3v3", "squadre", "squadra contro"]) else 0,
    }
    if H(["gara di ballo", "gara di canto"]):
        score["gara"] = 0
    if episode_said:  # "episodio caccia ... contro ..." resta caccia
        for t in ("caccia", "inseguimento", "salvataggio", "contest"):
            if H([t]):
                score[t] += 2
    best_name, best_score = max(score.items(), key=lambda kv: kv[1])
    template = None
    if best_score == 0:
        mode = "presentazione"
    elif best_name == "gara" and not episode_said:
        mode = "gara"
    elif best_name == "arena" and not episode_said:
        mode = "arena"
    elif best_name == "film":
        mode, template = "film", "battaglia-squadre"
    else:
        mode = "cartone"
        template = "gara" if best_name == "gara" else best_name
    if mode == "gara":
        template = "gran-premio"
    elif mode == "arena":
        template = "scontro-arena"
    elif mode == "presentazione":
        template = "presentazione"

    setting_hit = next((s for s in SETTINGS if H(s[2])), None)
    if setting_hit:
        setting = {"id": setting_hit[0], "label": setting_hit[1]}
    else:
        fallback = {"caccia": ("savana", "Savana all'alba"),
                    "inseguimento": ("foresta", "Foresta fitta"),
                    "salvataggio": ("spiaggia", "Spiaggia sul mare"),
                    "contest": ("neon", "Città neon di notte")}
        if mode in ("arena", "film"):
            setting = {"id": "arena", "label": "AION ARENA (colosseo, folla, torce)"}
        elif template in fallback:
            setting = {"id": fallback[template][0], "label": fallback[template][1]}
        elif mode == "gara":
            setting = {"id": "vulcano", "label": "Circuito del vulcano (lava e cenere)"}
        else:
            setting = {"id": "fantasy", "label": "Regno fantasy col castello"}
        if mode != "presentazione":
            defaults.append("ambientazione: " + setting["label"])

    winner, outcome = None, None
    for pat in (r"vince (?:il |la |lo |l )?([a-z]+)", r"([a-z]+) vince",
                r"vittoria (?:di|del|della) ([a-z]+)",
                r"vincitore (?:e) (?:il |la )?([a-z]+)"):
        m = re.search(pat, text)
        if not m:
            continue
        winner = next((k for k in LEX if _has(m.group(1), [m.group(1)], LEX[k])), None)
        if not winner and m.group(1) in ("umano", "eroe") and human:
            winner = human
        if not winner and m.group(1) in ("mostro", "bestia") and monster:
            winner = monster
        if winner:
            break
    if not winner:
        m = re.search(r"perde (?:il |la |lo )?([a-z]+)", text)
        if m:
            loser = next((k for k in LEX if _has(m.group(1), [m.group(1)], LEX[k])), None)
            if loser and human and monster:
                winner = monster if loser == human else human
            elif loser and mode == "gara":
                winner = next((r for r in racers_found if r != loser), None)
    if H(["pareggio", "pari", "nessuno vince"]):
        outcome = "pareggio sul filo di lana"
    if H(["fotofinish", "foto finish", "sul filo"]):
        outcome = ("vince %s al fotofinish" % NAMES[winner]) if winner else "fotofinish"
    if winner:
        understood.append("vince " + NAMES[winner])

    special_hit = next((s for s in SPECIAL_MOVES if H([s[0]])), None)
    special_move = special_hit[1] if special_hit else (
        "mossa speciale" if mode == "arena" or template == "arena" else None)
    if special_hit:
        understood.append("mossa: " + special_move)

    lighting = ("notte" if H(["notte", "notturno", "buio"])
                else "tramonto" if H(["tramonto", "alba", "sera", "crepuscolo"])
                else "giorno")
    mood = "festa" if H(["festa", "divertente", "comico", "buffo", "gag",
                         "risate"]) else lighting
    classic = H(["stile disney", "disney", "classico animato",
                 "film animato classico", "cartoni disney", "dipinto",
                 "pittorico", "stile dipinto"])
    rubber = H(["rubber hose", "rubber-hose", "stile semplice",
                "cartonato semplice", "cartone semplice", "retro",
                "vintage", "anni 30", "stile 4"])
    if classic:
        understood.append("stile: classico animato AION (appeal da film "
                          "animato, personaggi e identita' nostri)")
    style = ("classico animato AION" if classic
             else "Stile AION Rubber-Hose")
    technique = ("plastilina a scatti (stop-motion)"
                 if H(["plastilina", "stop motion", "a scatti"])
                 else "pixel art animata" if H(["pixel", "8 bit", "retro game"])
                 else "acquerello animato" if H(["acquerello", "pittura"])
                 else "2.5D cartoonesco (motore AION)")

    dur_seconds, dur_said = _duration(text, tokens, H)
    default_dur = {"arena": 25, "gara": 30, "cartone": 35, "film": 45,
                   "presentazione": 15}[mode]
    duration = min(60, max(5, dur_seconds if dur_said else default_dur))
    if not dur_said:
        defaults.append("durata: %d secondi" % duration)
    elif duration != dur_seconds:
        defaults.append("durata limitata a %d secondi (massimo del pannello)" % duration)
    fmt = ("quadrato" if H(["quadrato", "1 1", "instagram post"])
           else "orizzontale" if H(["orizzontale", "16 9", "schermo intero", "tv"])
           else "verticale")
    if not H(["quadrato", "orizzontale", "verticale", "9 16", "16 9", "1 1"]):
        defaults.append("formato: verticale 9:16 (short/reel)")

    episode, series = 1, "AION FILM" if mode == "film" else "AION CARTOONS"
    if H(["astronauta", "teleport", "teletrasporto", "pianeta", "spazio",
          "alieno", "aion orbit"]):
        series = "AION ORBIT"
        understood.append("serie: AION ORBIT (astronauta che si teleporta, "
                          "pianeta diverso e cosa assurda ogni episodio, "
                          "niente voci: gag visive)")
    m = re.search(r"(?:episodio|puntata|ep) (\d{1,3}|[a-z]+)", text)
    if m and _num(m.group(1)) and 1 <= _num(m.group(1)) <= 999:
        episode = _num(m.group(1))
        understood.append("episodio %d" % episode)
    quoted = re.search(r"[«“\"]([^»”\"]{2,60})[»”\"]", description)
    title_m = re.search(r"titolo[:\s]+(.{2,60})$", description, re.I)
    title = (quoted.group(1).strip() if quoted
             else title_m.group(1).strip() if title_m else None)

    def role_of(f):
        if template == "caccia":
            if f["id"] == "bufalo":
                return "preda"
            if f["id"] == "tigre":
                return "osserva e aspetta" if H(["guarda", "osserva", "aspetta"]) else "rivale"
            if f["id"] == "scimmie":
                return "rubano la preda" if H(["rubano", "ruba", "rubare"]) else "banda"
            if f["id"] in HUMANS:
                return "cacciatore"
        if mode == "gara":
            return "vincitore" if f["id"] == winner else "pilota"
        if mode == "arena" or template == "arena":
            return "vincitore" if f["id"] == winner else "sfidante"
        return "protagonista"

    characters = [{"id": f["id"], "name": f["name"], "count": f["count"],
                   "role": role_of(f)} for f in found]
    human_id, monster_id = human or "cavernicolo", monster or "gorilla"
    if mode in ("arena", "film") or template == "arena":
        if not human:
            characters.insert(0, {"id": human_id, "name": NAMES[human_id],
                                  "count": 1, "role": "sfidante"})
            defaults.append("umano: " + NAMES[human_id])
        if not monster:
            characters.append({"id": monster_id, "name": NAMES[monster_id],
                               "count": 1, "role": "sfidante"})
            defaults.append("mostro: " + NAMES[monster_id])
    if template == "caccia" and not characters:
        characters = [{"id": "cavernicolo", "name": "Cavernicolo", "count": 2,
                       "role": "cacciatore"},
                      {"id": "bufalo", "name": "Bufalo", "count": 1, "role": "preda"},
                      {"id": "tigre", "name": "Tigre", "count": 1,
                       "role": "osserva e aspetta"},
                      {"id": "scimmie", "name": "Scimmie", "count": 3,
                       "role": "rubano la preda"}]
    if mode == "presentazione" and not characters:
        characters = [{"id": "aion", "name": "AION", "count": 1,
                       "role": "presentatore"}]
    characters = characters[:8]

    if not winner and not outcome:
        if mode == "gara":
            winner = racers_found[0] if racers_found else "criceto"
            defaults.append("vincitore: %s (il tuo preferito)" % NAMES[winner])
        elif mode == "arena" or template == "arena":
            winner = human_id
            defaults.append("vincitore: " + NAMES[winner])
    if mode == "gara" and winner and winner not in RACERS:
        winner = "criceto"
    if (mode == "arena" or template == "arena") and winner \
            and winner not in (human_id, monster_id):
        winner = human_id

    if not title:
        title = (
            "%s vs %s" % (NAMES[human_id], NAMES[monster_id])
            if mode == "arena" or template == "arena"
            else "Gran Premio " + setting["label"].split(" (")[0].replace(
                "Circuito del ", "del ") if mode == "gara"
            else "Chi mangia stasera?" if template == "caccia"
            else "Inseguimento nella " + setting["id"] if template == "inseguimento"
            else "Salvataggio sulla spiaggia" if template == "salvataggio"
            else "Il grande contest AION" if template == "contest"
            else "La Battaglia delle Tre Stelle" if mode == "film"
            else description[:60] if description else "AION presenta")

    who = lambda i: NAMES.get(i, i)  # noqa: E731
    if mode == "arena" or template == "arena":
        beat_labels = [
            "Presentazione: %s e %s entrano in %s" % (
                who(human_id), who(monster_id), setting["label"].split(" (")[0]),
            "Primo scambio: %s parte forte" % who(monster_id),
            "Rimonta di %s tra la folla che urla" % who(human_id),
            "Mossa speciale: " + (special_move or "colpo decisivo"),
            "KO e posa del vincitore: " + who(winner or human_id)]
    elif mode == "gara":
        beat_labels = [
            "Presentazione piloti sul circuito (%s)" % setting["label"].split(" (")[0].lower(),
            "Semaforo e partenza a razzo", "Sorpassi e ostacoli in pista",
            "Turbo finale: %s rimonta" % who(winner or "criceto"),
            ("Fotofinish: vince %s per un muso!" % who(winner or "criceto"))
            if outcome and "fotofinish" in outcome
            else "Arrivo e podio: vince " + who(winner or "criceto")]
    elif template == "caccia":
        beat_labels = ["Il bufalo pascola tranquillo nella savana",
                       "I cavernicoli si avvicinano piano piano",
                       "La tigre guarda e aspetta il momento giusto",
                       "Le scimmie rubano la preda: rissa comica!",
                       "Finale: chi mangia stasera?"]
    elif template == "inseguimento":
        beat_labels = ["Il tesoro viene rubato", "Inseguimento a perdifiato",
                       "Trappole e salti sul fiume", "Cattura del ladro",
                       "Festa finale"]
    elif template == "salvataggio":
        beat_labels = ["Grido d'aiuto dalla spiaggia", "L'eroe corre a salvare",
                       "Il mostro blocca la strada", "Idea geniale",
                       "Salvataggio e abbraccio finale"]
    elif template == "contest":
        beat_labels = ["Presentazione dei concorrenti", "Prima prova",
                       "Gag comica inattesa", "Prova finale", "Giudizio e premio"]
    elif mode == "film":
        beat_labels = ["Apertura epica in AION ARENA",
                       "Le squadre si schierano 3 contro 3",
                       "Escalation: scambi e mosse speciali",
                       "Climax: il colpo decisivo",
                       "Payoff e cliffhanger del prossimo episodio"]
    else:
        beat_labels = ["AION saluta e presenta", "Il momento clou",
                       "Finale col sorriso"]

    signals = (best_score > 0) + bool(characters) + bool(setting_hit) + bool(winner)
    confidence = "alta" if signals >= 3 else "media" if signals == 2 else "bassa"
    question = None
    if mode == "presentazione" and len(description) < 80:
        question = {"text": "Che tipo di video vuoi?", "options": [
            {"label": "Scontro in arena", "overrides": {"mode": "arena"}},
            {"label": "Gara con fotofinish", "overrides": {"mode": "gara"}},
            {"label": "Episodio caccia",
             "overrides": {"mode": "cartone", "template": "caccia"}}]}

    plan = {"version": 1, "source": "procedurale", "description": description,
            "title": title, "mode": mode, "template": template,
            "series": series, "episode": episode, "characters": characters,
            "setting": setting, "human": human_id, "monster": monster_id,
            "winner": {"id": winner, "name": who(winner)} if winner else None,
            "outcome": outcome or (("vince " + who(winner)) if winner else None),
            "special_move": special_move, "mood": mood, "lighting": lighting,
            "style": style, "technique": technique,
            "visual_style": "classico-animato-aion" if classic else "aion-rubber-hose", "duration": duration,
            "format": fmt, "confidence": confidence, "question": question,
            "understood": understood, "defaults": defaults}
    if mode == "gara":
        plan["racers"] = ALL_RACERS

    ov = overrides if isinstance(overrides, dict) else {}
    if ov.get("mode") in ("arena", "gara", "cartone", "film", "presentazione"):
        extra = {"arena": "scontro in arena", "gara": "gara",
                 "cartone": "episodio " + str(ov.get("template") or "caccia"),
                 "film": "film", "presentazione": "presentazione"}[ov["mode"]]
        return parse_description(description + " " + extra,
                                 {k: v for k, v in ov.items()
                                  if k not in ("mode", "template")})
    if ov.get("duration") is not None:
        try:
            plan["duration"] = min(60, max(5, float(ov["duration"])))
        except (TypeError, ValueError):
            pass
    if ov.get("format") in ("verticale", "quadrato", "orizzontale"):
        plan["format"] = ov["format"]
    if ov.get("mood") in ("giorno", "tramonto", "notte", "festa"):
        plan["mood"] = ov["mood"]
        if ov["mood"] != "festa":
            plan["lighting"] = ov["mood"]
    if ov.get("winner") in NAMES:
        if plan["mode"] == "gara" and ov["winner"] in RACERS:
            plan["winner"] = {"id": ov["winner"], "name": NAMES[ov["winner"]]}
        elif ov["winner"] in (plan["human"], plan["monster"]):
            plan["winner"] = {"id": ov["winner"], "name": NAMES[ov["winner"]]}
        if plan["winner"]:
            plan["outcome"] = "vince " + plan["winner"]["name"]
    if isinstance(ov.get("title"), str) and ov["title"].strip():
        plan["title"] = ov["title"].strip()[:90]

    n = len(beat_labels)
    plan["beats"] = [{"at": round(plan["duration"] * i / n, 1),
                      "until": round(plan["duration"] * (i + 1) / n, 1),
                      "label": label} for i, label in enumerate(beat_labels)]
    try:  # memoria asset: il piano parte dalla libreria in stile
        from pathlib import Path as _P
        sys.path.insert(0, str(_P(__file__).resolve().parent))
        import asset_memory_25d as _mem
        plan["asset_memory"] = _mem.retrieve_for_plan(
            _mem.load_manifest(), description)
    except Exception:
        plan["asset_memory"] = {}
    plan["params"] = plan_to_params(plan)
    return plan


def _seed_of(text):
    h = 7
    for c in text:
        h = (h * 31 + ord(c)) % 999983
    return h


def plan_to_params(plan):
    """Piano -> parametri motore (stessa forma del pannello / autonomous_25d)."""
    if plan["mode"] == "gara":
        winner = (plan.get("winner") or {}).get("id", "criceto")
    elif plan["mode"] in ("arena", "film") or plan.get("template") == "arena":
        winner = "mostro" if (plan.get("winner") or {}).get("id") == plan["monster"] \
            else "umano"
    else:
        winner = "criceto"
    return {
        "title": plan["title"],
        "lines": [b["label"][:90] for b in plan["beats"]][:12],
        "duration": plan["duration"], "mood": plan["mood"],
        "seed": _seed_of(plan["description"] or plan["title"]),
        "camera": "normale", "fog": 0.25 if plan["lighting"] == "notte" else 0.12,
        "sparks": 90, "mode": plan["mode"],
        "story_template": plan["template"] if plan["template"] in (
            "arena", "gara", "caccia", "inseguimento", "salvataggio",
            "contest") else "arena",
        "episode": plan["episode"], "series": plan["series"],
        "human": plan["human"], "monster": plan["monster"],
        "theme": THEME_OF.get((plan.get("setting") or {}).get("id"), "vulcano"),
        "winner": winner, "racers": ALL_RACERS,
        "hud": "completo",
        "replay": bool(plan.get("outcome") and "fotofinish" in plan["outcome"]),
        "lighting": plan["lighting"],
        "grading": "cinema" if plan["style"] == "epico" else "vivace",
        "weather": ("cenere" if (plan.get("setting") or {}).get("id") == "vulcano"
                    else "coriandoli" if plan["mood"] == "festa" else "nessuno"),
        "shake": "leggera", "format_preset": plan["format"],
        "quality": "standard", "render_quality": "standard",
        "visual_style": plan.get("visual_style", "aion-rubber-hose"),
        "sprite_style": "dipinto" if plan.get("visual_style") == "classico-animato-aion" else "rubber-hose",
        "fluid_preset": "fluido",
        # Default ufficiale: Stile AION Rubber-Hose (semplice, riproducibile).
        # Dipinto/classico resta opzione esplicita nella descrizione.
        "pipeline": "painted-layered" if plan.get("visual_style") == "classico-animato-aion" else "rubber-hose-layered",
        "painted_assets": "auto",
        "layered_cel": True,
        "audio_mode": "completo",
        "music_tempo": "lento" if plan["style"] == "epico" else "veloce",
        "captions": True, "subtitle": plan.get("outcome") or "",
        "thumbnail": True, "metadata": True, "contact_sheet": True,
        "cinematography": True, "depth_of_field": True,
        "description": plan["description"],
        "plan": {k: v for k, v in plan.items() if k != "params"},
    }


def format_plan_it(plan):
    """Piano capito, in italiano semplice (CLI e monitor)."""
    chars = ", ".join(("%d " % c["count"] if c["count"] > 1 else "") + c["name"]
                      + " (" + c["role"] + ")" for c in plan["characters"])
    rows = ["Ho capito così:", "  Titolo: " + plan["title"],
            "  Tipo: %s · %s" % (plan["mode"], plan["template"]),
            "  Personaggi: " + (chars or "—"),
            "  Ambientazione: " + plan["setting"]["label"],
            "  Esito: " + (plan["outcome"] or "finale a sorpresa"),
            "  Durata/formato: %s s · %s" % (plan["duration"], plan["format"]),
            "  Umore/stile: %s · %s · %s" % (plan["mood"], plan["style"],
                                             plan["technique"]),
            "  Scene:"]
    rows += ["    %4.1f-%4.1f s  %s" % (b["at"], b["until"], b["label"])
             for b in plan["beats"]]
    if plan["defaults"]:
        rows.append("  Scelto da me (puoi cambiarlo): " + "; ".join(plan["defaults"]))
    if plan.get("question"):
        rows.append("  Domanda (facoltativa): " + plan["question"]["text"] + " "
                    + " / ".join(o["label"] for o in plan["question"]["options"]))
    return "\n".join(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Descrivi il video: dal testo italiano al piano capito")
    ap.add_argument("--brief", required=True, help="descrizione del video in italiano")
    ap.add_argument("--json", action="store_true", help="piano+params in JSON")
    ap.add_argument("--duration", type=float, help="durata in secondi (override)")
    ap.add_argument("--format", choices=["verticale", "quadrato", "orizzontale"])
    ap.add_argument("--winner", help="id vincitore (override)")
    args = ap.parse_args(argv)
    ov = {k: v for k, v in (("duration", args.duration),
                            ("format", args.format), ("winner", args.winner))
          if v is not None}
    plan = parse_description(args.brief, ov)
    print(json.dumps(plan, ensure_ascii=False, indent=2) if args.json
          else format_plan_it(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
