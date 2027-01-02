#!/usr/bin/env python3
"""VerificaPreMerge2 AION: controllo fail-closed prima di un merge raggruppato.

Controlla le consegne agente successive all'ultimo merge noto (PR #486,
2027-01-02 05:59:14 UTC): completezza, JSON, sintassi Python/JS, UTF-8,
segreti, file pesanti/binari da escludere e duplicati di script.
Non esegue codice degli agenti, non fa merge, non spende quota.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = Path.home() / "workspace" / "your_files"
OUT = BASE / "aion-verifica-premerge2"
CUTOFF = datetime(2027, 1, 2, 5, 59, 14, tzinfo=timezone.utc).timestamp()
TEXT_EXT = {".py", ".js", ".mjs", ".json", ".md", ".txt", ".html", ".css", ".glsl", ".wgsl", ".mtlx", ".yml", ".yaml", ".toml"}
SCRIPT_EXT = {".py", ".js", ".mjs", ".c"}
HEAVY_BYTES = 5_000_000
SECRET_PATTERNS = [
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("api_key_like", re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b")),
    ("bearer", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{32,}")),
    ("password_assign", re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*['\"][^'\"]{12,}['\"]")),
]
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|changeme|your[_-]|xxx+|<[^>]+>|\$\{|os\.environ|getenv)")


def files_in(d: Path):
    try:
        return [p for p in d.iterdir() if p.is_file()]
    except OSError:
        return []


def completeness(d: Path):
    fs = files_in(d)
    names = [p.name.lower() for p in fs]
    return {
        "gate": any(n.startswith("gate") and n.endswith(".json") for n in names),
        "report": any(n == "report.md" or n.endswith("-report.md") or n.endswith("_report.md") for n in names),
        "script": any(p.suffix.lower() in SCRIPT_EXT for p in fs),
        "prima_dopo": any("prima-dopo" in n and n.endswith(".png") and p.stat().st_size > 10_000
                          for n, p in zip(names, fs)),
    }


def gate_status(obj):
    """Estrae un verdetto prudente dai gate JSON eterogenei."""
    found = []
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                lk = str(k).lower()
                if lk in {"pass", "gate_pass", "passed", "ok", "success"} and isinstance(v, bool):
                    found.append(v)
                elif lk in {"verdict", "status", "gate", "result", "esito"} and isinstance(v, str):
                    u = v.upper()
                    if "PASS" in u:
                        found.append(True)
                    elif "FAIL" in u:
                        found.append(False)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(obj)
    if not found:
        return "sconosciuto"
    return "pass" if all(found) else ("misto" if any(found) else "fail")


def audit_candidate(d: Path):
    fs = files_in(d)
    comp = completeness(d)
    reasons = [f"manca {k}" for k, v in comp.items() if not v]
    json_ok = json_bad = 0
    statuses = []
    py_ok = py_bad = 0
    js_ok = js_bad = 0
    utf8_bad = []
    secrets = []
    heavy = []
    script_hashes = {}
    for p in fs:
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > HEAVY_BYTES:
            heavy.append({"file": p.name, "bytes": size})
        if p.suffix.lower() in SCRIPT_EXT and size <= HEAVY_BYTES:
            try:
                script_hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
            except OSError:
                pass
        if p.name.lower().startswith("gate") and p.suffix.lower() == ".json":
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
                json_ok += 1
                statuses.append(gate_status(obj))
            except Exception as e:
                json_bad += 1
                reasons.append(f"gate JSON invalido {p.name}: {type(e).__name__}")
        if p.suffix.lower() == ".py" and size <= 2_000_000:
            try:
                compile(p.read_text(encoding="utf-8"), str(p), "exec")
                py_ok += 1
            except Exception as e:
                py_bad += 1
                reasons.append(f"Python non compila {p.name}: {type(e).__name__}")
        if p.suffix.lower() in {".js", ".mjs"} and size <= 2_000_000:
            try:
                r = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, timeout=10)
                if r.returncode == 0:
                    js_ok += 1
                else:
                    js_bad += 1
                    reasons.append(f"JS sintassi {p.name}")
            except Exception:
                js_bad += 1
                reasons.append(f"JS non verificabile {p.name}")
        if p.suffix.lower() in TEXT_EXT and size <= 2_000_000:
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                utf8_bad.append(p.name)
                reasons.append(f"UTF-8 invalido {p.name}")
                continue
            except OSError:
                continue
            for label, pat in SECRET_PATTERNS:
                for m in pat.finditer(text):
                    if not PLACEHOLDER.search(m.group(0)):
                        secrets.append({"file": p.name, "tipo": label})
    if secrets:
        reasons.append(f"possibili segreti: {len(secrets)}")
    ready = not reasons
    return {
        "dir": d.name,
        "mtime_utc": datetime.fromtimestamp(d.stat().st_mtime, timezone.utc).isoformat(),
        "completezza": comp,
        "completa_4su4": all(comp.values()),
        "gate_json_ok": json_ok, "gate_json_bad": json_bad, "gate_status": statuses,
        "python_ok": py_ok, "python_bad": py_bad, "js_ok": js_ok, "js_bad": js_bad,
        "utf8_bad": utf8_bad, "segreti": secrets, "pesanti_da_escludere": heavy,
        "script_hash": script_hashes,
        "pronta_merge": ready,
        "blocchi": reasons,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_dirs = sorted([p for p in BASE.iterdir() if p.is_dir() and p.name.startswith("aion-") and p != OUT])
    candidates = [p for p in all_dirs if p.stat().st_mtime >= CUTOFF]
    audits = [audit_candidate(p) for p in candidates]
    # duplicati script tra candidate
    by_hash = defaultdict(list)
    for a in audits:
        for fname, h in a["script_hash"].items():
            by_hash[h].append(f"{a['dir']}/{fname}")
    duplicates = [v for v in by_hash.values() if len(v) > 1]
    complete_all = sum(1 for p in all_dirs if all(completeness(p).values()))
    summary = {
        "verificatore": "VerificaPreMerge2",
        "snapshot_utc": datetime.now(timezone.utc).isoformat(),
        "cutoff_ultimo_merge": "PR #486 2027-01-02T05:59:14Z",
        "cartelle_agente_totali": len(all_dirs),
        "complete_4su4_totali": complete_all,
        "candidate_dopo_merge": len(audits),
        "candidate_complete_4su4": sum(a["completa_4su4"] for a in audits),
        "pronte_merge": sum(a["pronta_merge"] for a in audits),
        "bloccate": sum(not a["pronta_merge"] for a in audits),
        "gate_json_ok": sum(a["gate_json_ok"] for a in audits),
        "gate_json_bad": sum(a["gate_json_bad"] for a in audits),
        "python_ok": sum(a["python_ok"] for a in audits),
        "python_bad": sum(a["python_bad"] for a in audits),
        "js_ok": sum(a["js_ok"] for a in audits),
        "js_bad": sum(a["js_bad"] for a in audits),
        "possibili_segreti": sum(len(a["segreti"]) for a in audits),
        "file_pesanti_da_escludere": sum(len(a["pesanti_da_escludere"]) for a in audits),
        "gruppi_script_duplicati": len(duplicates),
        "gate_status_counter": dict(Counter(s for a in audits for s in a["gate_status"])),
        "regole": ["niente carta/spesa", "YouTube diretto in pausa", "EverX evitato",
                   "MiniMax/Hunyuan UE vietati", "Kaggle mai pubblicabile",
                   "merge solo con approvazione Mirko o suo delegato esplicito"],
        "verdetto": "PASS" if audits and all(a["gate_json_bad"] == 0 and a["python_bad"] == 0
                                          and not a["segreti"] for a in audits) else "FAIL",
        "nota": "PASS del verificatore = nessun JSON/Python rotto ne segreto nelle candidate; "
                "le incomplete restano bloccate singolarmente, non entrano nel merge.",
    }
    audit = {"summary": summary, "candidate": audits, "duplicati_script": duplicates}
    (OUT / "audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "gate.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    make_image(summary)
    make_report(summary, audits, duplicates)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def make_image(s):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), (16, 14, 42))
    dr = ImageDraw.Draw(img)
    def font(sz, bold=False):
        paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        try:
            return ImageFont.truetype(paths[0], sz)
        except OSError:
            return ImageFont.load_default()
    dr.text((60, 50), "VERIFICA PRE-MERGE 2", font=font(54, True), fill=(255, 210, 63))
    dr.text((60, 125), "Candidate dopo PR #486 - fail-closed", font=font(32), fill=(220, 220, 255))
    rows = [
        ("PRIMA: merge alla cieca", s["candidate_dopo_merge"], (150, 150, 180)),
        ("DOPO: pronte verificate", s["pronte_merge"], (64, 220, 140)),
        ("Bloccate incomplete/rotte", s["bloccate"], (255, 110, 110)),
        ("Complete 4/4", s["candidate_complete_4su4"], (120, 190, 255)),
    ]
    maxv = max(1, max(v for _, v, _ in rows))
    y = 260
    for label, val, color in rows:
        dr.text((60, y), label, font=font(34, True), fill=(255, 255, 255))
        dr.rounded_rectangle([60, y + 52, 1020, y + 112], radius=18, fill=(45, 42, 82))
        dr.rounded_rectangle([60, y + 52, 60 + int(960 * val / maxv), y + 112], radius=18, fill=color)
        dr.text((940, y), str(val), font=font(40, True), fill=color)
        y += 190
    lines = [
        f"Gate JSON validi {s['gate_json_ok']} / rotti {s['gate_json_bad']}",
        f"Python compila {s['python_ok']} / rotti {s['python_bad']}   JS ok {s['js_ok']} / rotti {s['js_bad']}",
        f"Possibili segreti {s['possibili_segreti']}   Pesanti da escludere {s['file_pesanti_da_escludere']}",
        f"Cartelle agente {s['cartelle_agente_totali']} - complete {s['complete_4su4_totali']}",
        "Livello animazione 55,1/100 - film-3D ancora FAIL",
        "Nessun merge eseguito da questo verificatore",
    ]
    y += 10
    for line in lines:
        dr.text((60, y), line, font=font(30), fill=(235, 235, 255))
        y += 52
    img.save(OUT / "prima-dopo.png")


def make_report(s, audits, duplicates):
    ready = [a["dir"] for a in audits if a["pronta_merge"]]
    blocked = [(a["dir"], "; ".join(a["blocchi"])) for a in audits if not a["pronta_merge"]]
    lines = [
        "# VerificaPreMerge2 - verifica tutto prima del merge",
        "",
        f"Snapshot UTC: {s['snapshot_utc']}",
        f"Cutoff ultimo merge: {s['cutoff_ultimo_merge']}",
        "",
        "## Esito",
        f"- Candidate dopo PR #486: **{s['candidate_dopo_merge']}**",
        f"- Pronte al merge raggruppato: **{s['pronte_merge']}**",
        f"- Bloccate fail-closed: **{s['bloccate']}**",
        f"- Complete 4/4 tra candidate: **{s['candidate_complete_4su4']}**",
        f"- Gate JSON validi/rotti: **{s['gate_json_ok']}/{s['gate_json_bad']}**",
        f"- Python compila/rotti: **{s['python_ok']}/{s['python_bad']}**; JS ok/rotti: **{s['js_ok']}/{s['js_bad']}**",
        f"- Possibili segreti: **{s['possibili_segreti']}**",
        f"- File pesanti >5MB da escludere dal repo: **{s['file_pesanti_da_escludere']}**",
        f"- Gruppi script duplicati: **{len(duplicates)}**",
        f"- Verdetto verificatore: **{s['verdetto']}**",
        "",
        "## Pronte",
        *[f"- `{x}`" for x in ready],
        "",
        "## Bloccate con motivo",
        *[f"- `{d}`: {r}" for d, r in blocked],
        "",
        "## Regole dure",
        *[f"- {r}" for r in s["regole"]],
        "",
        "Gap onesto: verifica di processo/integrita, non qualita visiva. Livello animazione "
        "55,1/100, monitor film-3D FAIL finche forme/acting <85. Snapshot su cartelle ancora "
        "in scrittura da altri agenti: riverificare subito prima del merge vero. "
        "Nel merge raggruppato con approvazione Mirko: modulo + gate + report + audit, PNG fuori repo.",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
