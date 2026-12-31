"""Movimento e recitazione migliori per i rig dipinti AION (zero chiavi).

- Peso/inerzia: lean (inclinazione) proporzionale alla velocita', squash
  con overshoot e settle (molla smorzata) dopo impatti e atterraggi;
- anticipazione -> azione -> recupero con curve dedicate, non lineari;
- moto secondario fisico: catene molla-massa per capelli/mantello/coda
  (approssimazione cloth/hair) che inseguono il corpo con ritardo;
- recitazione facciale: blink periodico naturale, sguardo (gaze) verso
  l'avversario/punto d'azione, sopracciglia per emozione, lip-sync da
  ampiezza audio (visemi semplificati);
- rotoscoping/riferimento: tracciamento OpenCV (Lucas-Kanade) di un clip
  di riferimento -> curva di movimento riusabile sul rig; fallback numpy
  (template matching) se OpenCV non e' installato. OpenCV e' software
  libero headless: vedi docs/sprite-dipinti.md per lo stato reale.
- parallasse camera-matched: offset per profondita' coerente col movimento
  camera dichiarato (niente scivolamento degli strati).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

INK = (27, 19, 51)


# --- Curve: anticipazione / overshoot / settle --------------------------------

def ease_out_back(k, overshoot=1.9):
    k = min(1.0, max(0.0, k))
    return 1 + (overshoot + 1) * (k - 1) ** 3 + overshoot * (k - 1) ** 2


def anticipation(k):
    """0->1->0: carica prima dell'azione (si abbassa e arretra)."""
    return math.sin(min(1.0, max(0.0, k)) * math.pi)


def settle(t_since, freq=9.0, decay=5.5):
    """Oscillazione smorzata dopo un impatto: overshoot poi assestamento."""
    if t_since < 0:
        return 0.0
    return math.exp(-decay * t_since) * math.sin(freq * t_since)


def spring_chain(n, t, drive, freq=6.0, decay=2.2, phase_step=0.55):
    """Catena molla-massa approssimata in forma chiusa (deterministica):
    ogni anello insegue il precedente con ritardo crescente. drive = spostamento
    del corpo (px o rad). Ritorna gli offset per anello."""
    out = []
    for i in range(n):
        lag = i * phase_step / freq
        out.append(drive * math.exp(-decay * lag) *
                   math.sin(freq * max(0.0, t - lag)) / max(0.35, math.sin(freq * t) or 0.35)
                   if abs(math.sin(freq * t)) > 0.05 else drive * (1 - i / max(1, n)) * 0.4)
    return out


def secondary_offsets(t, velocity, n=5, amp=14.0, freq=6.5):
    """Offset secondari (capelli/mantello/coda) da velocita' del corpo:
    inseguono con ritardo elastico, si assestano a riposo."""
    base = -velocity * amp
    return [base * math.exp(-0.32 * i) *
            (0.72 + 0.28 * math.sin(freq * t - i * 0.62)) for i in range(n)]


# --- Stato di recitazione per frame -------------------------------------------

def blink_amount(t, seed=7):
    """Blink naturale: ogni ~2.8-4.2s, chiusura 0.22s con curva morbida."""
    period = 2.8 + (seed % 5) * 0.35
    phase = (t + seed * 0.37) % period
    if phase > 0.22:
        return 0.0
    return math.sin(phase / 0.22 * math.pi)


def gaze_at(t, target_dx=1.0, mood="pronto"):
    """Sguardo: agganciato all'avversario in attacco, vagante a riposo,
    verso il basso se colpito/KO."""
    if mood in ("attacco",):
        return (max(-1.0, min(1.0, target_dx)), 0.05)
    if mood in ("colpito", "ko"):
        return (0.25 * target_dx, 0.75)
    if mood == "vittoria":
        return (0.3 * target_dx, -0.55)
    return (0.55 * target_dx + 0.3 * math.sin(t * 0.9),
            0.18 * math.sin(t * 1.3 + 1.0))


def viseme(amplitude):
    """Lip-sync semplificato da ampiezza 0..1 -> (apertura, larghezza)."""
    a = min(1.0, max(0.0, amplitude))
    if a < 0.08:
        return (0.0, 0.55)
    if a < 0.35:
        return (0.35, 0.8)
    if a < 0.7:
        return (0.7, 0.95)
    return (1.0, 0.72)  # urlo: bocca tonda e aperta


