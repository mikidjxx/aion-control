#!/usr/bin/env python3
"""Agente5: bake normal+roughness subset 6 materiali + salto visibile prima/dopo.
blender -b --factory-startup -noaudio --python questo_file.py  CPU leggera, zero spend."""
import bpy, os, math, json, statistics
from mathutils import Vector, Matrix as M
YF=os.path.expanduser('~/workspace/your_files'); OUT='aion-agente5-bake-normal-roughness'
# subset: nome -> rough, metal, noise, bump forte (salto visibile), var
SUB={
 'aion_mane_gold':dict(rough=.34,metal=.55,noise=18,bump=.9,var=.30),
 'aion_shark_skin':dict(rough=.38,metal=0,noise=12,bump=.35,var=.16),
 'aion_tuxedo':dict(rough=.68,metal=0,noise=28,bump=.30,var=.12),
 'rival_fur_charcoal':dict(rough=.96,metal=0,noise=20,bump=1.0,var=.30),
 'arena_basalt':dict(rough=.90,metal=0,noise=7,bump=1.0,var=.34),
 'arena_lava':dict(rough=.42,metal=0,noise=6,bump=.6,var=.45,emission=1.6),
}
bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene
def imp(f):
 b=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{YF}/{f}')
 return [o for o in bpy.data.objects if o not in b]
def bbox(objs):
 pts=[o.matrix_world@v.co for o in objs if o.type=='MESH' for v in o.data.vertices]
 return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
G={'aion':imp('aion-agente1-c3-aion-v004-static.glb'),'rivale':imp('aion-agente1-c3-rivale-v004-static.glb'),
   'arena':imp('aion-agente1-c3-arena-v004.glb'),'mega':imp('aion-agente1-c3-megalodonte-v004-static.glb')}
bpy.context.view_layer.update()
def place(objs,h,x,y,rz=0):
 mn,mx=bbox(objs); s=h/(mx[2]-mn[2])
 for o in objs: o.scale=(s,s,s); o.rotation_euler[2]=rz
 bpy.context.view_layer.update(); mn,mx=bbox(objs)
 d=(x-(mn[0]+mx[0])/2,y-(mn[1]+mx[1])/2,-mn[2])
 for o in objs: o.location=(o.location[0]+d[0],o.location[1]+d[1],o.location[2]+d[2])
 bpy.context.view_layer.update()
mn,mx=bbox(G['arena']); s=42/max(mx[0]-mn[0],mx[1]-mn[1])
for o in G['arena']: o.scale=(s,s,s)
bpy.context.view_layer.update(); mn,mx=bbox(G['arena'])
for o in G['arena']: o.location=(o.location[0]-(mn[0]+mx[0])/2,o.location[1]-(mn[1]+mx[1])/2,o.location[2])
place(G['aion'],2.6,-1.65,0,.35); place(G['rivale'],4.2,1.65,.4,-.35)
mn,mx=bbox(G['mega'])
for o in G['mega']: o.scale=(.5,.5,.5); o.rotation_euler[2]=1.35
bpy.context.view_layer.update(); mn,mx=bbox(G['mega'])
for o in G['mega']: o.location=(o.location[0]-5-(mn[0]+mx[0])/2,o.location[1]+14.2-(mn[1]+mx[1])/2,o.location[2]+3.4-(mx[2]-mn[2])-mn[2])
# camera stretta: personaggi grandi in quadro (niente primo piano vuoto)
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); scene.collection.objects.link(cam); scene.camera=cam
cam.location=(0,-7.4,2.3); cam.data.lens=27; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=24
d=(Vector((0,.2,2.05))-Vector(cam.location)).normalized(); r=d.cross(Vector((0,0,1))).normalized(); u=r.cross(d).normalized()
cam.rotation_euler=M((r,u,-d)).transposed().to_euler()
def light(n,t,loc,e,c,rot=(0,0,0)):
 ld=bpy.data.lights.new(n,t); ld.energy=e; ld.color=c
 o=bpy.data.objects.new(n,ld); scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
