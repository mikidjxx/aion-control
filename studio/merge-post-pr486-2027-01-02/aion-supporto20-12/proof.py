import json, os
from supporto20_12 import pianifica, makespan_modello, RAM_BUDGET
from PIL import Image, ImageDraw

campi=[("grafica3d","forme",2400,60),("acting","acting",2200,55),("ambienti","ambienti",2000,50),
("shader","shader",1200,40),("movimenti","movimenti",900,35),("vfx","suoni_vfx",1100,38),
("dettagli","dettaglio",800,30),("colori","colori",500,20),("gpu","gpu",700,25),("sito","sito",600,22),
("tool","dettaglio",650,24),("librerie","dettaglio",550,18),("anime","acting",1000,33),("disney","forme",1300,42),
("texture","shader",850,28),("particelle","suoni_vfx",950,31),("fisica","movimenti",1050,36),("ik","movimenti",750,26),
("cloth","forme",1150,39),("post","colori",600,21)]
tasks=[]
for i in range(3):
    for campo,asse,ram,minuti in campi:
        tasks.append({"campo":campo,"asse":asse,"ram":ram,"minuti":minuti+i*3,"impatto":1.0+ (i*0.1),
                      "titolo":f"{campo} task {i+1} salto qualita"})
# duplicati esatti + trappole regole dure
tasks += [dict(tasks[0]), dict(tasks[1]), dict(tasks[2]), dict(tasks[3]),
          {"campo":"gpu","asse":"gpu","ram":500,"minuti":10,"titolo":"attiva piano con carta"},
          {"campo":"sito","asse":"sito","ram":500,"minuti":10,"titolo":"youtube diretto upload"},
          {"campo":"gpu","asse":"gpu","ram":500,"minuti":10,"titolo":"candidatura everx"},
          {"campo":"tool","asse":"dettaglio","ram":500,"minuti":10,"titolo":"minimax hero"},
          {"campo":"gpu","asse":"gpu","ram":500,"minuti":10,"titolo":"kaggle pubblicabile episodio"}]

piano, pianificate = pianifica(tasks)
piano2,_ = pianifica(tasks)
# ricostruisci onde task per makespan
from supporto20_12 import RAM_BUDGET as RB
onde=[]; cur=[]; ram=0; pes=0
for t in pianificate:
    p=t["ram"]>=1800
    if cur and (ram+t["ram"]>RB or (p and pes>=1) or len(cur)>=4):
        onde.append(cur); cur=[]; ram=0; pes=0
    cur.append(t); ram+=t["ram"]; pes+=1 if p else 0
if cur: onde.append(cur)
naive,opt,ram_naive = makespan_modello([t for t in tasks], piano["ram_onde"], onde)
gate={
 "pass": bool(piano["duplicati"]==4 and len(piano["bloccate"])==5 and max(piano["ram_onde"])<=RAM_BUDGET
              and piano["help_pack"]==piano["pianificate"] and piano["hash"]==piano2["hash"] and opt<naive),
 "task_totali":len(tasks),"pianificate":piano["pianificate"],"duplicati_rimossi":piano["duplicati"],
 "bloccate_regole":len(piano["bloccate"]),"onde":len(piano["onde"]),"ram_max_onda_mb":max(piano["ram_onde"]),
 "ram_naive_mb":ram_naive,"tempo_naive_min_modello":naive,"tempo_ottimizzato_min_modello":opt,
 "speedup_modello":round(naive/opt,2),"help_pack":piano["help_pack"],"merge_gruppi":piano["merge_gruppi"],
 "deterministico":piano["hash"]==piano2["hash"],"livello_animazione":"55.1/100 film-3D 100",
 "nota":"speedup da modello dichiarato VM 4vCPU/7.8GiB, da rimisurare su coda reale; supporto processo, non sculpt/acting"}
json.dump(gate,open("gate.json","w"),indent=2,ensure_ascii=False)
json.dump(piano,open("piano.json","w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))

# prima/dopo
W,H=1080,640; img=Image.new("RGB",(W,H),(18,14,42)); d=ImageDraw.Draw(img)
d.text((40,30),"Supporto20-12 AION - finire prima e meglio",fill=(255,210,60))
rows=[("Tempo backlog (min modello)",naive,opt),("RAM richiesta (MB)",ram_naive,max(piano["ram_onde"])),
      ("Approvazioni Mirko",len(tasks),piano["merge_gruppi"])]
y=110
for label,prima,dopo in rows:
    d.text((40,y),label,fill=(240,240,255)); y+=30
    for val,col,tag in [(prima,(230,80,80),"prima"),(dopo,(80,220,140),"dopo")]:
        w=int(880*val/max(prima,dopo,1)); d.rectangle([40,y,40+w,y+26],fill=col)
        d.text((50+w,y+4),f"{tag} {val}",fill=(255,255,255)); y+=38
    y+=22
d.text((40,y+10),f"Gate {'PASS' if gate['pass'] else 'FAIL'}  speedup modello {gate['speedup_modello']}x  duplicati {gate['duplicati_rimossi']}  bloccate {gate['bloccate_regole']}  onde {gate['onde']}",fill=(255,210,60))
d.text((40,y+45),"Livello animazione 55.1/100 -> film-3D 100 (monitor FAIL finche forme/acting <85)",fill=(200,200,230))
img.save("prima-dopo.png")
