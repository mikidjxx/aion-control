"""Pipeline "painted" 2.5D AION: sprite dipinti veri, pupazzi animati a pose.

Complementare a painted_sprites_25d (che dipinge proceduralmente i rig
geometrici): qui i personaggi sono CUTOUT RGBA dipinti fuori dal motore
(generati con un modello immagine o disegnati a mano su foglio chroma-key),
ritagliati automaticamente e animati come pupazzi classici:

- libreria asset da manifest JSON (personaggi/pose/espressioni/bocche,
  plate di sfondo a strati far/mid/near);
- chroma-key con despill + feather e separazione in sprite per componente
  connessa (solo PIL + numpy, OpenCV non richiesto);
- renderer sprite-puppet: pose-to-pose con anticipazione/overshoot/settle,
  squash & stretch a volume conservato, archi parabolici, bob secondario,
  ombra di contatto morbida, rim-light/glow opzionali, camera pan/zoom
  smorzata a molla, parallasse dei plate, motion blur per accumulo
  opzionale, export MP4 via pipe ffmpeg a 30fps (o fps di scena);
- fallback procedurale (forme dipinte semplici in palette AION) quando gli
  asset mancano: demo e test girano sempre, zero spesa, zero chiavi.

Identita' AION: rosa / viola / giallo sole / azzurro. Il chroma consigliato
e' il verde puro #00FF00: il magenta mangerebbe il rosa AION, il blu
l'azzurro. Vedi docs/painted-pipeline.md per layout fogli e limiti onesti.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Palette identita' AION (rosa, viola, giallo sole, azzurro) + inchiostro.
PALETTE = {
    "rosa": (255, 79, 163),
    "viola": (109, 40, 217),
    "giallo_sole": (255, 209, 26),
    "azzurro": (38, 183, 255),
    "inchiostro": (43, 24, 74),
}
DEFAULT_ASSETS_DIR = Path.home() / "workspace" / "aion-assets-painted"
ENV_ASSETS = "AION_PAINTED_ASSETS"
CHROMA_DEFAULT = (0, 255, 0)
LAYER_PARALLAX = {"far": 0.25, "mid": 0.55, "near": 1.15}
POSES_SUGGERITE = ("idle", "run1", "run2", "jump", "attack", "hit",
                   "victory", "ko")


# ---------------------------------------------------------------- easing
def _clamp01(t):
    return min(1.0, max(0.0, float(t)))


def ease_linear(t):
    return _clamp01(t)


def ease_in_out(t):
    t = _clamp01(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = _clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    return _clamp01(t) ** 3


def ease_in_back(t, s=1.70158):
    """Anticipazione: va indietro (negativo) prima di partire."""
    t = _clamp01(t)
    return (s + 1) * t ** 3 - s * t ** 2


def ease_out_back(t, s=1.70158):
    """Overshoot: supera 1 e si assesta (settle)."""
    t = _clamp01(t)
    u = t - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def ease_in_out_back(t, s=1.70158):
    """Anticipazione + overshoot in un'unica curva pose-to-pose."""
    t = _clamp01(t)
    s2 = s * 1.525
    if t < 0.5:
        u = 2 * t
        return ((s2 + 1) * u ** 3 - s2 * u ** 2) / 2
    u = 2 * t - 2
    return ((s2 + 1) * u ** 3 + s2 * u ** 2 + 2) / 2


