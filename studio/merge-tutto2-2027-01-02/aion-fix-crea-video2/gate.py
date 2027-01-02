#!/usr/bin/env python3
"""Gate FixCreaVideo2: patch su copia temporanea, sintassi JS, idempotenza, PNG prima/dopo."""
import json, pathlib, re, shutil, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).parent
SRC = pathlib.Path.home() / "workspace/aion-flow-merge-work/public/index.html"
checks = {}
def ok(name, cond): checks[name] = bool(cond); print(("PASS " if cond else "FAIL ") + name)

with tempfile.TemporaryDirectory() as td:
    work = pathlib.Path(td) / "index.html"; shutil.copy(SRC, work)
    before = work.read_text(errors="ignore")
    r1 = subprocess.run([sys.executable, str(HERE / "fix_crea_video.py"), str(work)], capture_output=True, text=True)
    after = work.read_text(errors="ignore")
    r2 = subprocess.run([sys.executable, str(HERE / "fix_crea_video.py"), str(work)], capture_output=True, text=True)
    ok("patch_applicata", r1.returncode == 0 and after != before)
    ok("idempotente", r2.returncode == 0 and "nessuna modifica" in r2.stdout)
    for name, needle in [
        ("stile_letto_e_persistito", "$('describe-style')?.value" in after and "overrides.style" in after),
        ("contatore_live", 'id="describe-count"' in after and "c.textContent=dtext.value.length" in after),
        ("chip_non_azzerati", "...describeState.overrides,...(dur?" in after),
        ("busy_guard_describe", "if(describeState.busy)return" in after),
        ("piano_stale_bloccato", "describeState.planText" in after),
        ("engine_submit_feedback", "Accodamento…" in after and "btn.disabled=true" in after),
        ("numeri_validati", "Number.isFinite(body[p.id])" in after),
        ("lines_default_sicuro", "Array.isArray(p.default)" in after),
        ("writing_include_input", "'TEXTAREA','SELECT','INPUT'" in after),
        ("touch_48px_font16", "min-height:48px" in after and "#describe-form textarea{font-size:16px" in after),
        ("retry_feedback", "Rimetto in coda…" in after),
    ]: ok(name, needle)
    ok("stile_morto_prima", "$('describe-style')" not in before)
    # sintassi JS di tutti gli script inline, prima e dopo
    for label, html in [("prima", before), ("dopo", after)]:
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
        good = True
        for i, js in enumerate(scripts):
            f = pathlib.Path(td) / f"{label}{i}.js"; f.write_text(js)
            if subprocess.run(["node", "--check", str(f)], capture_output=True).returncode != 0: good = False
        ok(f"sintassi_js_{label}_{len(scripts)}_script", good)

# PNG prima/dopo (schema onesto, non screenshot live: login token richiesto)
try:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1200, 675), (18, 16, 48)); dr = ImageDraw.Draw(img)
    dr.rectangle([30, 30, 580, 645], fill=(52, 44, 92)); dr.rectangle([620, 30, 1170, 645], fill=(30, 64, 74))
    lines_l = ["PRIMA - Crea video", "", "x Stile: select morta (mai letta)", "x Contatore fermo mentre scrivi",
               "x Chip vince/mood azzerati al submit", "x Doppio click = doppio job", "x Nessun feedback accodamento",
               "x Refresh ruba focus dagli input", "x Piano vecchio accodato col testo nuovo", "x Tasti piccoli, font <16px (zoom iOS)"]
    lines_r = ["DOPO - FixCreaVideo2", "", "v Stile letto, salvato, selezionato", "v Contatore live x/500",
               "v Chip preservati", "v Busy guard + pulsante disabilitato", "v 'Accodamento...' / 'Sto capendo...'",
               "v writing() include INPUT", "v Testo cambiato: ricontrollo piano", "v Touch 48px, font 16px, CTA sticky mobile"]
    for x, lines in [(55, lines_l), (645, lines_r)]:
        for i, t in enumerate(lines): dr.text((x, 60 + i * 52), t, fill=(255, 220, 90) if i == 0 else (240, 240, 255))
    img.save(HERE / "prima-dopo.png"); ok("png_prima_dopo", True)
except Exception as e:
    ok("png_prima_dopo", False); print(e)

gate = {"fix": "FixCreaVideo2", "checks": checks, "pass": all(checks.values()),
        "nota": "patch testata su copia di aion-flow-merge-work/public/index.html (post PR #477); click live dietro login token da verificare dopo merge approvato"}
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print("GATE", "PASS" if gate["pass"] else "FAIL", f"{sum(checks.values())}/{len(checks)}")
sys.exit(0 if gate["pass"] else 1)
