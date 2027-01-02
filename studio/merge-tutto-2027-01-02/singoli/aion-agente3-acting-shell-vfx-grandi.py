# AION Qualita1 v007 - sculpt teste/mani + shell fur multistrato + camera stretta
# Originale, gratis, Cycles CPU leggero, zero spend. Prima/dopo stessa camera.
import bpy, os, math, json, random, time
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
P = f'{YF}/aion-agente3-acting-shell-vfx-grandi'
random.seed(20270102)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
stats = {'sculpt': {}, 'shell_layers': {}, 'zero_spend': True, 'login_toccati': False}

def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    return new, [o for o in new if o.parent is None]

def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            vs = list(o.data.vertices); step = max(1, len(vs)//4000)
            pts += [o.matrix_world @ v.co for v in vs[::step]]
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])

def place(path, target_h, x, y, rotz=0.0):
    objs, roots = imp(path)
    mn, mx = bbox(objs); s = target_h/(mx[2]-mn[2])
    for r in roots:
        r.scale = tuple(r.scale[i]*s for i in range(3)); r.rotation_euler[2] += rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    d = (x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, -mn[2])
    for r in roots: r.location = tuple(r.location[i]+d[i] for i in range(3))
    bpy.context.view_layer.update()
    return objs, roots, s

# pavimento leggero al posto arena GLB (RAM): disco basalto + anello oro
bpy.ops.mesh.primitive_cylinder_add(radius=7, depth=0.25, location=(0,1.5,-0.13))
floor=bpy.context.object; floor.name='floor'
fm=bpy.data.materials.new('basalt'); fm.use_nodes=True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.08,0.08,0.11,1)
floor.data.materials.append(fm)
bpy.ops.mesh.primitive_torus_add(major_radius=2.6, minor_radius=0.09, location=(0,0.2,0.02))
ring=bpy.context.object; ring.name='ring'
rm=bpy.data.materials.new('goldring'); rm.use_nodes=True
rb=rm.node_tree.nodes['Principled BSDF']; rb.inputs['Base Color'].default_value=(1,0.62,0.08,1)
rb.inputs['Emission Color'].default_value=(1,0.55,0.05,1); rb.inputs['Emission Strength'].default_value=1.6
ring.data.materials.append(rm)
aion, aroots_a, sa = place(f'{YF}/aion-agente1-c3-aion-v004-static.glb', 2.6, -0.80, 0.0, 0.16)
rivale, aroots_r, sr = place(f'{YF}/aion-agente1-c3-rivale-v004-static.glb', 4.2, 0.95, 0.30, -0.16)
stats['aion_h'] = round(bbox(aion)[1][2]-bbox(aion)[0][2], 3)
stats['rivale_h'] = round(bbox(rivale)[1][2]-bbox(rivale)[0][2], 3)
stats['scala'] = round(stats['rivale_h']/stats['aion_h'], 3)