def ease_out_elastic(t):
    """Assestamento elastico smorzato (settle lungo, per impatti morbidi)."""
    t = _clamp01(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1


def ease_out_bounce(t):
    t = _clamp01(t)
    n, d = 7.5625, 2.75
    if t < 1 / d:
        return n * t * t
    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75
    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375
    t -= 2.625 / d
    return n * t * t + 0.984375


EASINGS = {
    "linear": ease_linear, "in": ease_in, "out": ease_out,
    "in_out": ease_in_out, "anticipate": ease_in_back,
    "overshoot": ease_out_back, "anticipate_overshoot": ease_in_out_back,
    "elastic": ease_out_elastic, "bounce": ease_out_bounce,
    # alias italiani
    "anticipazione": ease_in_back, "assestamento": ease_out_back,
}


def get_easing(name):
    try:
        return EASINGS[str(name or "in_out").lower()]
    except KeyError:
        raise ValueError(f"easing sconosciuto: {name!r} "
                         f"(validi: {sorted(EASINGS)})") from None


def settle_impulse(dt, amp=0.18, decay=7.0, freq=16.0):
    """Squash residuo dopo un arrivo/impocco: sinusoide smorzata, 0 a dt=0."""
    if dt <= 0:
        return 0.0
    return amp * math.exp(-decay * dt) * math.sin(freq * dt)


def squash_factors(squash):
    """squash>0 schiaccia in verticale; volume conservato (sx*sy ~= 1)."""
    sy = max(0.35, 1.0 - float(squash))
    return min(2.2, 1.0 / sy), sy  # sx * sy = 1: volume conservato


# ---------------------------------------------------------- asset library
def default_assets_path():
    env = os.environ.get(ENV_ASSETS)
    return Path(env).expanduser() if env else DEFAULT_ASSETS_DIR


# Alias pose: nomi scena -> nomi foglio esistenti (e viceversa).
POSE_ALIASES = {
    "idle": ("stand",), "stand": ("idle",),
    "run1": ("run", "walk"), "run2": ("run", "walk"),
    "run": ("run1",), "walk": ("run",),
    "victory": ("celebrate", "proud", "clap"),
    "celebrate": ("victory", "proud"),
    "attack": ("lunge", "battle", "roar", "point"),
    "hit": ("dizzy", "surprised"), "ko": ("dizzy",),
    "jump": ("celebrate",),
}


def _rel_path(value):
    """Valore manifest -> percorso: stringa o dict {file|path: ...}."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return value.get("file") or value.get("path")
    return None


class AssetLibrary:
    """Manifest JSON: personaggi con pose/espressioni/bocche, plate a strati.

    Schema (percorsi relativi alla cartella del manifest):
    {"version": 1,
     "characters": {"aion": {"anchor": [0.5, 1.0], "height": 0.62,
        "poses": {"idle": "aion/idle.png", ...},
        "expressions": {"felice": "aion/exp-felice.png"},
        "mouths": {"a": "aion/mouth-a.png"}}},
     "backgrounds": {"arena": {"far": "arena/far.png",
                               "mid": "arena/mid.png",
                               "near": "arena/near.png"}}}
    Accetta anche "characters"/"backgrounds" come liste di {"id": ..., ...}.
    """

    def __init__(self, manifest_path=None):
        path = Path(manifest_path).expanduser() if manifest_path \
            else default_assets_path()
        if path.is_dir():
            path = path / "manifest.json"
        self.manifest_path = path
        self.root = path.parent
        self.characters = {}
        self.backgrounds = {}
        self._cache = {}
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            self.characters = _index_by_id(data.get("characters", {}))
            self.backgrounds = _index_by_id(
                data.get("backgrounds") or data.get("plates", {}))

    @property
    def empty(self):
        return not self.characters and not self.backgrounds

    def has_character(self, char_id):
        return char_id in self.characters

    def poses(self, char_id):
        return sorted(self.characters.get(char_id, {}).get("poses", {}))

    def _load(self, rel):
        if rel not in self._cache:
            p = Path(rel)
            if not p.is_absolute():
                p = self.root / p
            self._cache[rel] = Image.open(p).convert("RGBA")
        return self._cache[rel]

    def sprite(self, char_id, pose="idle", kind="poses"):
        """PNG RGBA della posa (fallback: idle, poi prima posa disponibile)."""
        entry = self.characters.get(char_id)
        if not entry:
            return None
        table = entry.get(kind, {}) or {}
        rel = None
        for candidate in (pose, *POSE_ALIASES.get(pose, ()), "idle",
                          "stand"):
            if table.get(candidate):
                rel = _rel_path(table[candidate])
                break
        if rel is None and table:
            rel = _rel_path(next(iter(table.values())))
        return self._load(rel) if rel else None

    def anchor(self, char_id):
        a = self.characters.get(char_id, {}).get("anchor", [0.5, 1.0])
        return float(a[0]), float(a[1])

    def plate(self, bg_id, layer):
        entry = self.backgrounds.get(bg_id)
        if entry is None and len(self.backgrounds) == 1:
            entry = next(iter(self.backgrounds.values()))
        if not isinstance(entry, dict):
            return None
        rel = _rel_path(entry.get(layer))
        if rel:
            return self._load(rel)
        single = _rel_path(entry.get("file"))
        if not single or layer == "near":
            return None
        if layer == "mid":
            return self._load(single)
        key = single + "#far"
        if key not in self._cache:  # far derivato: sfocato e scurito
            img = self._load(single).filter(ImageFilter.GaussianBlur(6))
            dark = Image.new("RGBA", img.size, PALETTE["viola"] + (70,))
            img.alpha_composite(dark)
            self._cache[key] = img
        return self._cache[key]

    def summary(self):
        return {
            "manifest": str(self.manifest_path),
            "characters": {c: self.poses(c) for c in self.characters},
            "backgrounds": {b: sorted(self.backgrounds[b])
                            for b in self.backgrounds},
        }


def _index_by_id(value):
    if isinstance(value, dict):
        return dict(value)
    out = {}
    for item in value or []:
        if isinstance(item, dict) and item.get("id"):
            out[item["id"]] = {k: v for k, v in item.items() if k != "id"}
    return out


# ------------------------------------------------------------- chroma key
def detect_chroma(img):
    """Colore di sfondo stimato dai 4 angoli (mediana per canale)."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    k = max(2, min(h, w) // 40)
    corners = np.concatenate([
        arr[:k, :k].reshape(-1, 3), arr[:k, -k:].reshape(-1, 3),
        arr[-k:, :k].reshape(-1, 3), arr[-k:, -k:].reshape(-1, 3)])
    return tuple(int(round(v)) for v in np.median(corners, axis=0))


def chroma_key(img, chroma=None, inner=0.10, outer=0.32, despill=0.9,
               feather=1.0):
    """Rimuove lo sfondo solido: alpha da distanza colore + despill + feather.

    inner/outer: distanza colore normalizzata (0..1) sotto cui il pixel e'
    sfondo certo / sopra cui e' soggetto certo; in mezzo alpha morbida.
    """
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    chroma = np.array(chroma or detect_chroma(img), dtype=np.float32)
    dist = np.sqrt(((rgb - chroma) ** 2).mean(axis=2)) / 255.0
    u = np.clip((dist - inner) / max(1e-6, outer - inner), 0.0, 1.0)
    alpha = u * u * (3 - 2 * u)  # smoothstep
    # Despill: canali "alti" del chroma ridotti verso i canali "bassi",
    # pesato per vicinanza al chroma (i colori lontani non vengono toccati).
    high = [i for i in range(3) if chroma[i] > 160]
    low = [i for i in range(3) if chroma[i] < 96]
    if high and low and despill > 0:
        spill = rgb[:, :, high].min(axis=2) - rgb[:, :, low].max(axis=2)
        weight = np.clip((outer - dist) / outer, 0.0, 1.0) * despill
        cut = np.clip(spill, 0, None) * weight
        for i in high:
            rgb[:, :, i] = np.clip(rgb[:, :, i] - cut, 0, 255)
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    result = Image.fromarray(out, "RGBA")
    if feather and feather > 0:
        a = result.split()[3].filter(ImageFilter.GaussianBlur(feather))
        result.putalpha(a)
    return result


def _label_components(mask):
    """Etichette componenti connesse (8-conn.) via run-length union-find."""
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    parent = [0]

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    prev = []  # (x0, x1, label) riga precedente
    for y in range(h):
        row = mask[y]
        edges = np.flatnonzero(np.diff(np.concatenate(
            ([0], row.view(np.int8), [0]))))
        cur = []
        for x0, x1 in zip(edges[0::2], edges[1::2]):
            lab = None
            for px0, px1, plab in prev:
                if px0 <= x1 and x0 <= px1:  # sovrapposizione (+1 diagonale)
                    if lab is None:
                        lab = plab
                    else:
                        union(lab, plab)
            if lab is None:
                lab = len(parent)
                parent.append(lab)
            labels[y, x0:x1] = lab
            cur.append((int(x0), int(x1), lab))
        prev = cur
    roots = np.array([find(i) for i in range(len(parent))], dtype=np.int32)
    return roots[labels]


def split_sprites(rgba, min_area=None, alpha_threshold=24, pad=4):
    """Divide un foglio gia' scontornato in sprite, ordine di lettura.

    Ritorna lista di (immagine RGBA ritagliata, bbox originale).
    """
    arr = np.asarray(rgba)
    mask = arr[:, :, 3] > alpha_threshold
    if min_area is None:
        min_area = max(200, int(mask.size * 0.0004))
    labels = _label_components(mask)
    flat = np.flatnonzero(mask)
    if flat.size == 0:
        return []
    lab = labels.ravel()[flat]
    ys, xs = np.divmod(flat, mask.shape[1])
    ids = np.unique(lab)
    boxes = []
    for cid in ids:
        sel = lab == cid
        if int(sel.sum()) < min_area:
            continue
        boxes.append((cid, int(xs[sel].min()), int(ys[sel].min()),
                      int(xs[sel].max()) + 1, int(ys[sel].max()) + 1))
    # Ordine di lettura: raggruppa per righe (sovrapposizione verticale),
    # dentro la riga da sinistra a destra.
    boxes.sort(key=lambda b: (b[2], b[1]))
    rows = []
    for box in boxes:
        placed = False
        for row in rows:
            top = min(b[2] for b in row)
            bottom = max(b[4] for b in row)
            overlap = min(bottom, box[4]) - max(top, box[2])
            if overlap > 0.4 * min(bottom - top, box[4] - box[2]):
                row.append(box)
                placed = True
                break
        if not placed:
            rows.append([box])
    ordered = [b for row in rows for b in sorted(row, key=lambda b: b[1])]
    sprites = []
    for cid, x0, y0, x1, y1 in ordered:
        crop = arr[y0:y1, x0:x1].copy()
        crop[labels[y0:y1, x0:x1] != cid, 3] = 0  # via i vicini nel bbox
        img = Image.fromarray(crop, "RGBA")
        bbox = img.split()[3].getbbox()
        if bbox:
            img = img.crop(bbox)
        if pad:
            padded = Image.new("RGBA", (img.width + 2 * pad,
                                        img.height + 2 * pad), (0, 0, 0, 0))
            padded.alpha_composite(img, (pad, pad))
            img = padded
        sprites.append((img, (x0, y0, x1, y1)))
    return sprites


def make_assets(sheet_path, out_dir, character, pose_names=None, chroma=None,
                inner=0.10, outer=0.32, despill=0.9, feather=1.0,
                min_area=None):
    """Foglio chroma -> sprite PNG + manifest aggiornato in out_dir."""
    out_dir = Path(out_dir).expanduser()
    char_dir = out_dir / character
    char_dir.mkdir(parents=True, exist_ok=True)
    sheet = Image.open(sheet_path)
    keyed = chroma_key(sheet, chroma=chroma, inner=inner, outer=outer,
                       despill=despill, feather=feather)
    sprites = split_sprites(keyed, min_area=min_area)
    if not sprites:
        raise ValueError("nessuno sprite trovato: controlla chroma/soglie")
    names = list(pose_names or [])
    poses = {}
    for i, (img, _bbox) in enumerate(sprites):
        name = names[i] if i < len(names) else f"pose{i + 1}"
        rel = f"{character}/{name}.png"
        img.save(out_dir / rel)
        poses[name] = rel
    manifest_path = out_dir / "manifest.json"
    data = {"version": 1, "characters": {}, "backgrounds": {}}
    if manifest_path.is_file():
        data.update(json.loads(manifest_path.read_text(encoding="utf-8")))
    chars = _index_by_id(data.get("characters", {}))
    entry = chars.get(character, {"anchor": [0.5, 1.0]})
    entry.setdefault("anchor", [0.5, 1.0])
    entry["poses"] = {**entry.get("poses", {}), **poses}
    chars[character] = entry
    data["characters"] = chars
    data["backgrounds"] = _index_by_id(data.get("backgrounds", {}))
    manifest_path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                             encoding="utf-8")
    return {"character": character, "poses": poses,
            "manifest": str(manifest_path),
            "chroma": list(chroma or detect_chroma(sheet))}


