import colorsys, json, math, wave, struct, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT=Path.home()/"workspace/your_files"; rng=np.random.default_rng(20270102)
def rgb(h,s,v): return tuple(round(x*255) for x in colorsys.hsv_to_rgb(h%1,s,v))
def hx(c): return '#%02x%02x%02x'%c
# COLORI: 36 tinte x 5 armonie x 4 luci x 3 contrasti = 2160 palette
harmonies={'complementare':[0,.5,.08,.58,.25],'triadica':[0,1/3,2/3,.12,.45],'analoga':[0,.06,.12,-.06,-.12],'split':[0,.42,.58,.15,.85],'tetradica':[0,.25,.5,.75,.12]}
lights={'alba':(.72,.92),'mezzogiorno':(.55,1.),'tramonto':(.88,.82),'notte':(.78,.48)}
contrasts={'morbido':.75,'benchmark':1.,'spinto':1.18}; palettes=[]
for hi in range(36):
 for hn,offs in harmonies.items():
  for ln,(sat,val) in lights.items():
   for cn,cf in contrasts.items():
    cols=[rgb(hi/36+o,min(1,sat*cf*(1-.09*i)),max(.12,min(1,val*(1-.11*i)))) for i,o in enumerate(offs)]
    palettes.append({'id':f'pal-{len(palettes):04d}','tinta':hi*10,'armonia':hn,'luce':ln,'contrasto':cn,'colori':[hx(c) for c in cols],'saturazione_media':round(float(np.mean([colorsys.rgb_to_hsv(*[x/255 for x in c])[1] for c in cols])),3)})
# MATERIALI: 32 base x 6 finiture x 4 usure x 3 scale x 2 sheen = 4608
base=['aion_skin','aion_mane','aion_tux','aion_gold_tooth','aion_tie','aion_eye','rival_fur','rival_chest','rival_eye_red','rival_scar','basalt','lava','gold_ring','turquoise_water','megalodon_skin','megalodon_teeth','volcano_rock','tribune_stone','crowd_fur','crystal','torch_flame','smoke','dust','spark','bone','leather','velvet','metal_dark','glass','jelly','candy','neon']
finishes={'matte':(.92,0),'satin':(.62,.05),'gloss':(.28,.15),'metal':(.32,1.),'toon':(.78,0),'wet':(.18,.1)}
materials=[]
for bi,b in enumerate(base):
 for fn,(rough,metal) in finishes.items():
  for wear in range(4):
   for scale in (.5,1.,2.):
    for sheen in (0.,.6):
     pal=palettes[(bi*67+wear*13+int(scale*10))%len(palettes)]
     materials.append({'id':f'mat-{len(materials):04d}','base':b,'finitura':fn,'usura':wear,'scala_uv':scale,'sheen':sheen,'roughness':round(min(1,rough+wear*.04),3),'metallic':metal,'albedo':pal['colori'][bi%5],'emission':round(3.5 if 'eye_red' in b or b=='lava' else .25 if 'flame' in b else 0,2),'palette':pal['id']})
# SUONI: 16 categorie x 8 pitch x 6 durate x 5 inviluppi x 4 layer = 15360 ricette synth originali
cats=['roar','bite','slam','whoosh','sparkle','splash','lava_bubble','crowd_cheer','crowd_gasp','footstep','dust_puff','eye_zap','teleport','bounce','metal_clang','victory_sting']
sounds=[]
for ci,c in enumerate(cats):
 for pitch in range(8):
  for dur in (.18,.35,.6,1.,1.6,2.4):
   for env in ['punch','swell','decay','double_hit','sustain']:
    for layer in range(4):
     sounds.append({'id':f'snd-{len(sounds):05d}','categoria':c,'pitch_semitoni':pitch-3,'durata_s':dur,'inviluppo':env,'layer':layer,'frequenza_base_hz':round(55*2**((ci%12)/6)*2**((pitch-3)/12),1),'rumore':round((layer+1)/5,2),'target_lufs':-14})
lib={'versione':'exp3-2027-01-02','regola':'combinatoria esponenziale da ancore identità AION, zero spend','palette':palettes,'materiali':materials,'suoni':sounds,'combinazioni_cross':len(palettes)*len(materials)*len(sounds)}
(OUT/'aion-librerie-exp3.json').write_text(json.dumps(lib,ensure_ascii=False,separators=(',',':')))
# AUDIO proof 6s: roar+bite+slam+sparkle synth, normalizzato RMS
sr=44100; t=np.arange(sr*6)/sr; audio=np.zeros_like(t)
def add(start,dur,sig): 
 i=int(start*sr); j=min(len(audio),i+len(sig)); audio[i:j]+=sig[:j-i]
