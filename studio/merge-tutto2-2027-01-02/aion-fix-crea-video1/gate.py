#!/usr/bin/env python3
"""Gate FixCreaVideo1: python3 gate.py /path/index-patchato.html"""
import pathlib, re, subprocess, sys, json, tempfile
s = pathlib.Path(sys.argv[1]).read_text()
checks = {
 "esempio_testo_esplicito": "describePreviewCall({text:ex})" in s,
 "esempio_riempie_textarea": "if(t){t.value=ex" in s,
 "stile_letto": "$('describe-style')?.value" in s,
 "stile_persistito": "overrides.style==='benchmark'" in s,
 "contatore_vivo": 'id="describe-count"' in s and "c.textContent=dtext.value.length" in s,
 "label_busy": "Sto preparando il piano" in s,
 "anti_doppio_describe": "if(describeState.busy)return" in s,
 "anti_doppio_engine": "eng.dataset.busy" in s,
 "retry_feedback": "Rimetto in coda" in s,
 "queue_guard": "Prima premi «Capisci e prepara il video»" in s,
 "job_crashproof": "j.params?.title" in s,
 "params_crashproof": "Array.isArray(e?.parameters)" in s,
 "esempi_fallback": "Gara nel vulcano, vince il criceto" in s,
 "css_focus_touch": "#describe-text:focus" in s and "min-height:52px" in s,
}
scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
    f.write(max(scripts, key=len)); js = f.name
checks["js_syntax"] = subprocess.run(["node", "--check", js]).returncode == 0
out = {"gate": "PASS" if all(checks.values()) else "FAIL", "checks": checks,
       "passed": sum(checks.values()), "total": len(checks)}
print(json.dumps(out, ensure_ascii=False, indent=1))
pathlib.Path(__file__).with_name("gate.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
sys.exit(0 if out["gate"] == "PASS" else 1)