def add_plate(image_path, out_dir, background, layer):
    """Registra un plate di sfondo (far/mid/near) nel manifest."""
    if layer not in LAYER_PARALLAX:
        raise ValueError(f"layer non valido: {layer} (far|mid|near)")
    out_dir = Path(out_dir).expanduser()
    (out_dir / background).mkdir(parents=True, exist_ok=True)
    rel = f"{background}/{layer}.png"
    Image.open(image_path).convert("RGBA").save(out_dir / rel)
    manifest_path = out_dir / "manifest.json"
    data = {"version": 1, "characters": {}, "backgrounds": {}}
    if manifest_path.is_file():
        data.update(json.loads(manifest_path.read_text(encoding="utf-8")))
    bgs = _index_by_id(data.get("backgrounds", {}))
    bgs.setdefault(background, {})[layer] = rel
    data["backgrounds"] = bgs
    data["characters"] = _index_by_id(data.get("characters", {}))
    manifest_path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                             encoding="utf-8")
    return {"background": background, "layer": layer, "file": rel,
            "manifest": str(manifest_path)}


# ------------------------------------------------- fallback procedurale
# Forme semplici ma "dipinte" (contorno inchiostro, blush, luce negli occhi)
# solo per demo/test senza asset: NON e' il livello Disney, e' un segnaposto
# onesto finche' non arrivano i cutout veri.
def _lerp_color(a, b, u):
    return tuple(int(round(a[i] + (b[i] - a[i]) * u)) for i in range(3))


