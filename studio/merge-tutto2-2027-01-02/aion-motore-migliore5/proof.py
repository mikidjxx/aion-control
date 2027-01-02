import glob, json, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw
import motore_migliore5 as mm

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sorted(glob.glob(os.path.expanduser(
    '~/workspace/your_files/aion-qualita1-shapekey-dettaglio-v009-frames/*.png')))
frames = [np.asarray(Image.open(p).convert('RGB')) for p in SRC]
seq = frames + frames[-2::-1]          # pingpong dichiarato: 23 frame
print('frame reali v009:', len(frames), 'sequenza proof:', len(seq), seq[0].shape)

machine = mm.profile_machine()
dr = float(np.mean([mm.dirty_ratio(seq[i-1], seq[i]) for i in range(1, len(seq))]))
plan = mm.choose_plan(machine, dr, seq[0].shape[0] * seq[0].shape[1])
print('macchina:', machine)
print('piano:', json.dumps(plan, indent=1), 'hash', mm.plan_hash(plan))

lut = mm.compile_lut()

# timing interlacciato frame-per-frame: il carico VM varia, cosi' baseline e
# ottimizzato subiscono la stessa contesa (niente vantaggio d'ordine)
base_fn = lambda f: mm.detail_baseline(mm.grade_baseline(f))
opt_fn = lambda f: mm.grade_optimized(f, lut, plan['detail_scale'])
base_fn(seq[0]); opt_fn(seq[0])  # warmup fuori misura
base_out, opt_out, t_base, t_opt = [], [], 0.0, 0.0
for f in seq:
    t0 = time.perf_counter(); base_out.append(base_fn(f)); t_base += time.perf_counter() - t0
    t0 = time.perf_counter(); opt_out.append(opt_fn(f)); t_opt += time.perf_counter() - t0

def metrics(out):
    sat, det, con = [], [], []
    for x in out:
        mx, mn = x.max(axis=2), x.min(axis=2)
        sat.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0))))
        g = x.mean(axis=2)
        det.append(float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))) / 2)
        con.append(float(g.std()))
    frozen = sum(1 for i in range(1, len(out))
                 if float(np.abs(out[i] - out[i-1]).mean()) < 1e-4)
    return {'saturazione': round(float(np.mean(sat)), 4),
            'dettaglio_gradiente': round(float(np.mean(det)), 4),
            'contrasto': round(float(np.mean(con)), 4),
            'frozen': frozen}

mb, mo = metrics(base_out), metrics(opt_out)
mse = float(np.mean([(a - b) ** 2 for a, b in zip(base_out, opt_out)]))
psnr = float(10 * np.log10(1.0 / mse)) if mse > 0 else 99.0
mae = float(np.mean([np.abs(a - b).mean() for a, b in zip(base_out, opt_out)])) * 255
speedup = t_base / max(t_opt, 1e-9)

gate = {
    'soluzione': 'Adaptive Engine Scheduler: profila macchina+shot, compila 64 strati in LUT, '
                 'dettaglio half-res, dirty-tile solo se conviene, concorrenza governata, '
                 'budget RAM/gate proxy/checkpoint per shot',
    'macchina': machine, 'piano_scelto': plan, 'plan_hash': mm.plan_hash(plan),
    'frame': len(seq), 'risoluzione_nativa': list(seq[0].shape[1::-1]),
    'tempo_baseline_s': round(t_base, 3), 'tempo_ottimizzato_s': round(t_opt, 3),
    'speedup': round(speedup, 2),
    'psnr_vs_baseline_db': round(psnr, 2), 'mae_vs_baseline_255': round(mae, 3),
    'metriche_baseline': mb, 'metriche_ottimizzato': mo,
    'benchmark_mecha_cat': {'saturazione': 0.337, 'dettaglio': 0.0562, 'contrasto': 0.155},
    'criteri': {'speedup>=3': speedup >= 3, 'psnr>=32db': psnr >= 32,
                'dettaglio>=90%_baseline': mo['dettaglio_gradiente'] >= 0.9 * mb['dettaglio_gradiente'],
                'frozen=0': mo['frozen'] == 0, 'entro_budget_ram': plan['entro_budget']},
}
gate['gate'] = 'PASS' if all(gate['criteri'].values()) else 'FAIL'
with open(os.path.join(HERE, 'gate.json'), 'w') as f:
    json.dump(gate, f, indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))

# prima/dopo: input | baseline | ottimizzato (frame centrale)
i = len(seq) // 2
panels = [Image.fromarray(seq[i]),
          Image.fromarray((base_out[i] * 255).astype(np.uint8)),
          Image.fromarray((opt_out[i] * 255).astype(np.uint8))]
labels = ['INPUT v009', f'BASELINE 64 strati {t_base:.2f}s', f'SCHEDULER {t_opt:.2f}s  x{speedup:.1f}']
W, H = panels[0].size
sheet = Image.new('RGB', (W * 3, H + 22), (16, 14, 32))
d = ImageDraw.Draw(sheet)
for k, (p, lab) in enumerate(zip(panels, labels)):
    sheet.paste(p, (k * W, 22)); d.text((k * W + 6, 5), lab, fill=(255, 220, 90))
sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
sheet.save(os.path.join(HERE, 'prima-dopo.png'))

# proof video ottimizzata, upscale dichiarato
tmp = os.path.join(HERE, '_frames'); os.makedirs(tmp, exist_ok=True)
for k, x in enumerate(opt_out):
    Image.fromarray((x * 255).astype(np.uint8)).save(os.path.join(tmp, f'f{k:03d}.png'))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12',
                '-i', os.path.join(tmp, 'f%03d.png'),
                '-vf', 'scale=540:960:flags=lanczos', '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', os.path.join(HERE, 'proof-2s.mp4')], check=True)
for p in glob.glob(os.path.join(tmp, '*.png')):
    os.remove(p)
os.rmdir(tmp)
print('proof scritta in', HERE)
