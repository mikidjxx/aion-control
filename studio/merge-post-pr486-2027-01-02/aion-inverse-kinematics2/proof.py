import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from inverse_kinematics import two_bone_ik, fabrik, clamp_joint_angle

W, H, FPS, N = 540, 960, 24, 48
OUT = os.path.dirname(os.path.abspath(__file__))
GROUND = 805.0

def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def pose(t):
    """Target e radici al tempo t in [0,1]. Aion sx 2.6m, rivale dx 4.2m."""
    bob_a = -18 * math.sin(t * math.pi) ** 2 + 6 * math.sin(t * 6.28)
    crouch = smooth(0.55, 0.8, t) * (1 - smooth(0.9, 1.0, t))
    hip_a = np.array([168.0, 612 + bob_a + 16 * crouch])
    sho_a = hip_a + [0, -138]
    claw = np.array([292.0, 520 - 190 * smooth(0.1, 0.45, t) + 60 * smooth(0.7, 1, t)])
    hip_r = np.array([392.0, 565 - 10 * math.sin(t * math.pi) + 22 * crouch])
    sho_r = hip_r + [0, -185]
    slam = np.array([300.0, 470 + 185 * smooth(0.45, 0.72, t) - 90 * smooth(0.85, 1, t)])
    return dict(hip_a=hip_a, sho_a=sho_a, claw=claw, hip_r=hip_r, sho_r=sho_r, slam=slam,
                feet_a=[np.array([118.0, GROUND]), np.array([224.0, GROUND])],
                feet_r=[np.array([318.0, GROUND]), np.array([468.0, GROUND])],
                hand_a2=np.array([82.0, 585.0]), hand_r2=np.array([492.0, 612.0]))

def solve(t, ik=True):
    p = pose(t); limbs = {}
    specs = {  # nome: (root, target, l1, l2, pole)
        'leg_a1': (p['hip_a'] + [-24, 0], p['feet_a'][0], 108, 108, [-1, 0.2]),
        'leg_a2': (p['hip_a'] + [24, 0], p['feet_a'][1], 108, 108, [1, 0.2]),
        'arm_a1': (p['sho_a'] + [34, 6], p['claw'], 88, 82, [0.4, 1]),
        'arm_a2': (p['sho_a'] + [-34, 6], p['hand_a2'], 88, 82, [-0.6, 1]),
        'leg_r1': (p['hip_r'] + [-42, 0], p['feet_r'][0], 152, 152, [-1, 0.2]),
        'leg_r2': (p['hip_r'] + [42, 0], p['feet_r'][1], 152, 152, [1, 0.2]),
        'arm_r1': (p['sho_r'] + [-72, 10], p['slam'], 152, 142, [-1, 0.5]),
        'arm_r2': (p['sho_r'] + [72, 10], p['hand_r2'], 152, 142, [1, 0.5]),
    }
    for name, (root, target, l1, l2, pole) in specs.items():
        if ik:
            mid, end, err, ang = two_bone_ik(root, target, l1, l2, np.array(pole, float))
        else:  # FK naive: angoli fissi, tutto segue la radice (slide + miss)
            base = np.array([pole[0] * l1 * 0.55, l1 * 0.82])
            mid = root + base; end = mid + np.array([pole[0] * l2 * 0.3, l2 * 0.92])
            err = float(np.linalg.norm(end - target)); ang = 150.0
        limbs[name] = dict(root=root, mid=mid, end=end, target=target, err=err, ang=ang)
    # catena FABRIK: cravatta/criniera secondaria segue il petto
    tie_root = p['sho_a'] + [0, 26]
    tie_target = tie_root + [38 * math.sin(t * 9.0), 76]
    pts, ferr, iters = fabrik(tie_root, tie_target, [26, 26, 26, 26])
    return p, limbs, pts, ferr, iters

def metrics():
    rows = {True: [], False: []}; ferrs, iters_list, viols = [], [], []
    for i in range(N):
        t = i / (N - 1)
        for ik in (True, False):
            p, limbs, pts, ferr, iters = solve(t, ik)
            rows[ik].append(limbs)
            if ik:
                ferrs.append(ferr); iters_list.append(iters)
                for L in limbs.values():
                    viols.append(clamp_joint_angle(L['mid'], L['root'], L['end'], 22, 178)[1])
    def agg(ik):
        feet = np.array([[rows[ik][i][k]['end'] for k in ('leg_a1', 'leg_a2', 'leg_r1', 'leg_r2')]
                         for i in range(N)])
        hands = [rows[ik][i][k]['err'] for i in range(N) for k in ('arm_a1', 'arm_r1')]
        return dict(
            foot_slide_px=float(np.max(feet.max(0) - feet.min(0))),
            foot_penetration_px=float(max(0.0, feet[:, :, 1].max() - GROUND)),
            hand_target_err_mean_px=float(np.mean(hands)),
            hand_target_err_max_px=float(np.max(hands)))
    return agg(True), agg(False), float(np.max(ferrs)), int(np.max(iters_list)), float(np.max(viols))