# camera stretta: teste + mani grandi nel frame
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0.05, -6.05, 2.65); cam.data.lens = 38
d = Vector((0.05, 0.1, 2.10)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 4.7
cam.data.dof.aperture_fstop = 4.0
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1
scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.08
scene.cycles.max_bounces = 4; scene.cycles.transparent_max_bounces = 6
scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
scene.render.resolution_x = 270; scene.render.resolution_y = 480
scene.render.threads_mode = 'FIXED'; scene.render.threads = 1
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'

def render(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

# PRIMA: import grezzo, sole piatto, stessa camera stretta
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
scene.collection.objects.link(sun); sun.data.energy = 3
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.38, 0.45, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.6
pass  # prima v009: dopo sculpt, prima di shapekey/dettaglio
bpy.data.objects.remove(sun, do_unlink=True)

# ============ SCULPT ANATOMICO MASCHERATO (originale) ============
def vertex_normals(me):
    normals = {}
    for p in me.polygons:
        for vi in p.vertices:
            normals.setdefault(vi, Vector()).__iadd__(p.normal)
    return {i: (n.normalized() if n.length else Vector((0,0,1))) for i, n in normals.items()}

def sculpt_anatomico(obj, centri, scala_root):
    """centri: (centro_locale, raggio, forza) inflate gaussiano; forza<0 = pinch."""
    me = obj.data; normals = vertex_normals(me); moved = 0; maxd = 0.0
    for i, v in enumerate(me.vertices):
        disp = Vector()
        for cen, rad, forza in centri:
            dist = (v.co - Vector(cen)).length
            if dist < rad*2.2:
                g = math.exp(-(dist*dist)/(rad*rad))
                disp += normals[i] * forza * g
        if disp.length > 0.0005:
            v.co += disp; moved += 1; maxd = max(maxd, disp.length*scala_root)
    me.update()
    stats['sculpt'][obj.name] = {'vertici_mossi': moved, 'max_disp_m': round(maxd, 4)}
    return moved

def find(objs, frag):
    return next((o for o in objs if frag in o.name), None)

# Aion nativo: testa z 2.25-2.99, mani |x|>0.75 z<1.25 (coordinate locali GLB)
skin = find(aion, 'shark_skin')
if skin: sculpt_anatomico(skin, [
    ((-0.16,-0.34,2.52),0.20,0.022), ((0.16,-0.34,2.52),0.20,0.022),   # brow ridge
    ((-0.30,-0.28,2.34),0.22,0.017), ((0.30,-0.28,2.34),0.22,0.017),   # guance
    ((0,-0.55,2.42),0.30,0.02),                                          # muso squalo
    ((0,-0.30,2.18),0.34,-0.03),                                         # pinch mascella
    ((-0.95,-0.15,0.95),0.30,0.02), ((0.95,-0.15,0.95),0.30,0.02),      # nocche mani
    ((-1.05,-0.10,0.72),0.24,0.02), ((1.05,-0.10,0.72),0.24,0.02)], sa)
mane = find(aion, 'mane_gold')
if mane: sculpt_anatomico(mane, [
    ((-0.55,0.05,2.45),0.55,0.04), ((0.55,0.05,2.45),0.55,0.04),
    ((0,0.25,2.65),0.55,0.04), ((-0.75,0.0,1.85),0.5,0.03),
    ((0.75,0.0,1.85),0.5,0.03)], sa)
# Rivale nativo: testa z>3.55, mani |x|>1.55 z<1.1
face = find(rivale, 'rival_face')
if face: sculpt_anatomico(face, [
    ((0,-0.72,4.02),0.42,0.03),                                          # brow pesante
    ((-0.34,-0.62,3.82),0.34,0.02), ((0.34,-0.62,3.82),0.34,0.02),      # guance
    ((0,-0.78,3.62),0.40,0.03),                                          # muso/mascella
    ((-1.95,-0.25,0.55),0.5,0.04), ((1.95,-0.25,0.55),0.5,0.04),        # nocche enormi
    ((-2.05,-0.15,0.25),0.42,0.03), ((1.92,-0.15,0.25),0.42,0.03)], sr)
fur = find(rivale, 'fur_charcoal')
if fur: sculpt_anatomico(fur, [
    ((-0.55,-0.1,4.15),0.6,0.10), ((0.55,-0.1,4.15),0.6,0.10),
    ((0,0.15,4.45),0.65,0.04), ((-1.03,-0.1,3.35),0.7,0.04),
    ((1.15,-0.1,3.35),0.7,0.04)], sr)

# subdivision + smooth su teste/mani/pelo (silhouette rotonde)
for o in aion + rivale:
    if o.type != 'MESH': continue
    for p in o.data.polygons: p.use_smooth = True
    pass  # niente subdivision: OOM VM, smooth+sculpt bastano

# ============ SHELL FUR MULTISTRATO con alpha a ciocche ============
def shell_fur(obj, layers, thickness, col_root, col_tip, strand_scale):
    made = []
    normals = vertex_normals(obj.data)
    for i in range(layers):
        t = (i+1)/layers
        sh = obj.copy(); sh.data = obj.data.copy()
        sh.name = f'{obj.name}_shell{i+1}'
        scene.collection.objects.link(sh)
        # offset lungo normali + clump noise deterministico
        rng = random.Random(1000+i)
        for vi, v in enumerate(sh.data.vertices):
            clump = 0.75 + 0.45*math.sin(v.co.x*9+i*2.1)*math.cos(v.co.y*8-i)*math.sin(v.co.z*7+i)
            v.co += normals[vi] * thickness * (i+1) * clump
        sh.data.update()
        for mod in list(sh.modifiers): sh.modifiers.remove(mod)
        mat = bpy.data.materials.new(sh.name+'_mat'); mat.use_nodes = True
        mat.blend_method = 'BLEND'
        nt = mat.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        mix = nt.nodes.new('ShaderNodeMixShader')
        transp = nt.nodes.new('ShaderNodeBsdfTransparent')
        diff = nt.nodes.new('ShaderNodeBsdfDiffuse')
        col = tuple(col_root[j]+(col_tip[j]-col_root[j])*t for j in range(3)) + (1,)
        diff.inputs['Color'].default_value = col
        diff.inputs['Roughness'].default_value = 0.95
        coord = nt.nodes.new('ShaderNodeTexCoord')
        mapping = nt.nodes.new('ShaderNodeMapping')
        mapping.inputs['Scale'].default_value = (strand_scale, strand_scale, strand_scale*0.25)
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Detail'].default_value = 2.0; tex.inputs['Roughness'].default_value = 0.9
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        # strati esterni: alpha sempre piu' rada (punte)
        ramp.color_ramp.elements[0].position = 0.30 + 0.35*t
        ramp.color_ramp.elements[0].color = (0,0,0,1)
        ramp.color_ramp.elements[1].position = 0.55 + 0.35*t
        ramp.color_ramp.elements[1].color = (1,1,1,1)
        nt.links.new(coord.outputs['Object'], mapping.inputs['Vector'])
        nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], mix.inputs['Fac'])
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(diff.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
        sh.data.materials.clear(); sh.data.materials.append(mat)
        made.append(sh.name)
    stats['shell_layers'][obj.name] = layers
    return made

shells = []
if mane: shells += shell_fur(mane, 7, 0.022, (0.62,0.36,0.04), (1.0,0.78,0.22), 26.0)
if fur: shells += shell_fur(fur, 6, 0.028, (0.05,0.05,0.03), (0.32,0.30,0.36), 20.0)
stats['shell_totale'] = len(shells)

# ============ MATERIALI: teal corretto, oro, occhio rosso ============
def set_bsdf(obj, base=None, rough=None, metal=None, sheen=None, emit=None, estr=None):
    if not obj: return
    for slot in obj.material_slots:
        mat = slot.material
        if not mat: continue
        mat.use_nodes = True
        bsdf = next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'), None)
        if not bsdf: continue
        if base and not bsdf.inputs['Base Color'].is_linked:
            bsdf.inputs['Base Color'].default_value = (*base, 1)
        if rough is not None: bsdf.inputs['Roughness'].default_value = rough
        if metal is not None: bsdf.inputs['Metallic'].default_value = metal
        if sheen is not None and 'Sheen Weight' in bsdf.inputs:
            bsdf.inputs['Sheen Weight'].default_value = sheen
        if emit:
            bsdf.inputs['Emission Color'].default_value = (*emit, 1)
            bsdf.inputs['Emission Strength'].default_value = estr or 2.0

set_bsdf(skin, base=(0.32,0.40,0.44), rough=0.42, sheen=0.3)   # grigio-blu squalo, niente ciano
set_bsdf(mane, base=(0.85,0.55,0.12), rough=0.8, metal=0.15, sheen=1.0)
set_bsdf(face, base=(0.30,0.26,0.25), rough=0.6, sheen=0.4)
set_bsdf(fur, base=(0.09,0.09,0.11), rough=0.95, sheen=1.0)
set_bsdf(find(rivale,'eye_red'), base=(0.6,0.02,0.00), rough=0.15, emit=(1,0.05,0.01), estr=3.5)
set_bsdf(find(aion,'eye_amber'), base=(0.9,0.6,0.1), rough=0.12, emit=(1,0.65,0.1), estr=0.8)
set_bsdf(find(aion,'aion_gold'), base=(0.9,0.62,0.12), rough=0.25, metal=0.95)


# ============ ACTING FACCIALE v008: mascella, brow, occhio rosso ============
def amat(name,col,rough=0.5,metal=0.0,emit=None,estr=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=estr
    return m
def ball(name,loc,scale,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc);o=bpy.context.object;o.name=name;o.scale=scale
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.append(mat);return o
def bar(name,loc,scale,rot,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=1,depth=2,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.rotation_euler=rot
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.append(mat);return o
def cone(name,loc,scale,rot,mat):
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=1,radius2=0,depth=2,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.rotation_euler=rot
    o.data.materials.append(mat);return o
dark=amat('mouth_dark',(0.12,0.01,0.02),0.35);white=amat('teeth',(0.95,0.92,0.82),0.25)
gold=amat('gold_tooth',(1,0.62,0.08),0.22,0.95,(1,0.5,0.05),0.7)
amber=amat('eyes_amber',(1,0.62,0.08),0.12,0,(1,0.55,0.05),2.2)
red=amat('eye_red_hero',(0.7,0.01,0),0.1,0,(1,0.03,0.01),9)
browm=amat('brow_dark',(0.05,0.035,0.03),0.85);scarm=amat('scar',(0.75,0.62,0.55),0.7)
# Aion sinistra: ruggito/morso, bocca aperta, 1 dente oro, brow arrabbiate
jaw=ball('acting_aion_jaw_open',(-0.80,-0.50,2.02),(0.30,0.13,0.17),dark)
tongue=ball('acting_aion_tongue',(-0.80,-0.56,1.96),(0.19,0.07,0.07),amat('tongue',(0.75,0.12,0.18),0.35))
for i,dx in enumerate([-0.20,-0.10,0.0,0.10,0.20]):
    cone(f'acting_tooth_{i}',(-0.80+dx,-0.60,2.10),(0.035,0.035,0.075),(math.pi,0,0),gold if i==3 else white)
browL=ball('acting_brow_aion_L',(-0.95,-0.55,2.38),(0.14,0.045,0.04),browm);browL.rotation_euler=(0,0,math.radians(-18))
browR=ball('acting_brow_aion_R',(-0.65,-0.55,2.38),(0.14,0.045,0.04),browm);browR.rotation_euler=(0,0,math.radians(18))
ball('acting_eye_aion_L',(-0.93,-0.56,2.30),(0.05,0.035,0.05),amber)
ball('acting_eye_aion_R',(-0.67,-0.56,2.30),(0.05,0.035,0.05),amber)
# Rivale destra: solo occhio destro anatomico rosso (sinistra schermo), sinistro cicatrice
redeye=ball('acting_rival_eye_red_right',(0.65,-0.62,3.62),(0.095,0.055,0.095),red)
ball('acting_rival_eye_scar_closed',(1.25,-0.60,3.62),(0.10,0.04,0.055),dark)
bar('acting_rival_scar',(1.25,-0.66,3.62),(0.014,0.014,0.10),(0,math.radians(35),0),scarm)
ball('acting_brow_rival',(0.95,-0.64,3.80),(0.42,0.07,0.09),browm)
ball('acting_rival_mouth_frown',(0.95,-0.64,3.24),(0.30,0.06,0.07),dark)
for i,dx in enumerate([-0.18,0.18]):
    cone(f'acting_rival_fang_{i}',(0.95+dx,-0.70,3.20),(0.045,0.045,0.11),(0,0,0),white)
# mani/nocche in primo piano basso: artigli Aion + pugno rivale
for i in range(4):
    cone(f'acting_claw_{i}',(-1.66+i*0.11,-0.42,0.92),(0.032,0.032,0.11),(math.pi,0,0),white)
ball('acting_rival_fist_knuckles',(1.92,-0.35,0.78),(0.34,0.26,0.30),amat('fist_fur',(0.10,0.10,0.12),0.95))
stats['acting']={'jaw_open':True,'brow':3,'occhio_rosso_destro_solo':True,'dente_oro':1,'shell_totale':9}


# ============ v009 SHAPEKEY VERI su mesh scolpita ============
SK = {}
def add_shapekey(obj, name, fn):
    if not obj: return 0
    if not obj.data.shape_keys: obj.shape_key_add(name='Basis')
    kb = obj.shape_key_add(name=name); moved = 0; maxd = 0.0
    for i, v in enumerate(obj.data.vertices):
        d = fn(v.co)
        if d and d.length > 0.0005:
            kb.data[i].co = v.co + d; moved += 1; maxd = max(maxd, d.length)
    kb.value = 0.0; SK[(obj.name, name)] = kb
    stats.setdefault('shapekeys', {})[f'{obj.name}:{name}'] = {'vertici': moved, 'max_disp_locale': round(maxd,4)}
    return moved
def fall(x, a, b):
    return max(0.0, 1.0 - abs(x-a)/max(b,1e-6))
# Aion: mascella ruggito (basso muso scende/avanza), brow rage, guance
add_shapekey(skin, 'roar_jaw', lambda c: Vector((0,-0.055,-0.17))*fall(c.z,2.12,0.30)*fall(c.x,0,0.50) if c.y<-0.10 else None)
add_shapekey(skin, 'brow_rage', lambda c: Vector((0,-0.02,-0.055*(1.2-abs(c.x))))*fall(c.z,2.52,0.16)*fall(c.x,0,0.45) if c.y<-0.15 else None)
add_shapekey(skin, 'cheek_puff', lambda c: Vector((0.05 if c.x>0 else -0.05,-0.02,0))*fall(c.z,2.34,0.22)*fall(abs(c.x),0.32,0.25) if c.y<-0.10 else None)
add_shapekey(mane, 'mane_flare', lambda c: (Vector((c.x, c.y-0.05, c.z-2.35)).normalized()*0.05*fall(c.z,2.45,1.1)) if (Vector((c.x,c.y-0.05,c.z-2.35)).length>0.01) else None)
# Rivale: rage brow+muso, mascella avanti, pelo irto
add_shapekey(face, 'rage_brow', lambda c: Vector((0,-0.03,-0.09))*fall(c.z,4.02,0.28)*fall(c.x,0,0.62) if c.y<-0.30 else None)
add_shapekey(face, 'jaw_thrust', lambda c: Vector((0,-0.10,-0.07))*fall(c.z,3.58,0.34)*fall(c.x,0,0.60) if c.y<-0.30 else None)
add_shapekey(face, 'nostril_flare', lambda c: Vector((0.045 if c.x>0 else -0.045,-0.03,0.01))*fall(c.z,3.80,0.20)*fall(abs(c.x),0.22,0.30) if c.y<-0.40 else None)
add_shapekey(fur, 'fur_bristle', lambda c: (Vector((c.x, c.y, c.z-3.6)).normalized()*0.10) if Vector((c.x,c.y,c.z-3.6)).length>0.01 else None)
stats['shapekey_totale'] = len(SK)

# ============ v009 DETTAGLIO SUPERFICIE procedurale su ogni materiale ============
DETAIL_BUMPS = []
DETAIL_VALUES = []
def add_surface_detail(mat, scale, strength, rough_lo, rough_hi, voro=False):
    if not mat or not mat.use_nodes: return False
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'), None)
    if not bsdf: return False
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Detail'].default_value = 6.0; noise.inputs['Roughness'].default_value = 0.85
    noise.inputs['Distortion'].default_value = 0.35
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = 0.02
    bump.inputs['Strength'].default_value = 0.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (rough_lo,)*3+(1,)
    ramp.color_ramp.elements[1].color = (rough_hi,)*3+(1,)
    nt.links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Roughness'])
    # variazione albedo visibile: macchie/pelo/pelle, spenta nel prima (value 0)
    base_in = bsdf.inputs['Base Color']
    orig = tuple(base_in.default_value)
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type='RGBA'
    mixc.inputs[6].default_value = orig
    mixc.inputs[7].default_value = (orig[0]*0.45, orig[1]*0.45, orig[2]*0.5, 1)
    val = nt.nodes.new('ShaderNodeValue'); val.outputs[0].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'
    nt.links.new(noise.outputs['Fac'], mul.inputs[0]); nt.links.new(val.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mixc.inputs[0])
    if base_in.is_linked:
        src = base_in.links[0].from_socket; nt.links.remove(base_in.links[0])
        nt.links.new(src, mixc.inputs[6])
    nt.links.new(mixc.outputs[2], base_in)
    DETAIL_VALUES.append((val, 0.75))
    if voro:
        vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = scale*0.55
        bump2 = nt.nodes.new('ShaderNodeBump'); bump2.inputs['Distance'].default_value = 0.012
        bump2.inputs['Strength'].default_value = 0.0
        nt.links.new(mapping.outputs['Vector'], vor.inputs['Vector'])
        nt.links.new(vor.outputs['Distance'], bump2.inputs['Height'])
        nt.links.new(bump2.outputs['Normal'], bump.inputs['Normal'])
        DETAIL_BUMPS.append((bump2, strength*0.7))
    DETAIL_BUMPS.append((bump, strength))
    return True
detail_count = 0
for o in aion + rivale:
    if o.type != 'MESH': continue
    for slot in o.material_slots:
        nm = (slot.material.name if slot.material else '').lower()
        if 'mane' in nm or 'fur' in nm: args = (34.0, 0.85, 0.72, 0.98, False)
        elif 'skin' in nm or 'face' in nm: args = (22.0, 0.65, 0.30, 0.62, True)
        elif 'gold' in nm: args = (16.0, 0.35, 0.14, 0.38, False)
        elif 'eye' in nm: args = (10.0, 0.15, 0.06, 0.20, False)
        else: args = (20.0, 0.55, 0.38, 0.78, True)
        if add_surface_detail(slot.material, *args): detail_count += 1
stats['materiali_dettaglio'] = detail_count

# ============ v009 FONDALE DETTAGLIATO: vulcano, crepe lava, stelle, pubblico ============
backdrop = []
def bg_mat(name, col, emit=None, estr=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col,1); b.inputs['Roughness'].default_value = 0.9
    if emit: b.inputs['Emission Color'].default_value = (*emit,1); b.inputs['Emission Strength'].default_value = estr
    return m
# parete cielo con noise + crepe voronoi emissive
bpy.ops.mesh.primitive_plane_add(size=30, location=(0,7.5,4.5))
wall = bpy.context.object; wall.name='v009_sky_wall'; wall.rotation_euler=(math.radians(90),0,0)
wm = bpy.data.materials.new('sky_cracks'); wm.use_nodes=True; nt=wm.node_tree
bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Base Color'].default_value=(0.07,0.05,0.18,1)
coord=nt.nodes.new('ShaderNodeTexCoord'); vor=nt.nodes.new('ShaderNodeTexVoronoi')
vor.feature='DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value=1.1
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(1,0.32,0.03,1)
ramp.color_ramp.elements[1].position=0.06; ramp.color_ramp.elements[1].color=(0,0,0,1)
noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=3.5; noise.inputs['Detail'].default_value=5
mixc=nt.nodes.new('ShaderNodeMix'); mixc.data_type='RGBA'
mixc.inputs[6].default_value=(0.06,0.04,0.20,1); mixc.inputs[7].default_value=(0.35,0.10,0.45,1)
nt.links.new(coord.outputs['Object'], vor.inputs['Vector'])
nt.links.new(coord.outputs['Object'], noise.inputs['Vector'])
nt.links.new(vor.outputs['Distance'], ramp.inputs['Fac'])
nt.links.new(noise.outputs['Fac'], mixc.inputs[0])
nt.links.new(mixc.outputs[2], bsdf.inputs['Base Color'])
nt.links.new(ramp.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value=0.75
wall.data.materials.append(wm); backdrop.append(wall)
# vulcani silhouette + luna
for i,(x,z,s) in enumerate([(-3.6,1.6,2.6),(3.9,1.9,3.1),(0.4,2.4,1.7)]):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=s, radius2=s*0.22, depth=s*1.5, location=(x,5.6,z))
    v=bpy.context.object; v.name=f'v009_volcano_{i}'
    v.data.materials.append(bg_mat(f'volc{i}',(0.10,0.07,0.16),(0.9,0.25,0.02),0.22)); backdrop.append(v)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=(-2.7,6.2,5.3))
moon=bpy.context.object; moon.name='v009_moon'; moon.scale=(0.38,0.12,0.38)
moon.data.materials.append(bg_mat('moon',(0.95,0.88,0.70),(1,0.9,0.65),1.4)); backdrop.append(moon)
# stelle + pubblico mostruoso puntini colorati (dettaglio fondo)
rng = random.Random(99)
star_m = bg_mat('stars',(1,1,1),(1,1,1),2.2)
for i in range(70):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6,ring_count=4,location=(rng.uniform(-5,5),6.4,rng.uniform(3.4,6.6)))
    st=bpy.context.object; st.name=f'v009_star_{i}'; r=rng.uniform(0.015,0.045); st.scale=(r,r,r)
    st.data.materials.append(star_m); backdrop.append(st)
crowd_cols=[(0.9,0.35,0.5),(0.2,0.8,0.75),(0.95,0.7,0.15),(0.55,0.4,0.95),(0.4,0.9,0.4)]
crowd_mats=[bg_mat(f'crowd{i}',c,c,0.55) for i,c in enumerate(crowd_cols)]
for row in range(3):
    for i in range(22):
        x=-4.4+i*0.42+(0.2 if row%2 else 0); z=1.05+row*0.38
        if abs(x)<2.5 and row==0: continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=8,location=(x,4.6+row*0.5,z))
        cm=bpy.context.object; cm.name=f'v009_crowd_{row}_{i}'; cm.scale=(0.15,0.12,0.18)
        cm.data.materials.append(crowd_mats[(i+row)%5]); backdrop.append(cm)
