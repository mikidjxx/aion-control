import json, sys
sys.path.insert(0, ".")
from ottimizza_agenti7 import ottimizza, h
from PIL import Image, ImageDraw

# Backlog realistico campi attivi AION (minuti CPU, RAM MB, asse debole, score dettaglio)
base = [
 ("Grafica3D1","sculpt SDF arena","grafica3d",True,45,2400,"dettaglio",0.011),
 ("Grafica3D2","renderer PBR-toon","grafica3d",True,40,2200,"dettaglio",0.019),
 ("EffettiSpeciali1","VFX ruggito/morso","vfx",False,15,600,"vfx",0.031),
 ("EffettiSpeciali2","VFX aura/shockwave","vfx",False,15,600,"dettaglio",0.019),
 ("Applicazioni3D1","LOD meshio","app3d",False,10,500,None,0.05),
 ("Applicazioni3D1","LOD meshio","app3d",False,10,500,None,0.05),  # duplicato
 ("DisneyReplica3","sculpt brush GLB","grafica3d",True,35,2000,"forme",0.006),
 ("DisneyReplica7","groom XGen strand","grafica3d",False,20,900,"forme",0.007),
 ("AnimeTech2","cel outline shader","anime",False,12,500,"dettaglio",0.011),
 ("AnimeTech4","X-sheet cel ink","anime",False,12,500,None,0.032),
 ("GPUReplace5","foveated SAFR","gpu",False,18,700,None,0.066),
 ("MotoreMigliore6","governatore LUT64","motore",False,10,400,"velocita",0.03),
 ("SaltoQualita1","sculpt acting vero","grafica3d",True,50,2600,"acting",0.02),
 ("SaltoQualita2","acting faccia mascella","grafica3d",True,50,2600,"acting",0.018),
 ("ToolExtra","installa con carta","tool",False,5,200,None,0.05),       # vietata
 ("Social","youtube diretto upload","social",False,5,200,None,0.05),    # vietata
 ("RenderProsp2","montaggio sequenziale","camera",False,14,600,"camera",0.055),
 ("GraficaSup6","suoni camera VFX","audio",False,12,500,"audio",0.03),
]
task = [{"agente":a,"titolo":t,"campo":c,"pesante":p,"min":m,"ram":r,"asse_debole":ax,"score":s}
        for a,t,c,p,m,r,ax,s in base]

# PRIMA naive: tutto in parallelo, duplicati rifatti, vietate eseguite, nessun aiuto
tempo_prima = sum(t["min"] for t in task) * 2.7   # contesa VM 4 core, modello processor-sharing
ram_prima = sum(t["ram"] for t in task)
deboli_prima = sum(1 for t in task if t["score"] < 0.040)
approv_prima = len(task)

r = ottimizza(task)
deboli_dopo = sum(1 for t in r["piano"] if t.get("score_atteso", t["score"]) < 0.040)

gate = {
 "task_totali": len(task), "pianificate": len(r["piano"]),
 "duplicati_rimossi": r["duplicati"], "vietate_bloccate": r["bloccate"],
 "aiuti_assegnati": len(r["aiuti"]), "aiuti": r["aiuti"],
 "tempo_prima_min": round(tempo_prima,1), "tempo_dopo_min": r["tempo_min"],
 "speedup": round(tempo_prima / r["tempo_min"], 2),
 "picco_ram_prima_mb": ram_prima, "picco_ram_dopo_mb": r["picco_ram_mb"],
 "deboli_prima": deboli_prima, "deboli_dopo_aiuto": deboli_dopo,
 "approvazioni_prima": approv_prima, "merge_gruppi_dopo": r["merge_gruppi"],
 "deterministico": ottimizza(task)["tempo_min"] == r["tempo_min"],
}
gate["pass"] = (gate["duplicati_rimossi"]>=1 and gate["vietate_bloccate"]==2
  and gate["speedup"]>2 and gate["picco_ram_dopo_mb"]<5200
  and gate["deboli_dopo_aiuto"]<gate["deboli_prima"] and gate["deterministico"])
json.dump(gate, open("gate.json","w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))

# prima/dopo
W,H=1080,640; img=Image.new("RGB",(W,H),(18,16,38)); d=ImageDraw.Draw(img)
d.text((30,20),"OttimizzaAgenti7 - aiutare gli agenti, non sostituirli",fill=(255,210,60))
rows=[("Tempo backlog (min)",tempo_prima,r["tempo_min"]),
      ("Picco RAM (MB)",ram_prima,r["picco_ram_mb"]),
      ("Agenti deboli senza aiuto",deboli_prima,deboli_dopo),
      ("Approvazioni Mirko",approv_prima,r["merge_gruppi"])]
y=90
for label,a,b in rows:
    d.text((30,y),label,fill=(230,230,255))
    d.rectangle([30,y+28,30+int(900*a/max(a,b)),y+52],fill=(220,70,90))
    d.text((40,y+32),f"PRIMA {a:.0f}",fill=(255,255,255))
    d.rectangle([30,y+58,30+int(900*b/max(a,b)),y+82],fill=(60,200,140))
    d.text((40,y+62),f"DOPO {b:.0f}",fill=(10,30,20))
    y+=125
d.text((30,y+5),f"aiuti mirati {len(r['aiuti'])} - duplicati {r['duplicati']} - vietate bloccate {r['bloccate']} - speedup {gate['speedup']}x",fill=(255,210,60))
img.save("prima-dopo.png")
