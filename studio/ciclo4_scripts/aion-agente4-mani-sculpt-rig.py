import bpy, math, os, json
from mathutils import Vector, Matrix
YF=os.path.expanduser('~/workspace/your_files')
OUT='/tmp/mani_frames'; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.use_denoising=True
sc.cycles.device='CPU'; sc.cycles.max_bounces=2
sc.render.resolution_x=270; sc.render.resolution_y=480; sc.render.resolution_percentage=100
sc.render.fps=12; sc.frame_start=1; sc.frame_end=37; sc.frame_step=2
sc.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.03,0.02,0.09,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.7

def mat(name,color,rough=0.55,metal=0.0,emit=None,estr=0.0,bump=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    if emit:
        bs.inputs['Emission Color'].default_value=(*emit,1); bs.inputs['Emission Strength'].default_value=estr
    if bump:
        nt=m.node_tree.nodes.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=18
        nt.inputs['Detail'].default_value=5
        bp=m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump
        m.node_tree.links.new(nt.outputs['Fac'],bp.inputs['Height'])
        m.node_tree.links.new(bp.outputs['Normal'],bs.inputs['Normal'])
    return m

def smooth(o,sub=1):
    for p in o.data.polygons: p.use_smooth=True
    if sub:
        md=o.modifiers.new('sub','SUBSURF'); md.levels=sub; md.render_levels=sub

def ellipsoid(name,loc,scale,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material); smooth(o,1); return o

def tube(name,points,radii,material,sides=12):
    # tube along +Z-ish chain points (local), rings perpendicular to segment dir approx XY plane
    verts=[]; faces=[]
    for i,(p,r) in enumerate(zip(points,radii)):
        for j in range(sides):
            a=2*math.pi*j/sides
            verts.append((p[0]+r*math.cos(a),p[1]+r*0.82*math.sin(a),p[2]))
    for i in range(len(points)-1):
        for j in range(sides):
            a=i*sides+j; b=i*sides+(j+1)%sides; c=(i+1)*sides+(j+1)%sides; d=(i+1)*sides+j
            faces.append((a,b,c,d))
    # tip cap center
    tip=len(verts); verts.append(points[-1])
    base=(len(points)-1)*sides
    for j in range(sides): faces.append((base+j,base+(j+1)%sides,tip))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    me.materials.append(material); smooth(o,1); return o

def cone(name,loc,radius,depth,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=radius,radius2=0.004,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); smooth(o,1); return o

FINGERS=[('index',-0.30,0.74,0.085),('middle',-0.10,0.86,0.09),('ring',0.11,0.78,0.085),('pinky',0.30,0.58,0.07)]
SEG=[0.44,0.33,0.23]

def build_hand(prefix,origin,scale,skin,claw_mat,cuff_mat,thumb_side):
    # origin at wrist center; palm up +Z, palm facing -Y (camera)
    root=bpy.data.objects.new(prefix+'_root',None); bpy.context.collection.objects.link(root)
    root.location=origin; root.scale=(scale,scale,scale)
    parts=[]
    # palm sculpted: rounded box via subdiv cube
    bpy.ops.mesh.primitive_cube_add(location=(0,0,0.42))
    palm=bpy.context.object; palm.name=prefix+'_palm'; palm.scale=(0.42,0.16,0.46)
    bpy.ops.object.transform_apply(scale=True)
    bev=palm.modifiers.new('bev','BEVEL'); bev.width=0.13; bev.segments=4
    palm.data.materials.append(skin); smooth(palm,2); parts.append(palm)
    # thenar + hypothenar mounds (sculpt volumes)
    th=ellipsoid(prefix+'_thenar',(thumb_side*0.24,-0.10,0.34),(0.20,0.13,0.34),skin,(0,thumb_side*0.25,thumb_side*0.35)); parts.append(th)
    hy=ellipsoid(prefix+'_hypothenar',(-thumb_side*0.27,-0.08,0.40),(0.14,0.11,0.30),skin); parts.append(hy)
    # knuckle pad row
    for nm,x,ln,r in FINGERS:
        k=ellipsoid(prefix+'_knuckle_'+nm,(x,-0.05,0.86),(r*1.25,r*1.05,r*1.25),skin); parts.append(k)
    # wrist + cuff
    wr=tube(prefix+'_wrist',[(0,0,-0.45),(0,0,-0.1),(0,0,0.15)],[0.30,0.32,0.34],skin); parts.append(wr)
    if cuff_mat:
        cu=tube(prefix+'_cuff',[(0,0,-0.52),(0,0,-0.30)],[0.40,0.38],cuff_mat); parts.append(cu)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.39,minor_radius=0.035,location=(0,0,-0.31))
        ring=bpy.context.object; ring.name=prefix+'_cuff_gold'
        ring.data.materials.append(mat(prefix+'gold',(0.95,0.65,0.12),0.3,0.9)); smooth(ring,0); parts.append(ring)
    # armature
    arm_data=bpy.data.armatures.new(prefix+'_arm')
    arm=bpy.data.objects.new(prefix+'_rig',arm_data); bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb=arm_data.edit_bones
    palm_b=eb.new('palm'); palm_b.head=(0,0,0); palm_b.tail=(0,0,0.85)
    chains={}
    for nm,x,ln,r in FINGERS:
        z=0.84; parent=palm_b; chain=[]
        for si,frac in enumerate(SEG):
            b=eb.new(f'{nm}.{si+1}'); b.head=(x,0,z); z+=ln*frac; b.tail=(x,0,z)
            b.parent=parent; b.use_connect=(si>0); parent=b; chain.append(b.name)
        chains[nm]=chain
    # thumb chain angled out
    tx,tz=thumb_side*0.34,0.30; parent=palm_b; chain=[]; tlen=0.62
    for si,frac in enumerate(SEG):
        b=eb.new(f'thumb.{si+1}')
        b.head=(tx,0,tz); tx+=thumb_side*tlen*frac*0.55; tz+=tlen*frac*0.84; b.tail=(tx,0,tz)
        b.parent=parent; parent=b; chain.append(b.name)
    chains['thumb']=chain
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.parent=root
    # finger meshes straight, skinned per segment with smooth joint blend
    def skin_mesh(o,groups_weights):
        for gname,weights in groups_weights.items():
            vg=o.vertex_groups.new(name=gname)
            for idx,w in weights: vg.add([idx],w,'REPLACE')
        md=o.modifiers.new('arm','ARMATURE'); md.object=arm
        o.parent=root
    for nm,x,ln,r in FINGERS:
        pts=[]; rads=[]; zs=[0.80]
        for frac in SEG: zs.append(zs[-1]+ln*frac)
        # rings: base, mid1, joint1, mid2, joint2, mid3, tip
        ring_z=[zs[0],(zs[0]+zs[1])/2,zs[1],(zs[1]+zs[2])/2,zs[2],(zs[2]+zs[3])/2,zs[3]]
        ring_r=[r*1.08,r,r*1.12,r*0.92,r*1.02,r*0.80,r*0.55]
        pts=[(x,0,z) for z in ring_z]
        o=tube(prefix+'_'+nm,pts,ring_r,skin)
        gw={g:[] for g in chains[nm]}
        sides=12
        seg_of_ring=[0,0,0,1,1,2,2]
        for ri in range(len(ring_z)):
            s=seg_of_ring[ri]
            for j in range(sides):
                idx=ri*sides+j
                if ri in (2,4):  # joint blend
                    gw[chains[nm][s]].append((idx,0.55)); gw[chains[nm][s+1]].append((idx,0.45))
                else:
                    gw[chains[nm][s]].append((idx,1.0))
        tip_idx=len(ring_z)*sides
        gw[chains[nm][2]].append((tip_idx,1.0))
        skin_mesh(o,gw); parts.append(o)
        if claw_mat:
            cl=cone(prefix+'_claw_'+nm,(x,-0.02,zs[3]+0.07),r*0.55,0.17,claw_mat,(math.radians(18),0,0))
            skin_mesh(cl,{chains[nm][2]:[(i,1.0) for i in range(len(cl.data.vertices))]})
            parts.append(cl)
    # thumb mesh along angled chain
    tpts=[(thumb_side*0.32,0,0.26)]; tx,tz=thumb_side*0.34,0.30
    for frac in SEG:
        tx+=thumb_side*0.62*frac*0.55; tz+=0.62*frac*0.84; tpts.append((tx,-0.02,tz))
    # insert mids
    full=[]
    for i in range(len(tpts)-1):
        full.append(tpts[i]); full.append(tuple((a+b)/2 for a,b in zip(tpts[i],tpts[i+1])))
    full.append(tpts[-1])
    o=tube(prefix+'_thumb',full,[0.115,0.11,0.12,0.10,0.105,0.085,0.06],skin)
    gw={g:[] for g in chains['thumb']}; seg_of_ring=[0,0,0,1,1,2,2]; sides=12
    for ri in range(len(full)):
        s=seg_of_ring[ri]
        for j in range(sides):
            idx=ri*sides+j
            if ri in (2,4):
                gw[chains['thumb'][s]].append((idx,0.55)); gw[chains['thumb'][s+1]].append((idx,0.45))
            else: gw[chains['thumb'][s]].append((idx,1.0))
    gw[chains['thumb'][2]].append((len(full)*sides,1.0))
    skin_mesh(o,gw); parts.append(o)
    if claw_mat:
        cl=cone(prefix+'_claw_thumb',(tpts[-1][0]+thumb_side*0.03,-0.03,tpts[-1][2]+0.06),0.05,0.15,claw_mat,(math.radians(18),0,thumb_side*-0.4))
        skin_mesh(cl,{chains['thumb'][2]:[(i,1.0) for i in range(len(cl.data.vertices))]})
        parts.append(cl)
    for o in parts:
        if o.parent is None: o.parent=root
    return root,arm,chains

