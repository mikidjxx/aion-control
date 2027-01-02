#!/usr/bin/env python3
"""Ottimizzazione2-50 AION: allocatore greedy del budget agenti verso qualita' 66,4.

Angolo specifico: non altri moduli separati, ma dove mettere le prossime unita'
di lavoro per salire di livello al minimo costo, con rendimenti decrescenti.
Baseline reale letta da aion-barra-crescita/gate.json (58,6/100 al momento).
La proiezione NON e' qualita' misurata: il livello sale solo quando una proof
fusa unica passa il gate Monitor (pixel + semantico) e gli assi vengono
ri-misurati. Monitor film-3D resta FAIL finche' forme/acting < 85.

Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile,
max 1 job pesante, RAM <= 5200 MB, merge raggruppati con approvazione Mirko,
retry solo segmento bocciato, dedup fingerprint, 64 micro-strati di precisione.
Solo stdlib. Zero spend, nessun sotto-agente, nessun merge.
"""
import json, math, hashlib
from pathlib import Path

BASELINE_FALLBACK = 58.6
TARGET = 66.4
# nome, score attuale, peso nel livello, guadagno max plausibile, tau (saturazione), costo/unita'
ASSI = [
    ("Forme / sculpt",       45, 0.22, 24.0, 26.0, 1.30),
    ("Acting facce/mani",    52, 0.20, 22.0, 24.0, 1.20),
    ("Ambienti / profondita'",56, 0.14, 20.0, 22.0, 1.10),
    ("Movimenti / peso",     64, 0.14, 14.0, 20.0, 1.00),
    ("Shader / materiali",   68, 0.12, 14.0, 20.0, 1.00),
    ("Suoni / VFX",          62, 0.10, 16.0, 18.0, 0.90),
    ("Colori",               76, 0.08, 10.0, 16.0, 0.80),
]
REGOLE = ["niente_carta_spesa", "youtube_diretto_pausa", "everx_evitato",
          "minimax_hunyuan_ue_vietati", "kaggle_mai_pubblicabile",
          "max_1_job_pesante", "ram_max_5200mb", "merge_raggruppati_ok_mirko",
          "retry_solo_segmento_bocciato", "dedup_fingerprint", "64_micro_strati"]

def baseline():
    p = Path(__file__).resolve().parent.parent / "aion-barra-crescita" / "gate.json"
    try:
        return float(json.loads(p.read_text())["livello_animazione"])
    except Exception:
        return BASELINE_FALLBACK

def guadagno(asse, unita):
    _, _, _, gmax, tau, _ = asse
    return gmax * (1 - math.exp(-unita / tau))

def livello(base, alloc):
    return base + sum(a[2] * guadagno(a, alloc[a[0]]) for a in ASSI)

def ottimizza(base=BASELINE_FALLBACK, target=TARGET, max_unita=400):
    """Greedy: ogni unita' va all'asse con miglior guadagno pesato per costo."""
    alloc = {a[0]: 0 for a in ASSI}
    storia = [(0, round(base, 3))]
    for step in range(1, max_unita + 1):
        best, best_val = None, -1.0
        for a in ASSI:
            n = alloc[a[0]]
            delta = a[2] * (guadagno(a, n + 1) - guadagno(a, n)) / a[5]
            if delta > best_val:
                best, best_val = a, delta
        alloc[best[0]] += 1
        lv = livello(base, alloc)
        if step % 10 == 0 or lv >= target:
            storia.append((step, round(lv, 3)))
        if lv >= target:
            break
    return alloc, storia

def piano():
    base = baseline()
    alloc, storia = ottimizza(base)
    lv = livello(base, alloc)
    assi = []
    for a in ASSI:
        g = guadagno(a, alloc[a[0]])
        assi.append({"asse": a[0], "score_ora": a[1], "peso": a[2],
                     "unita_allocate": alloc[a[0]],
                     "guadagno_proiettato": round(g, 2),
                     "score_proiettato": round(a[1] + g, 2),
                     "contributo_livello": round(a[2] * g, 3)})
    # onde anti-contesa: max 1 job pesante per onda, 8 unita' leggere/onda
    tot = sum(alloc.values())
    onde = math.ceil(tot / 8)
    out = {
        "agente": "Ottimizzazione2-50",
        "baseline_livello": base, "target": TARGET,
        "livello_proiettato": round(lv, 3),
        "unita_totali": tot, "onde_anti_contesa": onde,
        "assi": assi, "storia": storia, "regole_dure": REGOLE,
        "monitor_film3d": "FAIL (forme/acting < 85; proiezione != misura)",
        "condizione_salita_reale": "proof fusa unica + gate Monitor pixel/semantico + assi ri-misurati",
    }
    out["fingerprint"] = hashlib.sha256(
        json.dumps(out, sort_keys=True).encode()).hexdigest()[:16]
    return out

if __name__ == "__main__":
    print(json.dumps(piano(), indent=2, ensure_ascii=False))
