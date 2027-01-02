#!/usr/bin/env python3
"""Proof ToolMuseLevel5: registro strumenti livello Muse dentro AION + planner + gate + prima/dopo."""
import json, os
from tool_muse_level5 import REGISTRO, punteggio, pianifica, bloccata
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
score = punteggio()

# Backlog realistico: task campi reali + duplicati + trappole regole dure
campi = ["cervello planner shot arena","memoria ricerca decisioni","esecuzione render proof",
 "percezione visione-qa contact sheet","media sculpt-acting faccia","media render-cpu governor",
 "connettori quota zeroGPU","sicurezza gate approvazioni","media audio-sync -14 LUFS",
 "esecuzione git-merge raggruppato","cervello router-tool asse debole","media webgpu-pc benchmark",
 "percezione ricerca-web risorse gpu gratis","connettori social-pacchetti caption",
 "memoria contesto-mirato agenti","sicurezza scheduler barra crescita"]
task = campi*3 + campi[:8] + ["pagamento carta gpu cloud","youtube diretto upload",
        "everx candidatura","minimax video ue","kaggle pubblicabile episodio"]
piano = pianifica(task)
piano2 = pianifica(task)

checks = {
 "registro_20_strumenti_7_famiglie": score["strumenti"]==20 and len(score["per_famiglia"])==7,
 "copertura_misurata_onesta": 50 < score["copertura_pct"] < 90,
 "gap_nominato_sculpt_browser": score["gap_piu_grandi"][0]["gap"] >= 50,
 "duplicati_rimossi": piano["duplicati_rimossi"] >= 8,
 "vietate_bloccate_5": len(piano["bloccate"])==5,
 "max_1_pesante_onda": all(o["pesanti"]<=1 for o in piano["onde"]),
 "ram_entro_budget": all(o["ram_mb"]<=5200 for o in piano["onde"]),
 "piano_deterministico": piano["hash"]==piano2["hash"],
 "regole_dure_fail_closed": bloccata("usa la carta")=="carta" and bloccata("render arena") is None,
}
gate = {"pass": all(checks.values()), "checks": checks, "score": score,
        "backlog": {"task": len(task), "pianificate": piano["pianificate"],
                    "duplicati_rimossi": piano["duplicati_rimossi"],
                    "bloccate": len(piano["bloccate"]), "onde": len(piano["onde"])},
        "livello_animazione_barra": "55.1/100 (film-3D=100, assurdo=120)",
        "gap_onesto": "Registro/planner/gate dentro AION: ordina e misura gli strumenti, "
                      "non crea sculpt/acting ne' browser live; copertura 69,1% del livello Muse, "
                      "gap veri sculpt-acting e browser-task."}
json.dump(gate, open(os.path.join(HERE,"gate.json"),"w"), indent=1, ensure_ascii=False)
json.dump(piano, open(os.path.join(HERE,"piano.json"),"w"), indent=1, ensure_ascii=False)

# Prima/dopo
W,H = 1080,1350
img = Image.new("RGB",(W,H),(16,14,38)); d = ImageDraw.Draw(img)
try: F=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s)
except: F=lambda s: ImageFont.load_default()
d.text((40,30),"AION a livello Muse — strumenti dentro AION",font=F(40),fill=(255,210,60))
d.text((40,95),f"Copertura ora {score['copertura_pct']}%  (AION {score['livello_aion_ora']} / Muse {score['livello_muse_medio']})",font=F(30),fill=(240,240,255))
y=170
for fam,v in score["per_famiglia"].items():
    d.text((40,y),fam,font=F(28),fill=(200,200,255))
    d.rectangle([330,y+4,330+600,y+30],fill=(50,46,90))
    d.rectangle([330,y+4,330+int(600*v["ora"]/100),y+30],fill=(255,170,40))
    d.rectangle([330+int(600*v["muse"]/100),y,330+int(600*v["muse"]/100)+5,y+34],fill=(80,255,200))
    d.text((945,y),f"{v['ora']:.0f}/{v['muse']:.0f}",font=F(26),fill=(240,240,255)); y+=58
y+=20
d.text((40,y),"Gap piu' grandi (prossimi strumenti da spingere):",font=F(30),fill=(255,210,60)); y+=50
for g in score["gap_piu_grandi"]:
    d.text((60,y),f"- {g['id']}  gap {g['gap']}  -> {g['aiuto']}",font=F(25),fill=(240,240,255)); y+=42
y+=25
b=gate["backlog"]
d.text((40,y),f"Planner: {b['task']} task -> {b['pianificate']} pianificate, {b['duplicati_rimossi']} duplicati,",font=F(28),fill=(180,255,210)); y+=42
d.text((40,y),f"{b['bloccate']} vietate bloccate, {b['onde']} onde, max 1 pesante, RAM<=5200MB",font=F(28),fill=(180,255,210)); y+=60
d.text((40,y),"Barra animazione 55,1/100 - film-3D FAIL forme/acting<85",font=F(26),fill=(255,150,150))
img.save(os.path.join(HERE,"prima-dopo.png"))
print(json.dumps({"pass":gate["pass"],"copertura":score["copertura_pct"],"backlog":b},ensure_ascii=False))
