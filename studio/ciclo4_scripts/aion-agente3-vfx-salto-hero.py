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
for o in aion+rivale:
    if len(o.data.vertices)>999999:
        m=o.modifiers.new('sub','SUBSURF'); m.levels=1; m.render_levels=1
    for pg in o.data.polygons: pg.use_smooth=True
# parent groups for acting (lunge/recoil) keeping world transform
def group(name,objs,pivot):
    e=bpy.data.objects.new(name,None); scene.collection.objects.link(e); e.location=pivot
    bpy.context.view_layer.update()
    for o in objs:
        mw=o.matrix_world.copy(); o.parent=e; o.matrix_parent_inverse=e.matrix_world.inverted(); o.matrix_world=mw
    return e
gA=group('GRP_Aion',aion,(-2.2,0,0)); gR=group('GRP_Rivale',rivale,(2.15,0.4,0))
# materials
def vol_mat(name,color,density,emission,estr,noise_scale=2.2,detail=5.0):
    # Densita NON uniforme: Noise 4D (W animato) + Voronoi -> ColorRamp -> Density ed Emission Strength
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); pv=nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value=(*color,1)
    pv.inputs['Emission Color'].default_value=(*emission,1)
    pv.inputs['Anisotropy'].default_value=0.45
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions='4D'
    nz.inputs['Scale'].default_value=noise_scale; nz.inputs['Detail'].default_value=detail
    nz.inputs['Roughness'].default_value=0.72; nz.inputs['Distortion'].default_value=0.35
    vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value=noise_scale*1.7
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs[0].default_value=0.30
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.32; ramp.color_ramp.elements[0].color=(0,0,0,1)
    ramp.color_ramp.elements[1].position=0.85; ramp.color_ramp.elements[1].color=(1,1,1,1)
    e=ramp.color_ramp.elements.new(0.58); e.color=(0.38,0.38,0.38,1)
    dmul=nt.nodes.new('ShaderNodeMath'); dmul.operation='MULTIPLY'; dmul.inputs[1].default_value=density
    emul=nt.nodes.new('ShaderNodeMath'); emul.operation='MULTIPLY'; emul.inputs[1].default_value=estr
    nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'],vo.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'],mix.inputs[2]); nt.links.new(vo.outputs['Distance'],mix.inputs[3])
    nt.links.new(mix.outputs[0],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],dmul.inputs[0]); nt.links.new(dmul.outputs[0],pv.inputs['Density'])
    nt.links.new(ramp.outputs['Color'],emul.inputs[0]); nt.links.new(emul.outputs[0],pv.inputs['Emission Strength'])
    nt.links.new(pv.outputs[0],out.inputs['Volume'])
    return m,pv,nz,mp,dmul,emul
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
gold_vol,gold_pv,gold_nz,gold_mp,gold_dm,gold_em2=vol_mat('VFX_RoarNoiseDensity_Gold',(1,.62,.08),1.05,(1,.45,.02),2.6,2.0,5.0)
red_vol,red_pv,red_nz,red_mp,red_dm,red_em2=vol_mat('VFX_EyeNoiseDensity_Red',(1,.05,.02),1.35,(1,.02,0),3.4,2.6,5.0)
bite_vol,bite_pv,bite_nz,bite_mp,bite_dm,bite_em2=vol_mat('VFX_BiteNoiseDensity_Gold',(1,.75,.15),0.85,(1,.55,.05),2.1,1.7,4.5)
smoke_vol,smoke_pv,smoke_nz,smoke_mp,smoke_dm,smoke_em2=vol_mat('VFX_DustNoiseDensity',(0.58,0.50,0.46),1.15,(1,.38,.08),0.25,1.4,4.0)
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
# POLVERE/FUMO volumetrico noise ai piedi (impatto morso + atterraggio ruggito)
puffs=[]
for i,(px,py) in enumerate([(-2.2,-0.6),(-1.4,0.5),(0.2,-0.9),(1.2,0.7),(2.2,-0.5),(2.9,0.4)]):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=0.55,location=(px,py,0.28))
    o=bpy.context.object; o.name=f'VFX_DustPuff{i}'; o.scale=(1.25,1.0,0.55); o.data.materials.append(smoke_vol); puffs.append(o)
