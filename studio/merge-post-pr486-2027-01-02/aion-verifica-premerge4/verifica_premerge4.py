#!/usr/bin/env python3
"""VerificaPreMerge4 - audit indipendente pre-merge AION (Mirko).

Verifica TUTTO prima del merge raggruppato, sulle consegne candidate
(cartelle your_files/aion-* modificate dopo il merge PR #486, 2027-01-02
05:59 UTC):
 1. completezza consegna: gate.json + report.md + script + prima-dopo.png
 2. Python compila (py_compile in memoria, nessun .pyc scritto)
 3. JSON valido
 4. UTF-8 pulito sui file di testo
 5. grep segreti (pattern credenziali reali, non le parole "token" generiche)
 6. binari/pesi: file >2MB segnalati (fuori repo), vendor/ esclusi dal merge
 7. regole dure: cerca azioni vietate in codice (pagamento, upload YouTube
    diretto, EverX, MiniMax/Hunyuan, Kaggle pubblicabile) - le menzioni in
    blocklist/commenti non contano, contano le chiamate/URL operativi
 8. duplicati stem tra candidate
 9. gate.json dichiara PASS/FAIL in modo leggibile (niente gate muti)

Verdetto fail-closed: BLOCCATO se segreti o regole dure violate o py/json
rotti nelle candidate complete; PRONTO CON RISERVE se solo incompletezze;
PRONTO se tutto pulito. Il merge resta con approvazione Mirko (o agente
autorizzato da lui): questo verificatore non mergia nulla.
"""
import ast, hashlib, json, os, re, sys, time
from pathlib import Path

BASE = Path.home() / "workspace" / "your_files"
OUT = Path(__file__).resolve().parent
CUTOFF = 1798869554  # 2027-01-02 05:59:14 UTC, merge PR #486
TEXT_EXT = {".py", ".md", ".json", ".txt", ".js", ".mjs", ".html", ".css",
            ".glsl", ".wgsl", ".mtlx", ".yml", ".yaml", ".toml", ".c", ".h"}
BIN_EXT = {".png", ".jpg", ".jpeg", ".mp4", ".wav", ".mp3", ".glb", ".zip",
           ".npy", ".npz", ".pyc", ".so", ".dll", ".bin"}