light('Key','SUN',(0,0,20),3.4,(1,.9,.75),(math.radians(48),0,math.radians(-32)))
light('LavaRim','POINT',(0,13,4),1100,(1,.32,.06)); light('Fill','POINT',(-8,-7,5),420,(.65,.75,1)); light('Warm','POINT',(8,-6,4),380,(1,.62,.28))
w=bpy.data.worlds.new('W'); scene.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(.04,.03,.10,1); w.node_tree.nodes['Background'].inputs[1].default_value=.65
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=6
scene.cycles.use_denoising=True; scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.render.resolution_x=432; scene.render.resolution_y=768; scene.view_settings.view_transform='Standard'
scene.render.filepath=f'{YF}/{OUT}-prima.png'; bpy.ops.render.render(write_still=True)
# --- preset forti + nodi procedurali (bump+roughness da noise) ---
for name,pr in SUB.items():
 mat=bpy.data.materials[name]; nt=mat.node_tree
 bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 bsdf.inputs['Metallic'].default_value=pr['metal']
 if pr.get('emission'):
  ec=bsdf.inputs['Emission Color']; base=bsdf.inputs['Base Color'].default_value
  if not ec.links: ec.default_value=(base[0],base[1],base[2],1)
  bsdf.inputs['Emission Strength'].default_value=pr['emission']
 tc=nt.nodes.new('ShaderNodeTexCoord'); noise=nt.nodes.new('ShaderNodeTexNoise')
 noise.inputs['Scale'].default_value=pr['noise']; noise.inputs['Detail'].default_value=5; noise.inputs['Roughness'].default_value=.7
 nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
 ramp=nt.nodes.new('ShaderNodeValToRGB'); v=pr['var']
 ramp.color_ramp.elements[0].color=(1-v,1-v,1-v,1); ramp.color_ramp.elements[1].color=(1+v*.7,1+v*.7,1+v*.7,1)
 nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
 mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=1
 bc=bsdf.inputs['Base Color']
 if bc.links:
  src=bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src,mix.inputs['Color1'])
 else: mix.inputs['Color1'].default_value=tuple(bc.default_value)
 nt.links.new(ramp.outputs['Color'],mix.inputs['Color2']); nt.links.new(mix.outputs['Color'],bc)
 bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=pr['bump']; bump.inputs['Distance'].default_value=.12
 nt.links.new(noise.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
 rr=nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value=0; rr.inputs['From Max'].default_value=1
 rr.inputs['To Min'].default_value=max(0,pr['rough']-.22); rr.inputs['To Max'].default_value=min(1,pr['rough']+.18)
 nt.links.new(noise.outputs['Fac'],rr.inputs['Value']); nt.links.new(rr.outputs['Result'],bsdf.inputs['Roughness'])
# --- BAKE normal tangent + roughness 256px su BakeUV ---
scene.cycles.samples=1; scene.cycles.use_denoising=False; scene.render.bake.margin=4
report={}
for name,pr in SUB.items():
 obj=next(o for objs in G.values() for o in objs if o.type=='MESH' and o.material_slots
          and o.material_slots[0].material and o.material_slots[0].material.name==name)
 me=obj.data
 if 'BakeUV' not in me.uv_layers: me.uv_layers.new(name='BakeUV')
 me.uv_layers.active=me.uv_layers['BakeUV']
 bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
 bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.cube_project(cube_size=2.0) if name=='arena_basalt' else bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.003); bpy.ops.object.mode_set(mode='OBJECT')
 nt=bpy.data.materials[name].node_tree; entry={}
 for kind,btype in [('normal','NORMAL'),('roughness','ROUGHNESS')]:
  img=bpy.data.images.new(f'{name}_{kind}',256,256,alpha=False,float_buffer=False)
  img.colorspace_settings.name='Non-Color'
  tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=img; tex.location=(-300,-500); nt.nodes.active=tex
  bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
  bpy.ops.object.bake(type=btype)
  path=f'{YF}/{OUT}-{name}-{kind}.png'; img.filepath_raw=path; img.file_format='PNG'; img.save()
  px=list(img.pixels); chans=[[px[i+c] for i in range(0,len(px),64)] for c in range(3)]
  entry[kind]=dict(file=os.path.basename(path),size=os.path.getsize(path),
    mean=[round(statistics.mean(c),4) for c in chans],std=[round(statistics.pstdev(c),4) for c in chans])
  nt.nodes.remove(tex)
 entry['rough_target']=pr['rough']; report[name]=entry
# --- render DOPO con preset+bump forti (stessa camera) ---
scene.cycles.samples=6; scene.cycles.use_denoising=True
scene.render.filepath=f'{YF}/{OUT}-dopo.png'; bpy.ops.render.render(write_still=True)
ha=bbox(G['aion']); hr=bbox(G['rivale'])
gate={'subset':list(SUB),'bake':report,
 'normal_std_min':min(min(r['normal']['std']) for r in report.values()),
 'rough_mean_err_max':max(abs(r['roughness']['mean'][0]-r['rough_target']) for r in report.values()),
 'rough_std_min':min(r['roughness']['std'][0] for r in report.values()),
 'scala':round((hr[1][2]-hr[0][2])/(ha[1][2]-ha[0][2]),3),
 'aion_sinistra':(ha[0][0]+ha[1][0])/2<(hr[0][0]+hr[1][0])/2}
gate['PASS']=gate['normal_std_min']>.01 and gate['rough_std_min']>.01 and gate['rough_mean_err_max']<.25 and abs(gate['scala']-1.615)<.05 and gate['aion_sinistra']
json.dump(gate,open(f'{YF}/{OUT}-gate.json','w'),indent=1)
print('GATE',json.dumps(gate))