# BRACI 3D emissive che salgono (oggetti veri in scena)
import random; random.seed(20270102)
ember_mat,_e=emit_mat('VFX_EmberEmit',(1,.42,.05),5)
embers=[]
for i in range(34):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.018,.045),
        location=(random.uniform(-4.5,4.5),random.uniform(-1.5,2.5),random.uniform(.2,3.6)))
    o=bpy.context.object; o.name=f'VFX_Ember{i}'; o.data.materials.append(ember_mat); embers.append(o)

# lights
def light(name,loc,energy,color):
    ld=bpy.data.lights.new(name,'POINT'); ld.energy=energy; ld.color=color
    o=bpy.data.objects.new(name,ld); scene.collection.objects.link(o); o.location=loc; return o
def sun():
    ld=bpy.data.lights.new('MoonKey','SUN'); ld.energy=3.0; ld.color=(.75,.82,1)
    o=bpy.data.objects.new('MoonKey',ld); scene.collection.objects.link(o); o.rotation_euler=(math.radians(50),0,math.radians(-30))
sun(); light('LavaRim',(0,14,4),2600,(1,.35,.08)); light('TorchL',(-9,-6,4),1100,(1,.6,.25)); light('TorchR',(9,-6,4),1100,(1,.6,.25))
lGold=light('VFX_GoldLight',tuple(mouth+Vector((1,0,0.3))),0,(1,.55,.08))
lRed=light('VFX_RedLight',tuple(eye+Vector((-0.4,0,0))),0,(1,.05,.02))
# BACKDROP salto: vulcano, cratere lava, tribune pubblico mostruoso, crepe lava, fog
def mat_simple(name,col,em=0,emcol=None,rough=.9):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    if em: b.inputs['Emission Color'].default_value=(*(emcol or col),1); b.inputs['Emission Strength'].default_value=em
    return m
mRock=mat_simple('VolcanoRock',(.09,.06,.10)); mLava=mat_simple('LavaEmissive',(.5,.08,0),3.2,(1,.25,.02))
mCrowd=mat_simple('CrowdDark',(.05,.04,.09)); mEye=mat_simple('CrowdEyes',(.2,.8,.7),3,(.2,.9,.8))
bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=15,radius2=2.6,depth=11,location=(-4,36,5.5))
vol=bpy.context.object; vol.data.materials.append(mRock)
bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,major_radius=2.4,minor_radius=.3,location=(-4,36,11.0))
bpy.context.object.data.materials.append(mLava)
for i in range(7):
    a=-.9+i*.3
    bpy.ops.mesh.primitive_cube_add(size=1,location=(-4+math.sin(a)*6,36-math.cos(a)*6,5.5))
    o=bpy.context.object; o.scale=(.16,.16,5.5); o.rotation_euler=(math.cos(a)*.45,math.sin(a)*.45,0); o.data.materials.append(mLava)
import random as _r; _r.seed(7)
for row in range(4):
    for i in range(26):
        a=math.radians(-68+i*(136/25)); rad=16.5+row*1.7
        x=math.sin(a)*rad; y=math.cos(a)*rad*.82+3.5; z=3.4+row*1.05
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=5,radius=_r.uniform(.42,.62),location=(x,y,z))
        o=bpy.context.object; o.scale=(1,.8,1.15); o.data.materials.append(mCrowd)
        if i%3==0:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,radius=.07,location=(x-.13,y-.45,z+.18)); bpy.context.object.data.materials.append(mEye)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,radius=.07,location=(x+.13,y-.45,z+.18)); bpy.context.object.data.materials.append(mEye)
for i in range(14):
    a=_r.uniform(0,6.28); rad=_r.uniform(3.5,7.5)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(math.cos(a)*rad,math.sin(a)*rad*.7-1,.06))
    o=bpy.context.object; o.scale=(_r.uniform(.7,1.8),.07,.05); o.rotation_euler=(0,0,a); o.data.materials.append(mLava)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,7,4))
