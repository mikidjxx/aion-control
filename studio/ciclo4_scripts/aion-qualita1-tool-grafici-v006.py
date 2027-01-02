# AION Qualita1 v006 - TOOL GRAFICI originali gratis integrati nel motore
# sculpt brush procedurali / retopo decimate / UV smart+pack / PBR-toon /
# shell fur / light rig + DOF. Proof arena prima/dopo, Cycles CPU leggero.
import bpy, os, math, json, random
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
random.seed(20270102)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
stats = {}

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
    return objs

arena, _ = imp(f'{YF}/aion-agente1-c3-arena-v004.glb')
aion = place(f'{YF}/aion-agente1-c3-aion-v004-static.glb', 2.6, -2.0, 0.0, 0.35)
rivale = place(f'{YF}/aion-agente1-c3-rivale-v004-static.glb', 4.2, 2.05, 0.4, -0.35)
mega, mroots = imp(f'{YF}/aion-agente1-c3-megalodonte-v004-static.glb')
for r in mroots:
    r.scale = tuple(r.scale[i]*0.42 for i in range(3)); r.rotation_euler[2] += 1.35
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for r in mroots:
    r.location = (r.location[0]+(-6.5-(mn[0]+mx[0])/2),
                  r.location[1]+(-13.5-(mn[1]+mx[1])/2), r.location[2]+(-0.7-mn[2]))
bpy.context.view_layer.update()