skin_a=mat('aion_skin',(0.10,0.62,0.66),0.42,bump=0.25)
claw_a=mat('aion_claw',(0.96,0.90,0.78),0.3)
cuff=mat('tux_cuff',(0.02,0.02,0.03),0.6)
fur_r=mat('rival_fur',(0.16,0.11,0.09),0.95,bump=0.6)
nail_r=mat('rival_nail',(0.05,0.04,0.04),0.4)
root_a,arm_a,ch_a=build_hand('aion',(-0.62,0,0.55),0.62,skin_a,claw_a,cuff,1)
root_r,arm_r,ch_r=build_hand('rival',(0.72,0.25,0.30),0.62*1.615,fur_r,nail_r,None,-1)

# ground + lava ring backdrop
bpy.ops.mesh.primitive_circle_add(vertices=48,radius=2.6,fill_type='NGON',location=(0,0.4,-0.55))
g=bpy.context.object; g.data.materials.append(mat('arena_floor',(0.10,0.07,0.16),0.85,bump=0.4))
bpy.ops.mesh.primitive_torus_add(major_radius=1.9,minor_radius=0.05,location=(0,1.6,0.9),rotation=(math.radians(90),0,0))
lava=bpy.context.object; lava.data.materials.append(mat('lava',(0.9,0.25,0.03),0.5,emit=(1,0.3,0.03),estr=2.2))

