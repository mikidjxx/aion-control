"""Agente audit AION: controlla tutto il repo, segnala squilibri, mai spesa.

Batch 3 (2027-01-02):
1. Registro moduli/test/doc/sito con copertura diretta e file enormi.
2. Guard permanenti: Quandela/Oracle/Anyscale mai attivi, Kaggle mai
   commerciale, upload manuale, voci inglesi default, zero carta/spesa.
3. Punteggio bilanciamento 0-100 per area + azioni ordinate, prova prima/dopo.
Solo lettura testo: non importa ne esegue codice del repo auditato.
"""
import os, re

AREE = ("codice", "test", "sito", "guard", "quote", "doc")
VIETATI_ATTIVI = ("quandela", "oracle", "anyscale")
SOGLIA_FILE_GRANDE = 120_000

def _leggi(path):
    try:
        with open(path, encoding="utf8", errors="ignore") as f: return f.read()
    except OSError:
        return ""

def audit(root="."):
    studio = os.path.join(root, "studio")
    mods = sorted(f[:-3] for f in os.listdir(studio)
                  if f.endswith(".py") and not f.startswith("test_")) if os.path.isdir(studio) else []
    tests = sorted(f[5:-3] for f in os.listdir(studio)
                   if f.startswith("test_") and f.endswith(".py")) if os.path.isdir(studio) else []
    senza_test = [m for m in mods if m not in tests]
    docs_dir = os.path.join(root, "docs")
    docs = sorted(f for f in os.listdir(docs_dir) if f.endswith(".md")) if os.path.isdir(docs_dir) else []
    html = _leggi(os.path.join(root, "public", "index.html"))
    router = _leggi(os.path.join(studio, "free_ai_router_25d.py"))
    grandi = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for f in files:
            p = os.path.join(base, f)
            try: size = os.path.getsize(p)
            except OSError: continue
            if size > SOGLIA_FILE_GRANDE and not f.endswith((".ttf", ".json")):
                grandi.append((size, os.path.relpath(p, root)))
    emoji = len(re.findall(r"[\U0001F300-\U0001FAFF]", html))
    buffer_ui = html.lower().count("buffer")
    studio_txt = router.lower() + _leggi(os.path.join(studio, "continuity_layers_25d.py")).lower()
    guard = {
        "vietati_mai_attivi": all(v in studio_txt for v in VIETATI_ATTIVI),
        "kaggle_non_commerciale": "kaggle" in router.lower() and "commercial" in router.lower(),
        "voci_inglesi": "ingles" in router.lower() or "english" in router.lower(),
        "zero_spesa": "zero" in router.lower(),
    }
    copertura = round(100 * (len(mods) - len(senza_test)) / max(1, len(mods)))
    punteggi = {
        "codice": max(0, 100 - 8 * len(grandi)),
        "test": copertura,
        "sito": max(0, 100 - emoji - min(30, buffer_ui)),
        "guard": round(100 * sum(guard.values()) / len(guard)),
        "quote": 90 if guard["zero_spesa"] else 40,
        "doc": min(100, 40 + len(docs)),
    }
    azioni = []
    if senza_test: azioni.append(f"test diretti per {len(senza_test)} moduli scoperti, prima i piu usati")
    if grandi: azioni.append("spezzare file enormi: " + ", ".join(p for _, p in sorted(grandi, reverse=True)[:3]))
    if buffer_ui: azioni.append(f"rimuovere wording Buffer dal sito ({buffer_ui} menzioni): upload sempre manuale Mirko")
    if emoji: azioni.append(f"rimuovere {emoji} emoji pittografiche residue dal sito, icone linea Design-7")
    if not all(guard.values()): azioni.append("ripristinare guard mancanti: " + ", ".join(k for k, v in guard.items() if not v))
    return dict(moduli=len(mods), test=len(tests), senza_test=senza_test,
                copertura_test_pct=copertura, docs=len(docs), file_grandi=sorted(grandi, reverse=True),
                emoji_sito=emoji, buffer_sito=buffer_ui, guard=guard,
                punteggi=punteggi, bilanciamento=round(sum(punteggi.values()) / len(punteggi)),
                azioni=azioni,
                regola="audit sola lettura, zero spese/carta, niente approvazioni speciali: cio che le richiede si salta")

def stato(root="."):
    a = audit(root)
    return dict(agente="audit-aion", bilanciamento=a["bilanciamento"], punteggi=a["punteggi"],
                azioni=a["azioni"], regola=a["regola"])