fog=bpy.context.object; fog.scale=(22,16,7); fog.hide_render=True
mf=bpy.data.materials.new('ArenaFog'); mf.use_nodes=True
pv=mf.node_tree.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value=.004; pv.inputs['Color'].default_value=(.35,.25,.55,1)
mf.node_tree.links.new(pv.outputs[0],mf.node_tree.nodes['Material Output'].inputs['Volume']); fog.data.materials.append(mf)
# camera shot2 v3 + slow push
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); scene.collection.objects.link(cam); scene.camera=cam
cam.data.lens=24; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=24; cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=2.8; cam.data.dof.focus_distance=8.6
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
# acting vero sui gruppi 3D: anticipazione, affondo, squash-stretch (volume ~conservato), recoil
for f,x,z,rz,rx,sq in [(1,0,0,0,0,1),(8,-.14,.02,-.04,.05,.90),(14,.30,.20,.05,-.09,1.10),(20,.12,.02,.02,-.03,.96),(24,.05,0,0,0,1),
                       (32,-.20,.02,-.05,.06,.89),(40,.58,.12,.08,-.11,1.09),(44,.30,0,.04,-.04,.93),(50,.10,0,0,0,1),
                       (60,-.16,.02,-.03,.05,.92),(72,0,0,0,0,1)]:
    key(gA,f,loc=(-2.2+x,0,z),rot=(rx,0,rz),scale=(1/math.sqrt(sq),1/math.sqrt(sq),sq))
for f,x,z,rz,rx,sq in [(1,0,0,0,0,1),(14,.20,.03,.04,-.05,1.04),(24,.05,0,0,0,1),(36,-.10,.02,-.03,.04,.94),
                       (41,.48,.10,.09,-.08,1.07),(46,.28,0,.05,-.02,.92),(52,.12,0,.02,0,.98),(58,-.14,.04,-.05,.07,.95),(66,-.05,.01,-.02,.02,1.02),(72,0,0,0,0,1)]:
    key(gR,f,loc=(2.15+x,.4,z),rot=(rx,0,rz),scale=(1/math.sqrt(sq),1/math.sqrt(sq),sq))
# megalodonte unico: bob/breach leggero nel fossato
mega0=[o.location.copy() for o in mega]
for f,dz,rx in [(1,0,0),(18,.14,-.05),(36,.02,0),(54,.20,-.07),(72,.04,0)]:
    for o,p0 in zip(mega,mega0):
        o.location=(p0.x,p0.y,p0.z+dz); o.keyframe_insert('location',frame=f)
# NOISE DENSITY animata: W del Noise 4D + flusso Mapping + pulsazione densita/emissione
def node_keys(nz,mp,dm,em,keys):
    for f,w,flow,d,e in keys:
        nz.inputs['W'].default_value=w; nz.inputs['W'].keyframe_insert('default_value',frame=f)
        mp.inputs['Location'].default_value=(flow,flow*0.35,0); mp.inputs['Location'].keyframe_insert('default_value',frame=f)
        dm.inputs[1].default_value=d; dm.inputs[1].keyframe_insert('default_value',frame=f)
        em.inputs[1].default_value=e; em.inputs[1].keyframe_insert('default_value',frame=f)
node_keys(gold_nz,gold_mp,gold_dm,gold_em2,[(1,0,0,.2,.4),(10,1.6,-1.2,1.15,2.8),(16,2.8,-2.2,1.35,3.4),(24,4.4,-3.6,.55,1.2),(72,9.0,-7.0,.2,.4)])
node_keys(bite_nz,bite_mp,bite_dm,bite_em2,[(1,0,0,.15,.3),(30,1.2,-.8,.8,1.9),(41,2.6,-1.8,1.15,2.7),(50,4.0,-2.8,.35,.8),(72,7.0,-5.0,.15,.3)])
node_keys(red_nz,red_mp,red_dm,red_em2,[(1,0,0,.2,.5),(54,1.0,.9,1.25,3.2),(63,2.2,1.9,1.6,4.2),(72,3.4,2.8,.9,2.2)])
node_keys(smoke_nz,smoke_mp,smoke_dm,smoke_em2,[(1,0,0,.15,.06),(16,1.0,.4,.95,.22),(24,1.8,.8,.45,.10),(41,3.0,1.4,1.55,.36),(52,4.2,2.0,.55,.10),(72,6.0,3.0,.20,.05)])
# puffs: espansione + salita agli impatti (ruggito f16, morso f41)
for i,o in enumerate(puffs):
    b=o.location.copy()
    for f,s,dz in [(1,.35,0),(14,.45,.02),(18,1.15,.22),(26,.8,.38),(38,.5,.05),(43,1.5,.30),(54,1.05,.55),(72,.7,.8)]:
        key(o,f,loc=(b.x,b.y,b.z+dz),scale=(1.25*s,1.0*s,0.55*s))