def acting_state(t, mood="pronto", velocity=0.0, impact_age=None, seed=7,
                 target_dx=1.0, voice_amp=0.0, anticipation_k=0.0):
    """Stato completo per un frame: peso, inerzia, settle, viso, secondari.

    velocity: px/s normalizzati (1 = affondo pieno). impact_age: secondi
    dall'ultimo impatto (None = nessuno)."""
    lean = max(-9.0, min(9.0, velocity * 7.5))          # inerzia in avanti
    squash_y = 1.0 - 0.055 * anticipation(anticipation_k)
    squash_x = 1.0 + 0.04 * anticipation(anticipation_k)
    if impact_age is not None:
        s = settle(impact_age)
        squash_y += -0.10 * s
        squash_x += 0.07 * s
        lean += -3.2 * s
    breath = math.sin(t * 2.3 + seed) if mood in ("pronto", "vittoria") else 0.0
    squash_y *= 1 + breath * 0.012
    return {
        "lean_deg": lean,
        "squash": (squash_x, squash_y),
        "bob_px": breath * 2.2,
        "blink": blink_amount(t, seed),
        "gaze": gaze_at(t, target_dx, mood),
        "mouth": viseme(voice_amp),
        "secondary": secondary_offsets(t, velocity),
        "brow_lift": {"vittoria": -0.6, "attacco": 0.8, "colpito": 0.4,
                      "ko": 0.2}.get(mood, 0.0),
    }


def apply_acting(sprite, state):
    """Applica lean/squash/bob allo sprite (pivot ai piedi: il peso si
    legge dal contatto col suolo, non dal centro)."""
    img = sprite
    sx, sy = state["squash"]
    if abs(sx - 1) > 0.004 or abs(sy - 1) > 0.004:
        img = img.resize((max(8, int(img.width * sx)),
                          max(8, int(img.height * sy))), Image.LANCZOS)
    if abs(state["lean_deg"]) > 0.15:
        img = img.rotate(state["lean_deg"], resample=Image.BICUBIC,
                         center=(img.width / 2, img.height * 0.94))
    return img


def draw_secondary(sprite, fid, state, anchor, color, kind="capelli"):
    """Strisce secondarie (ciocche/mantello/coda) mosse dalla catena molla:
    disegnate dietro/sopra il corpo secondo il tipo."""
    img = sprite.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    ax, ay = anchor
    u = img.width / 420.0
    offsets = state["secondary"]
    for strand in range(3):
        x0 = ax + (strand - 1) * 10 * u
        pts = [(x0, ay)]
        for i, off in enumerate(offsets):
            pts.append((x0 + off * u * (0.5 + strand * 0.14),
                        ay + (i + 1) * 13 * u))
        d.line(pts, fill=color + (150,), width=max(2, int(4.2 * u)),
               joint="curve")
    return img


def draw_face_acting(sprite, face_center, face_unit, state, skin, iris):
    """Blink + sguardo + lip-sync sopra il viso dipinto (ancore del rig)."""
    img = sprite.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    fx, fy = face_center
    s = face_unit
    gx, gy = state["gaze"]
    blink = state["blink"]
    for side in (-1, 1):
        ex, ey = fx + side * 17 * s, fy
        if blink > 0.55:  # palpebra chiusa: pelle + linea curva
            d.ellipse([ex - 10 * s, ey - 12 * s, ex + 10 * s, ey + 12 * s],
                      fill=skin + (255,))
            d.arc([ex - 9 * s, ey - 6 * s, ex + 9 * s, ey + 8 * s], 15, 165,
                  fill=INK + (255,), width=max(2, int(3.4 * s)))
        elif blink > 0.12:  # mezza palpebra
            d.rectangle([ex - 10 * s, ey - 12 * s, ex + 10 * s,
                         ey - 12 * s + 15 * s * blink], fill=skin + (255,))
            d.line([(ex - 10 * s, ey - 12 * s + 15 * s * blink),
                    (ex + 10 * s, ey - 12 * s + 15 * s * blink)],
                   fill=INK + (200,), width=max(1, int(2.4 * s)))
        else:  # pupilla spostata dallo sguardo
            px, py = ex + gx * 3.4 * s, ey + gy * 3.0 * s
            d.ellipse([px - 3.2 * s, py - 4.4 * s, px + 3.2 * s, py + 4.4 * s],
                      fill=INK + (255,))
            d.ellipse([px - 2.2 * s, py - 5.2 * s, px + 0.4 * s, py - 2.6 * s],
                      fill=(255, 255, 255, 255))
    open_, wide = state["mouth"]
    if open_ > 0.05:  # lip-sync: bocca che si apre con la voce
        mw, mh = 13 * s * wide, (4 + 15 * open_) * s
        d.ellipse([fx - mw, fy + 16 * s, fx + mw, fy + 16 * s + mh],
                  fill=(120, 45, 45, 255), outline=INK + (255,),
                  width=max(1, int(2.6 * s)))
        d.rectangle([fx - mw * 0.92, fy + 16 * s, fx + mw * 0.92,
                     fy + 16 * s + mh * 0.34], fill=(255, 255, 255, 255))
        if open_ > 0.55:
            d.ellipse([fx - mw * 0.55, fy + 16 * s + mh * 0.55,
                       fx + mw * 0.55, fy + 16 * s + mh * 0.98],
                      fill=(240, 120, 135, 255))
    return img