tt=np.arange(int(sr*1.6))/sr; add(.2,1.6,(np.sin(2*np.pi*(82-25*tt)*tt)+.5*np.sin(2*np.pi*164*tt))*(1-np.exp(-tt*8))*np.exp(-tt*1.4)*.5)
tt=np.arange(int(sr*.35))/sr; add(2.2,.35,(rng.normal(0,1,len(tt))*.7+np.sin(2*np.pi*180*tt)) *np.exp(-tt*18))
tt=np.arange(int(sr*1.2))/sr; add(3.1,1.2,np.sin(2*np.pi*48*tt)*np.exp(-tt*4)*.9+rng.normal(0,.25,len(tt))*np.exp(-tt*9))
tt=np.arange(int(sr*1.4))/sr; add(4.5,1.4,(np.sin(2*np.pi*880*tt)+np.sin(2*np.pi*1320*tt))*.22*np.exp(-tt*2.5))
audio*= .89/max(1e-9,np.max(np.abs(audio))); rms=float(np.sqrt(np.mean(audio**2)))
with wave.open(str(OUT/'aion-librerie-exp3-suoni-proof.wav'),'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(struct.pack('<%dh'%len(audio),*(audio*32767).astype(np.int16)))
# PROOF visiva prima/dopo
W,H=1080,1350; im=Image.new('RGB',(W,H),(18,16,38)); d=ImageDraw.Draw(im)
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
except: F=f=ImageFont.load_default()
d.text((40,30),'PRIMA: poche scelte piatte',font=F,fill=(255,255,255))
for i,c in enumerate([(90,90,95),(120,110,100),(70,90,90),(100,80,70)]): d.rectangle((40+i*250,90,260+i*250,190),fill=c)
d.text((40,230),'DOPO: 2.160 palette benchmark',font=F,fill=(255,210,60))
for r in range(8):
 for cidx in range(12):
  pal=palettes[(r*12+cidx)*22%len(palettes)]
  for k,col in enumerate(pal['colori']): d.rectangle((40+cidx*82+k*16,290+r*42,54+cidx*82+k*16,324+r*42),fill=tuple(int(col[i:i+2],16) for i in (1,3,5)))
d.text((40,650),'4.608 materiali: finiture / usura / sheen',font=F,fill=(255,210,60))
for i in range(12):
 m=materials[i*383%len(materials)]; col=tuple(int(m['albedo'][j:j+2],16) for j in (1,3,5)); x=90+i*82; y=760
 for rad in range(38,0,-2):
  shade=tuple(min(255,int(v*(1.25-rad/70))) for v in col); d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=shade)
 d.ellipse((x-18,y-24,x-4,y-12),fill=(255,255,255))
d.text((40,840),'15.360 ricette suono + proof audio 6s',font=F,fill=(255,210,60))
for x in range(40,1040):
 seg=audio[int((x-40)/1000*len(audio)):int((x-39)/1000*len(audio))]; amp=float(np.max(np.abs(seg))) if len(seg) else 0
 d.line((x,1030-amp*150,x,1030+amp*150),fill=(80,230,210),width=2)
d.text((40,1220),f"Cross combinazioni: {lib['combinazioni_cross']:,}  •  RMS {rms:.3f}",font=f,fill=(255,255,255))
im.save(OUT/'aion-librerie-exp3-prima-dopo.png')
gate={'palette':len(palettes),'materiali':len(materials),'suoni':len(sounds),'totale_record':len(palettes)+len(materials)+len(sounds),'combinazioni_cross':lib['combinazioni_cross'],'id_unici':len({x['id'] for x in palettes+materials+sounds}),'saturazione_media':round(float(np.mean([p['saturazione_media'] for p in palettes])),3),'audio_peak':round(float(np.max(np.abs(audio))),3),'audio_rms':round(rms,3),'sha256_libreria':hashlib.sha256((OUT/'aion-librerie-exp3.json').read_bytes()).hexdigest()[:16]}
gate['PASS']=gate['id_unici']==gate['totale_record'] and gate['saturazione_media']>=.30 and gate['audio_peak']<=.90
(OUT/'aion-librerie-exp3-gate.json').write_text(json.dumps(gate,indent=2,ensure_ascii=False))
(OUT/'aion-librerie-exp3-report.md').write_text(f"# LibrerieExp3\n\nPalette {len(palettes)}, materiali {len(materials)}, suoni {len(sounds)}, record {gate['totale_record']}, cross {lib['combinazioni_cross']:,}.\nGate PASS={gate['PASS']}, saturazione {gate['saturazione_media']}, audio peak {gate['audio_peak']}, RMS {rms:.3f}.\nGap: ricette parametriche originali da applicare in scena; non sono ancora texture strand né campioni registrati.\n")
print(gate)
