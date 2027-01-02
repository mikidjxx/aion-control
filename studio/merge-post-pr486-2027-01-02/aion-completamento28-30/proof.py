import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from completamento28_30 import ASSI, TARGET, audit_cartelle, piano_completamento, media_assi
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
root = os.path.expanduser("~/workspace/your_files")
a = audit_cartelle(root)
p = piano_completamento(a)
# determinismo
p2 = piano_completamento(a)
det = [t["task"] for t in p["task"]] == [t["task"] for t in p2["task"]]

gate = {
    "agente": "Completamento28-30",
    "audit_reale": {k: v for k, v in a.items() if k != "quasi_nomi"},
    "quasi_finite_chiudibili": len(a["quasi_nomi"]),
    "media_assi_attuale": media_assi(ASSI),
    "media_assi_target": media_assi(TARGET),
    "target_64_raggiunto_su_carta": media_assi(TARGET) >= 64,
    "livello_barra_reale": 55.1,
    "task_pianificate": len(p["task"]),
    "onde": len(p["onde"]),
    "ram_max_onda_mb": p["ram_max_onda"],
    "pesanti_max_onda": p["pesanti_max_onda"],
    "bloccate_regole_dure": p["bloccate"],
    "piano_deterministico": det,
    "zero_spend": True, "niente_carta": True, "merge_eseguito": False,
    "monitor_film3d": "FAIL finche' forme/acting <85 e proof fusa non passa gate",
    "gate": "PASS" if det and p["ram_max_onda"] <= 5200 and p["pesanti_max_onda"] <= 1
            and media_assi(TARGET) >= 64 else "FAIL",
}
with open(os.path.join(HERE, "gate.json"), "w") as f:
    json.dump(gate, f, indent=1, ensure_ascii=False)
with open(os.path.join(HERE, "piano.json"), "w") as f:
    json.dump({"onde": [[t["task"] for t in o] for o in p["onde"]]}, f, indent=1, ensure_ascii=False)

# prima/dopo: assi attuali vs target >=64
W, H = 1080, 640
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((30, 20), "Completamento28-30 AION: assi attuali (viola) -> target >=64 (oro)", fill=(255, 220, 120))
y = 80
for asse, cur in ASSI.items():
    d.text((30, y), f"{asse:12s} {cur} -> {TARGET[asse]}", fill=(230, 230, 255))
    d.rectangle([300, y, 300 + cur * 7, y + 22], fill=(120, 90, 220))
    d.rectangle([300, y + 26, 300 + TARGET[asse] * 7, y + 40], fill=(240, 180, 40))
    y += 66
d.line([300 + 64 * 7, 70, 300 + 64 * 7, H - 60], fill=(80, 230, 200), width=3)
d.text((300 + 64 * 7 - 30, H - 45), "64", fill=(80, 230, 200))
d.text((30, H - 45), f"cartelle {a['totali']} complete {a['complete']} quasi {a['quasi']} incomplete {a['incomplete']} | barra reale 55,1/100", fill=(200, 200, 220))
img.save(os.path.join(HERE, "prima-dopo.png"))

report = f"""# Completamento28-30 — completamento e ottimizzazione verso qualita' >=64

Gate **{gate['gate']}**, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Audit reale su your_files/aion-*
- Cartelle agente: **{a['totali']}**, complete 4/4: **{a['complete']}**, quasi (3/4): **{a['quasi']}**, incomplete: **{a['incomplete']}**
- Manca piu' spesso: {a['manca']}
- Regola: chiudere solo il pezzo mancante delle quasi-finite prima di aprire lavoro nuovo.

## Ottimizzazione verso >=64 (priorita' 64 strati, regola Mirko)
- Media assi attuale {media_assi(ASSI)} (barra reale 55,1/100) -> target {media_assi(TARGET)} (>=64 su carta)
- Colli di bottiglia prima: forme 45->63, ambienti 48->64, acting 52->67
- Task pianificate {len(p['task'])} in {len(p['onde'])} onde anti-contesa, RAM max onda {p['ram_max_onda']} MB (<=5200), pesanti max/onda {p['pesanti_max_onda']}, piano deterministico {det}
- Ultima task obbligatoria: fusione proof unica + gate Monitor + barra aggiornata

## Gap onesto
Supporto/completamento: ordina e chiude, non crea sculpt/acting. Livello reale resta
55,1/100 e monitor film-3D FAIL finche' forme/acting <85; il >=64 e' target pianificato,
non qualita' misurata, finche' la proof fusa non passa il gate Monitor.
Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
"""
with open(os.path.join(HERE, "report.md"), "w") as f:
    f.write(report)
print(json.dumps(gate, indent=1, ensure_ascii=False))
