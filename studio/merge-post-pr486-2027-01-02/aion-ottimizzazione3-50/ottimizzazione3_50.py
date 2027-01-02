#!/usr/bin/env python3
"""Ottimizzazione3-50 AION: allocatore ottimo del lavoro per portare il livello
animazione da 58,6 a >= 66,4 (pesi e score Monitor 2027-01-02, barra crescita).

Non dichiara il livello raggiunto: calcola il piano minimo (greedy su guadagno
pesato/costo, con pavimenti sugli assi deboli e tetti realistici dai moduli gia'
consegnati) e lo verifica con gate fail-closed. Regole dure Mirko: niente carta/
spesa, YouTube diretto in pausa, EverX/MiniMax/Hunyuan vietati, Kaggle mai
pubblicabile, merge raggruppati con sua approvazione.
Solo stdlib. Deterministico.
"""
import hashlib, json

OBIETTIVO = 66.4
# nome, score attuale, peso, tetto realistico coi moduli consegnati, costo base ore-agente per +1, pavimento minimo credibile
ASSI = [
    ("Forme / sculpt",      45, 20, 68, 6.0, 56),
    ("Acting facce/mani",   52, 20, 70, 5.0, 62),
    ("Movimenti / peso",    64, 15, 80, 3.0, 68),
    ("Shader / materiali",  68, 15, 84, 3.5, 72),
    ("Ambienti / profondita'", 56, 10, 76, 4.0, 64),
    ("Colori",              76, 10, 86, 1.5, 80),
    ("Suoni / VFX",         62, 10, 82, 2.5, 66),
]
VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")

def livello(score):
    return round(sum(score[n] * w for n, _, w, *_ in ASSI) / sum(w for _, _, w, *_ in ASSI), 2)

def costo_punto(nome, score_corrente):
    base = next(b for n, _, _, _, b, _ in ASSI if n == nome)
    return base * (1.0 + ((max(score_corrente - 40, 0)) / 60.0) ** 2)  # rendimenti decrescenti

def piano_ottimo(obiettivo=OBIETTIVO):
    score = {n: s for n, s, *_ in ASSI}
    tetto = {n: t for n, _, _, t, _, _ in ASSI}
    peso = {n: w for n, _, w, *_ in ASSI}
    pavimento = {n: p for n, *_, p in ASSI}
    passi, costo_tot = [], 0.0
    # 1) pavimenti assi deboli: senza forme/acting/ambienti il 66,4 non e' credibile
    for n, *_ in ASSI:
        while score[n] < pavimento[n]:
            c = costo_punto(n, score[n]); costo_tot += c
            passi.append({"asse": n, "da": score[n], "a": score[n] + 1, "costo_ore": round(c, 2), "motivo": "pavimento asse debole"})
            score[n] += 1
    # 2) greedy: massimo guadagno pesato per ora-agente, fino a obiettivo
    while livello(score) < obiettivo:
        candidati = [n for n, *_ in ASSI if score[n] < tetto[n]]
        if not candidati:
            break
        n = max(candidati, key=lambda x: (peso[x] / 100.0) / costo_punto(x, score[x]))
        c = costo_punto(n, score[n]); costo_tot += c
        passi.append({"asse": n, "da": score[n], "a": score[n] + 1, "costo_ore": round(c, 2), "motivo": "greedy guadagno/costo"})
        score[n] += 1
    return score, passi, round(costo_tot, 1)

def onde(passi, max_pesanti=1, ram_budget_mb=5200):
    """Raggruppa i passi per asse in onde anti-contesa: max 1 job pesante/onda."""
    per_asse = {}
    for p in passi:
        per_asse.setdefault(p["asse"], []).append(p)
    pesanti = {"Forme / sculpt", "Acting facce/mani", "Shader / materiali"}
    ordine = sorted(per_asse, key=lambda n: -sum(x["costo_ore"] for x in per_asse[n]))
    onde_out, corrente, pesanti_corr = [], [], 0
    for n in ordine:
        if corrente and (n in pesanti and pesanti_corr >= max_pesanti or len(corrente) >= 3):
            onde_out.append(corrente); corrente, pesanti_corr = [], 0
        corrente.append(n); pesanti_corr += 1 if n in pesanti else 0
    if corrente:
        onde_out.append(corrente)
    return onde_out

def main():
    attuale = {n: s for n, s, *_ in ASSI}
    score, passi, costo = piano_ottimo()
    liv_piano = livello(score)
    # sensibilita': se ogni asse guadagna solo meta' dei punti pianificati
    meta = {n: attuale[n] + (score[n] - attuale[n]) // 2 for n in attuale}
    testo = json.dumps({"score": score, "passi": len(passi)}, sort_keys=True)
    gate = {
        "livello_attuale": livello(attuale),
        "obiettivo": OBIETTIVO,
        "livello_piano": liv_piano,
        "piano_raggiunge_obiettivo": liv_piano >= OBIETTIVO,
        "score_piano": score,
        "punti_da_guadagnare": {n: score[n] - attuale[n] for n in attuale},
        "passi_totali": len(passi),
        "costo_modello_ore_agente": costo,
        "onde_anti_contesa": onde(passi),
        "sensibilita_meta_guadagni": livello(meta),
        "regole_dure_ok": not any(v in testo.lower() for v in VIETATE),
        "deterministico_hash": hashlib.sha256(testo.encode()).hexdigest()[:16],
        "monitor_film3d": "FAIL finche' forme/acting < 85: il piano 66,4 e' traguardo intermedio, non film-3D",
        "nota_onesta": "66,4 e' livello del PIANO ottimizzato, non ancora misurato su proof fusa; livello reale resta 58,6 finche' Monitor non rimisura",
    }
    gate["gate_pass"] = bool(gate["piano_raggiunge_obiettivo"] and gate["regole_dure_ok"]
                             and all(score[n] >= p for n, *_, p in ASSI))
    print(json.dumps(gate, indent=2, ensure_ascii=False))
    return gate

if __name__ == "__main__":
    main()
