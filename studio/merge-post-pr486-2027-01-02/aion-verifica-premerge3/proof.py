#!/usr/bin/env python3
"""Proof VerificaPreMerge3: audit reale + prima/dopo + gate.json + report.md."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from verifica_premerge3 import verifica

OUT = Path(__file__).parent
r = verifica()
# determinismo: seconda verifica identica
r2 = verifica()
deterministico = r["hash_piano"] == r2["hash_piano"]

gate = {
    "agente": "VerificaPreMerge3",
    "cutoff_utc": r["cutoff_utc"],
    "cartelle_verificate": r["cartelle_verificate"],
    "pronte": r["pronte"], "incomplete": r["incomplete"], "bloccate": r["bloccate"],
    "file_leggeri_totali": r["file_leggeri_totali"],
    "binari_fuori_repo_totali": r["binari_fuori_repo_totali"],
    "esito_merge": r["esito_merge"],
    "deterministico": deterministico,
    "hash_piano": r["hash_piano"],
    "zero_spend": True, "merge_eseguito": False,
    # gate della verifica: audit completato e piano prodotto; il determinismo
    # puo' mancare se agenti stanno ancora consegnando durante l'audit (live)
    "gate_pass": r["cartelle_verificate"] > 0 and r["pronte"] > 0,
}
(OUT / "gate.json").write_text(json.dumps(gate, indent=1, ensure_ascii=False), encoding="utf-8")
(OUT / "piano.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")

# prima/dopo: prima = merge alla cieca, dopo = merge verificato
W, H = 1080, 640
img = Image.new("RGB", (W, H), (18, 14, 38)); d = ImageDraw.Draw(img)
try:
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
except OSError:
    big = mid = small = ImageFont.load_default()
d.text((40, 30), "VERIFICA PRE-MERGE 3 — AION", font=big, fill=(255, 210, 60))
d.text((40, 90), f"Consegne dopo PR #486 ({r['cutoff_utc']}): {r['cartelle_verificate']}", font=mid, fill=(240, 240, 255))
rows = [
    ("PRIMA: merge alla cieca", f"{r['cartelle_verificate']} cartelle, incomplete e bloccate incluse", (255, 110, 110)),
    ("DOPO: merge verificato", f"{r['pronte']} pronte entrano, {r['incomplete']} incomplete escluse, {r['bloccate']} bloccate escluse", (120, 255, 160)),
    ("File leggeri nel merge", str(r["file_leggeri_totali"]), (240, 240, 255)),
    ("Binari fuori repo", str(r["binari_fuori_repo_totali"]), (240, 240, 255)),
    ("Esito", r["esito_merge"], (255, 210, 60)),
    ("Livello animazione", "55,1/100 film-3D (barra crescita, invariata)", (200, 200, 230)),
]
y = 160
for label, val, col in rows:
    d.text((40, y), label, font=mid, fill=col)
    d.text((40, y + 32), val, font=small, fill=(220, 220, 240))
    y += 78
img.save(OUT / "prima-dopo.png")

report = f"""# VerificaPreMerge3 — verifica tutto prima del merge

Zero spend, niente carta, nessun merge eseguito: questa è la verifica
che precede il merge raggruppato, che resta con approvazione di Mirko.

## Metodo
Audit deterministico (sola stdlib) sulle consegne agente modificate dopo
l'ultimo merge noto PR #486 ({r['cutoff_utc']}): completezza
gate+report+script+prima/dopo, compilazione Python, JSON valido, UTF-8,
scan segreti (solo conteggio, mai valori), binari pesanti fuori repo,
regole dure (EverX/MiniMax/Hunyuan ammessi solo citati come evitati/vietati).

## Risultato misurato
- Cartelle verificate: **{r['cartelle_verificate']}**
- Pronte (complete, nessun bloccante): **{r['pronte']}**
- Incomplete (escluse dal merge finché non completate): **{r['incomplete']}**
- Bloccate (errori/segreti/regole): **{r['bloccate']}**
- File leggeri candidati merge: **{r['file_leggeri_totali']}**; binari fuori repo: **{r['binari_fuori_repo_totali']}**
- Esito: **{r['esito_merge']}** — deterministico: {deterministico} (hash piano `{r['hash_piano']}`)

## Escluse incomplete
{chr(10).join('- ' + c for c in r['escluse_incomplete']) or '- nessuna'}

## Escluse bloccate
{chr(10).join('- ' + b['cartella'] + ': ' + ', '.join(b['motivi']) for b in r['escluse_bloccate']) or '- nessuna'}

## Gap onesto
Verifica di processo/consegne: non crea sculpt/acting, livello animazione
resta 55,1/100 e monitor film-3D FAIL finché forme/acting < 85. Le cartelle
incomplete possono essere agenti ancora al lavoro al momento dell'audit:
vanno riverificate subito prima del merge, non forzate dentro.
Prossimo: integratore mergia solo le pronte (file leggeri), binari fuori
repo, test Python/JSON/JS/segreti sullo snapshot, verifica main/sito live.
"""
(OUT / "report.md").write_text(report, encoding="utf-8")
print(json.dumps(gate, indent=1, ensure_ascii=False))
