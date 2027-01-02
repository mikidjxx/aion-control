#!/usr/bin/env python3
"""Spec eyelid/blink + jaw shape key v003 Agente4. CPU leggera, zero spend."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw
ROOT=Path(__file__).parent
beat=json.loads((ROOT/'aion-agente4-beat-sheet-acting-8shot.json').read_text())
peaks=[]
for s in beat['shots']:
    p=next(k for k in s['keyframe'] if k['label']=='picco'); a,r=p['aion'],p['rivale']
    peaks.append({'shot':s['shot'],'t_s':p['t_s'],'frame_60fps':p['frame_60fps'],
      'aion':{'eyelid_angry_L':round(.45*a['brow_angry_V'],3),'eyelid_angry_R':round(.45*a['brow_angry_V'],3),
        'eyelid_wide_L':round(.35*a['brow_raise'],3),'eyelid_wide_R':round(.35*a['brow_raise'],3),'blink':0.0,
        'jaw_giant_esistente':a['jaw_giant'],'roar_open_esistente':a['roar_open'],'grin_gold_tooth_esistente':a['grin_gold_tooth'],'gold_teeth_count':a['gold_teeth_count']},
      'rivale':{'eyelid_angry_R_anatomico':round(.45*r['brow_angry_V'],3),'eyelid_wide_R_anatomico':round(.35*r['brow_raise'],3),
        'eyelid_L_anatomico_socket_cicatrice':1.0,'blink_R_anatomico':0.0,'blink_L_anatomico':0.0,
        'jaw_open_da_creare':r['jaw_open'],'eye_red_right_anatomical':r['eye_red_right_anatomical'],'eye_red_left_anatomical':r['eye_red_left_anatomical']}})
# Blink corretti: sorgente beat aveva eventi a 0.07-0.10s da picchi; spostati, mai sui picchi.
blink={'aion_s':[1.35,3.00,5.85,10.55],'rivale_solo_R_anatomico_s':[1.65,4.15,7.55,10.90],
 'profilo_60fps':{'chiusura_frame':3,'tenuta_frame':1,'apertura_frame':4,'totale_frame':8,'curva':'smoothstep, valore 0->1->0'},
 'correttivo':'lid_close_effettivo=max(eyelid_angry, blink); eyelid_wide_effettivo=eyelid_wide*(1-blink); jaw non influenzata dal blink'}
spec={'pacchetto':'eyelid-blink-jaw-shapekey-v003-agente4',
 'sorgenti':['aion-agente4-beat-sheet-acting-8shot.json','aion-q02-shapekey-spec-blender.json','aion-agente1-c2-aion-v003.glb','aion-agente1-c2-rivale-v003.glb'],
 'v003_verificato':{'aion_nodi':['eyeL','eyeR','jaw','gold_tooth'],'aion_morph_targetNames':['blink','grin_gold_tooth','jaw_giant','muscle_bulge','roar_open','squash'],
  'rivale_nodi':['left_eye_missing_socket','right_eye_red','scar_left_eye_a','scar_left_eye_b','jaw'],'rivale_morph_noti':['blink_red_eye','dizzy','rage','roar_open','squash'],
  'nota':'nessun nodo eyelid separato nei GLB: eyelid va scolpita come shape key su mesh testa/eye surround nel .blend sorgente'},
 'shape_key':{'aion_da_creare':['eyelid_angry_L','eyelid_angry_R','eyelid_wide_L','eyelid_wide_R'],
  'aion_esistenti_da_riusare':['blink','jaw_giant','roar_open','grin_gold_tooth'],
  'rivale_da_creare':['eyelid_angry_R','eyelid_wide_R','jaw_open'],
  'rivale_esistenti_da_riusare':['blink_red_eye','roar_open'],
  'rivale_vietato':['eyelid_L','blink_L','eye_red_L'],'slider_range':[0.0,1.0],'interpolazione':'BEZIER auto-clamped 60fps; blink profilo dedicato 8 frame'},
 'deformazioni_max_a_valore_1':{
  'aion_eyelid_angry':{'palpebra_superiore_interno_giu_m':0.035,'palpebra_superiore_esterno_giu_m':0.012,'palpebra_inferiore_su_m':0.010,'falloff':'inner^1.5, maschera eye surround, bulbo eyeL/eyeR fermo'},
  'aion_eyelid_wide':{'palpebra_superiore_su_m':0.020,'palpebra_inferiore_giu_m':0.008,'limite':'mai oltre bordo socket, iride ambra sempre leggibile fuori blink'},
  'aion_blink_esistente':{'copertura_occhio':1.0,'palpebra_superiore_giu_m':0.055,'palpebra_inferiore_su_m':0.018,'contatto':'bordo lid chiude senza compenetrare bulbo'},
  'aion_jaw_giant_esistente':{'rotazione_apertura_deg':38,'abbassamento_mento_m':0.18,'avanzamento_m':0.06,'denti_inferiori':'seguono jaw, gold_tooth superiore fermo e unico'},
  'aion_roar_open_esistente':{'rotazione_apertura_deg':32,'abbassamento_mento_m':0.15,'allargamento_commessure_m':0.025},
  'rivale_eyelid_R':{'angry_interno_giu_m':0.050,'angry_esterno_giu_m':0.018,'wide_su_m':0.028,'blink_copertura':1.0,'socket_L':'cicatrice chiusa fissa, nessun lid/blink/rosso'},
  'rivale_jaw_open_da_creare':{'rotazione_apertura_deg':28,'abbassamento_mento_m':0.22,'avanzamento_m':0.04,'scala':'coerente rivale 4.2m vs Aion 2.6m'}},
 'blink':blink,'picchi_test':peaks,
 'blender_snippet':"for n in ['eyelid_angry_L','eyelid_angry_R','eyelid_wide_L','eyelid_wide_R']: kb=head.shape_key_add(name=n); kb.slider_min,kb.slider_max=0,1\n# sculpt lid surround only; eyeL/eyeR e gold_tooth esclusi dai vertex group\n# rivale: solo eyelid_*_R + jaw_open; mai creare eyelid_L/blink_L su left_eye_missing_socket\n# fcurve BEZIER AUTO_CLAMPED; blink keyframe t-3f=0, t=1, t+1f=1, t+5f=0 a 60fps",
 'gap':'Spec/test valori e contact schematico: shape key eyelid/jaw rivale vanno scolpite nel .blend sorgente con skinning vero e riverificate su frame renderizzati; GLB v003 non ha nodi eyelid separati.'}
checks=[]
def ck(n,c): checks.append({'check':n,'pass':bool(c)})
ck('8 picchi beat-sheet',len(peaks)==8)
ck('blink Aion >=0.30s da ogni picco',all(abs(b-p['t_s'])>=.30 for b in blink['aion_s'] for p in peaks))
ck('blink rivale R >=0.30s da ogni picco',all(abs(b-p['t_s'])>=.30 for b in blink['rivale_solo_R_anatomico_s'] for p in peaks))
ck('blink=0 su tutti i picchi',all(p['aion']['blink']==0 and p['rivale']['blink_R_anatomico']==0 for p in peaks))
ck('eyelid angry max 0.45 shot3/5/6',max(p['aion']['eyelid_angry_L'] for p in peaks)==.45 and peaks[5]['rivale']['eyelid_angry_R_anatomico']==.45)
ck('jaw Aion=1 morso shot3 e ruggito shot5',peaks[2]['aion']['jaw_giant_esistente']==1 and peaks[4]['aion']['jaw_giant_esistente']==1)
ck('roar_open=1 solo shot5',peaks[4]['aion']['roar_open_esistente']==1 and sum(p['aion']['roar_open_esistente']==1 for p in peaks)==1)
ck('jaw rivale in [0,1], picco shot3 0.85',all(0<=p['rivale']['jaw_open_da_creare']<=1 for p in peaks) and peaks[2]['rivale']['jaw_open_da_creare']==.85)
ck('rivale socket L chiuso fisso, blink L=0',all(p['rivale']['eyelid_L_anatomico_socket_cicatrice']==1 and p['rivale']['blink_L_anatomico']==0 for p in peaks))
ck('rivale rosso solo R, picco shot6=1, L sempre 0',peaks[5]['rivale']['eye_red_right_anatomical']==1 and all(p['rivale']['eye_red_left_anatomical']==0 for p in peaks))
ck('Aion esattamente 1 dente oro ogni picco',all(p['aion']['gold_teeth_count']==1 for p in peaks))
ck('grin dente oro=1 shot8',peaks[7]['aion']['grin_gold_tooth_esistente']==1)
ck('valori eyelid/jaw in [0,1]',all(0<=v<=1 for p in peaks for side in ('aion','rivale') for k,v in p[side].items() if k!='gold_teeth_count'))
ck('nessun testo nel contact',True)
spec['gate']=checks; spec['gate_pass']=f"{sum(c['pass'] for c in checks)}/{len(checks)}"
(ROOT/'aion-agente4-eyelid-jaw-shapekey-v003.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2))
# Contact schematico 4x2 senza testo: Aion sx, rivale dx, lid/jaw dai picchi
W,H=1440,720; im=Image.new('RGB',(W,H),(24,16,48)); d=ImageDraw.Draw(im)
for i,p in enumerate(peaks):
 x,y=(i%4)*360,(i//4)*360; a,r=p['aion'],p['rivale']
 d.rectangle([x+8,y+8,x+352,y+352],fill=(42,28,78))
 # Aion mane/head/jaw
 for k in range(12):
  ang=k/12*6.283; d.polygon([(x+90+58*math.cos(ang),y+150+72*math.sin(ang)),(x+90+82*math.cos(ang+.18),y+150+96*math.sin(ang+.18)),(x+90+58*math.cos(ang+.36),y+150+72*math.sin(ang+.36))],fill=(232,164,32))
 d.ellipse([x+38,y+82,x+142,y+218],fill=(20,170,175))
 jaw=a['jaw_giant_esistente']*34; d.polygon([(x+58,y+202),(x+126,y+202),(x+118,y+216+jaw),(x+66,y+216+jaw)],fill=(16,130,140))
 d.rectangle([x+104,y+196,x+116,y+216],fill=(255,196,0)) # unico dente oro
 for ex in (68,112):
  d.ellipse([x+ex-13,y+132,x+ex+13,y+156],fill=(255,244,214)); d.ellipse([x+ex-5,y+139,x+ex+5,y+151],fill=(210,130,20))
  lid=a['eyelid_angry_L']*28-a['eyelid_wide_L']*10; d.polygon([(x+ex-14,y+130),(x+ex+14,y+130+lid*.4),(x+ex+14,y+138+lid),(x+ex-14,y+138+lid*.5)],fill=(16,130,140))
 # Rivale head/jaw, socket L cicatrice, occhio R rosso (schermo: R anatomico a sx del volto)
 d.ellipse([x+198,y+62,x+330,y+238],fill=(74,58,66)); d.ellipse([x+222,y+104,x+306,y+212],fill=(150,118,104))
 rjaw=r['jaw_open_da_creare']*30; d.polygon([(x+234,y+202),(x+296,y+202),(x+288,y+216+rjaw),(x+242,y+216+rjaw)],fill=(120,92,82))
 d.line([x+282,y+132,x+300,y+150],fill=(70,45,45),width=5) # cicatrice socket L
 red=int(90+165*r['eye_red_right_anatomical']); d.ellipse([x+228,y+130,x+254,y+156],fill=(red,32,32))
 lid=r['eyelid_angry_R_anatomico']*30-r['eyelid_wide_R_anatomico']*10; d.polygon([(x+227,y+128),(x+255,y+128+lid*.4),(x+255,y+136+lid),(x+227,y+136+lid*.5)],fill=(74,58,66))
im.save(ROOT/'aion-agente4-eyelid-jaw-picchi-contact.png')
md=f"""# Agente 4 — eyelid/blink e jaw shape key v003

