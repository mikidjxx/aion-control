from PIL import Image,ImageDraw,ImageFont
import json,os
D=os.path.expanduser('~/workspace/your_files')
rows=[
('GraficaSup1 sculpt',35,'FAIL','solo prima/script: consegna incompleta'),
('GraficaSup2 shader',68,'FAIL','luci meglio, gradiente 43% benchmark, mesh primitive'),
('GraficaSup3 acting',52,'FAIL','jerk -38%, ma margini negativi e scena PASS=false'),
('GraficaSup4 ambienti',48,'FAIL','2.5D piatto, sat .208, dettaglio .0086'),
('GraficaSup5 colori',74,'FAIL','pixel PASS, semantico mesh/acting invariato'),
('GraficaSup6 suoni/VFX',20,'FAIL','solo script al cutoff: nessuna proof audio'),
('LibrerieExp1 pattern',42,'FAIL','2,0e12 ricette ma tile schematiche, non scena 3D'),
('LibrerieExp2 movimenti',30,'FAIL','solo script al cutoff: nessuna proof/gate'),
('LibrerieExp3 colori/suoni',55,'FAIL','22.128 record parametrici, non applicati in scena'),
]
W,H=1200,900
im=Image.new('RGB',(W,H),(13,16,38)); d=ImageDraw.Draw(im)
try:
 F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21); s=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
except: F=f=s=ImageFont.load_default()
d.text((40,28),'SUPERVISORE 1 — AUDIT vs MECHA CAT',font=F,fill=(255,209,102))
d.text((40,78),'Benchmark: sat .337 · dettaglio .056 · contrasto .155 · soggetti 25-60% · audio sync',font=f,fill=(220,225,255))
y=130
for name,score,verdict,note in rows:
 d.text((40,y),name,font=f,fill='white'); d.rectangle((390,y+2,790,y+24),fill=(45,50,80)); d.rectangle((390,y+2,390+4*score,y+24),fill=(255,90,90) if score<60 else (255,190,70))
 d.text((810,y),f'{score}/100 {verdict}',font=f,fill=(255,120,120)); d.text((40,y+30),note,font=s,fill=(175,185,220)); y+=72
d.text((40,y+8),'VERDETTO: nessuna proof è salto film-3D. Quantità librerie ≠ qualità.',font=F,fill=(255,120,120))
d.text((40,y+58),'Prossimo gate: dettaglio ≥.040, margini ≥24px, frozen 0, audio -14 LUFS, semantico PASS.',font=f,fill=(220,225,255))
im.save(f'{D}/aion-supervisore1-audit-scorecard.png')
gate={'supervisore':'Supervisore1 grafica+librerie','benchmark_mecha_cat':{'saturazione':0.337,'dettaglio_gradiente':0.056,'contrasto':0.155,'soggetti_pct':'25-60','audio':'sync circa -14 LUFS'},'agenti':[{'nome':a,'score':b,'verdetto':c,'motivo':d} for a,b,c,d in rows],'verdetto_globale':'FAIL film-3D','regole_spinta':['nessuna proof a Mirko come salto se semantico FAIL','prima/dopo stessa camera e nativo dichiarato','iterare asse più debole finché dettaglio >=0.040 poi >=0.056','margini soggetti >=24px, frozen 0, scala 1.615, 1 megalodonte, solo occhio destro rivale rosso','librerie valide solo se materializzate in scena 3D e gate monitor PASS','audio sync -14 LUFS su ogni proof'],'zero_spend':True,'merge':False}
json.dump(gate,open(f'{D}/aion-supervisore1-audit-gate.json','w'),ensure_ascii=False,indent=1)
print('scorecard+gate ok',len(rows))
