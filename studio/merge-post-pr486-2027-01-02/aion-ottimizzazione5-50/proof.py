import json
from PIL import Image, ImageDraw, ImageFont
from ottimizzazione5 import ottimizza, TARGET

r = ottimizza()
W, H = 1080, 1350
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
try:
    F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
    f = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", s)
except Exception:
    F = f = lambda s: ImageFont.load_default()
d.text((50, 40), "AION Ottimizzazione5-50", font=F(44), fill=(255, 210, 60))
d.text((50, 105), f"Livello pesato {r['livello_iniziale_pesato']} -> proiettato {r['livello_proiettato']}  (target {TARGET})",
       font=f(30), fill=(240, 240, 255))
d.text((50, 150), "PROIEZIONE da allocatore, non misura: sale solo con gate Monitor su proof fusa",
       font=f(24), fill=(255, 150, 150))
y = 230
for asse, prima in r["assi_iniziali"].items():
    dopo = r["assi_proiettati"][asse]
    d.text((50, y), asse, font=f(27), fill=(220, 220, 240))
    d.rectangle([50, y + 38, 50 + int(9.8 * prima), y + 66], fill=(110, 110, 150))
    d.rectangle([50, y + 70, 50 + int(9.8 * dopo), y + 98], fill=(255, 180, 40))
    d.text((60 + int(9.8 * dopo), y + 66), f"{prima} -> {dopo}", font=f(25), fill=(255, 220, 130))
    y += 125
tx = 50 + int(9.8 * TARGET)
d.line([tx, 220, tx, y - 20], fill=(80, 255, 170), width=4)
d.text((tx - 60, y - 12), f"target {TARGET}", font=f(26), fill=(80, 255, 170))
d.text((50, H - 70), f"{len(r['task_scelti'])} task scelti, CPU {r['cpu_totale_min']} min, max 1 pesante, RAM<=5200MB",
       font=f(26), fill=(200, 200, 230))
img.save("prima-dopo.png")
json.dump(r, open("gate.json", "w"), indent=2, ensure_ascii=False)
righe = "\n".join(f"- {t['task']} ({t['asse']} +{t['delta_effettivo']}, {t['cpu_min']}min CPU, "
                  f"RAM {t['ram_mb']}MB{', pesante' if t['pesante'] else ''}) -> livello {t['livello_dopo']}"
                  for t in r["task_scelti"])
open("report.md", "w").write(f"""# Ottimizzazione5-50 — verso qualita' 66,4
Allocatore greedy originale: guadagno pesato/costo, rendimenti decrescenti,
prerequisiti, dedup fingerprint, max 1 job pesante, RAM <= 5200 MB, 64 strati.
- Livello iniziale pesato ricalcolato: {r['livello_iniziale_pesato']} (barra dichiara 58,6 con pesi suoi)
- Target Mirko: {TARGET} — livello proiettato: **{r['livello_proiettato']}**
- CPU totale stimata: {r['cpu_totale_min']} min su VM 4 vCPU (job pesanti in serie)

## Ordine scelto
{righe}

## Gap onesto
Proiezione di allocazione, NON qualita' misurata: il livello reale sale solo
quando la proof unica fusa passa gate Monitor pixel+semantico. Monitor
film-3D resta FAIL (forme/acting < 85). Zero spend, niente carta, nessun
merge: file leggeri nel merge raggruppato con approvazione Mirko, PNG fuori repo.
""")
print(json.dumps({"pass": r["pass"], "proiettato": r["livello_proiettato"],
                  "task": len(r["task_scelti"]), "cpu": r["cpu_totale_min"]}))