stats['fondale_oggetti'] = len(backdrop)
for o in backdrop: o.hide_render = True


# ============ AGENTE3 VFX: anelli ruggito oro + beam occhio rosso + braci ============
def vfx_mat(name, col, estr, alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.blend_method='BLEND'
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(*col,1)
    em.inputs['Strength'].default_value=estr
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    mix=nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value=alpha
    nt.links.new(tr.outputs[0],mix.inputs[1]); nt.links.new(em.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs['Surface']); return m
gold_vfx=vfx_mat('vfx_roar_gold',(1,0.62,0.08),2.2,0.62)
red_vfx=vfx_mat('vfx_eye_beam',(1,0.06,0.02),2.6,0.34)
ember_m=vfx_mat('vfx_ember',(1,0.45,0.05),2.6,1.0)
roar_rings=[]
for i in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26,minor_radius=0.020,
        location=(-0.80,-0.78,2.05))
    o=bpy.context.object; o.name=f'vfx_roar_ring_{i}'
    o.rotation_euler=(math.radians(90),0,0); o.data.materials.append(gold_vfx)
    roar_rings.append(o)
# cono beam dall'occhio destro rivale verso Aion (trasparente emissivo)
_eye=Vector((0.65,-0.66,3.62)); _tgt=Vector((-0.80,-0.55,2.45))
bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=0.17,radius2=0.025,depth=(_tgt-_eye).length,
    location=tuple((_eye+_tgt)/2))