# --- Parallasse camera-matched --------------------------------------------------

def parallax_offset(depth, cam_dx, cam_dy, zoom=1.0):
    """Offset di uno strato a profondita' depth (0 lontano, 1 vicino) per
    un movimento camera dichiarato: gli strati non scivolano tra loro."""
    k = depth * (0.35 + 0.65 * max(0.0, zoom - 1.0) * 2.2 + 0.3)
    return (-cam_dx * k, -cam_dy * k * 0.6)


# --- Rotoscoping / moto di riferimento (OpenCV se presente) ---------------------

def _cv2():
    try:
        import cv2
        return cv2
    except Exception:
        return None


def track_reference(frames, points=None, max_points=24):
    """Traccia punti di un clip di riferimento (lista di array RGB/gray).

    Con OpenCV: goodFeaturesToTrack + Lucas-Kanade piramidale (rotoscoping
    classico). Senza: template matching numpy sul centroide del movimento.
    Ritorna curva {backend, points: [[(x,y),...] per frame], velocity:[...]}
    riusabile come drive per acting_state/secondary."""
    if len(frames) < 2:
        raise ValueError("servono almeno 2 frame di riferimento")
    grays = []
    for f in frames:
        a = np.asarray(f)
        grays.append(a.mean(axis=2).astype(np.uint8) if a.ndim == 3
                     else a.astype(np.uint8))
    cv2 = _cv2()
    if cv2 is not None:
        prev = grays[0]
        if points is None:
            pts = cv2.goodFeaturesToTrack(prev, max_points, 0.01, 8)
            pts = pts.reshape(-1, 2) if pts is not None else np.zeros((0, 2))
        else:
            pts = np.array(points, dtype=np.float32)
        track = [pts.tolist()]
        for gray in grays[1:]:
            if len(pts) == 0:
                track.append([])
                prev = gray
                continue
            nxt, status, _err = cv2.calcOpticalFlowPyrLK(
                prev, gray, pts.reshape(-1, 1, 2).astype(np.float32), None,
                winSize=(21, 21), maxLevel=3)
            nxt = nxt.reshape(-1, 2)
            ok = status.reshape(-1) > 0
            pts = nxt[ok] if ok.any() else nxt
            track.append(pts.tolist())
            prev = gray
        backend = "opencv-lucas-kanade"
    else:
        # Fallback: centroide pesato della differenza tra frame.
        track = []
        for a, b in zip(grays, grays[1:]):
            diff = np.abs(b.astype(np.int16) - a.astype(np.int16))
            ys, xs = np.nonzero(diff > 24)
            track.append([[float(xs.mean()), float(ys.mean())]]
                         if len(xs) else [])
        track.insert(0, track[0] if track else [])
        backend = "numpy-centroid-fallback"
    velocity = []
    for a, b in zip(track, track[1:]):
        if a and b:
            n = min(len(a), len(b))
            velocity.append(float(np.mean(
                [math.hypot(b[i][0] - a[i][0], b[i][1] - a[i][1])
                 for i in range(n)])))
        else:
            velocity.append(0.0)
    return {"backend": backend, "frames": len(frames),
            "points": track, "velocity": velocity,
            "mean_velocity": float(np.mean(velocity)) if velocity else 0.0}


def motion_curve_from_reference(frames, fps=24):
    """Curva di drive normalizzata (velocita'/lean) dal riferimento,
    pronta per acting_state(velocity=...) frame per frame."""
    tracked = track_reference(frames)
    peak = max(tracked["velocity"] + [1e-6])
    return {"backend": tracked["backend"], "fps": fps,
            "drive": [round(v / peak, 4) for v in tracked["velocity"]],
            "mean_velocity_px": round(tracked["mean_velocity"], 3)}


def capabilities():
    cv2 = _cv2()
    return {"acting": ["lean da inerzia", "anticipazione/overshoot/settle",
                       "moto secondario capelli/mantello/coda (molla-massa)",
                       "blink naturale", "gaze", "lip-sync da ampiezza",
                       "parallasse camera-matched"],
            "rotoscope_backend": ("opencv " + cv2.__version__) if cv2
            else "numpy fallback (OpenCV non installato)",
            "external_services": [], "keys_required": False}