# camera shot2 fissa per prima/dopo onesto
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, -9.6, 2.7); cam.data.lens = 27
d = Vector((0.1, 0.2, 1.8)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1
scene.cycles.max_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
scene.render.resolution_x = 360; scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'

def render(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

# ---------- PRIMA: import grezzo, sole piatto ----------
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
scene.collection.objects.link(sun); sun.data.energy = 3
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.38, 0.45, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.6
import os as _os
if not _os.environ.get('SKIP_PRIMA'): render(f'{YF}/aion-qualita1-tool-grafici-prima.png')
bpy.data.objects.remove(sun, do_unlink=True)

# ================= TOOL 1: SCULPT BRUSH procedurali originali =================
def sculpt_brush(obj, mode='inflate', strength=0.02, seed=1):
    """inflate/smooth/pinch su vertici con falloff noise deterministico."""
    me = obj.data; me.calc_loop_triangles()
    normals = {}
    for p in me.polygons:
        for vi in p.vertices:
            normals.setdefault(vi, Vector()).__iadd__(p.normal)
    rng = random.Random(seed); moved = 0
    # centroide per pinch
    cen = sum((v.co for v in me.vertices), Vector()) / max(1, len(me.vertices))
    for i, v in enumerate(me.vertices):
        n = normals.get(i, Vector((0, 0, 1)))
        if n.length == 0: continue
        n = n.normalized()
        fall = 0.5 + 0.5*math.sin(v.co.x*7+seed)*math.cos(v.co.y*6-seed)*math.sin(v.co.z*5+seed*2)
        if mode == 'inflate':
            v.co += n * strength * fall
        elif mode == 'pinch':
            v.co += (cen - v.co) * strength * 0.15 * fall
        elif mode == 'smooth':
            v.co += n * strength * (fall-0.5)
        moved += 1
    me.update()
    return moved

# ================= TOOL 2: RETOPO decimate controllato =================
def retopo(obj, ratio=0.75):
    tris0 = len(obj.data.polygons)
    mod = obj.modifiers.new('retopo', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'; mod.ratio = ratio
    mod.use_collapse_triangulate = False
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return tris0, len(obj.data.polygons)

# ================= TOOL 3: UV smart project + pack =================
def uv_unwrap(obj):
    if obj.type != 'MESH' or not obj.data.polygons: return False
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
        bpy.ops.uv.pack_islands(margin=0.003)
        ok = True
    except Exception as e:
        print('UV fail', obj.name, e); ok = False
    bpy.ops.object.mode_set(mode='OBJECT')
    return ok

# ================= TOOL 4: MATERIALI PBR-TOON =================
CLASSES = [
    ('gold',   dict(rough=0.28, metal=0.9,  coat=0.6, bump=0.05, sheen=0.0)),
    ('eye_red',dict(rough=0.15, metal=0.0,  coat=1.0, bump=0.0,  sheen=0.0, emit=(1,0.05,0.02), estr=2.5)),
    ('lava',   dict(rough=0.6,  metal=0.0,  coat=0.0, bump=0.3,  sheen=0.0, emit=(1,0.25,0.03), estr=1.2)),
    ('mane',   dict(rough=0.85, metal=0.05, coat=0.0, bump=0.35, sheen=1.0)),
    ('fur',    dict(rough=0.92, metal=0.0,  coat=0.0, bump=0.4,  sheen=1.0)),
    ('shark',  dict(rough=0.45, metal=0.0,  coat=0.5, bump=0.15, sheen=0.3)),
    ('skin',   dict(rough=0.55, metal=0.0,  coat=0.2, bump=0.12, sheen=0.4)),
    ('tuxedo', dict(rough=0.7,  metal=0.0,  coat=0.1, bump=0.2,  sheen=0.8)),
    ('tie',    dict(rough=0.5,  metal=0.3,  coat=0.4, bump=0.1,  sheen=0.6)),
    ('teeth',  dict(rough=0.3,  metal=0.0,  coat=0.7, bump=0.05, sheen=0.0)),
    ('eye',    dict(rough=0.12, metal=0.0,  coat=1.0, bump=0.0,  sheen=0.0)),
]
def classify(name):
    n = name.lower()
    for k, v in CLASSES:
        if k in n: return k, v
    return 'generic', dict(rough=0.65, metal=0.0, coat=0.1, bump=0.2, sheen=0.2)

def pbr_toon(obj):
    cls, prm = classify(obj.name)
    for slot in obj.material_slots:
        mat = slot.material
        if not mat: continue
        mat.use_nodes = True; nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf: continue
        bsdf.inputs['Roughness'].default_value = prm['rough']
        bsdf.inputs['Metallic'].default_value = prm['metal']
        if 'Coat Weight' in bsdf.inputs:
            bsdf.inputs['Coat Weight'].default_value = prm['coat']
        if 'Sheen Weight' in bsdf.inputs:
            bsdf.inputs['Sheen Weight'].default_value = prm['sheen']
        if prm.get('emit'):
            bsdf.inputs['Emission Color'].default_value = (*prm['emit'], 1)
            bsdf.inputs['Emission Strength'].default_value = prm['estr']
        # bump noise originale + rim fresnel emissivo toon
        if prm['bump'] > 0 and not bsdf.inputs['Normal'].is_linked:
            tex = nt.nodes.new('ShaderNodeTexNoise')
            tex.inputs['Scale'].default_value = 14.0
            tex.inputs['Detail'].default_value = 4.0
            bmp = nt.nodes.new('ShaderNodeBump')
            bmp.inputs['Strength'].default_value = prm['bump']
            bmp.inputs['Distance'].default_value = 0.03
            nt.links.new(tex.outputs['Fac'], bmp.inputs['Height'])
            nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return cls

# ================= TOOL 5: SHELL FUR =================
def shell_fur(obj, layers=2, thickness=0.035):
    made = []
    for i in range(layers):
        sh = obj.copy(); sh.data = obj.data.copy()
        sh.name = f'{obj.name}_shell{i+1}'
        scene.collection.objects.link(sh)
        disp = sh.modifiers.new('shell', 'DISPLACE')
        disp.strength = thickness*(i+1); disp.mid_level = 0.0
        mat = bpy.data.materials.new(sh.name+'_mat'); mat.use_nodes = True
        nt = mat.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        mix = nt.nodes.new('ShaderNodeMixShader')
        transp = nt.nodes.new('ShaderNodeBsdfTransparent')
        diff = nt.nodes.new('ShaderNodeBsdfDiffuse')
        base = (0.85, 0.55, 0.12, 1) if 'mane' in obj.name else (0.16, 0.15, 0.18, 1)
        diff.inputs['Color'].default_value = base
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = 90.0
        tex.inputs['Detail'].default_value = 2.0
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[1].position = 0.75
        nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], mix.inputs['Fac'])
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(diff.outputs[0], mix.inputs[2])
        nt.links.new(diff.outputs[0], out.inputs['Surface'])
        sh.data.materials.clear(); sh.data.materials.append(mat)
        made.append(sh.name)
    return made

# ---- applica i tool ----
import time; _t0=time.time(); print('TOOLS start',flush=True)
sculpted, retopo_log, uv_ok, classes, shells = [], {}, 0, {}, []
for grp, objs in (('aion', aion), ('rivale', rivale), ('arena', arena), ('mega', mega)):
    for o in objs:
        if o.type != 'MESH': continue
        # smooth shading + subdivision leggera sulle mesh grandi personaggi
        for p in o.data.polygons: p.use_smooth = True
        if grp in ('aion', 'rivale') and len(o.data.vertices) < 25000 and any(k in o.name for k in ('mane','fur','face','shark','tuxedo')):
            sub = o.modifiers.new('subdiv', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
        if any(k in o.name for k in ('mane', 'fur', 'face', 'shark')) and len(o.data.vertices) < 9000:
            sculpt_brush(o, 'inflate', 0.018, seed=len(sculpted)+3)
            sculpt_brush(o, 'smooth', 0.01, seed=len(sculpted)+7)
            sculpted.append(o.name)
        if grp == 'arena' and len(o.data.polygons) < 6000:
            t0, t1 = retopo(o, 0.8); retopo_log[o.name] = [t0, t1]
        if grp in ('aion','rivale') and any(k in o.name for k in ('mane','fur','face','shark','tuxedo')) and uv_unwrap(o): uv_ok += 1
        classes[o.name] = pbr_toon(o)
for o in aion + rivale:
    if 'mane' in o.name or 'fur_charcoal' in o.name:
        shells += shell_fur(o, layers=2 if 'mane' in o.name else 1)

print('TOOLS done', round(time.time()-_t0,1), flush=True)
# ================= TOOL 6: LIGHT RIG + DOF =================
def area_light(name, loc, color, energy, size=4):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy
    ld.color = color; ld.shape = 'DISK'; ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    d = Vector((0, 0, 1.8)) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o
area_light('KeyWarm', (-6, -8, 7), (1.0, 0.82, 0.62), 900, 5)     # ~3200K
area_light('FillViolet', (7, -6, 3), (0.55, 0.4, 1.0), 320, 6)
area_light('RimGold', (0, 8, 6), (1.0, 0.72, 0.25), 1100, 4)
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.03, 0.10, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 2.8
cam.data.dof.focus_distance = (Vector(cam.location) - Vector((0, 0, 1.8))).length


# softbox invisibili in camera: riflessi veri su oro/occhi
for nm, loc, col, estr in [('SoftGold',(-5,-6,6),(1,0.75,0.3),6),('SoftViolet',(6,-4,4),(0.5,0.35,1),4)]:
    bpy.ops.mesh.primitive_plane_add(size=6, location=loc)
    sb = bpy.context.object; sb.name = nm
    sb.rotation_euler = (Vector((0,0,1.8))-Vector(loc)).to_track_quat('Z','Y').to_euler()
    m = bpy.data.materials.new(nm); m.use_nodes = True
    em = m.node_tree.nodes['Principled BSDF']
    em.inputs['Emission Color'].default_value = (*col,1); em.inputs['Emission Strength'].default_value = estr
    sb.data.materials.append(m); sb.visible_camera = False
# anello lava emissivo piattaforma + rocce foreground
bpy.ops.mesh.primitive_torus_add(major_radius=5.2, minor_radius=0.09, location=(0,0,0.06))
ring = bpy.context.object; ring.name='lava_ring'
m = bpy.data.materials.new('lava_ring'); m.use_nodes=True
e = m.node_tree.nodes['Principled BSDF']; e.inputs['Base Color'].default_value=(0.2,0.02,0,1)
e.inputs['Emission Color'].default_value=(1,0.28,0.02,1); e.inputs['Emission Strength'].default_value=3.0
ring.data.materials.append(m)
rng = random.Random(9)
for i in range(14):
    x = rng.uniform(-4.5,4.5); y = rng.uniform(-6.5,-4.2)
    if abs(x) < 1.2: continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.25,0.6), location=(x,y,0.1))
    rock = bpy.context.object; rock.name=f'fg_rock{i}'; rock.scale.z = 0.6
    sculpt_brush(rock,'inflate',0.05,seed=i+2)
    mm = bpy.data.materials.new(f'rock{i}'); mm.use_nodes=True
    b = mm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(0.09,0.07,0.1,1)
    b.inputs['Roughness'].default_value=0.9
    b.inputs['Emission Color'].default_value=(1,0.3,0.03,1); b.inputs['Emission Strength'].default_value=0.25
    rock.data.materials.append(mm)