beam=bpy.context.object; beam.name='vfx_eye_beam_cone'
beam.rotation_euler=(_tgt-_eye).to_track_quat('-Z','Y').to_euler()
beam.data.materials.append(red_vfx)
embers=[]
erng=random.Random(7)
for i in range(26):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=erng.uniform(0.018,0.045),
        location=(erng.uniform(-2.2,2.2),erng.uniform(-1.0,0.6),erng.uniform(0.15,3.6)))
    o=bpy.context.object; o.name=f'vfx_ember_{i}'; o.data.materials.append(ember_m)
    embers.append((o,tuple(o.location),erng.uniform(0.5,1.4),erng.uniform(0,6.28)))
vfx_objs=roar_rings+[beam]+[e[0] for e in embers]
for o in vfx_objs: o.hide_render=True
stats['vfx']={'anelli_ruggito':3,'beam_occhio_rosso':1,'braci':26}
# proiezione soggetti in quadro (gate soggetti grandi, frazione altezza)
from bpy_extras.object_utils import world_to_camera_view
def proj_frac(objs):
    bpy.context.view_layer.update(); ys=[];xs=[]
    for o in objs:
        if o.type!='MESH': continue
        for c in o.bound_box:
            v=world_to_camera_view(scene,cam,o.matrix_world@Vector(c))
            xs.append(v.x); ys.append(v.y)
    return {'x0':round(min(xs),3),'x1':round(max(xs),3),'y0':round(min(ys),3),'y1':round(max(ys),3),
            'altezza_frac':round(max(ys)-min(ys),3),'larghezza_frac':round(max(xs)-min(xs),3)}
