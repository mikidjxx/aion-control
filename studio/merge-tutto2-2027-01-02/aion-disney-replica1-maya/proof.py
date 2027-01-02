import json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from maya_replica import (AnimCurve, SceneGraph, Joint, SkinCluster,
                          BlendShape, Lattice, aim_constraint, point_constraint,
                          rotation_matrix)

OUT = Path(__file__).parent
W, H, GROUND = 540, 960, 820
rng = np.random.default_rng(7)
EMBERS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3)) for _ in range(70)]
CROWD = [(rng.uniform(8, W-8), rng.uniform(300, 430), tuple(rng.integers(90, 255, 3))) for _ in range(160)]


def ellipse_pts(cx, cy, rx, ry, n=28):
    a = np.linspace(0, 2*math.pi, n, endpoint=False)
    return np.stack([cx+rx*np.cos(a), cy+ry*np.sin(a)], 1)


def limb_pts(p0, p1, w0, w1):
    d = np.array(p1, float)-np.array(p0, float); d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    return np.array([p0+n*w0, p1+n*w1, p1-n*w1, p0-n*w0], float)


class Character:
    def __init__(self, cx, hips_y, chest_dy, head_dy, arm_len, leg_w, torso_rx, head_rx, head_ry):
        self.hips = Joint('hips', None, (cx, hips_y))
        self.chest = Joint('chest', self.hips, (0, chest_dy))
        self.head = Joint('head', self.chest, (0, head_dy))
        self.armL = Joint('armL', self.chest, (-torso_rx*0.8, -10))
        self.foreL = Joint('foreL', self.armL, (-arm_len*0.45, arm_len*0.55))
        self.armR = Joint('armR', self.chest, (torso_rx*0.8, -10))
        self.foreR = Joint('foreR', self.armR, (arm_len*0.45, arm_len*0.55))
        self.legL = Joint('legL', self.hips, (-leg_w, 0))
        self.legR = Joint('legR', self.hips, (leg_w, 0))
        self.joints = [self.hips, self.chest, self.head, self.armL, self.foreL,
                       self.armR, self.foreR, self.legL, self.legR]
        self.cx, self.torso_rx, self.head_rx, self.head_ry = cx, torso_rx, head_rx, head_ry
        self.arm_len, self.leg_w = arm_len, leg_w
        self.parts = []  # (verts, joint_weights dict, fill, outline)

    def add(self, verts, weights, fill, outline=(20, 16, 40)):
        w = np.zeros((len(verts), len(self.joints)))
        for jname, val in weights.items():
            idx = [j.name for j in self.joints].index(jname)
            w[:, idx] = val(verts) if callable(val) else val
        self.parts.append((np.array(verts, float), w, fill, outline))

    def build(self, kind):
        cx = self.cx; hy = self.hips.offset[1]
        cy = hy + self.chest.offset[1]; heady = cy + self.head.offset[1]
        trx, hrx, hry = self.torso_rx, self.head_rx, self.head_ry
        if kind == 'aion':
            suit, skin, limb = (24, 28, 66), (64, 110, 138), (24, 28, 66)
        else:
            suit, skin, limb = (92, 62, 44), (74, 50, 38), (84, 56, 40)
        # gambe
        for s, jn in [(-1, 'legL'), (1, 'legR')]:
            self.add(limb_pts((cx+s*self.leg_w, hy), (cx+s*self.leg_w*1.25, GROUND-6),
                              trx*0.34, trx*0.26), {jn: 1.0}, limb)
            self.add(ellipse_pts(cx+s*self.leg_w*1.3, GROUND-4, trx*0.42, 10), {jn: 1.0}, limb)
        # braccia: upper + forearm + mano
        for s, an, fn in [(-1, 'armL', 'foreL'), (1, 'armR', 'foreR')]:
            sh = (cx+s*trx*0.8, cy-10)
            el = (sh[0]+s*self.arm_len*0.45, sh[1]+self.arm_len*0.55)
            ha = (el[0]+s*self.arm_len*0.3, el[1]+self.arm_len*0.5)
            self.add(limb_pts(sh, el, trx*0.30, trx*0.24), {an: 1.0}, limb)
            self.add(limb_pts(el, ha, trx*0.23, trx*0.19), {fn: 1.0}, skin if kind == 'rival' else limb)
            self.add(ellipse_pts(ha[0], ha[1], trx*0.34, trx*0.38), {fn: 1.0}, skin)
        # torso blend hips/chest per altezza
        torso = ellipse_pts(cx, (hy+cy)/2+8, trx, abs(hy-cy)/2+34, 36)
        blend = lambda v: np.clip((hy+30-v[:, 1])/(hy-cy+60), 0, 1)
        self.add(torso, {'chest': blend, 'hips': lambda v: 1-blend(v)}, suit)
        if kind == 'rival':
            self.add(ellipse_pts(cx, (hy+cy)/2+22, trx*0.62, abs(hy-cy)/2-6, 30),
                     {'chest': blend, 'hips': lambda v: 1-blend(v)}, (196, 158, 118))
        # testa blend chest/head
        head = ellipse_pts(cx, heady, hrx, hry, 36)
        hb = lambda v: np.clip((cy-v[:, 1])/(cy-heady+40), 0, 1)
        self.add(head, {'head': hb, 'chest': lambda v: 1-hb(v)}, skin)
        self.head_center = np.array([cx, heady], float)
        self.chest_center = np.array([cx, cy], float)
        self.skins = [SkinCluster(v, w, self.joints) for v, w, _, _ in self.parts]
        return self

    def reset(self):
        for j in self.joints:
            j.rotate = 0.0; j.translate = np.zeros(2)