def limb(d, L, color, width):
    d.line([tuple(L['root']), tuple(L['mid']), tuple(L['end'])], fill=color, width=width, joint='curve')
    for pt, r in ((L['mid'], width * 0.42), (L['end'], width * 0.5)):
        d.ellipse([pt[0]-r, pt[1]-r, pt[0]+r, pt[1]+r], fill=color)

def draw(t, ik=True, annotate=False):
    p, limbs, tie, _, _ = solve(t, ik)
    img = Image.new('RGB', (W, H)); d = ImageDraw.Draw(img, 'RGBA')
    for y in range(H):  # cielo viola -> arancio lava
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(24+70*f), int(16+26*f), int(58-18*f)))
    rng = np.random.default_rng(7)
    for x, y in zip(rng.integers(0, W, 90), rng.integers(0, 300, 90)):
        d.ellipse([x, y, x+2, y+2], fill=(255, 240, 200, 180))
    d.ellipse([408, 52, 492, 136], fill=(245, 225, 170)); d.ellipse([428, 66, 452, 90], fill=(220, 195, 145))
    for cx, hh in ((70, 300), (470, 340), (270, 210)):  # vulcani
        d.polygon([(cx-150, 640), (cx, 640-hh), (cx+150, 640)], fill=(52, 36, 66))
        d.polygon([(cx-26, 640-hh+52), (cx, 640-hh), (cx+26, 640-hh+52), (cx+8, 640-hh+120), (cx-10, 640-hh+150)], fill=(255, 106, 26))
    for i in range(130):  # pubblico mostri
        x = (i * 37) % W; y = 648 + (i * 23) % 58; r = 7 + (i % 4)
        d.ellipse([x-r, y-r, x+r, y+r], fill=[(90,60,130),(50,110,120),(150,80,60),(80,140,90)][i % 4])
        d.ellipse([x-2, y-2, x+2, y+2], fill=(255, 220, 120))
    d.ellipse([-60, 742, W+60, 905], fill=(18, 150, 165))  # fossato turchese
    d.polygon([(452, 762), (478, 716), (492, 764)], fill=(70, 90, 110))  # 1 megalodonte
    d.ellipse([28, 742, 512, 872], fill=(62, 48, 74), outline=(255, 190, 60), width=4)
    for i in range(46):  # braci
        x = (i * 61 + int(t*140)) % W; y = 860 - ((i * 47 + int(t*260)) % 520)
        d.ellipse([x, y, x+4, y+4], fill=(255, 150, 40, 210))
    # --- rivale (dietro) ---
    limb(d, limbs['leg_r1'], (44, 38, 48), 46); limb(d, limbs['leg_r2'], (44, 38, 48), 46)
    hip, sho = p['hip_r'], p['sho_r']
    d.ellipse([hip[0]-105, sho[1]-38, hip[0]+105, hip[1]+58], fill=(52, 44, 58))
    d.ellipse([hip[0]-62, sho[1]+6, hip[0]+62, hip[1]+42], fill=(176, 138, 102))
    limb(d, limbs['arm_r2'], (52, 44, 58), 42); limb(d, limbs['arm_r1'], (58, 48, 64), 44)
    for k in ('arm_r1', 'arm_r2'):
        e = limbs[k]['end']; d.ellipse([e[0]-24, e[1]-24, e[0]+24, e[1]+24], fill=(120, 96, 78))
    hc = sho + [0, -92]
    d.ellipse([hc[0]-76, hc[1]-72, hc[0]+76, hc[1]+72], fill=(58, 48, 64))
    d.ellipse([hc[0]-46, hc[1]+8, hc[0]+46, hc[1]+66], fill=(196, 158, 118))
    d.rectangle([hc[0]-58, hc[1]-44, hc[0]+58, hc[1]-24], fill=(36, 30, 42))
    d.ellipse([hc[0]-44, hc[1]-20, hc[0]-18, hc[1]+6], fill=(255, 40, 40))  # occhio dx anatomico
    d.line([(hc[0]+20, hc[1]-18), (hc[0]+44, hc[1]+2)], fill=(20, 16, 24), width=6)  # cicatrice sx
    d.polygon([(hc[0]-30, hc[1]+44), (hc[0]-18, hc[1]+44), (hc[0]-24, hc[1]+62)], fill=(245, 240, 220))
    d.polygon([(hc[0]+18, hc[1]+44), (hc[0]+30, hc[1]+44), (hc[0]+24, hc[1]+62)], fill=(245, 240, 220))
    # --- Aion ---
    limb(d, limbs['leg_a1'], (18, 18, 30), 30); limb(d, limbs['leg_a2'], (18, 18, 30), 30)
    hip, sho = p['hip_a'], p['sho_a']
    d.polygon([(sho[0]-52, sho[1]-16), (sho[0]+52, sho[1]-16), (hip[0]+40, hip[1]+34), (hip[0]-40, hip[1]+34)], fill=(16, 16, 28))
    d.polygon([(sho[0]-22, sho[1]-12), (sho[0]+22, sho[1]-12), (sho[0], sho[1]+72)], fill=(240, 238, 230))
    d.line([tuple(pt) for pt in tie], fill=(240, 180, 40), width=13, joint='curve')  # cravatta FABRIK
    limb(d, limbs['arm_a2'], (16, 16, 28), 27); limb(d, limbs['arm_a1'], (20, 20, 34), 28)
    for k in ('arm_a1',):  # artigli
        e = limbs[k]['end']
        for dx, dy in ((-16, -22), (0, -28), (16, -22)):
            d.line([tuple(e), (e[0]+dx, e[1]+dy)], fill=(235, 235, 225), width=6)
    hc = sho + [0, -78]
    for a in range(0, 360, 24):  # criniera oro
        r1, r2 = 52, 86
        d.polygon([(hc[0]+r1*math.cos(math.radians(a)), hc[1]+r1*math.sin(math.radians(a))),
                   (hc[0]+r2*math.cos(math.radians(a+11)), hc[1]+r2*math.sin(math.radians(a+11))),
                   (hc[0]+r1*math.cos(math.radians(a+22)), hc[1]+r1*math.sin(math.radians(a+22)))], fill=(242, 178, 44))
    d.ellipse([hc[0]-52, hc[1]-56, hc[0]+58, hc[1]+52], fill=(64, 168, 180))
    d.polygon([(hc[0]-8, hc[1]-58), (hc[0]+16, hc[1]-96), (hc[0]+30, hc[1]-52)], fill=(64, 168, 180))  # pinna
    d.ellipse([hc[0]+8, hc[1]+2, hc[0]+66, hc[1]+44], fill=(140, 205, 210))  # muso
    d.ellipse([hc[0]+2, hc[1]-30, hc[0]+24, hc[1]-8], fill=(255, 255, 255))
    d.ellipse([hc[0]+9, hc[1]-24, hc[0]+19, hc[1]-14], fill=(10, 10, 16))
    d.arc([hc[0]+14, hc[1]+8, hc[0]+62, hc[1]+46], 15, 150, fill=(20, 30, 40), width=5)
    d.polygon([(hc[0]+34, hc[1]+30), (hc[0]+46, hc[1]+30), (hc[0]+40, hc[1]+46)], fill=(255, 205, 40))  # 1 dente oro
    if annotate:
        for k in ('arm_a1', 'arm_r1'):
            tg = limbs[k]['target']
            d.ellipse([tg[0]-15, tg[1]-15, tg[0]+15, tg[1]+15], outline=(255, 60, 200), width=4)
    return img

