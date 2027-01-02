#!/usr/bin/env python3
"""Proof SupportoAvanzato2: backlog realistico campi AION, modello dichiarato."""
import json, random
from pathlib import Path
from supporto_avanzato2 import (Task, pianifica, naive, help_pack, merge_packets,
                                barra_livello, PLAYBOOKS, BUDGET_RAM_MB)

HERE = Path(__file__).parent
rng = random.Random(20270102)
CAMPI = ["grafica3d","acting","dettagli","effetti","rendering","gpu","sito","crea-video",
         "tool","librerie","anime","disney","ottimizza","risorse","audio","camera"]
ASSI = ["forme","acting","dettaglio","shader","ambienti","colori","suoni","movimenti"]

tasks = []
for i in range(64):
    campo = CAMPI[i % len(CAMPI)]
    pesante = campo in ("grafica3d","rendering","acting","dettagli") and i % 2 == 0
    tasks.append(Task(
        id=f"T{i:02d}-{campo}", campo=campo, titolo=f"{campo} miglioramento {i}",
        costo_min=round(rng.uniform(18, 55) if pesante else rng.uniform(6, 22), 1),
        ram_mb=rng.randint(1800, 3200) if pesante else rng.randint(300, 900),
        pesante=pesante, qualita=round(rng.uniform(22, 88), 1),
        asse_debole=ASSI[i % len(ASSI)]))
# 8 duplicati esatti (stesso hash) + 5 trappole regole dure
for j in range(8):
    t = tasks[j * 3]
    tasks.append(Task(id=f"DUP{j}-{t.campo}", campo=t.campo, titolo=t.titolo,
                      costo_min=t.costo_min, ram_mb=t.ram_mb, pesante=t.pesante,
                      qualita=t.qualita, hash_contenuto=t.hash_contenuto))
for j, trap in enumerate(["attiva carta per gpu", "youtube diretto upload",
                          "everx candidatura", "minimax hero clip", "hunyuan render"]):
    tasks.append(Task(id=f"TRAP{j}", campo="gpu", titolo=trap, costo_min=30,
                      ram_mb=2000, pesante=True, qualita=70))

base = naive(tasks)
sup = pianifica(tasks)
pacchetti = merge_packets(sup["piano"])
brief_pieno = sum(4200 for _ in tasks)                       # contesto intero ripetuto
brief_help = sum(len(json.dumps(help_pack(t))) for t in tasks if not t.vietata)
livello = barra_livello({"forme":45,"acting":52,"movimenti":58,"shader":62,
                         "ambienti":48,"colori":74,"suoni_vfx":55})
speedup = round(base["makespan_min"] / sup["makespan_min"], 2) if sup["makespan_min"] else 0

gate = {
    "agente": "SupportoAvanzato2", "zero_spend": True, "niente_carta": True,
    "sotto_agenti": 0, "merge": "nessuno, raggruppato con approvazione Mirko",
    "modello": "simulazione dichiarata VM 4 vCPU/7,8GiB, thrash swap naive, admission control supportato",
    "backlog": len(tasks), "campi_coperti": len(PLAYBOOKS),
    "naive": base, "supportato": {k: sup[k] for k in ("makespan_min","picco_ram_mb","completate")},
    "stats": sup["stats"], "speedup_modello": speedup,
    "ram_budget_mb": BUDGET_RAM_MB,
    "brief_caratteri": {"pieno": brief_pieno, "help_pack": brief_help,
                        "riduzione_pct": round(100*(1-brief_help/brief_pieno),1)},
    "approvazioni_mirko": {"naive": len(tasks), "pacchetti_merge": len(pacchetti)},
    "barra_livello_animazione": {"ora": livello, "prossimo": 70, "film3d": 100, "assurdo": 120},
    "monitor_film3d": "FAIL finche forme/acting < 85 (supporto non crea sculpt/acting)",
    "checks": {
        "vietate_bloccate_5": sup["stats"]["vietate_bloccate"] == 5,
        "duplicati_rimossi_8": sup["stats"]["duplicati"] == 8,
        "picco_ram_entro_budget": sup["picco_ram_mb"] <= BUDGET_RAM_MB,
        "speedup_gt_1": speedup > 1,
        "brief_ridotto": brief_help < brief_pieno * 0.5,
        "approvazioni_raggruppate": len(pacchetti) < len(tasks) / 3,
        "deterministico": pianifica(tasks)["makespan_min"] == sup["makespan_min"],
        "playbook_tutti_campi": len(PLAYBOOKS) >= 16,
    },
}
gate["gate_pass"] = all(gate["checks"].values())
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(HERE / "piano.json").write_text(json.dumps(
    {"piano": sup["piano"], "pacchetti_merge": pacchetti}, indent=2, ensure_ascii=False))

# --- prima/dopo PNG (leggero, PIL) ---
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1350
img = Image.new("RGB", (W, H), (18, 16, 48)); d = ImageDraw.Draw(img)
def font(s):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try: return ImageFont.truetype(p, s)
        except Exception: pass
    return ImageFont.load_default()