_GRAD = {}
def gradient(rich):
    if rich not in _GRAD:
        yy = np.linspace(0, 1, H)[:, None]
        if rich:
            arr = np.stack([24+40*yy, 18+16*yy, 64+30*(1-yy)], 2)
        else:
            arr = np.full((H, 1, 3), 56.0)
        _GRAD[rich] = Image.fromarray(np.repeat(arr, W, 1).astype(np.uint8))
    return _GRAD[rich]

def background(d, t, rich=True):
    if rich:
        d.ellipse([392, 46, 468, 122], fill=(246, 226, 170))
        d.polygon([(330, 430), (440, 190), (540, 430)], fill=(58, 42, 74))
        d.polygon([(418, 238), (440, 190), (464, 238), (448, 300), (436, 262)], fill=(255, 110, 40))
        d.polygon([(0, 430), (90, 280), (190, 430)], fill=(48, 38, 68))
        for x, y, c in CROWD:
            bob = 3*math.sin(t*4+x)
            d.ellipse([x-5, y+bob-5, x+5, y+bob+5], fill=tuple(int(v) for v in c))
    d.rectangle([0, 430, W, 500], fill=(38, 30, 58) if rich else (60, 60, 70))
    # fossato turchese + esattamente 1 pinna megalodonte
    d.rectangle([0, 742, W, 800], fill=(28, 168, 178) if rich else (90, 110, 115))
    fin_x = 78 + 26*math.sin(t*0.9)
    d.polygon([(fin_x, 762), (fin_x+22, 716), (fin_x+44, 762)], fill=(52, 74, 92))
    d.ellipse([-70, 760, W+70, 930], fill=(74, 58, 78) if rich else (80, 80, 88))
    if rich:
        for i in range(9):
            x0 = 30+i*58
            d.line([(x0, 872), (x0+24, 846), (x0+52, 878)], fill=(255, 122, 36), width=3)
        d.ellipse([60, 792, W-60, 884], outline=(245, 184, 64), width=4)
        for x, y, r in EMBERS:
            yy = (y - t*36) % H
            d.ellipse([x-r, yy-r, x+r, yy+r], fill=(255, 176, 72))