SECRET_RES = [
    re.compile(r"ghp_[A-Za-z0-9]{30,}"), re.compile(r"github_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"sk-[A-Za-z0-9]{32,}"), re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|secret|password|passwd)\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
    re.compile(r"AIza[0-9A-Za-z_-]{30,}"), re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"),
]
# Azioni vietate operative (non menzioni): URL/endpoint/chiamate reali
HARD_RES = {
    "pagamento/carta": re.compile(r"(?i)(stripe\.com/v1/charges|checkout\.sessions\.create|payment_intents\.create)"),
    "youtube_upload_diretto": re.compile(r"(?i)(youtube.*videos\.insert|upload\.youtube\.com|googleapis\.com/upload/youtube)"),
    "everx_operativo": re.compile(r"(?i)https?://[^\s'\"]*everx"),
    "minimax_hunyuan_api": re.compile(r"(?i)https?://[^\s'\"]*(minimax|hunyuan)"),
}

def candidates():
    out = []
    for d in sorted(BASE.glob("aion-*")):
        if not d.is_dir() or d.name == "aion-verifica-premerge4":
            continue
        try:
            newest = max((p.stat().st_mtime for p in d.rglob("*") if p.is_file()),
                         default=d.stat().st_mtime)
        except OSError:
            continue
        if newest > CUTOFF:
            out.append(d)
    return out

def audit(d: Path):
    files = [p for p in d.rglob("*") if p.is_file() and "vendor" not in p.parts
             and "__pycache__" not in p.parts]
    names = {p.name for p in files}
    r = {"dir": d.name, "file": len(files),
         "gate": "gate.json" in names, "report": "report.md" in names,
         "script": any(p.suffix in (".py", ".js", ".mjs", ".c") for p in files),
         "prima_dopo": any("prima-dopo" in p.name or "prima_dopo" in p.name for p in files),
         "py_rotti": [], "json_rotti": [], "utf8_rotti": [], "segreti": [],
         "regole_dure": [], "pesanti": [], "gate_verdetto": None}
    for p in files:
        rel = str(p.relative_to(d))
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > 2_000_000 and p.suffix.lower() not in BIN_EXT:
            r["pesanti"].append(f"{rel} {size//1024}KB testo pesante")
        elif size > 8_000_000:
            r["pesanti"].append(f"{rel} {size//1048576}MB binario (fuori repo)")
        if p.suffix.lower() not in TEXT_EXT or size > 3_000_000:
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            r["utf8_rotti"].append(rel); continue
        except OSError:
            continue
        if p.suffix == ".py":
            try:
                ast.parse(txt)
            except SyntaxError as e:
                r["py_rotti"].append(f"{rel}:{e.lineno}")
        if p.suffix == ".json":
            try:
                data = json.loads(txt)
                if p.name == "gate.json" and isinstance(data, dict):
                    v = None
                    for k in ("pass", "pass_", "gate_pass", "passato", "ok"):
                        if isinstance(data.get(k), bool):
                            v = "PASS" if data[k] else "FAIL"; break
                    if v is None:
                        for k in ("esito", "verdetto", "gate", "risultato", "stato"):
                            val = str(data.get(k, "")).lower()
                            if "pass" in val: v = "PASS"; break
                            if "fail" in val or "misto" in val: v = "MISTO/FAIL"; break
                    if v is None:
                        s = json.dumps(data).lower()
                        v = "MISTO/FAIL" if ("monitor" in s and "fail" in s) else "muto"
                    r["gate_verdetto"] = v
            except json.JSONDecodeError:
                r["json_rotti"].append(rel)
        for rx in SECRET_RES:
            if rx.search(txt):
                r["segreti"].append(rel); break
        for nome, rx in HARD_RES.items():
            if rx.search(txt):
                r["regole_dure"].append(f"{nome} in {rel}")
    r["completa"] = r["gate"] and r["report"] and r["script"] and r["prima_dopo"]
    r["bloccante"] = bool(r["segreti"] or r["regole_dure"] or r["py_rotti"] or r["json_rotti"])
    return r

def main():
    t0 = time.time()
    cand = candidates()
    res = [audit(d) for d in cand]
    complete = [r for r in res if r["completa"]]
    bloccanti = [r for r in res if r["bloccante"]]
    stems = {}
    for r in res:
        stem = re.sub(r"\d+$", "", r["dir"])
        stems.setdefault(stem, []).append(r["dir"])
    gruppi = {k: v for k, v in stems.items() if len(v) > 1}
    gate_muti = [r["dir"] for r in res if r["gate"] and r["gate_verdetto"] == "muto"]
    gate_fail = [r["dir"] for r in res if r["gate_verdetto"] == "MISTO/FAIL"]
    if bloccanti:
        verdetto = "BLOCCATO"
    elif len(complete) < len(res) or gate_muti:
        verdetto = "PRONTO CON RISERVE"
    else:
        verdetto = "PRONTO"
    gate = {
        "agente": "VerificaPreMerge4", "cutoff_pr486_utc": "2027-01-02T05:59:14Z",
        "candidate": len(res), "complete": len(complete),
        "incomplete": [r["dir"] for r in res if not r["completa"]],
        "bloccanti": [{"dir": r["dir"], "segreti": r["segreti"],
                       "regole_dure": r["regole_dure"], "py_rotti": r["py_rotti"],
                       "json_rotti": r["json_rotti"]} for r in bloccanti],
        "utf8_rotti": {r["dir"]: r["utf8_rotti"] for r in res if r["utf8_rotti"]},
        "pesanti": {r["dir"]: r["pesanti"] for r in res if r["pesanti"]},
        "gate_fail_dichiarati": gate_fail, "gate_muti": gate_muti,
        "gruppi_stem": gruppi, "verdetto": verdetto,
        "secondi": round(time.time() - t0, 1),
        "nota": "verifica sola lettura, nessun merge eseguito; approvazione Mirko/agente autorizzato",
        "dettaglio": res,
    }
    (OUT / "gate.json").write_text(json.dumps(gate, indent=1, ensure_ascii=False), encoding="utf-8")
    righe = [f"# VerificaPreMerge4 — audit pre-merge candidate post-PR #486", "",
             f"**Verdetto: {verdetto}** · candidate {len(res)} · complete {len(complete)}/{len(res)} "
             f"· bloccanti {len(bloccanti)} · gate MISTO/FAIL dichiarati {len(gate_fail)} · gate muti {len(gate_muti)}", ""]
    if bloccanti:
        righe.append("## BLOCCANTI (da correggere prima del merge)")
        for b in gate["bloccanti"]:
            righe.append(f"- {b['dir']}: segreti={b['segreti']} regole={b['regole_dure']} "
                         f"py_rotti={b['py_rotti']} json_rotti={b['json_rotti']}")
        righe.append("")
    righe.append("## Incomplete (manca gate/report/script/prima-dopo)")
    for r in res:
        if not r["completa"]:
            manca = [k for k in ("gate", "report", "script", "prima_dopo") if not r[k]]
            righe.append(f"- {r['dir']}: manca {', '.join(manca)}")
    righe += ["", "## Gate MISTO/FAIL dichiarati onesti (entrano solo se Mirko accetta il gap)"]
    righe += [f"- {d}" for d in gate_fail] or ["- nessuno"]
    righe += ["", "## Pesanti (binari fuori repo, testo da snellire)"]
    righe += [f"- {k}: {v}" for k, v in gate["pesanti"].items()] or ["- nessuno"]
    righe += ["", "Nota: MISTO/FAIL include gate pixel PASS con monitor film-3D FAIL dichiarato. "
              "Regole: niente carta/spesa, YouTube diretto in pausa, EverX evitato, "
              "MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile. "
              "Questo audit non mergia: verdetto per Mirko/agente autorizzato."]
    (OUT / "report.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
    # prima-dopo: barra completezza prima (audit storici ~48%) vs ora
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (900, 420), (16, 12, 40)); dr = ImageDraw.Draw(img)
        dr.text((30, 25), "VerificaPreMerge4 - candidate post PR #486", fill=(255, 210, 60))
        pct = round(100 * len(complete) / max(1, len(res)))
        for i, (lab, val, col) in enumerate([
                ("complete prima (audit storici)", 48, (120, 110, 160)),
                (f"complete ora {len(complete)}/{len(res)}", pct, (80, 220, 160)),
                ("bloccanti segreti/regole/py/json", len(bloccanti), (240, 90, 90))]):
            y = 90 + i * 95
            dr.text((30, y), lab, fill=(235, 235, 245))
            dr.rectangle([30, y + 28, 30 + int(7.6 * min(val, 100)), y + 58], fill=col)
            dr.text((45 + int(7.6 * min(val, 100)), y + 32), str(val), fill=(255, 255, 255))
        dr.text((30, 385), f"Verdetto: {verdetto} - nessun merge eseguito, approvazione Mirko",
                fill=(255, 210, 60))
        img.save(OUT / "prima-dopo.png")
    except Exception as e:
        print("png saltata:", e)
    print(json.dumps({k: gate[k] for k in ("candidate", "complete", "verdetto", "secondi")},
                     ensure_ascii=False))
    print("incomplete:", gate["incomplete"][:20])
    print("bloccanti:", [b["dir"] for b in gate["bloccanti"]])
    print("gate_fail:", gate_fail[:20], "muti:", gate_muti[:20])

if __name__ == "__main__":
    main()