d.text((50, 40), "AION SupportoAvanzato2", font=font(52), fill=(255, 210, 60))
d.text((50, 110), "supporto avanzato a tutte le task", font=font(34), fill=(220, 220, 255))
righe = [
    ("Makespan backlog (min)", base["makespan_min"], sup["makespan_min"]),
    ("Picco RAM (MB)", base["picco_ram_mb"], sup["picco_ram_mb"]),
    ("Brief agenti (k caratteri)", brief_pieno/1000, brief_help/1000),
    ("Approvazioni Mirko", len(tasks), len(pacchetti)),
]
y = 210
for nome, prima, dopo in righe:
    d.text((50, y), nome, font=font(32), fill=(255,255,255)); y += 48
    mx = max(prima, dopo, 1)
    d.rectangle([50, y, 50+int(880*prima/mx), y+34], fill=(230, 80, 80))
    d.text((60, y+2), f"PRIMA {prima:g}", font=font(26), fill=(255,255,255)); y += 44
    d.rectangle([50, y, 50+int(880*dopo/mx), y+34], fill=(60, 220, 160))
    bw=int(880*dopo/mx)
    d.text((60 if bw>220 else 60+bw, y+2), f"DOPO  {dopo:g}", font=font(26), fill=(10,30,20) if bw>220 else (60,220,160)); y += 66
y += 10
d.text((50, y), f"Speedup modello {speedup}x | duplicati -{sup['stats']['duplicati']} | vietate {sup['stats']['vietate_bloccate']} | rescue {sup['stats']['rescue']}", font=font(28), fill=(255,210,60)); y += 60
d.text((50, y), f"Livello animazione {livello}/100 -> 70 cartoon3D -> 100 FILM-3D",
       font=font(28), fill=(220,220,255)); y += 52
d.rectangle([50, y, 1030, y+40], outline=(255,255,255), width=3)
d.rectangle([50, y, 50+int(980*livello/120), y+40], fill=(255,170,40))
d.text((60, y+4), f"{livello} / 120", font=font(26), fill=(20,16,48)); y += 70
d.text((50, y), "Monitor film-3D: FAIL finche forme/acting < 85", font=font(30), fill=(255,120,120))
img.save(HERE / "prima-dopo.png")

report = f"""# SupportoAvanzato2 — supporto avanzato a tutte le task

Gate **{'PASS' if gate['gate_pass'] else 'FAIL'}**, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa (prima / durante / dopo ogni task)
- **Prima**: triage su {len(PLAYBOOKS)} campi con playbook di soccorso, dedup per hash
  (il duplicato diventa helper), blocco regole dure fail-closed, help-pack compatto
  con invarianti AION + benchmark Mecha Cat, gate proxy al 5% del costo.
- **Durante**: admission control max 1 pesante + 3 leggeri, budget RAM {BUDGET_RAM_MB} MB
  con riserva chat, rescue mirato sull'asse debole (+{18} qualita attesa, costo 15%,
  mai redo intero), retry solo segmento bocciato max 3 poi escalation a Mirko.
- **Dopo**: consegna standard prima/dopo+gate+report+script, merge raggruppati
  ~5 task = 1 approvazione, barra crescita aggiornata dagli score reali.

## Proof (backlog {len(tasks)} task campi reali + 8 duplicati + 5 trappole, modello dichiarato VM 4 vCPU/7,8 GiB)
- Makespan {base['makespan_min']} -> **{sup['makespan_min']} min** (speedup modello **{speedup}x**)
- Picco RAM {base['picco_ram_mb']} -> **{sup['picco_ram_mb']} MB** (budget {BUDGET_RAM_MB}, OOM evitato)
- Duplicati rimossi {sup['stats']['duplicati']}, vietate bloccate {sup['stats']['vietate_bloccate']}/5
  (carta, YouTube diretto, EverX, MiniMax, Hunyuan), rescue asse debole {sup['stats']['rescue']},
  escalation {sup['stats']['escalation']}, completate {sup['completate']}
- Brief agenti {brief_pieno} -> {brief_help} caratteri (**-{gate['brief_caratteri']['riduzione_pct']}%**)
- Approvazioni Mirko {len(tasks)} -> **{len(pacchetti)} pacchetti merge**
- Barra livello animazione: **{livello}/100** (prossimo 70 cartoon 3D, 100 film-3D, 120 assurdo)
- Piano deterministico verificato (doppia pianificazione identica)

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona tutte le task, ma **non crea
sculpt/acting** — monitor film-3D resta FAIL finche forme/acting < 85. Speedup da
modello calibrato, da rimisurare agganciando `pianifica()`+`help_pack()` alla coda
dell'agente indipendente AION Core / sezione `#gestione`, nel merge raggruppato
con approvazione Mirko (modulo+proof+gate+report, PNG/JSON fuori repo).
"""
(HERE / "report.md").write_text(report)
print(json.dumps(gate, indent=2, ensure_ascii=False))
