#!/usr/bin/env python3
"""Agente 2: applica offset parallasse pattern/layout ai frame arena recenti,
misura shift reali per banda (phase correlation) sul proof camera09 v2,
corregge la tabella pattern/layout. Nessun testo nelle immagini. Solo PIL/numpy/ffmpeg."""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageFilter

YF = os.path.expanduser("~/workspace/your_files")
spec = json.load(open(os.path.join(YF, "aion-agente2-camera-render-spec.json")))
pat = json.load(open(os.path.join(YF, "aion-agente2-pattern-layout-arena.json")))
VID = os.path.join(YF, "aion-agente2-camera-agent09-proof-12s-v2.mp4")  # 540x960
TMP = "/tmp/parallax"; os.makedirs(TMP, exist_ok=True)

def frame(t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", VID,
                    "-frames:v", "1", "-y", out], check=True)
    return np.asarray(Image.open(out).convert("L"), dtype=float)

def phase_shift(a, b):
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.fftshift(np.real(np.fft.ifft2(R)))
    y, x = np.unravel_index(np.argmax(r), r.shape)
    return int(-(x - w // 2)), int(-(y - h // 2)), round(float(r.max()), 3)

# --- 1. Misura shift reali per banda sul proof piu recente (8 shot) ---
misure = {}
for s in spec["shots"]:
    t0, t1 = s["t_s"]
    a = frame(t0 + 0.05, f"{TMP}/s{s['shot']}a.png")
    b = frame(t1 - 0.05, f"{TMP}/s{s['shot']}b.png")
    pshot = [p for p in pat["shots"] if p["shot"] == s["shot"]][0]
    righe = {}
    for lay in pshot["strati"]:
        f0, f1 = lay["banda_y_frac"]; H = a.shape[0]
        c = (f0 + f1) / 2; half = (f1 - f0) * 0.2
        y0, y1 = int((c - half) * H), int((c + half) * H)
        dx, dy, peak = phase_shift(a[y0:y1], b[y0:y1])
        righe[lay["strato"]] = dict(dx_540=dx, dy_540=dy, peak=peak,
                                    dx_720=round(dx / 0.75, 1),
                                    tabella_v1_720=lay["shift_px"])
    misure[s["shot"]] = righe

# --- 2. Tabella corretta v2 ---
# Errori v1: distanza FG con valore assoluto (strato dietro camera in shot
# 2,3,5,6,7 trattato come visibile); pan con formula dx/Z (shot4 -933px,
# rotazione reale 71.6 gradi impossibile); arco shot6 senza ri-mira sul
# soggetto; shift assoluti non ancorati al soggetto (in layout serve il
# relativo, altrimenti slitta tutto il frame).
def angolo(cam, tgt):
    return math.degrees(math.atan2(tgt[0] - cam[0], tgt[1] - cam[1]))

shots_v2, errori = [], []
for s in spec["shots"]:
    pshot = [p for p in pat["shots"] if p["shot"] == s["shot"]][0]
    f_px = s["focale_mm_equiv"] / 24 * 1280
    cam0, cam1 = s["camera_blender_start"], s["camera_blender_end"]
    dx_cam = cam1[0] - cam0[0]
    dtheta = angolo(cam1, s["target_blender_end"]) - angolo(cam0, s["target_blender_start"])
    mov = s["unico_movimento_camera"]
    z_subj = s["distanza_soggetto_m"]
    strati = []
    for lay in pshot["strati"]:
        z0 = lay["y_mondo"] - cam0[1]          # firmata: <=0 dietro camera
        z1 = lay["y_mondo"] - cam1[1]
        visibile = z0 > 0.5
        if not visibile:
            shift_abs = shift_rel = None
            if lay["strato"] == "foreground_occludente":
                errori.append(f"shot{s['shot']} foreground y=-15 dietro camera "
                              f"(y={cam0[1]}): v1 distanza {lay['distanza_m']}m shift "
                              f"{lay['shift_px']}px, in realta non visibile, ancorare ai bordi")
        elif "pan" in mov:
            shift_abs = round(-f_px * math.tan(math.radians(dtheta)), 1)
            shift_rel = 0.0  # rotazione pura: nessuno shift differenziale
        elif "arco" in mov or "truck" in mov:
            # traslazione + ri-mira sul soggetto (target fisso in spec)
            shift_abs = round(-dx_cam * f_px / z0 - f_px * math.tan(math.radians(dtheta)), 1)
            shift_rel = round(-dx_cam * f_px * (1 / z0 - 1 / z_subj), 1)
        else:  # dolly/push: centro fermo, conta la scala
            shift_abs = shift_rel = 0.0
        strati.append(dict(
            strato=lay["strato"], y_mondo=lay["y_mondo"],
            distanza_firmata_m=round(z0, 1), visibile=visibile,
            fattore_parallasse=round(z_subj / z0, 3) if visibile else None,
            shift_assoluto_px_720=shift_abs,
            shift_relativo_soggetto_px_720=shift_rel,
            scala_fine_su_inizio=round(z0 / z1, 3) if visibile and z1 > 0.5 else None,
            banda_y_frac=lay["banda_y_frac"],
            misurato_proof=misure[s["shot"]][lay["strato"]]))
    if abs(dtheta) > 25:
        errori.append(f"shot{s['shot']} pan {dtheta:.1f} gradi in {s['durata_s']}s: "
                      f"spec camera da correggere (target troppo vicino), "
                      f"shift v1 {pshot['strati'][0]['shift_px']}px non applicabile")
    shots_v2.append(dict(shot=s["shot"], tipo=s["tipo"], movimento=mov,
                         focale_mm=s["focale_mm_equiv"], f_px=round(f_px),
                         dx_camera_m=round(dx_cam, 2), delta_theta_deg=round(dtheta, 1),
                         strati=strati))

# Differenziale misurato: proof = plate piatta pan/zoom, bande tutte uguali
diff_misurato = {}
for n, righe in misure.items():
    dxs = [r["dx_540"] for r in righe.values() if r["peak"] >= 0.25]
    diff_misurato[n] = (max(dxs) - min(dxs)) if len(dxs) > 1 else None

out = dict(pacchetto="agente2-pattern-layout-arena-v2-corretta",
           base="spec camera v2 + misure proof camera09 v2 540x960 (dx_720=dx_540/0.75)",
           regola="Z firmata=y_strato-y_camera; visibile solo Z>0.5; pan=rotazione "
                  "shift uguale tutti gli strati, relativo=0; truck/arco con ri-mira: "
                  "relativo=-dx_cam*f_px*(1/Z-1/Z_soggetto); dolly/push: shift centro 0, "
                  "scala=Z_inizio/Z_fine; applicare in layout lo shift RELATIVO",
           errori_corretti=errori,
           differenziale_misurato_px_540_per_shot=diff_misurato,
           nota_misura="proof camera09: shift bande quasi identici per shot "
                       "(shot2 -35px tutte, shot3 +53, shot6 +6 a 540px): plate "
                       "piatta pan/zoom, parallasse differenziale NON implementata nel proof",
           shots=shots_v2)
json.dump(out, open(os.path.join(YF, "aion-agente2-pattern-layout-arena-v2.json"), "w"),
          indent=1, ensure_ascii=False)

# --- 3. Applica offset relativi corretti (shot2 truck) al frame Agente1 ---
frame_path = os.path.join(YF, "aion-agente1-c2-frame-dopo-texture.png")
im = Image.open(frame_path).convert("RGB")  # 720x1280
W, H = im.size
s2 = [s for s in shots_v2 if s["shot"] == 2][0]
# partizione bande non sovrapposte (bordi tra strati far->near)
bordi = [0.0, 0.18, 0.42, 0.52, 0.62, 0.68, 1.0]
nomi = ["cielo", "vulcano", "tribune", "pubblico", "fossato_megalodonte", "piattaforma"]
shift = {l["strato"]: (l["shift_relativo_soggetto_px_720"] or 0) for l in s2["strati"]}
# warp continuo per riga: shift interpolato tra centri banda (niente strappi)
centri = [(bordi[i] + bordi[i + 1]) / 2 for i in range(len(nomi))]
ctrl_y = [0.0] + centri + [1.0]
ctrl_s = [shift[nomi[0]]] + [shift[n] for n in nomi] + [shift[nomi[-1]]]
# rimuovi soggetti dal fondo prima del warp (fill specchiato) niente ghost
boxes0 = json.load(open(os.path.join(YF, "aion-agente1-c2-boxes-shot2.json")))
clean = im.copy()
for nome, (x0, y0, x1, y1) in boxes0.items():
    x1c = min(x1, W); wbox = x1c - x0
    src = im.crop((max(0, x0 - wbox), y0, x0, y1)) if x0 >= wbox else im.crop((x1c, y0, min(W, x1c + wbox), y1))
    fill = src.transpose(Image.FLIP_LEFT_RIGHT).resize((wbox, y1 - y0)).filter(ImageFilter.GaussianBlur(4))
    clean.paste(fill, (x0, y0))
arr = np.asarray(clean)
warped_arr = np.empty_like(arr)
for y in range(H):
    dx = int(round(float(np.interp(y / H, ctrl_y, ctrl_s))))
    warped_arr[y] = np.roll(arr[y], dx, axis=0)
warped = Image.fromarray(warped_arr)
# soggetti ancorati con maschera ellittica feather (niente rettangoli/ghost)
from PIL import ImageDraw
boxes = json.load(open(os.path.join(YF, "aion-agente1-c2-boxes-shot2.json")))
for nome, (x0, y0, x1, y1) in boxes.items():
    x1c = min(x1, W)
    mask = Image.new("L", (x1c - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, x1c - x0 - 2, y1 - y0 - 2], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(6))
    warped.paste(im.crop((x0, y0, x1c, y1)), (x0, y0), mask)
proof = Image.new("RGB", (1080, 960), (16, 12, 32))
proof.paste(im.resize((540, 960)), (0, 0))
proof.paste(warped.resize((540, 960)), (540, 0))
proof.save(os.path.join(YF, "aion-agente2-parallasse-prima-dopo.png"))
warped.save(os.path.join(YF, "aion-agente2-parallasse-frame-dopo.png"))

# --- 4. Gate camera sul frame dopo ---
manifest = [dict(file="aion-agente2-parallasse-frame-dopo.png", tipo="frame", shot=2,
                 soggetti_richiesti=["aion", "rivale"],
                 boxes={"aion": boxes["aion"],
                        "rivale": [boxes["rivale"][0], boxes["rivale"][1], W, boxes["rivale"][3]]},
                 pari_z=True, megalodonte_max_per_pannello=0, duplicati=False,
                 asse_ok=True, testo_in_scena=False, occlusione_fg_frac=0.06,
                 note="rivale croppato bordo destro (box agente1 x1=777>720), megalodonte assente")]
json.dump(manifest, open(os.path.join(YF, "aion-agente2-parallasse-manifest.json"), "w"), indent=1)
gate = subprocess.run(["python3", os.path.join(YF, "aion-agente2-camera-gate.py"),
                       "--manifest", os.path.join(YF, "aion-agente2-parallasse-manifest.json"),
                       "--out", os.path.join(YF, "aion-agente2-parallasse-gate-report.json")],
                      capture_output=True, text=True)
print("gate exit", gate.returncode)
print(gate.stdout[-800:], gate.stderr[-300:])
print("shift relativi shot2 applicati:", {k: round(v, 1) for k, v in shift.items()})
print("differenziale misurato px540:", diff_misurato)
print("errori corretti:", len(errori))
for e in errori: print(" -", e)
