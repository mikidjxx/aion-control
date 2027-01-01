#!/usr/bin/env python3
"""Loop QA Gemini per AION (Batch1, 2027-01-01).

keyframe -> Gemini multimodale (pool famiglia: gemini/sorella/fratello)
-> lista difetti JSON -> gate accetta/rigenera/rifiuta.
Quota guard: max 400 richieste/giorno per account (free tier, niente billing).
Solo brief cartoon + keyframe AION: mai dati sensibili/personali.
Fallback: gate interno PIL (vuoto/contrasto/saturazione/nitidezza) se quota
esaurita, 429 o helper assente. Mai fingere un QA Gemini non avvenuto:
il campo source dice sempre chi ha giudicato.
"""
from __future__ import annotations
import json, re, subprocess, sys
from datetime import date
from pathlib import Path

POOL = ["custom.gemini", "custom.gemini-sorella", "custom.gemini-fratello"]
DAILY_CAP = 400
CONNECTORS = Path.home() / "workspace/custom-connectors"
DEFAULT_LEDGER = Path.home() / "workspace/aion-batch1-work/studio/gemini_qa_quota.json"
ACCEPT_SCORE = 70

QA_PROMPT = (
    "Sei il QA di AION-STUDIO, cartoni verticali 9:16. Guarda il keyframe. "
    "Brief: {brief}\nRispondi SOLO con JSON valido, niente altro testo:\n"
    '{{"score": 0-100, "verdict": "accept|regenerate|reject", '
    '"defects": ["difetto concreto", ...], "fix_hint": "una frase per rigenerare"}}\n'
    "Controlla: personaggi leggibili e coerenti col brief, anatomia (mani/occhi), "
    "materiali e luce cinematografica, profondita, testo o loghi indesiderati, "
    "personaggi extra. Difetti specifici, non generici."
)

class QuotaGuard:
    """Contatore giornaliero per account, persistito su file JSON."""
    def __init__(self, ledger=DEFAULT_LEDGER, cap=DAILY_CAP, today=None):
        self.ledger, self.cap = Path(ledger), cap
        self.today = today or date.today().isoformat()
        self.data = {}
        if self.ledger.exists():
            try: self.data = json.loads(self.ledger.read_text())
            except Exception: self.data = {}
        if self.data.get("day") != self.today:
            self.data = {"day": self.today, "counts": {}}
    def used(self, account): return int(self.data["counts"].get(account, 0))
    def remaining(self, account): return max(0, self.cap - self.used(account))
    def pick(self, pool=POOL):
        """Account con piu quota residua, o None se tutti al cap."""
        cand = [a for a in pool if self.remaining(a) > 0]
        return max(cand, key=self.remaining) if cand else None
    def spend(self, account):
        self.data["counts"][account] = self.used(account) + 1
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        self.ledger.write_text(json.dumps(self.data, indent=1))
        return self.remaining(account)