def pixel_metrics(img):
    a = np.asarray(img).astype(float) / 255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)))
    gray = a.mean(2)
    detail = float(np.mean(np.abs(np.gradient(gray, axis=0))) + np.mean(np.abs(np.gradient(gray, axis=1)))) / 2
    return sat, detail, float(gray.std())

def main():
    ik_m, fk_m, ferr, iters, viol = metrics()
    frames = [draw(i / (N - 1), True) for i in range(N)]
    sat, detail, contrast = pixel_metrics(frames[N // 2])
    diffs = [float(np.mean(np.abs(np.asarray(frames[i]).astype(int) - np.asarray(frames[i-1]).astype(int)))) for i in range(1, N)]
    frozen = int(sum(1 for x in diffs if x < 0.05))
    # prima/dopo annotato al picco
    before = draw(0.72, False, True); after = draw(0.72, True, True)
    sheet = Image.new('RGB', (W * 2, H + 44), (14, 12, 26)); sd = ImageDraw.Draw(sheet)
    sheet.paste(before, (0, 44)); sheet.paste(after, (W, 44))
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 23)
    except Exception: font = ImageFont.load_default()
    sd.text((18, 8), 'PRIMA FK: slide + mano manca', fill=(255, 120, 120), font=font)
    sd.text((W + 18, 8), 'DOPO IK: piantati + sul target', fill=(140, 255, 170), font=font)
    sheet.save(f'{OUT}/prima-dopo.png')
    contact = Image.new('RGB', (W // 2 * 3, H // 2 * 2))
    for j, idx in enumerate([0, 10, 20, 30, 38, 47]):
        contact.paste(frames[idx].resize((W // 2, H // 2)), ((j % 3) * W // 2, (j // 3) * H // 2))
    contact.save(f'{OUT}/contact.png')
    tmp = '/tmp/aion-ik2'; os.makedirs(tmp, exist_ok=True)
    for i, fr in enumerate(frames): fr.save(f'{tmp}/f{i:03d}.png')
    sr = 44100; tt = np.arange(sr * 2) / sr
    audio = 0.5 * np.sin(2 * np.pi * (90 - 40 * tt) * tt) * np.exp(-2.2 * np.abs(tt - 0.8))
    audio += 0.7 * np.sin(2 * np.pi * 55 * tt) * np.exp(-14 * np.abs(tt - 1.45))
    with wave.open(f'{tmp}/a.wav', 'wb') as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr)
        wv.writeframes((np.clip(audio, -1, 1) * 30000).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/f%03d.png',
                    '-i', f'{tmp}/a.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest',
                    f'{OUT}/proof-2s.mp4'], check=True)
    gate = dict(
        ik=ik_m, fk_naive=fk_m, fabrik_tie_err_max_px=ferr, fabrik_iters_max=iters,
        joint_limit_violation_max_deg=viol, frozen=frozen, motion_mean=float(np.mean(diffs)),
        saturazione=sat, dettaglio=detail, contrasto=contrast,
        benchmark_mecha_cat=dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155),
        gate_ik_pass=bool(ik_m['foot_slide_px'] < 0.5 and ik_m['foot_penetration_px'] == 0
                          and ik_m['hand_target_err_max_px'] < 1.0 and viol == 0 and frozen == 0),
        monitor_film3d='FAIL: proof stilizzata 2.5D, IK vera ma niente sculpt/skinning/strand')
    json.dump(gate, open(f'{OUT}/gate.json', 'w'), indent=2, ensure_ascii=False)
    report = f"""# InverseKinematics2 — IK integrata in AION

Modulo originale `inverse_kinematics.py`: IK analitica a due ossa con pole
vector, FABRIK multi-segmento (cravatta/criniera/dita), limiti articolari,
clamp target irraggiungibile, foot plant anti-slide. Nessun codice copiato,
zero spend, niente carta, nessun merge.

## Misure (48 frame nativi 24fps, 540x960)
- Piedi slide: FK {fk_m['foot_slide_px']:.1f}px -> IK {ik_m['foot_slide_px']:.2f}px
- Penetrazione suolo: FK {fk_m['foot_penetration_px']:.1f}px -> IK {ik_m['foot_penetration_px']:.1f}px
- Errore mano-target medio: FK {fk_m['hand_target_err_mean_px']:.1f}px -> IK {ik_m['hand_target_err_mean_px']:.3f}px (max {ik_m['hand_target_err_max_px']:.3f}px)
- FABRIK cravatta errore max {ferr:.3f}px, iterazioni max {iters}
- Violazioni limiti articolari: {viol:.1f} gradi; frozen {frozen}; audio loudnorm -14 LUFS
- Pixel: saturazione {sat:.3f} / dettaglio {detail:.4f} / contrasto {contrast:.3f}
  (benchmark Mecha Cat 0.337 / 0.0562 / 0.155)

## Gap onesto
Monitor film-3D FAIL: IK vera e misurata su proof stilizzata 2.5D.
Prossimo: stessi solver sul rig GLB v004 in Godot/Blender (pole 3D,
foot IK + hand target su sculpt/strand, acting camera vicina).
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo.
"""
    open(f'{OUT}/report.md', 'w').write(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
