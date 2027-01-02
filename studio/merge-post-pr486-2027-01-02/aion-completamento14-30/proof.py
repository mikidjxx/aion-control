import json
from pathlib import Path
from PIL import Image
from completamento14 import ASSI, alloca_64, guadagno, livello, metriche, potenzia_64

QUI = Path(__file__).parent
alloc = alloca_64()
ora = livello({k: 0 for k in ASSI})
proiettato = livello(alloc)
assi_dopo = {k: round(a["ora"] + guadagno(k, alloc[k]), 1) for k, a in ASSI.items()}

base = Image.open(QUI / "frame-base.png").convert("RGB")
dopo = potenzia_64(base)
dopo.save(QUI / "frame-dopo.png")
m0, m1 = metriche(base), metriche(dopo)

# prima/dopo affiancati, ridotti per peso
w, h = 360, 640
pd = Image.new("RGB", (w * 2 + 8, h), (20, 16, 40))
pd.paste(base.resize((w, h)), (0, 0))
pd.paste(dopo.resize((w, h)), (w + 8, 0))
pd.save(QUI / "prima-dopo.png")

gate = {
    "agente": "Completamento14-30",
    "strati_allocati": sum(alloc.values()),
    "allocazione_64": alloc,
    "livello_ora_pesato": round(ora, 2),
    "livello_proiettato_fusione": round(proiettato, 2),
    "obiettivo_minimo": 64,
    "assi_dopo_proiezione": assi_dopo,
    "pixel_prima": m0, "pixel_dopo": m1,
    "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
    "monitor_film3d": "FAIL finche' forme/acting < 85",
    "nota": "Proiezione da fusione moduli consegnati, non qualita' animazione misurata. "
            "Diventa reale solo con proof unica fusa che passa gate Monitor.",
    "pass": bool(proiettato >= 64 and m1["dettaglio"] > m0["dettaglio"]
                 and m1["clipping"] < 0.08 and sum(alloc.values()) == 64),
}
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
