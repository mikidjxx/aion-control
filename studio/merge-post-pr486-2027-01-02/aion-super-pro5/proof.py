import json, os
from super_pro5 import pianifica, ASSI
os.chdir(os.path.dirname(os.path.abspath(__file__)))
campi = list(ASSI) + ["gpu","sito","tool"]
tasks = [{"id":f"t{i}","titolo":f"task {campi[i%len(campi)]} numero {i}","campo":campi[i%len(campi)],
          "minuti":20+(i*7)%70,"ram_mb":600+(i*331)%2600,"pesante":i%4==0} for i in range(60)]
tasks += [dict(tasks[i], id=f"dup{i}") for i in range(6)]  # duplicati
tasks += [{"id":f"viet{i}","titolo":t,"campo":"gpu","minuti":10,"ram_mb":500}
          for i,t in enumerate(["pagamento carta gpu","youtube diretto upload","everx candidatura","minimax video","kaggle pubblicabile episodio"])]
r1, r2 = pianifica(tasks), pianifica(tasks)
gate = {"pass": r1["duplicati"]==6 and r1["bloccate"]==5 and r1["ram_max_onda_mb"]<=5200
        and r1["hash"]==r2["hash"] and r1["livello_proiettato"]>r1["livello_ora"] and r1["help_pack"]==r1["pianificate"],
        **r1, "modello_dichiarato":"tempo/proiezione modello calibrato VM 4vCPU/7.8GiB, da confermare gate reale"}
json.dump(gate, open("gate.json","w"), indent=1, ensure_ascii=False)
json.dump(r1, open("piano.json","w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))
# prima/dopo
from PIL import Image, ImageDraw
img = Image.new("RGB",(1000,560),(16,14,38)); d = ImageDraw.Draw(img)
d.text((30,20),"SUPER PRO 5 - aiuta gli agenti verso FILM-3D 100",fill=(255,210,60))
d.text((30,55),f"Livello ora {r1['livello_ora']}/100  proiettato con helper {r1['livello_proiettato']}  (modello, gate reale conferma)",fill=(255,255,255))
y=95
for k,v in ASSI.items():
    d.text((30,y),f"{k:12s} {v}",fill=(200,200,255)); d.rectangle([220,y,220+v*5,y+16],fill=(120,80,220))
    v2=r1["assi_proiettati"][k]; d.rectangle([220+v*5,y,220+v2*5,y+16],fill=(255,190,40)); y+=30
d.text((30,y+10),f"task pianificate {r1['pianificate']} duplicati {r1['duplicati']} vietate {r1['bloccate']} onde {r1['onde']}",fill=(255,255,255))
d.text((30,y+40),f"tempo modello {r1['tempo_naive_min']} -> {r1['tempo_ott_min']} min speedup {r1['speedup_modello']}x RAM onda {r1['ram_max_onda_mb']}MB",fill=(160,255,190))
d.text((30,y+70),f"critici prima: {', '.join(r1['critici'])}  merge pack {r1['merge_pack']}  gate {'PASS' if gate['pass'] else 'FAIL'}",fill=(255,255,255))
img.save("prima-dopo.png"); print("gate", gate["pass"])