def light(name,loc,energy,color,size=2.0):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.color=color; ld.shape='DISK'; ld.size=size
    o=bpy.data.objects.new(name,ld); bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=((Vector((0,0,0.8))-Vector(loc)).to_track_quat('-Z','Y')).to_euler()
    return o
light('key',(-2.5,-3.5,3.2),900,(1,0.82,0.62),3)
light('fill',(2.8,-3,1.6),350,(0.55,0.5,1),3)
light('rim',(0,2.5,3.4),700,(1,0.55,0.2),2.5)

cam_data=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cam_data)
bpy.context.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-5.4,1.05); cam.rotation_euler=(math.radians(88),0,0); cam_data.lens=42

# poses: frame -> (curl per segment deg, thumb oppose deg, spread)
POSES={1:(4,6,4,8),10:(52,68,46,38),19:(86,102,72,62),28:(30,40,26,55),37:(4,6,4,8)}
# frame28 = pinch-ish: index/thumb special handled below
for arm,chains in ((arm_a,ch_a),(arm_r,ch_r)):
    for pb in arm.pose.bones: pb.rotation_mode='XYZ'
    for frame,(c1,c2,c3,opp) in POSES.items():
        sc.frame_set(frame)
        for nm,chain in chains.items():
            curls=[c1,c2,c3]
            if frame==28:
                if nm=='index': curls=[38,30,18]
                elif nm=='thumb': curls=[30,22,14]
                else: curls=[78,92,64]
            for si,bname in enumerate(chain):
                pb=arm.pose.bones[bname]
                # curl toward camera = rotate around local X; thumb also oppose around Y
                pb.rotation_euler=(math.radians(curls[si]), math.radians(opp*0.55) if nm=='thumb' else 0, 0)
                pb.keyframe_insert('rotation_euler',frame=frame)
        # palm acting tilt
        pb=arm.pose.bones['palm']
        tilt={1:0,10:-7,19:-12,28:6,37:0}[frame]
        pb.rotation_euler=(math.radians(tilt),0,math.radians(tilt*0.4))
        pb.keyframe_insert('rotation_euler',frame=frame)
# root bounce acting
for root,base in ((root_a,0.55),(root_r,0.30)):
    for frame,dz in ((1,0),(10,-0.05),(19,0.07),(28,0.02),(37,0)):
        root.location.z=base+dz; root.keyframe_insert('location',frame=frame)

stats={'bones_per_hand':len(arm_a.pose.bones),'frames':37,'fps':12,'scale_ratio':1.615,
 'poses':['open','grip','fist','pinch','open']}
json.dump(stats,open(os.path.join(YF,'aion-agente4-mani-sculpt-rig-stats.json'),'w'),indent=1)
sc.render.filepath=os.path.join(OUT,'f_')
bpy.ops.render.render(animation=True)
print('DONE',stats)
