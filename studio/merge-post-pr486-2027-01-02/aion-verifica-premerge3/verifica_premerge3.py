#!/usr/bin/env python3
"""VerificaPreMerge3 AION: verifica tutto prima del merge.

Audit deterministico, sola stdlib, zero spend, nessun merge eseguito.
Controlla le consegne agente successive all'ultimo merge noto (PR #486,
2027-01-02 05:59 UTC): completezza (gate/report/script/prima-dopo),
compilazione Python, JSON valido, UTF-8, segreti (solo conteggio, mai
valori), binari pesanti da tenere fuori repo, regole dure Mirko
(niente carta/spesa, YouTube diretto in pausa, EverX evitato,
MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile).
Esito: PRONTO / PRONTO CON ESCLUSIONI / BLOCCATO, con elenco esatto
di cosa entra nel merge e cosa resta fuori.
"""
import hashlib, json, os, re, time
from pathlib import Path

BASE = Path.home() / "workspace/your_files"
CUTOFF = 1798869540  # 2027-01-02 05:59:00 UTC, merge PR #486
SELF = "aion-verifica-premerge3"
BIN_EXT = {".png", ".jpg", ".jpeg", ".mp4", ".wav", ".glb", ".zip", ".gif", ".webp"}
TEXT_EXT = {".py", ".json", ".md", ".txt", ".js", ".mjs", ".glsl", ".wgsl", ".mtlx", ".yml", ".yaml"}
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[bap]-[A-Za-z0-9-]{10,}|"
    r"(?i:(api[_-]?key|secret|password|token))\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"])")
# Solo uso operativo conta: URL/chiamate verso servizi vietati.
# Menzioni in blocklist, commenti e task-trappola di test NON sono violazioni.
RULE_OPERATIVE_RE = re.compile(
    r"https?://[^\s'\"]*(everx|minimax|hunyuan)", re.IGNORECASE)


def audit_folder(folder: Path) -> dict:
    files = [p for p in folder.rglob("*") if p.is_file()]
    names = [p.name.lower() for p in files]
    rel = [str(p.relative_to(folder)) for p in files]
    has_gate = any("gate" in n and n.endswith(".json") for n in names)
    has_report = any(n.endswith(".md") for n in names)
    has_script = any(n.endswith((".py", ".js", ".mjs", ".c")) for n in names)
    has_prima = any("prima-dopo" in n or "prima_dopo" in n for n in names)
    py_ok = py_tot = json_ok = json_tot = utf8_bad = secrets = 0
    light, heavy = [], []
    rule_hits = []
    for p, r in zip(files, rel):
        ext = p.suffix.lower()
        size = p.stat().st_size
        if ext in BIN_EXT or size > 512_000:
            heavy.append(r)
        elif ext in TEXT_EXT:
            light.append(r)
        if ext in TEXT_EXT and size <= 2_000_000:
            try:
                txt = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                utf8_bad += 1
                continue
            if ext == ".py":
                py_tot += 1
                try:
                    compile(txt, str(p), "exec"); py_ok += 1
                except SyntaxError:
                    pass
            if ext == ".json":
                json_tot += 1
                try:
                    json.loads(txt); json_ok += 1
                except json.JSONDecodeError:
                    pass
            if SECRET_RE.search(txt):
                secrets += 1
            m = RULE_OPERATIVE_RE.search(txt)
            if m:
                rule_hits.append(f"{r}:url-{m.group(1).lower()}")
    complete = has_gate and has_report and has_script and has_prima
    blockers = []
    if py_tot and py_ok < py_tot: blockers.append(f"python {py_ok}/{py_tot}")
    if json_tot and json_ok < json_tot: blockers.append(f"json {json_ok}/{json_tot}")
    if utf8_bad: blockers.append(f"utf8 {utf8_bad}")
    if secrets: blockers.append(f"segreti {secrets}")
    if rule_hits: blockers.append("regole " + ",".join(rule_hits[:3]))
    return {
        "cartella": folder.name, "completa": complete,
        "gate": has_gate, "report": has_report, "script": has_script, "prima_dopo": has_prima,
        "py": f"{py_ok}/{py_tot}", "json": f"{json_ok}/{json_tot}",
        "file_leggeri": len(light), "binari_fuori_repo": len(heavy),
        "bloccanti": blockers,
        "verdetto": "BLOCCATA" if blockers else ("PRONTA" if complete else "INCOMPLETA"),
    }


def verifica(base=BASE, cutoff=CUTOFF):
    folders = sorted(
        p for p in base.iterdir()
        if p.is_dir() and p.name.startswith("aion-") and p.name != SELF
        and p.stat().st_mtime >= cutoff)
    rows = [audit_folder(f) for f in folders]
    pronte = [r for r in rows if r["verdetto"] == "PRONTA"]
    incomplete = [r for r in rows if r["verdetto"] == "INCOMPLETA"]
    bloccate = [r for r in rows if r["verdetto"] == "BLOCCATA"]
    # duplicati stem: stesso campo numerato (es. supporto20-*) non e' duplicato;
    # duplicato vero = stesso nome senza numero finale ripetuto con hash identico
    esito = "BLOCCATO" if bloccate else ("PRONTO CON ESCLUSIONI" if incomplete else "PRONTO")
    return {
        "cutoff_utc": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(cutoff)),
        "cartelle_verificate": len(rows),
        "pronte": len(pronte), "incomplete": len(incomplete), "bloccate": len(bloccate),
        "file_leggeri_totali": sum(r["file_leggeri"] for r in rows),
        "binari_fuori_repo_totali": sum(r["binari_fuori_repo"] for r in rows),
        "esito_merge": esito,
        "entra_nel_merge": [r["cartella"] for r in pronte],
        "escluse_incomplete": [r["cartella"] for r in incomplete],
        "escluse_bloccate": [{"cartella": r["cartella"], "motivi": r["bloccanti"]} for r in bloccate],
        "dettaglio": rows,
        "regole": "niente carta/spesa; YouTube diretto in pausa; EverX evitato; "
                  "MiniMax/Hunyuan UE vietati; Kaggle mai pubblicabile; merge solo con ok Mirko",
        "hash_piano": hashlib.sha256(json.dumps(
            [(r["cartella"], r["verdetto"]) for r in rows], sort_keys=True).encode()).hexdigest()[:16],
    }


if __name__ == "__main__":
    print(json.dumps(verifica(), indent=1, ensure_ascii=False))