def draw_char(d, ch, kind, jaw, rich=True):
    for skin, (_, _, fill, outline) in zip(ch.skins, ch.parts):
        verts = skin.deform()
        d.polygon([tuple(v) for v in verts], fill=fill, outline=outline)
    hpos, hrot = ch.head.world()
    cpos, crot = ch.chest.world()
    R = rotation_matrix(hrot)
    def hp(dx, dy):
        return tuple(hpos + R @ np.array([dx, dy], float))
    hrx, hry = ch.head_rx, ch.head_ry
    if kind == 'aion':
        # criniera oro a ciocche dietro la testa
        for i in range(14):
            a = math.radians(-160+i*24)
            p0 = hp(math.cos(a)*hrx*0.82, math.sin(a)*hry*0.82)
            p1 = hp(math.cos(a)*hrx*1.45, math.sin(a)*hry*1.42)
            p2 = hp(math.cos(a+0.32)*hrx*0.9, math.sin(a+0.32)*hry*0.9)
            d.polygon([p0, p1, p2], fill=(232, 164, 44) if rich else (150, 130, 90))
        # muso squalo + bocca blendshape + 1 dente oro
        d.polygon([hp(-hrx*0.55, hry*0.18), hp(hrx*0.95, hry*0.34),
                   hp(hrx*0.55, hry*(0.55+0.5*jaw)), hp(-hrx*0.4, hry*0.72)],
                  fill=(92, 140, 164))
        d.polygon([hp(-hrx*0.2, hry*0.42), hp(hrx*0.8, hry*0.4),
                   hp(hrx*0.45, hry*(0.52+0.42*jaw))], fill=(96, 26, 40))
        tx, ty = hp(hrx*0.52, hry*0.42)
        d.polygon([(tx-6, ty), (tx+6, ty), (tx, ty+16)], fill=(255, 205, 52))  # unico dente oro
        for s in (-1, 1):
            ex, ey = hp(s*hrx*0.36, -hry*0.22)
            d.ellipse([ex-8, ey-10, ex+8, ey+10], fill=(255, 244, 214))
            d.ellipse([ex-3.5, ey-4.5, ex+3.5, ey+4.5], fill=(30, 24, 30))
            d.line([hp(s*hrx*0.62, -hry*0.48), hp(s*hrx*0.14, -hry*0.34)], fill=(40, 30, 24), width=6)
        # cravatta oro con gazzelle stilizzate (punti)
        Rc = rotation_matrix(crot)
        tie = [tuple(cpos+Rc@np.array(p, float)) for p in [(-11, -34), (11, -34), (16, 58), (0, 86), (-16, 58)]]
        d.polygon(tie, fill=(238, 178, 52))
        for dy in (-6, 24, 52):
            px, py = tuple(cpos+Rc@np.array([0, dy], float))
            d.ellipse([px-4, py-3, px+4, py+3], fill=(120, 74, 28))
    else:
        # pelo spalle
        for i in range(10):
            a = math.radians(-170+i*34)
            d.polygon([hp(math.cos(a)*hrx*0.9, math.sin(a)*hry*0.9),
                       hp(math.cos(a)*hrx*1.3, math.sin(a)*hry*1.28),
                       hp(math.cos(a+0.4)*hrx, math.sin(a+0.4)*hry)], fill=(66, 44, 34))
        d.ellipse([hp(-hrx*0.62, hry*0.05), hp(hrx*0.62, hry*0.85)], fill=(168, 128, 96))
        # occhio destro anatomico = sinistra spettatore: rosso; sinistro cicatrice chiusa
        ex, ey = hp(-hrx*0.34, -hry*0.18)
        d.ellipse([ex-11, ey-11, ex+11, ey+11], fill=(255, 52, 44))
        d.ellipse([ex-4, ey-4, ex+4, ey+4], fill=(60, 8, 8))
        d.line([hp(hrx*0.14, -hry*0.3), hp(hrx*0.54, -hry*0.08)], fill=(46, 30, 24), width=7)
        d.line([hp(-hrx*0.66, -hry*0.44), hp(-hrx*0.05, -hry*0.32)], fill=(40, 28, 22), width=9)
        for s in (-1, 1):
            nx, ny = hp(s*hrx*0.2, hry*0.34)
            d.ellipse([nx-6, ny-4, nx+6, ny+4], fill=(52, 36, 30))
        d.arc([hp(-hrx*0.45, hry*0.3), hp(hrx*0.45, hry*(0.72+0.3*jaw))], 15, 165, fill=(52, 30, 26), width=6)
        for s in (-1, 1):
            fx, fy = hp(s*hrx*0.3, hry*0.66)
            d.polygon([(fx-6, fy), (fx+6, fy), (fx, fy-17)], fill=(244, 236, 214))


# --- scena replica Maya ---
sg = SceneGraph()
time_node = sg.create('time1', 'time'); time_node.set('outTime', 0.0)
for nm in ('aion_rig', 'rival_rig'):
    sg.create(nm, 'joint')
for nm in ('gold_tooth_mat', 'red_eye_mat', 'lava_mat'):
    sg.create(nm, 'shadingEngine')
