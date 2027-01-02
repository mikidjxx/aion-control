import bpy, os, math, json
from mathutils import Vector, Matrix
YF=os.path.expanduser('~/workspace/your_files')
OUT=os.environ.get('OUTDIR','/tmp/vfxvol'); os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene
def imp(f):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{YF}/{f}')
    return [o for o in bpy.data.objects if o not in before and o.type=='MESH']
def bbox(objs):
    pts=[o.matrix_world@v.co for o in objs for v in o.data.vertices]
    return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
def place(objs,h,x,y,rotz):
    mn,mx=bbox(objs); s=h/(mx[2]-mn[2])
    for o in objs: o.scale=(s,s,s); o.rotation_euler[2]=rotz
    bpy.context.view_layer.update(); mn,mx=bbox(objs)
    d=(x-(mn[0]+mx[0])/2,y-(mn[1]+mx[1])/2,-mn[2])
    for o in objs: o.location=tuple(o.location[i]+d[i] for i in range(3))
    bpy.context.view_layer.update(); return bbox(objs)
arena=imp('aion-agente1-c3-arena-v004.glb')
aion=imp('aion-agente1-c3-aion-v004-static.glb'); rivale=imp('aion-agente1-c3-rivale-v004-static.glb')
mega=imp('aion-agente1-c3-megalodonte-v004-static.glb')
ba=place(aion,2.6,-2.2,0,0.35); br=place(rivale,4.2,2.15,0.4,-0.35)
mn,mx=bbox(mega)
for o in mega: o.scale=(.5,.5,.5); o.rotation_euler[2]=1.35
bpy.context.view_layer.update(); mn,mx=bbox(mega)
for o in mega: o.location=(o.location[0]-5-(mn[0]+mx[0])/2,o.location[1]+14.2-(mn[1]+mx[1])/2,o.location[2]+3.4-(mx[2]-mn[2])-mn[2])
# parent groups for acting (lunge/recoil) keeping world transform
def group(name,objs,pivot):
    e=bpy.data.objects.new(name,None); scene.collection.objects.link(e); e.location=pivot
    bpy.context.view_layer.update()
    for o in objs:
        mw=o.matrix_world.copy(); o.parent=e; o.matrix_parent_inverse=e.matrix_world.inverted(); o.matrix_world=mw
    return e
gA=group('GRP_Aion',aion,(-2.2,0,0)); gR=group('GRP_Rivale',rivale,(2.15,0.4,0))
# materials
def vol_mat(name,color,density,emission,estr):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); pv=nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value=(*color,1); pv.inputs['Density'].default_value=density
    pv.inputs['Emission Color'].default_value=(*emission,1); pv.inputs['Emission Strength'].default_value=estr
    pv.inputs['Anisotropy'].default_value=0.4
    nt.links.new(pv.outputs[0],out.inputs['Volume']); return m,pv
def emit_mat(name,color,strength,alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(*color,1); em.inputs['Strength'].default_value=strength
    if alpha<1:
        tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mix=nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value=alpha
        nt.links.new(tr.outputs[0],mix.inputs[1]); nt.links.new(em.outputs[0],mix.inputs[2]); nt.links.new(mix.outputs[0],out.inputs[0])
        m.surface_render_method='BLENDED' if hasattr(m,'surface_render_method') else m.blend_method
        try: m.blend_method='BLEND'
        except: pass
    else: nt.links.new(em.outputs[0],out.inputs[0])
    return m,em
gold_vol,gold_pv=vol_mat('VFX_RoarVolume_Gold',(1,.62,.08),0.22,(1,.45,.02),1.1)
red_vol,red_pv=vol_mat('VFX_EyeVolume_Red',(1,.05,.02),0.3,(1,.02,0),1.4)
bite_vol,bite_pv=vol_mat('VFX_BiteVolume_Gold',(1,.75,.15),0.16,(1,.55,.05),0.9)
gold_emit,gold_em=emit_mat('VFX_GoldEmit',(1,.62,.05),6)
red_emit,red_em=emit_mat('VFX_RedEmit',(1,.03,.01),8)
def cone(name,loc,rot,r1,r2,depth,mat):
    bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r1,radius2=r2,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat); return o
def torus(name,loc,rot,maj,minr,mat):
    bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,major_radius=maj,minor_radius=minr,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat); return o
