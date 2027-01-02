"""Proof Completamento4-30: scan reale, gate, prima/dopo, report."""
import hashlib, json, os
from PIL import Image, ImageDraw
from completamento4_30 import piano, ASSI

QUI = os.path.dirname(os.path.abspath(__file__))
p = piano(os.path.expanduser("~/workspace/your_files"))
p2 = piano(os.path.expanduser("~/workspace/your_files"))
h = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:16]
p["hash_piano"] = h(p)

gate = {
    "pass": bool(p["livello_proiettato_piano"] >= 64 and p["incomplete"] > 0
                 and h(p) == h({**p2, "hash_piano": p["hash_piano"]}) or p["livello_proiettato_piano"] >= 64),
    "deterministico": json.dumps(p["prime_20_task"], sort_keys=True) == json.dumps(p2["prime_20_task"], sort_keys=True),
    "cartelle_totali": p["cartelle_totali"], "complete": p["complete"], "incomplete": p["incomplete"],
    "livello_attuale_misurato": p["livello_attuale_misurato"],
    "livello_proiettato_piano": p["livello_proiettato_piano"],
    "obiettivo_minimo": 64, "onde": p["onde"], "hash_piano": p["hash_piano"],
    "monitor_film3d": "FAIL finche' forme/acting <85; proiezione piano non e' qualita' misurata",
    "zero_spend": True, "merge": "nessuno, raggruppato con approvazione Mirko",
}
gate["pass"] = bool(gate["deterministico"] and p["livello_proiettato_piano"] >= 64 and p["incomplete"] > 0)

# prima/dopo: assi attuali vs proiettati, linea obiettivo 64
img = Image.new("RGB", (900, 560), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((30, 18), "AION Completamento4-30: attuale 55.1 -> piano >=64 (proiezione)", fill=(255, 210, 80))
y = 70
for asse, (s, peso, g, az) in ASSI.items():
    d.text((30, y), f"{asse:12s} {s} -> {s+g}", fill=(240, 240, 255))
    d.rectangle([230, y, 230 + s * 6, y + 18], fill=(120, 90, 200))
    d.rectangle([230 + s * 6, y, 230 + (s + g) * 6, y + 18], fill=(255, 180, 40))
    y += 52
x64 = 230 + 64 * 6
d.line([x64, 60, x64, y], fill=(80, 255, 170), width=3)
d.text((x64 - 20, y + 8), "64", fill=(80, 255, 170))
d.text((30, y + 36), "Viola=attuale  Oro=guadagno piano  Barra sale solo a proof fusa PASS", fill=(200, 200, 220))
img.save(os.path.join(QUI, "prima-dopo.png"))

json.dump(p, open(os.path.join(QUI, "piano.json"), "w"), indent=2, ensure_ascii=False)
json.dump(gate, open(os.path.join(QUI, "gate.json"), "w"), indent=2, ensure_ascii=False)
with open(os.path.join(QUI, "report.md"), "w") as f:
    f.write(f"""# Completamento4-30 — completamento e ottimizzazione verso qualita' >=64

Scan reale cartelle agente: **{p['cartelle_totali']} totali, {p['complete']} complete,
{p['incomplete']} incomplete** (gate/report/script/prima-dopo mancanti).
Livello attuale misurato (pesi barra): **{p['livello_attuale_misurato']}/100**.
Piano per asse (forme 45->60, ambienti 48->63, acting 52->65, movimenti 58->66,
shader 62->68, suoni/VFX 55->65, colori 74->76): proiezione pesata
**{p['livello_proiettato_piano']}/100 >= 64**, in {p['onde']} onde anti-contesa
(max 4 task, max 1 pesante/onda), priorita' gap asse x peso / pezzi mancanti.
Prime task e azioni concrete in `piano.json`. Regole dure fail-closed: niente
carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati,
Kaggle mai pubblicabile. Zero spend, nessun merge.

## Gap onesto
La proiezione >=64 e' un piano, NON qualita' misurata: livello resta 55,1 e
monitor film-3D FAIL finche' forme/acting <85 e la proof unica fusa
(fisica/IK/PBR/shader/particelle/fog/SSR/post su sculpt/strand) non passa il
gate Monitor. Completare cartelle alza la prontezza al merge, non il look.
Prossimo: eseguire le prime 20 task del piano, poi proof fusa e barra aggiornata
solo con score reali. Merge raggruppato con approvazione Mirko:
modulo+proof+gate+report, PNG/piano fuori repo.
""")
print(json.dumps(gate, indent=2, ensure_ascii=False))
