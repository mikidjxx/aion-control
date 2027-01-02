"""Finalizza gate da frame salvati (campione ogni 3 frame, dichiarato)."""
import json, os, subprocess
from PIL import Image
from proof import frame_before, metrics, ROOT, FR, FPS, W, H
from angolazioni_riprese2 import SEQUENZA_ARENA, valida_sequenza, esporta_json

idx=list(range(0,72,3))
after=[Image.open(os.path.join(FR,f"f{i:03d}.png")) for i in idx]
before=[frame_before(i) for i in idx]
video=os.path.join(ROOT,"proof-6s.mp4")
probe=json.loads(subprocess.check_output(["ffprobe","-v","quiet","-print_format","json","-show_format","-show_streams",video],text=True))
esporta_json(os.path.join(ROOT,"shot-list.json"))
mb,ma,regia=metrics(before),metrics(after),valida_sequenza()
pixel=ma["saturazione"]>=.30 and ma["dettaglio"]>=.025 and ma["contrasto"]>=.14
gate={"campione_metriche":"ogni 3 frame, 24 frame prima e 24 dopo, piena risoluzione 540x960",
"prima":mb,"dopo":ma,"benchmark_mecha_cat":{"saturazione":.337,"dettaglio":.0562,"contrasto":.155},
"soglie_monitor":{"saturazione":.30,"dettaglio":.025,"contrasto":.14},
"gate_pixel_pass":bool(pixel),"gate_regia":regia,
"gate_complessivo_pass":bool(pixel and regia["ok"] and ma["frozen"]==0),
"monitor_film_3d":"FAIL - proof 2.5D stilizzata, niente sculpt/skinning/strand veri",
"video":{"durata_s":float(probe["format"]["duration"]),"frame_nativi":72,"fps_nativi":FPS,
"output_fps":24,"duplicazione_dichiarata":True,"risoluzione":[W,H],
"audio":"loudnorm -14 LUFS target in mux"},
"invarianti":{"aion_sinistra_m":2.6,"rivale_destra_m":4.2,"scala":1.615,"dente_oro_aion":1,
"occhio_rosso":"solo anatomico destro rivale","megalodonti":1,"testo_in_scena":False}}
with open(os.path.join(ROOT,"gate.json"),"w",encoding="utf-8") as f: json.dump(gate,f,ensure_ascii=False,indent=2)
print(json.dumps(gate,ensure_ascii=False,indent=2))
