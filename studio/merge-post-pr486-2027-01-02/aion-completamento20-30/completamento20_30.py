#!/usr/bin/env python3
"""Completamento20-30 AION: chiudere le consegne incomplete e ottimizzare
verso livello qualita' >= 64/100 (barra attuale 58,6, benchmark film-3D=100).

Tre pezzi, tutti misurabili e onesti:
1) Audit reale delle cartelle agente: complete 4/4 (gate+report+script+
   prima/dopo), quasi-complete (manca 1 pezzo), incomplete. Piano di
   completamento: prima le quasi (chiusura economica), onde anti-contesa.
2) Piano guadagni per asse verso 64: ogni guadagno e' un obiettivo da
   realizzare e ri-misurare col Monitor, NON un punteggio gia' ottenuto.
3) Ottimizzazione immagine a 64 micro-strati (regola Mirko: 8 famiglie x
   8 passi) applicata a un frame vero, con metriche prima/dopo vs
   benchmark Mecha Cat (sat 0,337 / dettaglio 0,0562 / contrasto 0,155).

Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
Nessun sotto-agente, nessuno spend, nessun merge da questo modulo.
"""
import hashlib, json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path.home() / "workspace/your_files"
SELF = "aion-completamento20-30"

# Assi barra crescita (score Monitor 2027-01-02, pesi barra_crescita.py)
ASSI = [
    ("Forme / sculpt", 45, 20),
    ("Acting facce/mani", 52, 20),
    ("Movimenti / peso", 64, 15),
    ("Shader / materiali", 68, 15),
    ("Ambienti / profondita'", 56, 10),
    ("Colori", 76, 10),
    ("Suoni / VFX", 62, 10),
]
# Guadagni obiettivo per arrivare a 64: colli di bottiglia prima.
# Ogni riga: asse -> (punti obiettivo, aiuto concreto gia' in AION, verifica)
GUADAGNI_64 = {
    "Forme / sculpt": (10, "sculpt teste/mani + strand criniera su GLB v004, mai subdivision su mesh mergiate (OOM)",
                       "Monitor forme ri-misurate su proof fusa"),
    "Acting facce/mani": (8, "shapekey brow/mascella + interno bocca, mani grandi, margini >=24px, camera vicina ai picchi",
                          "Monitor acting su beat ruggito/morso"),
    "Ambienti / profondita'": (8, "shader ambienti + Terrain3D/procedural in scena Godot, parallasse 1/Z vera, pubblico istanziato",
                               "Monitor ambienti su frame arena"),
    "Shader / materiali": (4, "texture PBR + emissive maps sui corpi GLB, non solo lookdev su sfere",
                           "dettaglio in scena >=0,040 verso 0,0562"),
    "Movimenti / peso": (2, "fisica Pymunk + IK foot-plant agganciati al rig, penetrazione 0, slide 0",
                         "gate fisica su proof fusa"),
    "Suoni / VFX": (1, "particelle/fog/SSR fusi nella proof, audio sync -14 LUFS",
                    "gate audio/VFX su proof fusa"),
}
OBIETTIVO = 64.0

COSTI_PEZZO = {"report.md": 10, "gate.json": 8, "prima-dopo.png": 15, "script.py": 20}
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile", "pagamento")


def livello(assi=ASSI):
    return round(sum(s * w for _, s, w in assi) / sum(w for _, _, w in assi), 1)


def livello_obiettivo():
    assi = [(n, s + GUADAGNI_64.get(n, (0,))[0], w) for n, s, w in ASSI]
    return livello(assi), assi


def _pezzi(cartella: Path):
    nomi = {p.name for p in cartella.iterdir() if p.is_file()}
    return {
        "gate.json": "gate.json" in nomi,
        "report.md": "report.md" in nomi,
        "script.py": any(n.endswith(".py") for n in nomi),
        "prima-dopo.png": any(n.startswith("prima") and n.endswith(".png") for n in nomi),
    }


def audit_cartelle(root=ROOT):
    """Audit reale: complete / quasi (manca 1) / incomplete, con pezzi mancanti."""
    complete, quasi, incomplete = [], [], []
    for p in sorted(root.glob("aion-*")):
        if not p.is_dir() or p.name == SELF:
            continue
        pezzi = _pezzi(p)
        mancanti = [k for k, ok in pezzi.items() if not ok]
        rec = {"cartella": p.name, "mancanti": mancanti}
        if not mancanti:
            complete.append(rec)
        elif len(mancanti) == 1:
            quasi.append(rec)
        else:
            incomplete.append(rec)
    return {"complete": complete, "quasi": quasi, "incomplete": incomplete,
            "totale": len(complete) + len(quasi) + len(incomplete)}