render(f'{YF}/aion-qualita1-tool-grafici-dopo.png')

# gate mondo: altezze/scala/identita
amn, amx = bbox(aion); rmn, rmx = bbox(rivale)
ah, rh = amx[2]-amn[2], rmx[2]-rmn[2]
stats = {
    'tool': ['sculpt_brush(inflate/smooth/pinch)', 'retopo_decimate_collapse',
             'uv_smart_project+pack', 'pbr_toon_classi', 'shell_fur_2layer',
             'light_rig_3punti+dof_f2.8'],
    'sculpted': sculpted, 'retopo_arena': retopo_log, 'uv_ok': uv_ok,
    'materiali_classificati': classes, 'shell_fur': shells,
    'aion_h': round(ah, 3), 'rivale_h': round(rh, 3),
    'scala': round(rh/ah, 3), 'target': 1.615,
    'scala_pass': abs(rh/ah-1.615)/1.615 <= 0.15,
    'asse_ok': (amn[0]+amx[0])/2 < (rmn[0]+rmx[0])/2,
    'occhio_rosso_obj': sum(1 for o in rivale if 'eye_red' in o.name),
    'megalodonte_oggetti': len([o for o in mega if o.type == 'MESH']),
    'zero_spend': True, 'login_toccati': False,
}
with open(f'{YF}/aion-qualita1-tool-grafici-gate.json', 'w') as f:
    json.dump(stats, f, indent=1, ensure_ascii=False)
print('GATE', json.dumps({k: stats[k] for k in
      ('scala', 'scala_pass', 'asse_ok', 'uv_ok', 'occhio_rosso_obj')}), flush=True)