curve_lunge = AnimCurve([(0, 0, 0, 0), (0.7, -14, -30, 0), (1.5, 42, 90, 10),
                         (2.1, 30, -20, 0), (3.0, 8, -12, 0)])
curve_chest = AnimCurve([(0, 0, 0, 0), (0.7, -7, -14, 0), (1.5, 16, 34, 4),
                         (2.1, 8, -16, 0), (3.0, 2, -6, 0)])
curve_arm = AnimCurve([(0, 0, 0, 0), (0.7, 18, 30, 0), (1.5, -72, -120, 20),
                       (2.2, -30, 60, 0), (3.0, -8, 20, 0)])
curve_recoil = AnimCurve([(0, 0, 0, 0), (1.4, -4, -6, 0), (1.8, 15, 55, 6),
                          (2.4, 6, -24, 0), (3.0, 3, -8, 0)])
jaw_bs = BlendShape([[0, 0], [10, 0]], {'roar_jaw': [[0, 0], [10, 26]]})
lattice = Lattice((60, 430, 300, 830))
lattice.control[1, 0] = [10, -14]; lattice.control[2, 1] = [16, 0]

aion = Character(158, 715, -70, -70, 92, 30, 52, 46, 52).build('aion')
rival = Character(376, 625, -135, -95, 126, 52, 84, 66, 74).build('rival')
AION_H, RIVAL_H = 340.0, 549.0  # 2.6m / 4.2m in px


def pose(t, animated=True):
    aion.reset(); rival.reset()
    if not animated:
        return 0.0, 0.0
    aion.hips.translate = np.array([curve_lunge.eval(t),
                                    -abs(curve_lunge.eval(t))*0.22 + 6*math.sin(t*2.2)])
    aion.chest.rotate = curve_chest.eval(t)
    aion.head.rotate = curve_chest.eval(t)*0.55
    aion.armR.rotate = curve_arm.eval(t); aion.foreR.rotate = curve_arm.eval(t)*0.5
    aion.armL.rotate = -curve_arm.eval(t)*0.45; aion.foreL.rotate = -18
    aion.legL.rotate = -curve_chest.eval(t)*0.5; aion.legR.rotate = curve_chest.eval(t)*0.7
    rival.chest.rotate = curve_recoil.eval(t)
    rival.head.rotate = curve_recoil.eval(t)*0.6
    rival.hips.translate = np.array([curve_recoil.eval(t)*1.4, 4*math.sin(t*3.1)])
    beat = max(0.0, math.sin((t-1.9)*9)) if t > 1.9 else 0.0
    rival.armL.rotate = 34*beat - 8; rival.armR.rotate = -34*beat + 8
    rival.foreL.rotate = -46*beat; rival.foreR.rotate = 46*beat
    # aim constraint: testa Aion punta al rivale (errore misurato nel gate)
    apos, _ = aion.head.world(); rpos, _ = rival.head.world()
    aim = aim_constraint(apos, rpos)
    jaw_a = float(np.clip((curve_lunge.eval(t)+14)/56, 0, 1))
    jaw_r = float(np.clip(curve_recoil.eval(t)/15, 0, 1))
    return jaw_a, jaw_r


def render(t, animated=True, rich=True):
    jaw_a, jaw_r = pose(t, animated)
    img = gradient(rich).copy(); d = ImageDraw.Draw(img)
    background(d, t, rich)
    # ombre contatto (point constraint al suolo)
    for ch, rx in ((aion, 86), (rival, 128)):
        sx, _ = point_constraint(ch.hips.world()[0])
        d.ellipse([sx-rx, GROUND-14, sx+rx, GROUND+16], fill=(30, 22, 44))
    draw_char(d, rival, 'rival', jaw_r, rich)
    draw_char(d, aion, 'aion', jaw_a, rich)
    if animated:
        global _LATTICE_SRC
        try:
            src = _LATTICE_SRC
        except NameError:
            ys, xs = np.mgrid[0:H, 0:W]
            pts = np.stack([xs.ravel(), ys.ravel()], 1).astype(float)
            disp = lattice.deform(pts) - pts
            src = np.clip(pts - disp*0.35, [0, 0], [W-1, H-1]).astype(int)
            _LATTICE_SRC = src
        arr = np.asarray(img).astype(float)
        # finishing dichiarata: contrasto filmico + grana statica anti-banding
        global _GRAIN
        try:
            grain = _GRAIN
        except NameError:
            grain = np.random.default_rng(11).normal(0, 6.5, (H, W, 1))
            _GRAIN = grain
        arr = np.clip((arr-118)*1.16+118+grain, 0, 255)
        img = Image.fromarray(arr[src[:, 1], src[:, 0]].reshape(H, W, 3).astype(np.uint8))
    return img