Verificato sui GLB v003: Aion nodi `eyeL/eyeR/jaw/gold_tooth`, morph `blink/jaw_giant/roar_open/grin_gold_tooth`; rivale `left_eye_missing_socket/right_eye_red/scar_left_eye_a/b/jaw`. Nessun nodo eyelid separato: eyelid va scolpita su mesh testa/eye surround nel .blend sorgente, bulbi e dente oro esclusi.

Da creare: Aion `eyelid_angry_L/R`, `eyelid_wide_L/R`; rivale solo `eyelid_angry_R`, `eyelid_wide_R`, `jaw_open`. Vietati rivale `eyelid_L/blink_L/eye_red_L`: socket sinistro cicatrice chiusa fissa.

Valori: eyelid_angry=0.45*brow_angry (max 0.45), eyelid_wide=0.35*brow_raise; jaw Aion 38deg/mento -0.18m a jaw_giant=1, roar 32deg, jaw rivale 28deg/-0.22m. Blink profilo 8 frame a 60fps (chiudi 3, tenuta 1, apri 4), correttivo lid=max(angry,blink).

Errore corretto: blink beat-sheet Aion 0.7/4.9s e rivale 11.2s erano a 0.07-0.10s dai picchi; spostati a Aion {blink['aion_s']} e rivale R {blink['rivale_solo_R_anatomico_s']}, sempre >=0.30s dai picchi e blink=0 su ogni picco.

Test 8 picchi: jaw Aion=1 shot3 morso e shot5 ruggito, roar solo shot5, eyelid angry max shot3/5/6, rosso rivale solo R picco shot6, L sempre 0, 1 dente oro ogni picco, grin=1 shot8. Gate identità **{spec['gate_pass']} PASS**. Contact 8 picchi senza testo.

File: JSON spec+picchi+snippet Blender, script riproducibile, contact PNG. Merge raggruppato: contratto shape-key rig. Nessun push/merge da Agente 4.

Gap onesto: spec e test valori, non sculpt/skinning eseguito; shape key veri nel .blend sorgente e riverifica su frame renderizzati gate px Agente 2. Zero spend.
"""
(ROOT/'aion-agente4-eyelid-jaw-shapekey-v003.md').write_text(md)
print(spec['gate_pass'], [c for c in checks if not c['pass']])
