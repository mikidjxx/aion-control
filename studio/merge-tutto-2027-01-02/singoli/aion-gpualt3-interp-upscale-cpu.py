#!/usr/bin/env python3
"""
AION GPUAlt3 — Interpolazione + Upscaling CPU che sostituisce la GPU.
Invenzione originale del motore AION (nessun codice copiato):
  Render nativo economico (270x480 @ 8fps = 1/12 dei pixel di 540x960 @ 24fps)
  -> ricostruzione 540x960 @ 24fps solo CPU:
  1) Interpolazione motion-compensated: flusso ottico bidirezionale Farneback,
     warp avanti/indietro verso l'istante t, maschera di occlusione da
     consistenza forward-backward, blend pesato (niente ghosting da duplicazione).
  2) Upscaling edge-aware 2x: Lanczos4 + iniezione dettaglio guidata dai bordi
     (unsharp mascherato dalla mappa gradienti) + micro-contrasto locale.
Gate: PSNR/SSIM contro ground truth, confronto con baseline ingenua
(duplicazione frame + bilineare), frozen, motion, tempo CPU/frame.
"""
import cv2, numpy as np, json, time, subprocess, os

SRC = os.path.expanduser("~/workspace/your_files/aion-agente1-sculpt-strand-2s.mp4")
OUT = os.path.expanduser("~/workspace/your_files")
NW, NH, NFPS = 270, 480, 8          # render nativo economico
OW, OH, OFPS = 540, 960, 24         # output ricostruito
STEP = OFPS // NFPS                 # 3

def read_frames(path):
    cap = cv2.VideoCapture(path); frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release(); return frames

def flow(a, b):
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY); gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    return cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 15, 3, 5, 1.2, 0)

def warp(img, fl, scale):
    h, w = img.shape[:2]
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img, xs + fl[..., 0] * scale, ys + fl[..., 1] * scale,
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def interpolate(a, b, t, flows=None):
    """Frame intermedio motion-compensated con maschera occlusione FB."""
    fab, fba = flows if flows else (flow(a, b), flow(b, a))
    wa = warp(a, fab, -t)        # a spinto in avanti verso t (campionamento inverso)
    wb = warp(b, fba, -(1 - t))  # b tirato indietro verso t
    # consistenza forward-backward: dove fab + warp(fba) != 0 -> occlusione
    fba_w = warp(fba, fab, -1.0)
    err = np.linalg.norm(fab + fba_w, axis=2)
    occ = np.clip((err - 1.5) / 3.0, 0, 1)[..., None].astype(np.float32)
    wa_f, wb_f = wa.astype(np.float32), wb.astype(np.float32)
    # in occlusione fidati del frame piu' vicino nel tempo
    wgt_a = (1 - t) * (1 - occ) + (1.0 if t < 0.5 else 0.0) * occ
    wgt_b = t * (1 - occ) + (1.0 if t >= 0.5 else 0.0) * occ
    out = (wa_f * wgt_a + wb_f * wgt_b) / np.maximum(wgt_a + wgt_b, 1e-6)
    return np.clip(out, 0, 255).astype(np.uint8)

def upscale_edge_aware(img):
    """2x Lanczos4 + dettaglio guidato dai bordi + micro-contrasto."""
    up = cv2.resize(img, (OW, OH), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    blur = cv2.GaussianBlur(up, (0, 0), 1.2)
    detail = up - blur
    gray = cv2.cvtColor(np.clip(up, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    edge = np.clip(np.sqrt(gx * gx + gy * gy) / 90.0, 0, 1)[..., None]
    gain = 0.30 + 0.75 * edge          # dettaglio forte solo sui bordi veri
    out = up + detail * gain
    # micro-contrasto locale leggero (CLAHE su L di LAB, blend 35%)
    lab = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l2 = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8)).apply(l)
    lab2 = cv2.merge([cv2.addWeighted(l, 0.82, l2, 0.18, 0), a, b])
    return cv2.cvtColor(lab2, cv2.COLOR_LAB2BGR)

def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float(10 * np.log10(255 ** 2 / mse)) if mse > 0 else 99.0

def ssim(a, b):
    a = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float64)
    b = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(np.float64)
    mu_a, mu_b = cv2.GaussianBlur(a, (11, 11), 1.5), cv2.GaussianBlur(b, (11, 11), 1.5)
    sa = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu_a ** 2
    sb = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu_b ** 2
    sab = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu_a * mu_b
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return float(np.mean(((2 * mu_a * mu_b + c1) * (2 * sab + c2)) /
                         ((mu_a ** 2 + mu_b ** 2 + c1) * (sa + sb + c2))))