def parse_qa_text(text):
    """Estrae il JSON QA anche se il modello aggiunge testo intorno."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m: return None
    try: d = json.loads(m.group(0))
    except Exception: return None
    score = max(0, min(100, int(d.get("score", 0))))
    verdict = d.get("verdict") if d.get("verdict") in ("accept", "regenerate", "reject") \
        else ("accept" if score >= ACCEPT_SCORE else "regenerate")
    return dict(score=score, verdict=verdict,
                defects=[str(x)[:160] for x in (d.get("defects") or [])][:8],
                fix_hint=str(d.get("fix_hint", ""))[:240])

def internal_gate(image):
    """Gate interno PIL: vuoto, contrasto, saturazione, nitidezza (bordi)."""
    from PIL import Image, ImageFilter, ImageStat
    im = Image.open(image).convert("RGB")
    small = im.resize((90, 160))
    stat = ImageStat.Stat(small)
    mean = sum(stat.mean) / 3
    contrast = sum(stat.stddev) / 3
    hsv = small.convert("HSV"); sat = ImageStat.Stat(hsv).mean[1]
    edges = ImageStat.Stat(small.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0]
    defects, score = [], 100
    if contrast < 18: defects.append("immagine piatta/vuota: poco contrasto"); score -= 45
    if mean < 25 or mean > 235: defects.append("esposizione estrema"); score -= 25
    if sat < 35: defects.append("colori spenti: saturazione bassa"); score -= 20
    if edges < 4: defects.append("pochi dettagli/bordi: scena vuota o sfocata"); score -= 25
    score = max(0, score)
    return dict(score=score, defects=defects,
                verdict="accept" if score >= ACCEPT_SCORE else "regenerate",
                fix_hint="; ".join(defects) or "ok",
                metrics=dict(mean=round(mean, 1), contrast=round(contrast, 1),
                             saturation=round(sat, 1), edges=round(edges, 1)))

def _run_helper(account, prompt, image, runner=None):
    """Chiama l'helper del connettore (chiave solo via surrogate, mai qui)."""
    if runner is not None:
        return runner(account, prompt, image)
    helper = CONNECTORS / account / "bin/gemini.py"
    if not helper.exists():
        return dict(status=0, text="", error=f"helper assente: {helper}")
    cmd = [sys.executable, str(helper), "chat", prompt, "--max-tokens", "300"]
    if image: cmd += ["--image", str(image)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        return json.loads(r.stdout) if r.stdout.strip() else \
            dict(status=r.returncode, text="", error=r.stderr[-400:])
    except Exception as e:
        return dict(status=0, text="", error=str(e))

def qa_keyframe(image, brief, guard=None, runner=None, use_gemini=True):
    """Un giudizio: Gemini dal pool se quota ok, altrimenti gate interno."""
    guard = guard or QuotaGuard()
    if use_gemini:
        account = guard.pick()
        if account:
            res = _run_helper(account, QA_PROMPT.format(brief=str(brief)[:300]), image, runner)
            if res.get("status") == 200:
                guard.spend(account)
                parsed = parse_qa_text(res.get("text", ""))
                if parsed:
                    return {**parsed, "source": f"gemini:{account}",
                            "quota_remaining": guard.remaining(account)}
            elif res.get("status") == 429:  # quota free esaurita: segna pieno, ruota
                guard.data["counts"][account] = guard.cap - 1
                guard.spend(account)  # persiste account pieno per oggi
                nxt = guard.pick()
                if nxt:
                    return qa_keyframe(image, brief, guard, runner, use_gemini=True)
            # altri errori: fallback interno dichiarato sotto
    gate = internal_gate(image)
    return {**gate, "source": "internal-gate (fallback dichiarato)",
            "quota_remaining": {a: guard.remaining(a) for a in POOL}}

def qa_loop(generate, brief, max_rounds=3, guard=None, runner=None, use_gemini=True):
    """generate(round, fix_hint) -> path keyframe. Rigenera finche accept,
    reject immediato su verdict reject, o max_rounds esauriti = reject gate."""
    history, hint = [], ""
    for rnd in range(1, max_rounds + 1):
        image = generate(rnd, hint)
        verdict = qa_keyframe(image, brief, guard, runner, use_gemini)
        history.append(dict(round=rnd, image=str(image), **verdict))
        if verdict["verdict"] == "accept":
            return dict(ok=True, accepted=True, image=str(image), rounds=rnd, history=history)
        if verdict["verdict"] == "reject":
            return dict(ok=False, accepted=False, image=str(image), rounds=rnd,
                        reason="reject gate Gemini/interno", history=history)
        hint = verdict.get("fix_hint", "")
    return dict(ok=False, accepted=False, image=history[-1]["image"], rounds=max_rounds,
                reason=f"non accettato dopo {max_rounds} rigenerazioni", history=history)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(); p.add_argument("image"); p.add_argument("--brief", default="keyframe AION")
    p.add_argument("--internal", action="store_true")
    a = p.parse_args()
    print(json.dumps(qa_keyframe(a.image, a.brief, use_gemini=not a.internal),
                     indent=1, ensure_ascii=False))