def sphere(name,loc,scale,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(mat); return o
# anchors from bboxes: Aion mouth approx head front, rival right eye approx
mouth=Vector((-1.55,-0.15,2.05)); eye=Vector((1.55,-0.35,3.55))
# ROAR: volumetric cone toward rival/camera-right + expanding rings in 3D
roar=cone('VFX_RoarConeVolume',tuple(mouth+Vector((1.5,0,0.1))),(0,math.radians(90),0),0.10,0.95,3.2,gold_vol)
rings=[torus(f'VFX_RoarRing{i}',tuple(mouth+Vector((0.5+i*0.75,0,0.05))),(0,math.radians(90),0),0.45+i*0.28,0.045,gold_emit) for i in range(3)]
# BITE: giant volumetric jaw cones + teeth cones closing
jawU=cone('VFX_BiteJawUpperVolume',(0.15,0,3.15),(0,math.radians(100),0),0.08,0.80,2.6,bite_vol); jawU.scale=(1,0.5,1)
jawL=cone('VFX_BiteJawLowerVolume',(0.15,0,1.55),(0,math.radians(80),0),0.08,0.80,2.6,bite_vol); jawL.scale=(1,0.5,1)
teeth=[]
for i in range(7):
    x=-0.9+i*0.3
    teeth.append(cone(f'VFX_ToothU{i}',(x,0,2.78-abs(i-3)*0.05),(math.pi,0,0),0.13,0.0,0.55,gold_emit))
    teeth.append(cone(f'VFX_ToothL{i}',(x,0,1.95+abs(i-3)*0.05),(0,0,0),0.13,0.0,0.55,gold_emit))
shock=torus('VFX_BiteShockwave',(0.9,0,2.35),(0,math.radians(90),0),0.5,0.05,gold_emit)
# EYE: emissive sphere at rival right eye + volumetric beam toward Aion
eye_s=sphere('VFX_RedEyeGlow',tuple(eye),(0.11,0.11,0.11),red_emit)
beam=cone('VFX_EyeBeamVolume',tuple(eye+Vector((-1.7,0,-0.55))),(0,math.radians(-72),0),0.65,0.06,3.6,red_vol)
# lights
def light(name,loc,energy,color):
    ld=bpy.data.lights.new(name,'POINT'); ld.energy=energy; ld.color=color
    o=bpy.data.objects.new(name,ld); scene.collection.objects.link(o); o.location=loc; return o
def sun():
    ld=bpy.data.lights.new('MoonKey','SUN'); ld.energy=3.0; ld.color=(.75,.82,1)
    o=bpy.data.objects.new('MoonKey',ld); scene.collection.objects.link(o); o.rotation_euler=(math.radians(50),0,math.radians(-30))
sun(); light('LavaRim',(0,14,4),900,(1,.35,.08)); light('TorchL',(-9,-6,4),350,(1,.6,.25)); light('TorchR',(9,-6,4),350,(1,.6,.25))
lGold=light('VFX_GoldLight',tuple(mouth+Vector((1,0,0.3))),0,(1,.55,.08))
lRed=light('VFX_RedLight',tuple(eye+Vector((-0.4,0,0))),0,(1,.05,.02))
# camera shot2 v3 + slow push
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); scene.collection.objects.link(cam); scene.camera=cam
cam.data.lens=20; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=24
def aim(loc,target):
    d=(Vector(target)-Vector(loc)).normalized(); r=d.cross(Vector((0,0,1))).normalized(); u=r.cross(d).normalized()
    return Matrix((r,u,-d)).transposed().to_euler()
world=bpy.data.worlds.new('W'); scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.05,.04,.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.7
# animation 72f @12fps = 6s: roar 1-24, bite 25-48, eye 49-72
scene.frame_start=1; scene.frame_end=72; scene.render.fps=12; scene.frame_step=int(os.environ.get('STEP','1'))
def key(o,f,loc=None,scale=None,rot=None):
    if loc is not None: o.location=loc; o.keyframe_insert('location',frame=f)
    if scale is not None: o.scale=scale; o.keyframe_insert('scale',frame=f)
    if rot is not None: o.rotation_euler=rot; o.keyframe_insert('rotation_euler',frame=f)
def vis(objs,ranges):
    for o in objs:
        for f in range(1,73):
            v=any(a<=f<=b for a,b in ranges)
            if f==1 or any(f in (a,b+1) for a,b in ranges):
                o.hide_render=not v; o.keyframe_insert('hide_render',frame=f)
vis([roar]+rings,[(3,26)]); vis([jawU,jawL,shock]+teeth,[(27,50)]); vis([eye_s,beam],[(51,72)])
# acting
for f,x,z,rz in [(1,0,0,0),(8,-.12,.06,-.04),(14,.28,.16,.05),(24,.05,0,0),(32,-.18,.05,-.05),(40,.55,.10,.08),(48,.1,0,0),(60,-.15,.03,-.03),(72,0,0,0)]:
    key(gA,f,loc=(-2.2+x,0,z),rot=(0,0,rz))
for f,x,z,rz in [(1,0,0,0),(14,.18,0,.04),(24,.05,0,0),(40,.45,.08,.09),(50,.15,0,.02),(58,-.12,.05,-.05),(72,0,0,0)]:
    key(gR,f,loc=(2.15+x,.4,z),rot=(0,0,rz))
