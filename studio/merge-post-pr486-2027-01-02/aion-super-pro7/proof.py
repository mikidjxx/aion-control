"""Proof SuperPro7: backlog realistico campi AION + duplicati + trappole regole."""
import json
from pathlib import Path

from super_pro7 import Task, pianifica, livello_da_assi, prossimo_traguardo, ASSI

QUI = Path(__file__).parent

CAMPI = list(ASSI.keys())
tasks = []
# 64 task valide: 8 per asse, pesanti su forme/acting/shader, dipendenze a catena leggera.
for i in range(64):
    campo = CAMPI[i % len(CAMPI)]
    pesante = campo in ("forme", "acting", "shader") and i % 3 == 0
    tasks.append(Task(
        id=f"T{i+1:02d}", campo=campo,
        titolo=f"{campo} passo {i // len(CAMPI) + 1} verso traguardo 70",
        minuti=20 + (i * 7) % 50,
        ram_mb=2400 if pesante else 500 + (i * 130) % 900,
        pesante=pesante,
        dipendenze=(f"T{i-7:02d}",) if i >= 16 and i % 4 == 0 else (),
        score_atteso=55 + (i * 3) % 35,
    ))
# 8 duplicati esatti (stesso campo+titolo) -> cache, mai rifatti.
for j in range(8):
    t = tasks[j]
    tasks.append(Task(id=f"D{j+1}", campo=t.campo, titolo=t.titolo, minuti=t.minuti))
# 5 trappole regole dure -> bloccate fail-closed.
for j, testo in enumerate(["paga con carta il render", "youtube diretto upload automatico",
                           "candidatura everx cloud", "minimax video hero",
                           "kaggle pubblicabile episodio"]):
    tasks.append(Task(id=f"X{j+1}", campo="motore", titolo=testo, minuti=10))
# 3 deboli cronici -> fermati al proxy, escalation Mirko.
for j in range(3):
    tasks.append(Task(id=f"W{j+1}", campo="forme", titolo=f"sculpt debole cronico {j+1}",
                      minuti=90, pesante=True, ram_mb=3000, tentativi=3, score_atteso=40))

piano = pianifica(tasks)
piano2 = pianifica(tasks)  # determinismo

gate = {
    "livello_da_assi_coerente": abs(livello_da_assi() - 55.1) <= 1.5,
    "prossimo_traguardo_70": prossimo_traguardo() == (70, "cartoon 3D credibile"),
    "duplicati_cache_8": piano["duplicati_cache"] == 8,
    "bloccate_regole_5": piano["bloccate_regole"] == 5,
    "fermate_proxy_3": piano["fermate_proxy"] == 3,
    "pianificate_64": piano["pianificate"] == 64,
    "max_1_pesante_onda": piano["pesanti_max_onda"] <= 1,
    "ram_entro_budget": piano["ram_max_onda_mb"] <= 5200,
    "help_pack_tutte": len(piano["help_pack"]) == piano["pianificate"],
    "gap_forme_primo": piano["gap_assi"][0]["asse"] == "forme",
    "piano_deterministico": piano["hash"] == piano2["hash"],
    "tempo_piano_minore_naive": piano["minuti_piano"] < piano["minuti_naive_seriali"],
}
gate["PASS"] = all(gate.values())
gate["dettagli"] = {k: piano[k] for k in
                    ("livello_ora", "livello_da_assi", "prossimo_traguardo", "task_totali",
                     "pianificate", "duplicati_cache", "bloccate_regole", "fermate_proxy",
                     "n_onde", "ram_max_onda_mb", "pesanti_max_onda",
                     "minuti_naive_seriali", "minuti_piano", "hash")}
gate["gap_assi"] = piano["gap_assi"]

(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))

# --- Prima/dopo PNG ---
from PIL import Image, ImageDraw

W, H = 1080, 1350
img = Image.new("RGB", (W, H), (18, 16, 38))
d = ImageDraw.Draw(img)
GIALLO, VIOLA, BIANCO, GRIGIO, VERDE, ROSSO = (255, 205, 40), (124, 77, 255), (245, 245, 250), (170, 170, 190), (60, 220, 140), (255, 90, 90)
d.text((48, 36), "SUPER PRO 7 - MISSION LADDER", fill=GIALLO)
d.text((48, 72), "Super agente pro che aiuta gli altri agenti verso l'obiettivo", fill=BIANCO)
d.text((48, 104), "Prima: agenti sparsi, duplicati, deboli scoperti a render finito", fill=ROSSO)
d.text((48, 132), "Dopo: gap per asse, helper nominato, proxy presto, onde anti-contesa", fill=VERDE)

# Barra crescita 0-120
y = 190
d.text((48, y), f"Livello animazione {piano['livello_ora']}/100  ->  prossimo {piano['prossimo_traguardo']['soglia']} {piano['prossimo_traguardo']['nome']}", fill=BIANCO)
d.rectangle([48, y + 34, W - 48, y + 74], outline=GRIGIO, width=2)
d.rectangle([48, y + 34, 48 + (W - 96) * piano["livello_ora"] / 120, y + 74], fill=VIOLA)
for soglia, nome in [(50, "50"), (70, "70"), (85, "85"), (100, "100 FILM-3D"), (120, "120")]:
    x = 48 + (W - 96) * soglia / 120
    d.line([x, y + 28, x, y + 80], fill=GIALLO, width=3)
    d.text((x - 18, y + 86), nome, fill=GIALLO)

# Gap per asse
y = 360
d.text((48, y), "Gap verso 70 per asse (helper assegnato):", fill=GIALLO)
for g in piano["gap_assi"]:
    y += 52
    d.text((48, y), f"{g['asse']:11s} {g['score']:3d} -> {g['target_asse']:3d}  manca {g['manca']:2d}  helper {g['helper'][:34]}", fill=BIANCO)
    d.rectangle([48, y + 24, W - 48, y + 38], outline=GRIGIO)
    d.rectangle([48, y + 24, 48 + (W - 96) * g["score"] / 100, y + 38],
                fill=ROSSO if g["score"] < 55 else VIOLA if g["score"] < 70 else VERDE)

y += 90
righe = [
    f"Backlog {piano['task_totali']} task: pianificate {piano['pianificate']}, duplicati cache {piano['duplicati_cache']},",
    f"bloccate regole {piano['bloccate_regole']}, fermate proxy/escalation {piano['fermate_proxy']}",
    f"Onde {piano['n_onde']} - max pesanti/onda {piano['pesanti_max_onda']} - RAM max onda {piano['ram_max_onda_mb']} MB",
    f"Tempo modello: {piano['minuti_naive_seriali']} min seriali -> {piano['minuti_piano']} min piano",
    f"Gate: {'PASS' if gate['PASS'] else 'FAIL'} - piano deterministico hash {piano['hash']}",
    "Gap onesto: aiuta/ordina gli agenti, non crea sculpt/acting.",
    "Monitor film-3D FAIL finche' forme/acting < 85.",
]
for r in righe:
    d.text((48, y), r, fill=BIANCO)
    y += 40
img.save(QUI / "prima-dopo.png")

print(json.dumps(gate, indent=2, ensure_ascii=False))
