#!/usr/bin/env python3
"""RisorseGPU1: gate fail-closed risorse GPU gratuite online per AION.
Conta come pubblicabile garantito solo: niente carta, Italia ok, uso commerciale
non vietato dai termini noti, quota pubblicata. Tutto il resto = opportunista,
candidatura o escluso. Zero spend, nessuna candidatura inviata."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent
R = [
 # nome, carta, commerciale_pubblicabile, quota_pubblicata, classe, nota
 ("HF ZeroGPU 48GB", False, True, True, "GARANTITA", "300s/giorno rolling, hero Wan/LTX"),
 ("Google Flow (manuale in AION)", False, True, True, "GARANTITA", "~5 clip 8s/giorno, non GPU grezza"),
 ("Google Colab T4 16GB", False, None, False, "OPPORTUNISTA", "quota non pubblicata, max 12h, niente bypass UI/multi-account"),
 ("Paperspace Gradient M4000 8GB", False, None, False, "DA VERIFICARE LIVE", "free GPU in listino, disponibilita' non confermata, progetti pubblici, Maxwell debole"),
 ("HF Community GPU Grant", False, True, False, "CANDIDATURA", "upgrade Space innovativo, importo/durata non pubblicati"),
 ("Runpod Starter $1000", None, True, True, "CANDIDATURA", "azienda vera, email dominio, sito/LinkedIn, <1M raccolti; carta al riscatto non dichiarata: stop se la chiede"),
 ("NVIDIA Inception", False, True, False, "CANDIDATURA FUTURA", "gratis ma serve societa' costituita <10 anni; crediti partner importo non pubblicato"),
 ("Kaggle 2xT4", False, False, True, "SOLO INTERNO", "termini non commerciali: mai episodi pubblicabili"),
 ("Databricks Free GPU", False, False, False, "SOLO INTERNO", "non commerciale, verifica LinkedIn, quota non pubblicata"),
 ("Modal $30/mese", True, True, True, "ESCLUSA CARTA", "metodo di pagamento richiesto"),
 ("ModelScope A10 36h", False, False, True, "ESCLUSA", "real-name Cina, studio/ricerca non commerciale"),
]
def gate(r):
    nome, carta, comm, quota, classe, nota = r
    if carta: return "FAIL carta"
    if comm is False: return "FAIL non commerciale"
    if classe == "GARANTITA" and quota: return "PASS garantita"
    return "CONDIZIONATA " + classe.lower()

rows = [{"risorsa": r[0], "carta": r[1], "commerciale": r[2], "quota_pubblicata": r[3],
         "classe": r[4], "gate": gate(r), "nota": r[5]} for r in R]
garantite = [r for r in rows if r["gate"] == "PASS garantita"]
gate_json = {
 "data": "2027-01-02", "zero_spend": True, "carta": False, "candidature_inviate": 0,
 "risorse_valutate": len(rows), "garantite_pubblicabili": [r["risorsa"] for r in garantite],
 "hero_gpu_secondi_giorno_garantiti": 300,
 "flow_clip_video_secondi_giorno": 40,
 "opportuniste_non_contate": [r["risorsa"] for r in rows if r["classe"] in ("OPPORTUNISTA","DA VERIFICARE LIVE")],
 "candidature": [r["risorsa"] for r in rows if "CANDIDATURA" in r["classe"]],
 "escluse_o_interne": [r["risorsa"] for r in rows if r["gate"].startswith("FAIL")],
 "verdetto": "Nessuna GPU gratuita continua commerciale senza carta; stack legale = ZeroGPU hero + Flow manuale + Colab/Paperspace opportunisti + candidature HF Grant/Runpod",
 "righe": rows,
}
(OUT/"gate.json").write_text(json.dumps(gate_json, ensure_ascii=False, indent=2))

# Prima/dopo: conteggio ingenuo (tutto gratis) vs gate legale pubblicabile
W,H = 1080,1350
img = Image.new("RGB",(W,H),(18,16,48)); d = ImageDraw.Draw(img)
try:
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",44)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",25)
except Exception:
    fb=f=fs=ImageFont.load_default()
d.text((50,40),"RISORSE GPU GRATIS — GATE LEGALE",font=fb,fill=(255,210,60))
d.text((50,110),"Prima: tutto 'gratis' contato  |  Dopo: solo pubblicabile senza carta",font=fs,fill=(220,220,255))
y=190
colori={"PASS garantita":(60,220,140),"FAIL carta":(240,80,80),"FAIL non commerciale":(240,80,80)}
for r in rows:
    c = colori.get(r["gate"],(255,190,70))
    d.rounded_rectangle([50,y,W-50,y+78],14,fill=(34,30,80),outline=c,width=3)
    d.text((70,y+8),r["risorsa"],font=f,fill=(255,255,255))
    d.text((70,y+44),(r["gate"]+" · "+r["nota"])[:64],font=fs,fill=c)
    y+=92
d.text((50,y+10),"Garantito: ZeroGPU 300s/giorno + Flow ~40s video/giorno",font=f,fill=(60,220,140))
d.text((50,y+52),"Colab/Paperspace opportunisti NON contati. Niente carta.",font=fs,fill=(220,220,255))
img.save(OUT/"prima-dopo.png")
print(json.dumps({k:gate_json[k] for k in ("risorse_valutate","garantite_pubblicabili","hero_gpu_secondi_giorno_garantiti","flow_clip_video_secondi_giorno")},ensure_ascii=False))
print("PASS" if len(garantite)==2 else "FAIL")