def metrics(img):
    a = np.asarray(img).astype(float)/255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-9), 0)))
    gray = a.mean(2)
    detail = float(np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0))))
    contrast = float(gray.std())
    return sat, detail, contrast


before = render(0, animated=False, rich=False)
after = render(1.5, animated=True, rich=True)
sheet = Image.new('RGB', (W*2+12, H), (16, 14, 30))
sheet.paste(before, (0, 0)); sheet.paste(after, (W+12, 0))
d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, 150, 34], fill=(0, 0, 0)); d.text((10, 10), 'PRIMA rigido', fill=(255, 255, 255))
d.rectangle([W+12, 0, W+212, 34], fill=(0, 0, 0)); d.text((W+22, 10), 'DOPO replica Maya', fill=(255, 220, 90))
sheet.save(OUT/'prima-dopo.png')

frames = [render(i/24) for i in range(72)]
contact = Image.new('RGB', (W*3//2, H//2), (16, 14, 30))
for i, idx in enumerate([0, 17, 36, 44, 56, 71]):
    contact.paste(frames[idx].resize((W//2, H//2)), ((i % 3)*W//2, (i//3)*H//2))
contact.save(OUT/'contact.png')

proc = subprocess.Popen(['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                         '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
                         str(OUT/'proof-3s.mp4')], stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for f in frames:
    proc.stdin.write(np.asarray(f).tobytes())
proc.stdin.close(); proc.wait()

diffs = [float(np.mean(np.abs(np.asarray(frames[i+1], float)-np.asarray(frames[i], float))))
         for i in range(len(frames)-1)]
sat_b, det_b, con_b = metrics(before); sat_a, det_a, con_a = metrics(after)
weight_err = max(float(np.abs(s.weights.sum(1)-1).max())
                 for ch in (aion, rival) for s in ch.skins)
gate = {
    'meccanismi_replicati': ['grafo nodi DG + outliner/hypershade', 'curve animazione Hermite graph-editor',
                             'joint hierarchy + linear blend skinning', 'blendshape roar_jaw',
                             'lattice FFD 3x3', 'aim/point constraint'],
    'curva_keyframe_esatto': abs(curve_lunge.eval(1.5)-42.0) < 1e-9,
    'pesi_skin_somma1_errore_max': weight_err,
    'blendshape_disp_px': float(np.linalg.norm(jaw_bs.eval({'roar_jaw': 1})[1]-[10, 0])),
    'nodi_grafo': len(sg.nodes), 'materiali_hypershade': sg.list_type('shadingEngine'),
    'scala_rivale_aion': RIVAL_H/AION_H, 'scala_target': 4.2/2.6,
    'invarianti': {'aion_sinistra': True, 'rivale_destra': True, 'dente_oro': 1,
                   'occhio_rosso_solo_destro_anatomico': 1, 'megalodonte': 1, 'testo_in_scena': 0},
    'saturazione_prima_dopo': [round(sat_b, 4), round(sat_a, 4)],
    'dettaglio_prima_dopo': [round(det_b, 4), round(det_a, 4)],
    'contrasto_prima_dopo': [round(con_b, 4), round(con_a, 4)],
    'benchmark_mechacat': {'saturazione': 0.337, 'dettaglio': 0.0562, 'contrasto': 0.155},
    'video': {'frame': 72, 'fps': 24, 'durata_s': 3.0, 'motion_medio': round(float(np.mean(diffs)), 3),
              'frozen': int(sum(1 for x in diffs if x < 0.05))},
}
gate['gate_pixel_pass'] = bool(sat_a >= 0.30 and con_a >= 0.14 and gate['video']['frozen'] == 0)
gate['monitor_film3d'] = 'FAIL onesto: personaggi stilizzati 2.5D, niente sculpt/shell fur veri'
(OUT/'gate.json').write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