def main():
    gt = read_frames(SRC)                      # ground truth 540x960 24fps
    gt = [cv2.resize(f, (OW, OH)) for f in gt]
    native_idx = list(range(0, len(gt), STEP))
    native = [cv2.resize(gt[i], (NW, NH), interpolation=cv2.INTER_AREA) for i in native_idx]
    print(f"GT {len(gt)} frame {OW}x{OH}@{OFPS} | nativo economico {len(native)} frame {NW}x{NH}@{NFPS}")

    t0 = time.time(); recon, base = [], []
    for k in range(len(native) - 1):
        flows = (flow(native[k], native[k + 1]), flow(native[k + 1], native[k]))
        for s in range(STEP):
            t = s / STEP
            small = native[k] if s == 0 else interpolate(native[k], native[k + 1], t, flows)
            recon.append(upscale_edge_aware(small))
            base.append(cv2.resize(native[k], (OW, OH), interpolation=cv2.INTER_LINEAR))
    recon.append(upscale_edge_aware(native[-1])); base.append(cv2.resize(native[-1], (OW, OH), interpolation=cv2.INTER_LINEAR))
    elapsed = time.time() - t0
    n = min(len(recon), len(gt)); recon, base, gt = recon[:n], base[:n], gt[:n]

    p_r = [psnr(recon[i], gt[i]) for i in range(n)]; p_b = [psnr(base[i], gt[i]) for i in range(n)]
    s_r = [ssim(recon[i], gt[i]) for i in range(n)]; s_b = [ssim(base[i], gt[i]) for i in range(n)]
    interp_only = [i for i in range(n) if i % STEP != 0]
    diffs = [float(np.mean(cv2.absdiff(recon[i], recon[i - 1]))) for i in range(1, n)]
    frozen = sum(1 for d in diffs if d < 0.05)
    px_native = NW * NH * NFPS; px_full = OW * OH * OFPS
    gate = {
        "invenzione": "GPUAlt3 interpolazione motion-compensated FB + upscaling edge-aware CPU",
        "nativo_economico": f"{NW}x{NH}@{NFPS}fps", "output": f"{OW}x{OH}@{OFPS}fps",
        "pixel_renderizzati_ratio": round(px_native / px_full, 4),
        "risparmio_render": f"{px_full/px_native:.0f}x meno pixel da renderizzare",
        "psnr_recon_db": round(float(np.mean(p_r)), 2), "psnr_baseline_db": round(float(np.mean(p_b)), 2),
        "psnr_solo_interpolati_recon_db": round(float(np.mean([p_r[i] for i in interp_only])), 2),
        "psnr_solo_interpolati_baseline_db": round(float(np.mean([p_b[i] for i in interp_only])), 2),
        "ssim_recon": round(float(np.mean(s_r)), 4), "ssim_baseline": round(float(np.mean(s_b)), 4),
        "frame_output": n, "frozen": frozen, "motion_medio": round(float(np.mean(diffs)), 3),
        "tempo_cpu_totale_s": round(elapsed, 2), "tempo_cpu_per_frame_ms": round(elapsed / n * 1000, 1),
        "gpu_usata": False, "spesa": 0,
    }
    gate["gate"] = "PASS" if (gate["psnr_recon_db"] > gate["psnr_baseline_db"] + 1.0
                              and gate["ssim_recon"] > gate["ssim_baseline"] and frozen == 0) else "FAIL"
    print(json.dumps(gate, indent=2, ensure_ascii=False))

    def write_mp4(frames, path, fps=OFPS):
        raw = path + ".raw.mp4"
        vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"mp4v"), fps, (frames[0].shape[1], frames[0].shape[0]))
        for f in frames: vw.write(f)
        vw.release()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-crf", "18", path], check=True)
        os.remove(raw)

    write_mp4(recon, f"{OUT}/aion-gpualt3-ricostruito-cpu-2s.mp4")
    # prima/dopo: nativo piccolo | baseline | GPUAlt3 | ground truth (frame interpolato)
    i = interp_only[len(interp_only) // 2]
    small_up = cv2.resize(native[i // STEP], (OW, OH), interpolation=cv2.INTER_NEAREST)
    panels = []
    for img, label in [(small_up, "NATIVO 270x480 8fps"), (base[i], "BASELINE dup+bilineare"),
                       (recon[i], "GPUAlt3 CPU interp+upscale"), (gt[i], "GROUND TRUTH 540x960")]:
        p = cv2.resize(img, (360, 640)); cv2.rectangle(p, (0, 0), (360, 34), (10, 8, 30), -1)
        cv2.putText(p, label, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)
        panels.append(p)
    cv2.imwrite(f"{OUT}/aion-gpualt3-prima-dopo.png", np.hstack(panels))
    contact = np.hstack([cv2.resize(recon[j], (216, 384)) for j in range(0, n, max(1, n // 6))][:6])
    cv2.imwrite(f"{OUT}/aion-gpualt3-contact.png", contact)
    json.dump(gate, open(f"{OUT}/aion-gpualt3-gate.json", "w"), indent=2, ensure_ascii=False)
    print("OK", gate["gate"])

if __name__ == "__main__":
    main()