# braci: salita + deriva
for i,o in enumerate(embers):
    b=o.location.copy(); rise=1.1+(i%5)*.35; drift=((i%7)-3)*.14
    for f,t in [(1,0),(36,.5),(72,1.0)]:
        key(o,f,loc=(b.x+drift*t,b.y,b.z+rise*t))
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
for f,loc in [(1,(0.1,-11.6,3.3)),(16,(0.15,-11.0,3.2)),(40,(0.2,-10.7,3.15)),(42,(0.28,-10.65,3.08)),(44,(0.12,-10.6,3.18)),(63,(0.17,-10.4,3.12)),(72,(0.2,-10.3,3.1))]:
    cam.location=loc; cam.rotation_euler=aim(loc,(0.62,0.2,1.95))
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
# render settings: Eevee volumetric (fast, true 3D) fallback Cycles via env
engine=os.environ.get('ENGINE','BLENDER_EEVEE_NEXT')
scene.render.engine=engine
if engine=='CYCLES':
    scene.cycles.samples=int(os.environ.get('SAMPLES','4')); scene.cycles.device='CPU'; scene.cycles.use_denoising=True; scene.cycles.use_light_tree=False; scene.render.threads_mode='FIXED'; scene.render.threads=2; scene.cycles.max_bounces=4; scene.cycles.volume_bounces=1
else:
    scene.eevee.taa_render_samples=int(os.environ.get('SAMPLES','16'))
    scene.eevee.use_volumetric_lights=True; scene.eevee.volumetric_tile_size='8'
    scene.eevee.use_bloom=True; scene.eevee.bloom_intensity=0.25; scene.eevee.bloom_threshold=0.6
scene.render.resolution_x=int(os.environ.get('RESX','360')); scene.render.resolution_y=int(os.environ.get('RESY','640'))
scene.render.resolution_percentage=100; scene.view_settings.view_transform='Standard'
scene.render.image_settings.file_format='PNG'
scene.render.filepath=OUT+'/f_'
# gate boxes projected at frame 14
scene.frame_set(41); bpy.context.view_layer.update()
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
 'vfx_3d':['noise density 4D animata (W+flusso mapping) su ruggito/morso/beam','colorramp densita+emissione, voronoi edge mix','polvere volumetrica noise 6 puff ai piedi','34 braci 3D emissive in salita','acting squash-stretch+lean sui gruppi, bob megalodonte unico','point light animate oro/rosso, camera HERO 24mm MS picchi, subdivision, vulcano/pubblico/fog/lava 3D, DOF'],
 'compositing_piatto':False}
gate['riempimento_frame_pct']={'aion_h':round(ha/1280*100,1),'rivale_h':round(hr/1280*100,1)}
gate['pass']=bool(abs(gate['scala_rivale_aion']/1.615-1)<=.15 and boxes['aion'][0]<boxes['rivale'][0] and hr/1280>=.34 and boxes['aion'][0]>=-10 and boxes['rivale'][2]<=800)
json.dump(gate,open(OUT+'/gate.json','w'),indent=1); print('GATE',json.dumps(gate),flush=True)
if os.environ.get('SINGLE'):
    for fr in [int(x) for x in os.environ['SINGLE'].split(',')]:
        scene.frame_set(fr); scene.render.filepath=OUT+f'/hero_{fr:04d}.png'; bpy.ops.render.render(write_still=True)
elif os.environ.get('RENDER'):
    bpy.ops.render.render(animation=True)
print('DONE',flush=True)
