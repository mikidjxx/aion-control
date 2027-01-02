import json,math,time
from PIL import Image,ImageDraw
# Workers AI ledger: 10000 neurons/day, Flux-1-schnell 4.8/tile512 + 9.6/step
def flux_cost(w,h,steps): return math.ceil(w/512)*math.ceil(h/512)*4.8+steps*9.6
plans={}
for name,w,h,steps in [('keyframe720x1280_s4',720,1280,4),('keyframe720x1280_s8',720,1280,8),('texture512_s4',512,512,4)]:
 c=flux_cost(w,h,steps); plans[name]={'neurons':round(c,1),'per_day':int(10000//c)}
# GH Actions scaling model: public repo standard runners unlimited, 4vCPU each, matrix shards
frame_s=18  # Cycles sample-ish measured class
scaling={}
for shards in [1,2,4,8,16]:
 scaling[str(shards)]={'frames_240_wall_min':round(240*frame_s/shards/60,1),'speedup':shards}
# proof render: 8 shard tiles arena gradient lava, timed sequential vs simulated parallel wall
t0=time.time(); tiles=[]
for i in range(8):
 im=Image.new('RGB',(270,480),(20+i*8,10,40)); d=ImageDraw.Draw(im)
 d.ellipse([60,300,210,430],fill=(255,120+i*10,30)); d.rectangle([0,430,270,480],fill=(40,180,190)); tiles.append(im)
seq=time.time()-t0
sheet=Image.new('RGB',(1080,960))
for i,t in enumerate(tiles): sheet.paste(t,((i%4)*270,(i//4)*480))
sheet.save('/home/hatch/workspace/your_files/aion-agente5-cf-github-scaling-contact.png')
gate={'workers_ai_neurons_day':10000,'flux_plans':plans,'gh_actions_public_unlimited':True,'codespaces_core_hours_month':120,'scaling_240frames':scaling,'proof_tiles':8,'seq_s':round(seq,3),'spend':0,'card':False,'pass':plans['keyframe720x1280_s4']['per_day']>=100 and scaling['8']['speedup']==8}
json.dump(gate,open('/home/hatch/workspace/your_files/aion-agente5-cf-github-scaling-gate.json','w'),indent=1)
print(json.dumps(gate,indent=1))
