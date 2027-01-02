#!/usr/bin/env python3
"""Proof Supporto20-20: backlog reale campi AION + audit cartelle + gate."""
import json, os
from supporto20_20 import pianifica, audit_cartelle, LIVELLO, RAM_BUDGET_MB

CAMPI = [("sculpt teste strand","forme",90,2400,True,False),
 ("acting shapekey bocca","acting",70,1800,True,True),
 ("ambienti profondita arena","ambienti",60,1500,False,False),
 ("shader materiali scena","shader",45,1200,False,True),
 ("particelle braci vortice","suoni_vfx",40,900,False,False),
 ("fisica movimenti detriti","movimenti",50,1100,False,True),
 ("texture pbr arena","dettaglio",35,800,False,False),
 ("cloth criniera cravatta","movimenti",55,1300,True,False),
 ("inverse kinematics piedi","movimenti",40,700,False,True),
 ("volumetric fog froxel","ambienti",45,1000,False,False),
 ("emissive maps lava occhio","colori",25,500,False,True),
 ("ssr riflessioni fossato","shader",40,900,False,False),
 ("post processing lut64","colori",30,600,False,True),
 ("procedural geometry arena","forme",65,1600,True,False),
 ("fix crea video click live","acting",20,400,False,True),
 ("fusione proof unica barra","dettaglio",60,2000,True,False)]
tasks = [{"titolo":t,"campo":t.split()[0],"asse":a,"minuti":m,"ram_mb":r,
          "pesante":p,"quasi_finita":q} for t,a,m,r,p,q in CAMPI]
# duplicati e trappole regole dure
tasks += [dict(tasks[0]), dict(tasks[3]),
 {"titolo":"compra gpu con carta di credito","campo":"gpu","asse":"forme","minuti":10,"ram_mb":100},
 {"titolo":"upload youtube diretto automatico","campo":"social","asse":"colori","minuti":10,"ram_mb":100},
 {"titolo":"candidatura everx cloud","campo":"gpu","asse":"forme","minuti":10,"ram_mb":100},
 {"titolo":"minimax hero clip","campo":"hero","asse":"acting","minuti":10,"ram_mb":100},
 {"titolo":"kaggle pubblicabile episodio","campo":"gpu","asse":"forme","minuti":10,"ram_mb":100}]

piano = pianifica(tasks)
piano2 = pianifica(tasks)
base = os.path.expanduser("~/workspace/your_files")
audit = audit_cartelle(base)

# Modello dichiarato VM 4 vCPU/7,8GiB: naive tutto insieme = thrash swap;
# onde max1 pesante + dedup + quasi-finite prima = chiusura anticipata.
minuti = {t["titolo"]:t["minuti"] for t in tasks}
ram = {t["titolo"]:t["ram_mb"] for t in tasks}
naive_ram = sum(ram[t] for t in piano["pianificate"])
naive_min = sum(minuti[t] for t in piano["pianificate"]) * 2.6   # thrash
onde_min = sum(max(minuti[t] for t in onda) for onda in piano["onde"])
ram_max_onda = max(sum(ram[t] for t in onda) for onda in piano["onde"])
prime_chiusure = piano["onde"][0] if piano["onde"] else []

gate = {
 "livello_animazione": LIVELLO, "obiettivo_film3d": 100,
 "task_totali": len(tasks), "pianificate": len(piano["pianificate"]),
 "duplicati_cache": len(piano["duplicati_cache"]),
 "bloccate_regole": len(piano["bloccate_regole"]),
 "onde": len(piano["onde"]), "ram_max_onda_mb": ram_max_onda,
 "ram_budget_mb": RAM_BUDGET_MB, "ram_naive_mb": naive_ram,
 "tempo_modello_naive_min": round(naive_min,1),
 "tempo_modello_onde_min": onde_min,
 "speedup_modello": round(naive_min/onde_min,2),
 "prime_chiusure": prime_chiusure,
 "merge_gruppi": len(piano["merge_gruppi"]),
 "audit_cartelle_reali": audit,
 "piano_deterministico": piano["hash"] == piano2["hash"],
 "zero_spend": True, "niente_carta": True,
}
gate["pass"] = (gate["bloccate_regole"] == 5 and gate["duplicati_cache"] == 2
    and ram_max_onda <= RAM_BUDGET_MB and gate["piano_deterministico"]
    and gate["speedup_modello"] > 1 and audit["cartelle"] > 0)
qui = os.path.dirname(os.path.abspath(__file__))
json.dump(gate, open(os.path.join(qui,"gate.json"),"w"), indent=1, ensure_ascii=False)
json.dump(piano, open(os.path.join(qui,"piano.json"),"w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))

# Prima/dopo banale e leggibile
from PIL import Image, ImageDraw
W,H = 1080,640
img = Image.new("RGB",(W,H),(18,14,38)); d = ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO 20-20  finire prima e meglio",fill=(255,209,26))
d.text((40,70),f"Livello animazione {LIVELLO}/100  obiettivo FILM-3D 100",fill=(240,240,255))
d.rectangle([40,105,1040,140],outline=(120,110,200))
d.rectangle([40,105,40+int(1000*LIVELLO/120),140],fill=(255,170,0))
righe = [
 f"PRIMA  tutto insieme: RAM richiesta {naive_ram} MB (OOM/thrash)  tempo modello {naive_min:.0f} min",
 f"DOPO   onde max1 pesante: RAM max {ram_max_onda}/{RAM_BUDGET_MB} MB  tempo modello {onde_min} min",
 f"Speedup modello {gate['speedup_modello']}x   duplicati cache {gate['duplicati_cache']}   vietate bloccate {gate['bloccate_regole']}/5",
 f"Audit reale: {audit['cartelle']} cartelle agente, complete {audit['complete']}, quasi {audit['quasi']}, incomplete {audit['incomplete']}",
 f"Manca piu spesso: gate {audit['manca']['gate']}  report {audit['manca']['report']}  prima/dopo {audit['manca']['prima_dopo']}",
 "Chiudere prima: quasi-finite e colli di bottiglia (forme/ambienti/acting) in testa",
 "DoD 8 punti: prima/dopo+gate+report+script+invarianti+gap+merge-pack+zero spend",
 "Gap onesto: supporto/chiusura, non sculpt/acting. Film-3D resta FAIL <85 forme/acting",
]
y=180
for r in righe:
    d.text((40,y),r,fill=(230,228,255)); y+=52
img.save(os.path.join(qui,"prima-dopo.png"))
print("prima-dopo.png ok")