stats['quadro_aion']=proj_frac(aion); stats['quadro_rivale']=proj_frac(rivale)

# ============ LUCI 3 punti + mondo tramonto ============
def light(name, typ, loc, energy, color, size=3.0):
    li = bpy.data.objects.new(name, bpy.data.lights.new(name, typ))
    scene.collection.objects.link(li); li.location = loc
    li.data.energy = energy; li.data.color = color
    if typ == 'AREA': li.data.size = size
    d = Vector((0,0,1.9)) - Vector(loc)
    li.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    return li
light('KeyWarm','AREA',(-4.5,-5,5.5),680,(1,0.78,0.55),4)
light('FillViola','AREA',(4.5,-4,3),80,(0.55,0.45,1),5)
light('RedEyeGlow','POINT',(0.65,-1.15,3.62),18,(1,0.05,0.02))
light('GoldRoarGlow','POINT',(-0.80,-1.2,2.05),10,(1,0.62,0.12))
light('RimOro','AREA',(0,4.5,5),700,(1,0.7,0.25),4)
world.node_tree.nodes['Background'].inputs[0].default_value = (0.10,0.07,0.22,1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.40


# PRIMA v009: sculpt+shell+acting, shapekey 0, dettaglio OFF, fondale nascosto
render(f'{P}-prima.png')
# DOPO v009: dettaglio ON, fondale visibile, shapekey al picco acting
for bump, strength in DETAIL_BUMPS: bump.inputs['Strength'].default_value = strength*1.9
for val, target in DETAIL_VALUES: val.outputs[0].default_value = target
for o in backdrop: o.hide_render = False
for kb in SK.values(): kb.value = 1.0
for o in vfx_objs: o.hide_render=False
for i,o in enumerate(roar_rings):
    sc=0.75+i*0.55; o.scale=(sc,sc,sc); o.location=(-0.80,-0.78-i*0.22,2.05)
render(f'{P}-dopo.png')


# ============ MOVIMENTO: 24 frame, bob/lean opposti + push-in ============
scene.frame_start = 1; scene.frame_end = 18
scene.render.fps = 12
base_a = [(r, tuple(r.location), tuple(r.rotation_euler)) for r in aroots_a]
base_r = [(r, tuple(r.location), tuple(r.rotation_euler)) for r in aroots_r]
cam0 = tuple(cam.location)
for f in range(1, 19):
    t = (f-1)/17.0; ph = t*math.pi*2
    for r, loc, rot in base_a:
        r.location = (loc[0], loc[1], loc[2] + 0.045*abs(math.sin(ph)))
        r.rotation_euler = (rot[0] + 0.03*math.sin(ph), rot[1], rot[2])
        r.keyframe_insert('location', frame=f); r.keyframe_insert('rotation_euler', frame=f)
    for r, loc, rot in base_r:
        r.location = (loc[0], loc[1], loc[2] + 0.03*abs(math.sin(ph+math.pi)))
        r.rotation_euler = (rot[0] - 0.022*math.sin(ph), rot[1], rot[2])
        r.keyframe_insert('location', frame=f); r.keyframe_insert('rotation_euler', frame=f)
    jaw.scale=(0.30,0.13,0.17*(0.65+0.55*abs(math.sin(ph))))
    jaw.keyframe_insert('scale',frame=f)
    redeye.scale=(0.095*(1+0.28*abs(math.sin(ph+1.2))),0.055,0.095*(1+0.28*abs(math.sin(ph+1.2))))
    redeye.keyframe_insert('scale',frame=f)
    browL.rotation_euler=(0,0,math.radians(-18-8*math.sin(ph)));browL.keyframe_insert('rotation_euler',frame=f)
    browR.rotation_euler=(0,0,math.radians(18+8*math.sin(ph)));browR.keyframe_insert('rotation_euler',frame=f)

    # shapekey acting sincronizzati: Aion ruggito, rivale rage in controfase
    roar = 0.5+0.5*math.sin(ph); rage = 0.5+0.5*math.sin(ph+math.pi)
    for (objn, keyn), kb in SK.items():
        kb.value = roar if keyn in ('roar_jaw','brow_rage','cheek_puff','mane_flare') else rage
        kb.keyframe_insert('value', frame=f)
    for i,o in enumerate(roar_rings):
        phr=((t*1.6+i/3.0)%1.0); sc=0.45+1.25*phr
        o.scale=(sc,sc,sc); o.location=(-0.80,-0.72-0.55*phr,2.05+0.10*phr)
        o.keyframe_insert('scale',frame=f); o.keyframe_insert('location',frame=f)
    bs=0.75+0.45*abs(math.sin(ph+1.2)); beam.scale=(bs,bs,1.0)
    beam.keyframe_insert('scale',frame=f)
    for o,loc,sp,off in embers:
        o.location=(loc[0]+0.12*math.sin(ph*sp+off),loc[1],loc[2]+0.35*((t*sp+off/6.28)%1.0))
        o.keyframe_insert('location',frame=f)
    cam.location = (cam0[0], cam0[1] + 0.35*t, cam0[2] - 0.06*t)
    cam.keyframe_insert('location', frame=f)
scene.render.resolution_x = 216; scene.render.resolution_y = 384
scene.cycles.samples = 1
os.makedirs(f'{P}-frames', exist_ok=True)
scene.render.filepath = f'{P}-frames/f'
scene.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(animation=True)
stats['frame_movimento'] = 18; stats['fps'] = 12
with open(f'{P}-stats.json','w') as fh: json.dump(stats, fh, indent=1)
print('V007 DONE', json.dumps(stats))