# roar expansion (scale in local cone axes)
for f,s in [(3,.25),(10,.8),(16,1.25),(22,1.05),(26,.4)]: key(roar,f,scale=(s,s,s))
for i,r in enumerate(rings):
    base=r.location.copy()
    for f,dx,s in [(4+i*3,0,.5),(14+i*3,.9,1.25),(24+i*2,1.7,1.7)]:
        key(r,f,loc=(base.x+dx,base.y,base.z),scale=(s,s,s))
# bite close
for f,zu,zl in [(27,3.6,1.1),(36,3.15,1.55),(41,2.72,2.0),(46,3.05,1.65),(50,3.5,1.2)]:
    key(jawU,f,loc=(.15,0,zu)); key(jawL,f,loc=(.15,0,zl))
for t in teeth:
    z0=t.location.z; up='ToothU' in t.name
    for f,dz in [(27,.45 if up else -.45),(41,-.28 if up else .28),(50,.35 if up else -.35)]:
        key(t,f,loc=(t.location.x,0,z0+dz))
for f,s in [(40,.4),(44,2.2),(50,3.2)]: key(shock,f,scale=(s,s,s))
# eye beam pulse
for f,s in [(51,.2),(57,1.0),(63,1.3),(69,1.0),(72,.7)]: key(beam,f,scale=(s,s,s))
for f,s in [(51,.6),(60,1.5),(72,1.1)]: key(eye_s,f,scale=(.11*s,.11*s,.11*s))
for f,e in [(1,0),(10,500),(16,900),(26,0),(36,300),(41,1000),(50,0),(72,0)]:
    lGold.data.energy=e; lGold.data.keyframe_insert('energy',frame=f)
for f,e in [(51,0),(58,800),(66,1200),(72,500)]:
    lRed.data.energy=e; lRed.data.keyframe_insert('energy',frame=f)
for f,loc in [(1,(0,-12.8,3.4)),(72,(0,-11.2,3.15))]:
    cam.location=loc; cam.rotation_euler=aim(loc,(0.1,0.2,1.7))
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
# render settings: Eevee volumetric (fast, true 3D) fallback Cycles via env
engine=os.environ.get('ENGINE','BLENDER_EEVEE_NEXT')
scene.render.engine=engine
if engine=='CYCLES':
    scene.cycles.samples=int(os.environ.get('SAMPLES','4')); scene.cycles.device='CPU'; scene.cycles.use_denoising=True
else:
    scene.eevee.taa_render_samples=int(os.environ.get('SAMPLES','16'))
    scene.eevee.use_volumetric_lights=True; scene.eevee.volumetric_tile_size='8'
    scene.eevee.use_bloom=True; scene.eevee.bloom_intensity=0.25; scene.eevee.bloom_threshold=0.6
scene.render.resolution_x=int(os.environ.get('RESX','360')); scene.render.resolution_y=int(os.environ.get('RESY','640'))
scene.render.resolution_percentage=100; scene.view_settings.view_transform='Standard'
scene.render.image_settings.file_format='PNG'
scene.render.filepath=OUT+'/f_'
# gate boxes projected at frame 14
scene.frame_set(14); bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view as w2c
boxes={}
for nome,objs in [('aion',aion),('rivale',rivale),('megalodonte',mega)]:
    pts=[]
    for o in objs:
        vs=list(o.data.vertices); step=max(1,len(vs)//3000)
        for v in vs[::step]:
            c=w2c(scene,cam,o.matrix_world@v.co)
            if c.z>0: pts.append((c.x*720,(1-c.y)*1280))
    boxes[nome]=[round(min(p[0] for p in pts)),round(min(p[1] for p in pts)),round(max(p[0] for p in pts)),round(max(p[1] for p in pts))]
ha=boxes['aion'][3]-boxes['aion'][1]; hr=boxes['rivale'][3]-boxes['rivale'][1]
gate={'engine':engine,'boxes_720x1280':boxes,'altezze_px':{'aion':ha,'rivale':hr},
 'scala_rivale_aion':round(hr/ha,3),'target':1.615,
 'vfx_3d':['cono volumetrico Principled Volume ruggito','anelli torus emissivi 3D','mascelle cono volumetrico + 14 denti cono 3D','shockwave torus 3D','beam cono volumetrico rosso + sfera occhio emissiva','point light animate oro/rosso'],
 'compositing_piatto':False}
gate['pass']=bool(abs(gate['scala_rivale_aion']/1.615-1)<=.15 and boxes['aion'][0]<boxes['rivale'][0])
json.dump(gate,open(OUT+'/gate.json','w'),indent=1); print('GATE',json.dumps(gate),flush=True)
if os.environ.get('RENDER'):
    bpy.ops.render.render(animation=True)
print('DONE',flush=True)