def piano_completamento(audit):
    """Chiudere prima le quasi-complete (1 pezzo), poi le incomplete.
    Onde anti-contesa: max 4 task, max 1 pesante (script), RAM stimata <=5200MB."""
    task = []
    for gruppo, bonus in (("quasi", 2.0), ("incomplete", 1.0)):
        for rec in audit[gruppo]:
            for pezzo in rec["mancanti"]:
                task.append({"cartella": rec["cartella"], "pezzo": pezzo,
                             "minuti": COSTI_PEZZO[pezzo], "bonus_chiusura": bonus,
                             "pesante": pezzo == "script.py", "ram_mb": 1400 if pezzo == "script.py" else 700})
    task.sort(key=lambda t: (-t["bonus_chiusura"], t["minuti"], t["cartella"], t["pezzo"]))
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in task:
        if corrente and (len(corrente) >= 4 or ram + t["ram_mb"] > 5200 or (t["pesante"] and pesanti >= 1)):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t["ram_mb"]; pesanti += int(t["pesante"])
    if corrente:
        onde.append(corrente)
    return {"task": task, "onde": onde,
            "minuti_totali": sum(t["minuti"] for t in task),
            "ram_max_onda_mb": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
            "pesanti_max_onda": max((sum(t["pesante"] for t in o) for o in onde), default=0)}


def bloccata(testo: str) -> bool:
    t = testo.lower()
    return any(v in t for v in VIETATE)


# --- Ottimizzazione immagine 64 micro-strati (8 famiglie x 8 passi) ---
def _blur(x, raggio):
    img = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(raggio)), dtype=np.float64) / 255.0


def _famiglie(x):
    """Target di ogni famiglia di ottimizzazione (array float 0..1)."""
    luma = x @ np.array([0.2126, 0.7152, 0.0722])
    # 1 esposizione/WB: alza mezzitoni, raffredda leggermente le ombre
    t1 = np.clip(x * np.array([1.03, 1.05, 1.08]) + 0.012, 0, 1)
    # 2 lift/gamma/gain
    t2 = np.clip((x ** 0.94) * 1.04 - 0.008, 0, 1)
    # 3 qualifier: via ciano eccessivo Aion (B>G>R saturo -> grigio-blu), oro protetto
    t3 = x.copy()
    ciano = (x[..., 2] > x[..., 1]) & (x[..., 1] > x[..., 0]) & ((x.max(2) - x.min(2)) > 0.18)
    t3[..., 1] = np.where(ciano, x[..., 1] * 0.92, x[..., 1])
    t3[..., 0] = np.where(ciano, x[..., 0] * 1.05, x[..., 0])
    # 4 curva contrasto S morbida
    t4 = np.clip(x + 0.16 * (x - 0.5) * (1 - np.abs(x - 0.5) * 2) * 2, 0, 1)
    # 5 vibrance: saturazione dove e' bassa, protezione dove e' gia' alta
    mx, mn = x.max(2, keepdims=True), x.min(2, keepdims=True)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    t5 = np.clip(luma[..., None] + (x - luma[..., None]) * (1 + 0.35 * (1 - sat)), 0, 1)
    # 6 dettaglio locale multi-scala (2 raggi, anti-alone con limiter)
    det = (x - _blur(x, 1.2)) * 0.55 + (x - _blur(x, 3.5)) * 0.30
    t6 = np.clip(x + np.clip(det, -0.09, 0.09), 0, 1)
    # 7 bloom selettivo alte luci (lava/oro/occhio), screen blend debole
    bright = np.clip(x - 0.72, 0, 1) / 0.28
    t7 = np.clip(1 - (1 - x) * (1 - _blur(bright * x, 6) * 0.35), 0, 1)
    # 8 limiter morbido anti-clipping + dither deterministico anti-banding
    yy, xx = np.mgrid[0:x.shape[0], 0:x.shape[1]]
    dither = (((xx * 7 + yy * 13) % 8) / 8.0 - 0.5) / 255.0
    t8 = np.clip(np.where(x > 0.92, 0.92 + (x - 0.92) * 0.45, x) + dither[..., None], 0, 1)
    return [t1, t2, t3, t4, t5, t6, t7, t8]


def ottimizza_64(x):
    """64 micro-strati: ogni famiglia in 8 passi di blend 1/8 verso il target
    ricalcolato. Ritorna (immagine, passo massimo medio in LSB)."""
    passo_max = 0.0
    for _ in range(8):
        for target in _famiglie(x):
            nuovo = x + (target - x) / 8.0
            passo_max = max(passo_max, float(np.abs(nuovo - x).mean() * 255))
            x = nuovo
    return np.clip(x, 0, 1), passo_max


def metriche(x):
    mx, mn = x.max(2), x.min(2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    luma = x @ np.array([0.2126, 0.7152, 0.0722])
    dettaglio = float(np.mean(np.abs(np.gradient(luma, axis=0))) +
                      np.mean(np.abs(np.gradient(luma, axis=1)))) / 2
    contrasto = float(luma.std())
    clipping = float(np.mean((x >= 0.999) | (x <= 0.001)))
    return {"saturazione": round(sat, 4), "dettaglio": round(dettaglio, 4),
            "contrasto": round(contrasto, 4), "clipping": round(clipping, 4)}


def hash_piano(piano):
    blob = json.dumps(piano["task"], sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:16]