def procedural_plate(width, height, layer="mid"):
    """Plate AION ARENA procedurale (far/mid/near), piu' largo del frame."""
    w, h = int(width * 1.35), int(height * 1.15)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    ink = PALETTE["inchiostro"]
    if layer == "far":
        for y in range(h):
            u = y / max(1, h - 1)
            c = _lerp_color(PALETTE["azzurro"], PALETTE["rosa"],
                            min(1.0, u * 1.6)) if u < 0.62 else \
                _lerp_color(PALETTE["rosa"], PALETTE["viola"], (u - 0.62) / 0.38)
            d.line([(0, y), (w, y)], fill=c + (255,))
        sx, sy, sr = int(w * 0.78), int(h * 0.20), int(h * 0.11)
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr],
                  fill=PALETTE["giallo_sole"] + (255,))
        for i in range(5):  # archi arena
            x = int(w * (0.06 + i * 0.22))
            d.rounded_rectangle([x, int(h * 0.30), x + int(w * 0.13),
                                 int(h * 0.78)], radius=int(h * 0.06),
                                fill=(80, 40, 140, 150))
    elif layer == "mid":
        floor_y = int(h * 0.72)
        d.rectangle([0, floor_y, w, h], fill=(255, 226, 150, 255))
        d.ellipse([int(w * 0.12), int(h * 0.74), int(w * 0.88), int(h * 1.02)],
                  outline=PALETTE["viola"] + (255,), width=max(3, h // 90))
        rng = np.random.default_rng(7)
        for _ in range(260):  # pubblico puntinato
            x, y = rng.uniform(0, w), rng.uniform(h * 0.52, h * 0.70)
            c = [PALETTE[k] for k in ("rosa", "viola", "giallo_sole",
                                      "azzurro")][int(rng.integers(4))]
            r = max(2, int(h * 0.008))
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (220,))
        for i, key in enumerate(("rosa", "giallo_sole", "azzurro", "rosa")):
            x = int(w * (0.14 + i * 0.24))  # stendardi
            d.polygon([(x, int(h * 0.10)), (x + int(w * 0.07), int(h * 0.10)),
                       (x + int(w * 0.035), int(h * 0.30))],
                      fill=PALETTE[key] + (255,), outline=ink + (255,))
    else:  # near: pilastri laterali + coriandoli, centro libero
        for x in (0, int(w * 0.93)):
            d.rounded_rectangle([x, int(h * 0.05), x + int(w * 0.07), h],
                                radius=int(w * 0.02),
                                fill=PALETTE["viola"] + (235,),
                                outline=ink + (255,), width=max(2, h // 160))
        rng = np.random.default_rng(11)
        for _ in range(70):
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.5)
            c = [PALETTE[k] for k in ("rosa", "giallo_sole",
                                      "azzurro")][int(rng.integers(3))]
            r = max(2, int(h * 0.006))
            d.rectangle([x - r, y - r // 2, x + r, y + r // 2],
                        fill=c + (200,))
    return img


def procedural_sprite(char_id, pose="idle", size=560):
    """Personaggio segnaposto riconoscibile: aion/criceto/papera/cavernicolo."""
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    ink = PALETTE["inchiostro"] + (255,)
    lw = max(4, s // 90)
    cid = str(char_id).lower()
    ko = pose in ("ko", "hit")
    happy = pose in ("victory", "jump")
    run = pose.startswith("run")
    cx = s // 2

    def eye(x, y, r):
        if ko:
            d.line([(x - r, y - r), (x + r, y + r)], fill=ink, width=lw)
            d.line([(x - r, y + r), (x + r, y - r)], fill=ink, width=lw)
        elif happy:
            d.arc([x - r, y - r // 2, x + r, y + r], 180, 360,
                  fill=ink, width=lw)
        else:
            d.ellipse([x - r, y - int(r * 1.25), x + r, y + int(r * 1.25)],
                      fill=(255, 255, 255, 255), outline=ink, width=lw // 2)
            d.ellipse([x - r // 2, y - r // 2, x + r // 2, y + r // 2],
                      fill=ink)
            d.ellipse([x - r // 4, y - r // 2, x + r // 6, y - r // 8],
                      fill=(255, 255, 255, 255))

    def blush(x, y, r):
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2],
                  fill=PALETTE["rosa"] + (110,))

    leg = int(s * 0.06) if run else 0
    if "papera" in cid or "duck" in cid:
        body, belly = PALETTE["giallo_sole"], (255, 243, 180)
        d.ellipse([cx - s * .30, s * .42, cx + s * .30, s * .92],
                   fill=body + (255,), outline=ink, width=lw)
        d.ellipse([cx - s * .18, s * .58, cx + s * .18, s * .90],
                   fill=belly + (255,))
        d.ellipse([cx - s * .22, s * .08, cx + s * .22, s * .52],
                   fill=body + (255,), outline=ink, width=lw)
        d.ellipse([cx - s * .16, s * .34, cx + s * .20, s * .46],
                   fill=(255, 140, 0, 255), outline=ink, width=lw)  # becco
        wing = -s * .10 if pose in ("jump", "victory") else s * .04
        d.ellipse([cx - s * .34, s * .50 + wing, cx - s * .12, s * .76 + wing],
                  fill=(240, 190, 20, 255), outline=ink, width=lw)
        eye(cx - s * .09, s * .26, int(s * .045))
        eye(cx + s * .09, s * .26, int(s * .045))
        blush(cx - s * .17, s * .36, int(s * .05))
        blush(cx + s * .17, s * .36, int(s * .05))
        for dx in (-1, 1):
            d.ellipse([cx + dx * s * .13 - s * .07 + dx * leg, s * .90,
                       cx + dx * s * .13 + s * .07 + dx * leg, s * .97],
                      fill=(255, 140, 0, 255), outline=ink, width=lw // 2)
    elif "criceto" in cid or "hamster" in cid:
        body, belly = (240, 170, 90), (255, 238, 210)
        for dx in (-1, 1):  # orecchie tonde
            d.ellipse([cx + dx * s * .20 - s * .10, s * .06,
                       cx + dx * s * .20 + s * .10, s * .26],
                      fill=body + (255,), outline=ink, width=lw)
            d.ellipse([cx + dx * s * .20 - s * .05, s * .11,
                       cx + dx * s * .20 + s * .05, s * .21],
                      fill=PALETTE["rosa"] + (255,))
        d.ellipse([cx - s * .32, s * .16, cx + s * .32, s * .94],
                   fill=body + (255,), outline=ink, width=lw)
        d.ellipse([cx - s * .20, s * .52, cx + s * .20, s * .92],
                   fill=belly + (255,))
        eye(cx - s * .12, s * .40, int(s * .05))
        eye(cx + s * .12, s * .40, int(s * .05))
        d.ellipse([cx - s * .035, s * .48, cx + s * .035, s * .53],
                  fill=PALETTE["rosa"] + (255,), outline=ink, width=lw // 2)
        d.rectangle([cx - s * .045, s * .55, cx + s * .045, s * .63],
                    fill=(255, 255, 255, 255), outline=ink, width=lw // 2)
        blush(cx - s * .23, s * .52, int(s * .065))
        blush(cx + s * .23, s * .52, int(s * .065))
        for dx in (-1, 1):
            d.ellipse([cx + dx * s * .16 - s * .08 + dx * leg, s * .90,
                       cx + dx * s * .16 + s * .08 + dx * leg, s * .97],
                      fill=PALETTE["rosa"] + (255,), outline=ink, width=lw // 2)
    elif "aion" in cid:
        # Criniera leone rosa/viola, muso squalo azzurro, smoking, dente oro,
        # cravatta gazzella gialla: identita' AION in forma segnaposto.
        for i in range(12):
            a = i / 12 * 2 * math.pi
            x, y = cx + math.cos(a) * s * .24, s * .34 + math.sin(a) * s * .24
            c = PALETTE["rosa"] if i % 2 else PALETTE["viola"]
            d.ellipse([x - s * .11, y - s * .11, x + s * .11, y + s * .11],
                      fill=c + (255,), outline=ink, width=lw // 2)
        d.polygon([(cx - s * .20, s * .62), (cx + s * .20, s * .62),
                   (cx + s * .26, s * .96), (cx - s * .26, s * .96)],
                  fill=(30, 26, 48, 255), outline=ink)  # smoking
        d.polygon([(cx - s * .09, s * .62), (cx + s * .09, s * .62),
                   (cx, s * .86)], fill=(255, 255, 255, 255))
        d.polygon([(cx, s * .64), (cx - s * .045, s * .72),
                   (cx, s * .90), (cx + s * .045, s * .72)],
                  fill=PALETTE["giallo_sole"] + (255,), outline=ink,
                  width=lw // 2)  # cravatta
        d.ellipse([cx - s * .20, s * .14, cx + s * .20, s * .58],
                  fill=(170, 220, 245, 255), outline=ink, width=lw)  # muso
        d.polygon([(cx, s * .06), (cx - s * .07, s * .20),
                   (cx + s * .07, s * .20)],
                  fill=PALETTE["azzurro"] + (255,), outline=ink)  # pinna
        eye(cx - s * .09, s * .32, int(s * .04))
        eye(cx + s * .09, s * .32, int(s * .04))
        d.arc([cx - s * .13, s * .36, cx + s * .13, s * .56], 15, 165,
              fill=ink, width=lw)
        d.polygon([(cx + s * .05, s * .50), (cx + s * .10, s * .50),
                   (cx + s * .075, s * .57)],
                  fill=PALETTE["giallo_sole"] + (255,), outline=ink,
                  width=lw // 2)  # dente d'oro
        blush(cx - s * .16, s * .44, int(s * .045))
        blush(cx + s * .16, s * .44, int(s * .045))
    elif "cavern" in cid:
        d.ellipse([cx - s * .26, s * .44, cx + s * .26, s * .96],
                  fill=(150, 95, 55, 255), outline=ink, width=lw)  # pelliccia
        d.ellipse([cx - s * .20, s * .10, cx + s * .20, s * .52],
                  fill=(255, 205, 160, 255), outline=ink, width=lw)
        d.pieslice([cx - s * .22, s * .04, cx + s * .22, s * .40], 180, 360,
                   fill=(70, 45, 25, 255), outline=ink, width=lw)
        eye(cx - s * .09, s * .32, int(s * .04))
        eye(cx + s * .09, s * .32, int(s * .04))
        d.arc([cx - s * .08, s * .36, cx + s * .08, s * .50], 20, 160,
              fill=ink, width=lw)
        blush(cx - s * .15, s * .42, int(s * .05))
        blush(cx + s * .15, s * .42, int(s * .05))
    else:  # mostro generico viola
        d.ellipse([cx - s * .30, s * .18, cx + s * .30, s * .94],
                   fill=PALETTE["viola"] + (255,), outline=ink, width=lw)
        for dx in (-1, 1):
            d.polygon([(cx + dx * s * .16, s * .22), (cx + dx * s * .26,
                       s * .04), (cx + dx * s * .28, s * .26)],
                      fill=PALETTE["giallo_sole"] + (255,), outline=ink)
        eye(cx - s * .11, s * .42, int(s * .055))
        eye(cx + s * .11, s * .42, int(s * .055))
        d.arc([cx - s * .14, s * .48, cx + s * .14, s * .70], 15, 165,
              fill=(255, 255, 255, 255), width=lw)
        blush(cx - s * .22, s * .56, int(s * .06))
        blush(cx + s * .22, s * .56, int(s * .06))
    return img


# ------------------------------------------------------- timeline / camera
def sample_timeline(keys, t):
    """Stato personaggio al tempo t da keyframe pose-to-pose.

    Chiave: {t, pose, x, y (frazioni frame, y=ancora a terra), scale, rot,
    squash, arc (altezza arco in frazioni), ease (curva verso la prossima),
    blend (secondi di dissolvenza posa prima della prossima chiave)}.
    Ritorna dict con pose, pose_next, blend_u, x, y, scale, rot, squash.
    """
    if not keys:
        raise ValueError("timeline vuota")
    keys = sorted(keys, key=lambda k: float(k.get("t", 0)))
    t = float(t)
    if t <= float(keys[0].get("t", 0)):
        k = keys[0]
        return _key_state(k, k.get("pose", "idle"), None, 0.0)
    if t >= float(keys[-1].get("t", 0)):
        k = keys[-1]
        state = _key_state(k, k.get("pose", "idle"), None, 0.0)
        state["squash"] += settle_impulse(t - float(k.get("t", 0)))
        return state
    for a, b in zip(keys, keys[1:]):
        ta, tb = float(a.get("t", 0)), float(b.get("t", 0))
        if ta <= t < tb:
            u_raw = (t - ta) / max(1e-9, tb - ta)
            u = get_easing(a.get("ease", "in_out"))(u_raw)
            arc = float(a.get("arc", b.get("arc", 0)) or 0)
            state = {
                "pose": a.get("pose", "idle"),
                "pose_next": b.get("pose", "idle"),
                "x": _mix(a.get("x", 0.5), b.get("x", 0.5), u),
                "y": _mix(a.get("y", 0.86), b.get("y", 0.86), u)
                     - arc * 4 * u_raw * (1 - u_raw),
                "scale": _mix(a.get("scale", 1.0), b.get("scale", 1.0), u),
                "rot": _mix(a.get("rot", 0.0), b.get("rot", 0.0), u),
                "squash": _mix(a.get("squash", 0.0), b.get("squash", 0.0), u)
                          + settle_impulse(t - ta) if ta > 0 else
                          _mix(a.get("squash", 0.0), b.get("squash", 0.0), u),
                "blend_u": 0.0,
            }
            blend = float(a.get("blend", 0.0) or 0)
            if blend > 0 and state["pose"] != state["pose_next"]:
                state["blend_u"] = _clamp01((t - (tb - blend)) / blend)
            return state
    raise AssertionError("irraggiungibile")


def _mix(a, b, u):
    return float(a) + (float(b) - float(a)) * u


def _key_state(k, pose, pose_next, blend_u):
    return {"pose": pose, "pose_next": pose_next, "blend_u": blend_u,
            "x": float(k.get("x", 0.5)), "y": float(k.get("y", 0.86)),
            "scale": float(k.get("scale", 1.0)),
            "rot": float(k.get("rot", 0.0)),
            "squash": float(k.get("squash", 0.0))}


class SpringCamera:
    """Camera pan/zoom inseguita da molla smorzata (niente scatti)."""

    def __init__(self, x=0.0, y=0.0, zoom=1.0, stiffness=28.0, damping=None):
        self.pos = np.array([x, y, zoom], dtype=float)
        self.vel = np.zeros(3)
        self.k = float(stiffness)
        self.c = float(damping) if damping is not None \
            else 2 * math.sqrt(self.k) * 0.92  # quasi criticamente smorzata

    def step(self, dt, target):
        target = np.asarray(target, dtype=float)
        # Integrazione semi-implicita a sottosteppi stabili.
        steps = max(1, int(dt / (1 / 240)) + 1)
        h = dt / steps
        for _ in range(steps):
            acc = self.k * (target - self.pos) - self.c * self.vel
            self.vel += acc * h
            self.pos += self.vel * h
        return tuple(self.pos)


def sample_camera_keys(keys, t):
    if not keys:
        return (0.0, 0.0, 1.0)
    keys = sorted(keys, key=lambda k: float(k.get("t", 0)))
    if t <= float(keys[0].get("t", 0)):
        k = keys[0]
        return (float(k.get("x", 0)), float(k.get("y", 0)),
                float(k.get("zoom", 1.0)))
    for a, b in zip(keys, keys[1:]):
        ta, tb = float(a.get("t", 0)), float(b.get("t", 0))
        if ta <= t < tb:
            u = get_easing(a.get("ease", "in_out"))((t - ta) / (tb - ta))
            return tuple(_mix(a.get(f, d), b.get(f, d), u)
                         for f, d in (("x", 0), ("y", 0), ("zoom", 1.0)))
    k = keys[-1]
    return (float(k.get("x", 0)), float(k.get("y", 0)),
            float(k.get("zoom", 1.0)))


# ---------------------------------------------------------------- renderer
def _cover(img, w, h):
    """Copertura w x h: prima crop all'aspect, poi resize (niente giganti)."""
    target = w / h
    if img.width / img.height > target:
        cw = int(img.height * target)
        x = (img.width - cw) // 2
        img = img.crop((x, 0, x + cw, img.height))
    else:
        ch = int(img.width / target)
        y = (img.height - ch) // 2
        img = img.crop((0, y, img.width, y + ch))
    return img.resize((w, h), Image.LANCZOS)


_PLATE_CACHE = {}


def _draw_plate(canvas, plate, cam, factor):
    """Plate con parallasse: offset e zoom pesati dal fattore di profondita'."""
    w, h = canvas.size
    cam_x, cam_y, zoom = cam
    layer_zoom = 1.0 + (zoom - 1.0) * factor
    pw = int(w * 1.35 * layer_zoom) // 16 * 16
    ph = int(h * 1.18 * layer_zoom) // 16 * 16
    key = (id(plate), pw, ph)
    img = _PLATE_CACHE.get(key)
    if img is None:
        if len(_PLATE_CACHE) > 24:
            _PLATE_CACHE.clear()
        img = _PLATE_CACHE[key] = _cover(plate, pw, ph)
    ox = int((w - pw) / 2 - cam_x * w * factor)
    oy = int((h - ph) / 2 - cam_y * h * factor)
    canvas.alpha_composite(img, (ox, oy))


def _rim_and_glow(sprite, rim_color, glow_color):
    alpha = sprite.split()[3]
    out = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    if glow_color:
        glow = Image.new("RGBA", sprite.size, glow_color + (0,))
        glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(14))
                      .point(lambda v: int(v * 0.55)))
        out.alpha_composite(glow)
    out.alpha_composite(sprite)
    if rim_color:
        eroded = alpha.filter(ImageFilter.MinFilter(7))
        edge = np.asarray(alpha).astype(int) - np.asarray(eroded).astype(int)
        rim = Image.new("RGBA", sprite.size, rim_color + (0,))
        rim.putalpha(Image.fromarray(np.clip(edge, 0, 255).astype(np.uint8))
                     .filter(ImageFilter.GaussianBlur(1.2)))
        # Luce da alto-sinistra: sposta il rim verso la sorgente.
        shifted = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
        shifted.alpha_composite(rim, (-3, -3))
        out.alpha_composite(shifted)
    return out


def _transform_sprite(sprite, target_h, squash, rot, flip):
    sx, sy = squash_factors(squash)
    h = max(2, int(round(target_h * sy)))
    w = max(2, int(round(sprite.width * (target_h / sprite.height) * sx)))
    img = sprite.resize((w, h), Image.LANCZOS)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    return img


class PaintedRenderer:
    """Compone una scena JSON: plate parallasse + pupazzi sprite."""

    def __init__(self, scene, library=None):
        self.scene = scene
        self.library = library or AssetLibrary(scene.get("assets"))
        self.w = int(scene.get("width", 1280))
        self.h = int(scene.get("height", 720))
        self.fps = float(scene.get("fps", 30))
        self.duration = float(scene.get("duration", 3.0))
        self._plates = {}
        self._sprites = {}
        cam_keys = scene.get("camera", {}).get("keys", []) \
            if isinstance(scene.get("camera"), dict) else []
        self.cam_keys = cam_keys
        start = sample_camera_keys(cam_keys, 0)
        self.camera = SpringCamera(*start)
        self._cam_t = 0.0

    # -- sorgenti con fallback procedurale
    def plate(self, layer):
        if layer not in self._plates:
            bg = self.scene.get("background", {})
            img = None
            if isinstance(bg, dict) and bg.get("name"):
                img = self.library.plate(bg["name"], layer)
            if img is None and isinstance(bg, dict) and bg.get(layer):
                img = Image.open(bg[layer]).convert("RGBA")
            if img is None and layer != "near":
                img = procedural_plate(self.w, self.h, layer)
            if img is None and isinstance(bg, dict) and bg.get("procedural_near"):
                img = procedural_plate(self.w, self.h, layer)
            self._plates[layer] = img
        return self._plates[layer]

    def sprite(self, char_id, pose):
        key = (char_id, pose)
        if key not in self._sprites:
            img = self.library.sprite(char_id, pose)
            if img is None:
                img = procedural_sprite(char_id, pose)
            self._sprites[key] = img
        return self._sprites[key]

    def camera_at(self, t):
        """Avanza la molla fino a t (chiamare con t crescente)."""
        if t < self._cam_t:  # riavvolgi: riparti dallo stato iniziale
            self.camera = SpringCamera(*sample_camera_keys(self.cam_keys, 0))
            self._cam_t = 0.0
        dt = t - self._cam_t
        if dt > 0:
            steps = max(1, int(dt * self.fps) + 1)
            for i in range(1, steps + 1):
                tt = self._cam_t + dt * i / steps
                self.camera.step(dt / steps,
                                 sample_camera_keys(self.cam_keys, tt))
            self._cam_t = t
        return tuple(self.camera.pos)

    def frame(self, t):
        cam = self.camera_at(t)
        canvas = Image.new("RGBA", (self.w, self.h),
                           PALETTE["viola"] + (255,))
        for layer in ("far", "mid"):
            plate = self.plate(layer)
            if plate is not None:
                _draw_plate(canvas, plate, cam, LAYER_PARALLAX[layer])
        chars = []
        for spec in self.scene.get("characters", []):
            state = sample_timeline(spec["timeline"], t)
            # Bob secondario + sway: vita anche nelle pose tenute.
            bob = spec.get("bob", {})
            if bob:
                phase = float(bob.get("phase", 0))
                freq = float(bob.get("freq", 2.2))
                state["y"] -= abs(math.sin(t * freq * math.pi + phase)) \
                    * float(bob.get("amp", 0.008))
                state["rot"] += math.sin(t * freq * math.pi + phase) \
                    * float(bob.get("sway", 1.2))
            chars.append((state["y"], spec, state))
        for _y, spec, state in sorted(chars, key=lambda c: c[0]):
            self._draw_character(canvas, spec, state, cam, t)
        near = self.plate("near")
        if near is not None:
            _draw_plate(canvas, near, cam, LAYER_PARALLAX["near"])
        return canvas.convert("RGB")

    def _draw_character(self, canvas, spec, state, cam, t):
        char_id = spec.get("id") or spec.get("character", "mostro")
        cam_x, cam_y, zoom = cam
        height_frac = float(spec.get("height", 0.55)) * state["scale"] * zoom
        target_h = height_frac * self.h
        # Posizione mondo -> schermo (camera sposta il mondo in opposto).
        cx = (state["x"] - cam_x) * self.w
        ground_y = float(spec.get("ground_y", 0.86))
        anchor_y = (state["y"] - cam_y) * self.h
        sprite = self.sprite(char_id, state["pose"])
        if state.get("blend_u", 0) > 0 and state.get("pose_next"):
            nxt = self.sprite(char_id, state["pose_next"])
            base = _transform_sprite(sprite, target_h, state["squash"],
                                     state["rot"], spec.get("flip", False))
            over = _transform_sprite(nxt, target_h, state["squash"],
                                     state["rot"], spec.get("flip", False))
            # Ombra prima del blend, poi dissolvenza pose-to-pose.
            self._shadow(canvas, spec, cx, ground_y, cam_y, base.width,
                         state["y"])
            for img, alpha_scale in ((base, 1 - state["blend_u"]),
                                     (over, state["blend_u"])):
                if alpha_scale <= 0:
                    continue
                faded = img.copy()
                faded.putalpha(faded.split()[3].point(
                    lambda v, s=alpha_scale: int(v * s)))
                self._paste(canvas, faded, cx, anchor_y)
            return
        img = _transform_sprite(sprite, target_h, state["squash"],
                                state["rot"], spec.get("flip", False))
        rim = spec.get("rim")
        glow = spec.get("glow")
        if rim or glow:
            pad = 24
            padded = Image.new("RGBA", (img.width + 2 * pad,
                                        img.height + 2 * pad), (0, 0, 0, 0))
            padded.alpha_composite(img, (pad, pad))
            img = _rim_and_glow(
                padded,
                tuple(rim) if isinstance(rim, (list, tuple))
                else PALETTE["azzurro"] if rim else None,
                tuple(glow) if isinstance(glow, (list, tuple))
                else PALETTE["rosa"] if glow else None)
        self._shadow(canvas, spec, cx, ground_y, cam_y, img.width, state["y"])
        self._paste(canvas, img, cx, anchor_y)

    def _paste(self, canvas, img, cx, anchor_y):
        ax, ay = 0.5, 1.0
        canvas.alpha_composite(img, (int(round(cx - ax * img.width)),
                                     int(round(anchor_y - ay * img.height))))

    def _shadow(self, canvas, spec, cx, ground_y, cam_y, sprite_w, char_y):
        if spec.get("shadow", True) is False:
            return
        elevation = max(0.0, ground_y - char_y)
        shrink = max(0.35, 1.0 - elevation * 1.6)
        sw = int(sprite_w * 0.78 * shrink)
        sh = max(4, int(sw * 0.16))
        alpha = int(120 * shrink)
        shadow = Image.new("RGBA", (sw, sh), (43, 24, 74, 0))
        d = ImageDraw.Draw(shadow)
        d.ellipse([0, 0, sw - 1, sh - 1], fill=(43, 24, 74, alpha))
        shadow = shadow.filter(ImageFilter.GaussianBlur(max(2, sh // 3)))
        gy = (ground_y - cam_y) * self.h
        canvas.alpha_composite(shadow, (int(cx - sw / 2), int(gy - sh / 2)))

    def frames(self):
        """Generatore frame RGB; motion blur = media di sotto-frame."""
        total = max(1, int(round(self.duration * self.fps)))
        sub = int(self.scene.get("motion_blur", 0) or 0)
        for i in range(total):
            t = i / self.fps
            if sub > 1:
                acc = None
                for j in range(sub):
                    tt = t + (j - (sub - 1) / 2) / (self.fps * sub)
                    arr = np.asarray(self.frame(max(0.0, tt))).astype(np.float32)
                    acc = arr if acc is None else acc + arr
                yield Image.fromarray((acc / sub).astype(np.uint8), "RGB")
            else:
                yield self.frame(t)


def render_scene(scene, out_path, library=None):
    """Renderizza la scena in MP4 (pipe ffmpeg, libx264, yuv420p)."""
    renderer = PaintedRenderer(scene, library)
    out_path = Path(out_path).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{renderer.w}x{renderer.h}", "-r", str(renderer.fps),
           "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "18", "-preset", "medium", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    count = 0
    try:
        for frame in renderer.frames():
            proc.stdin.write(frame.tobytes())
            count += 1
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg fallito: {err[-800:]}")
    return {"out": str(out_path), "frames": count, "fps": renderer.fps,
            "width": renderer.w, "height": renderer.h,
            "duration": renderer.duration}


def demo_scene(width=960, height=540, duration=3.0, fps=30):
    """Demo: criceto vs papera in arena, AION presenta. Asset veri se ci sono."""
    return {
        "width": width, "height": height, "fps": fps, "duration": duration,
        "background": {"name": "arena", "procedural_near": True},
        "motion_blur": 0,
        "camera": {"keys": [
            {"t": 0, "x": -0.03, "y": 0, "zoom": 1.0, "ease": "in_out"},
            {"t": duration * 0.55, "x": 0.03, "y": -0.01, "zoom": 1.10,
             "ease": "in_out"},
            {"t": duration, "x": 0.0, "y": 0, "zoom": 1.04}]},
        "characters": [
            {"id": "aion", "height": 0.62, "ground_y": 0.88, "rim": True,
             "bob": {"amp": 0.006, "freq": 1.6},
             "timeline": [
                 {"t": 0, "pose": "idle", "x": 0.50, "y": 0.88,
                  "ease": "anticipate_overshoot", "blend": 0.12},
                 {"t": duration * 0.4, "pose": "victory", "x": 0.50,
                  "y": 0.80, "arc": 0.05, "squash": -0.08,
                  "ease": "overshoot", "blend": 0.12},
                 {"t": duration * 0.62, "pose": "idle", "x": 0.50,
                  "y": 0.88, "squash": 0.14, "ease": "in_out"},
                 {"t": duration, "pose": "idle", "x": 0.50, "y": 0.88}]},
            {"id": "hamster", "height": 0.40, "ground_y": 0.90,
             "bob": {"amp": 0.012, "freq": 3.2, "phase": 0.5},
             "timeline": [
                 {"t": 0, "pose": "run1", "x": 0.08, "y": 0.90,
                  "ease": "in_out", "blend": 0.08},
                 {"t": duration * 0.5, "pose": "run2", "x": 0.34, "y": 0.90,
                  "ease": "anticipate_overshoot", "blend": 0.08},
                 {"t": duration * 0.78, "pose": "jump", "x": 0.40,
                  "y": 0.90, "arc": 0.16, "squash": -0.10,
                  "ease": "overshoot", "blend": 0.10},
                 {"t": duration, "pose": "victory", "x": 0.40, "y": 0.90,
                  "squash": 0.10}]},
            {"id": "duck", "height": 0.44, "ground_y": 0.90, "flip": True,
             "bob": {"amp": 0.010, "freq": 2.8, "phase": 2.0},
             "timeline": [
                 {"t": 0, "pose": "run1", "x": 0.92, "y": 0.90,
                  "ease": "in_out", "blend": 0.08},
                 {"t": duration * 0.5, "pose": "run2", "x": 0.66, "y": 0.90,
                  "ease": "anticipate_overshoot", "blend": 0.08},
                 {"t": duration * 0.78, "pose": "jump", "x": 0.60,
                  "y": 0.90, "arc": 0.13, "squash": -0.08,
                  "ease": "overshoot", "blend": 0.10},
                 {"t": duration, "pose": "victory", "x": 0.60, "y": 0.90,
                  "squash": 0.10}]},
        ],
    }


# ---------------------------------------------------------------------- QA
def palette_identity_score(frame):
    """Frazione di pixel in palette AION (rosa/viola/giallo/azzurro)."""
    a = np.asarray(frame.convert("RGB")).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    rosa = (r > 180) & (g < 150) & (b > 90) & (r > g + 50)
    viola = (b > 90) & (r > 50) & (r < 190) & (g < 110) & (b > g + 30)
    giallo = (r > 200) & (g > 160) & (b < 140)
    azzurro = (b > 150) & (g > 110) & (r < 140)
    return float((rosa | viola | giallo | azzurro).mean())


def qa_frames(frames, sheet_path=None, cols=4):
    """Contact sheet + punteggi: non-vuoto, palette, movimento, esposizione."""
    frames = list(frames)
    if not frames:
        raise ValueError("nessun frame per QA")
    arrays = [np.asarray(f.convert("RGB")).astype(np.float32) for f in frames]
    stds = [float(a.std()) for a in arrays]
    palette = [palette_identity_score(f) for f in frames]
    motion = [float(np.abs(arrays[i] - arrays[i - 1]).mean())
              for i in range(1, len(arrays))] or [0.0]
    scores = {
        "frames": len(frames),
        "non_blank": bool(min(stds) > 8),
        "std_min": round(min(stds), 2),
        "palette_identity": round(float(np.mean(palette)), 4),
        "palette_ok": bool(np.mean(palette) > 0.08),
        "motion_mean": round(float(np.mean(motion)), 3),
        "exposure_mean": round(float(np.mean([a.mean() for a in arrays])), 1),
    }
    scores["ok"] = bool(scores["non_blank"] and scores["palette_ok"])
    if sheet_path:
        tw, th = 320, int(320 * frames[0].height / frames[0].width)
        rows = math.ceil(len(frames) / cols)
        sheet = Image.new("RGB", (cols * tw, rows * (th + 18)),
                          PALETTE["inchiostro"])
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(frames):
            x, y = (i % cols) * tw, (i // cols) * (th + 18)
            sheet.paste(f.resize((tw, th), Image.LANCZOS), (x, y))
            d.text((x + 6, y + th + 3), f"frame {i}", fill=(255, 255, 255))
        Path(sheet_path).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(sheet_path)
        scores["contact_sheet"] = str(sheet_path)
    return scores


def qa_scene(scene, sheet_path, samples=8, library=None):
    renderer = PaintedRenderer(scene, library)
    times = [renderer.duration * i / max(1, samples - 1)
             for i in range(samples)]
    return qa_frames([renderer.frame(t) for t in times], sheet_path)


def qa_video(video_path, sheet_path, samples=8):
    with tempfile.TemporaryDirectory() as tmp:
        pattern = str(Path(tmp) / "f%03d.png")
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(video_path), "-vf",
             f"fps=1,scale=480:-1", pattern],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files = sorted(Path(tmp).glob("f*.png"))[:samples]
        if not files:
            raise ValueError(f"nessun frame estratto da {video_path}")
        return qa_frames([Image.open(f).convert("RGB") for f in files],
                         sheet_path)


# --------------------------------------------------------------------- CLI
def main(argv=None):
    p = argparse.ArgumentParser(
        description="Pipeline painted 2.5D AION (sprite dipinti, zero spesa)")
    p.add_argument("--make-assets", metavar="SHEET",
                   help="foglio chroma-key -> sprite PNG + manifest")
    p.add_argument("--character", help="id personaggio per --make-assets")
    p.add_argument("--poses", help="nomi pose separati da virgola, "
                                   "in ordine di lettura")
    p.add_argument("--chroma", help="colore chroma R,G,B (default: angoli)")
    p.add_argument("--add-plate", metavar="IMG", help="registra un plate")
    p.add_argument("--background", default="arena")
    p.add_argument("--layer", default="mid", choices=list(LAYER_PARALLAX))
    p.add_argument("--assets", help="cartella asset (default env "
                                    "AION_PAINTED_ASSETS o "
                                    "~/workspace/aion-assets-painted)")
    p.add_argument("--render-scene", metavar="SCENE_JSON")
    p.add_argument("--demo", action="store_true",
                   help="scena demo (asset veri se presenti, else procedurale)")
    p.add_argument("--qa", metavar="SCENE_JSON_O_MP4")
    p.add_argument("--out", help="output MP4/PNG")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--duration", type=float, default=3.0)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--list-assets", action="store_true")
    args = p.parse_args(argv)
    assets_dir = Path(args.assets).expanduser() if args.assets \
        else default_assets_path()

    if args.list_assets:
        print(json.dumps(AssetLibrary(assets_dir).summary(), indent=2,
                         ensure_ascii=False))
        return 0
    if args.make_assets:
        if not args.character:
            p.error("--make-assets richiede --character")
        chroma = tuple(int(v) for v in args.chroma.split(",")) \
            if args.chroma else None
        result = make_assets(
            args.make_assets, assets_dir, args.character,
            pose_names=[s.strip() for s in args.poses.split(",")]
            if args.poses else None, chroma=chroma)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.add_plate:
        print(json.dumps(add_plate(args.add_plate, assets_dir,
                                   args.background, args.layer),
                         indent=2, ensure_ascii=False))
        return 0
    if args.demo:
        scene = demo_scene(args.width, args.height, args.duration, args.fps)
        result = render_scene(scene, args.out or "demo-painted.mp4",
                              AssetLibrary(assets_dir))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.render_scene:
        scene = json.loads(Path(args.render_scene).read_text("utf-8"))
        result = render_scene(scene, args.out or "scena-painted.mp4",
                              AssetLibrary(scene.get("assets", assets_dir)))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.qa:
        sheet = args.out or "qa-contact-sheet.png"
        if str(args.qa).lower().endswith((".mp4", ".mov", ".webm")):
            result = qa_video(args.qa, sheet)
        else:
            scene = json.loads(Path(args.qa).read_text("utf-8"))
            result = qa_scene(scene, sheet,
                              library=AssetLibrary(
                                  scene.get("assets", assets_dir)))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["ok"] else 1
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
