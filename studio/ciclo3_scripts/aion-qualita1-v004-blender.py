# AION lookdev v004 - Blender Cycles CPU, frame leggero 540x960 shot2
# Spec: aion-qualita1-lookdev-spec.json (materiali, shell fur 3 layer, luci)
import bpy, os, math, json, colorsys
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/aion-agente1-c2-{name}-v003.glb')
    new = [o for o in bpy.data.objects if o not in before]
    return new, [o for o in new if o.parent is None]

def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            vs = list(o.data.vertices); step = max(1, len(vs)//3000)
            pts += [o.matrix_world @ v.co for v in vs[::step]]
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])

arena, _ = imp('arena')

def place(name, target_h, x, y, rotz=0.0):
    objs, roots = imp(name)
    mn, mx = bbox(objs); s = target_h/(mx[2]-mn[2])
    for r in roots:
        r.scale = tuple(r.scale[i]*s for i in range(3)); r.rotation_euler[2] += rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    d = (x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, -mn[2])
    for r in roots: r.location = tuple(r.location[i]+d[i] for i in range(3))
    bpy.context.view_layer.update()
    print(name, 'bbox', [[round(v,2) for v in b] for b in bbox(objs)], flush=True)
    return objs

# soggetti rientrati: corregge crop destro rivale noto in spec
aion = place('aion', 2.6, -2.0, 0.0, 0.35)
rivale = place('rivale', 4.2, 2.05, 0.4, -0.35)
mega, mroots = imp('megalodonte')
mn, mx = bbox(mega)
for r in mroots:
    r.scale = tuple(r.scale[i]*0.42 for i in range(3)); r.rotation_euler[2] += 1.35
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for r in mroots:
    r.location = (r.location[0]+(-6.5-(mn[0]+mx[0])/2),
                  r.location[1]+(-13.5-(mn[1]+mx[1])/2), r.location[2]+(-0.7-mn[2]))

# ---- materiali v004 ----
def principled(mat):
    if not mat or not mat.use_nodes: return None
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)

def adjust_color(mat, mode):
    p = principled(mat)
    if not p: return
    c = p.inputs['Base Color'].default_value
    h, s, v = colorsys.rgb_to_hsv(c[0], c[1], c[2])
    if mode == 'aion' and 0.42 < h < 0.62 and s > 0.25:      # teal -22% sat
        h, s = h-0.015, s*0.78
    if 0.05 < h < 0.18 and s > 0.3:                          # oro +22% sat +10% val
        s, v = min(1, s*1.22), min(1, v*1.10)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    if not p.inputs['Base Color'].is_linked:
        p.inputs['Base Color'].default_value = (r, g, b, 1)

def add_bump(mat, strength=0.18, scale=18.0):
    p = principled(mat)
    if not p or p.inputs['Normal'].is_linked: return
    nt = mat.node_tree
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.02
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])

def set_mat(objs, mode, rough, bump=0.0):
    seen = set()
    for o in objs:
        if o.type != 'MESH': continue
        for slot in o.material_slots:
            m = slot.material
            if not m or m.name in seen: continue
            seen.add(m.name); adjust_color(m, mode)
            p = principled(m)
            if p:
                p.inputs['Roughness'].default_value = rough
                if 'Subsurface Weight' in p.inputs and mode == 'aion':
                    p.inputs['Subsurface Weight'].default_value = 0.35  # SSS finta/wrap
            if bump: add_bump(m, bump)
    print('MATERIALI', mode, sorted(seen), flush=True)

set_mat(aion, 'aion', 0.55, bump=0.18)       # pelle roughness .55 + bump scaglie
set_mat(rivale, 'rivale', 0.92, bump=0.10)   # pelo roughness .92
set_mat(arena, 'arena', 0.85)                # pietra .85
for m in bpy.data.materials:                 # oro metallico / lava / occhio rosso
    p = principled(m); n = m.name.lower()
    if not p: continue
    if 'gold' in n or 'oro' in n:
        p.inputs['Metallic'].default_value = 0.85; p.inputs['Roughness'].default_value = 0.32
    if 'lava' in n and 'Emission Strength' in p.inputs:
        p.inputs['Emission Strength'].default_value = 1.6
    if 'eye' in n or 'occhio' in n:
        c = p.inputs['Base Color'].default_value
        if c[0] > 0.4 and c[0] > c[1]*1.5 and 'Emission Strength' in p.inputs:
            p.inputs['Emission Strength'].default_value = 2.0  # solo destro rosso (identita a monte)

# ---- shell fur: solidify su oggetti criniera/pelo (fallback: materiale oro/scuri) ----
def shell_fur(objs, keys, offsets, alphas, label):
    targets = [o for o in objs if o.type == 'MESH' and
               any(k in o.name.lower() for k in keys)]
    if not targets:
        targets = [o for o in objs if o.type == 'MESH' and o.material_slots and
                   any(k in (s.material.name.lower() if s.material else '') for s in o.material_slots for k in keys)]
    made = 0
    for o in targets[:14]:
        for off, alpha in zip(offsets, alphas):
            dup = o.copy(); dup.data = o.data.copy(); dup.name = o.name + f'_shell{made}'
            scene.collection.objects.link(dup)
            mod = dup.modifiers.new('shell', 'SOLIDIFY'); mod.thickness = off*2; mod.offset = 1.0
            for slot in dup.material_slots:
                if slot.material:
                    slot.material = slot.material.copy()
                    slot.material.blend_method = 'BLEND'
                    p = principled(slot.material)
                    if p and 'Alpha' in p.inputs: p.inputs['Alpha'].default_value = alpha
            made += 1
    print('SHELL_FUR', label, 'target', len(targets), 'shell create', made, flush=True)
    return made

shell_a = shell_fur(aion, ['mane', 'criniera', 'hair', 'fur', 'gold', 'oro'],
                    [0.004, 0.008, 0.012], [0.55, 0.35, 0.18], 'aion 3 layer')
shell_r = shell_fur(rivale, ['fur', 'pelo', 'hair', 'mane'],
                    [0.006, 0.012], [0.45, 0.25], 'rivale 2 layer')

# ---- camera shot2 + luci v004 ----
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, -13.8, 3.2); cam.data.lens = 24
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
d = Vector((0.1, 0.2, 1.8)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def light(name, typ, loc, energy, color, target=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    if target:
        dd = Vector(target) - Vector(loc)
        o.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
    return o

light('KeyWarm3200K', 'SUN', (-8, -6, 14), 3.4, (1.0, 0.78, 0.55), (0, 0, 1.5))  # alto-sx
light('FillViolet', 'POINT', (0, -10, 1.2), 260, (0.45, 0.35, 0.95))            # basso cool
light('RimGoldMane', 'POINT', (-3.5, 5, 4.5), 700, (1.0, 0.72, 0.25))           # dietro criniera
light('RimRedRivale', 'POINT', (6, 5, 3.5), 320, (1.0, 0.18, 0.10))             # lato rivale
light('LavaRim', 'POINT', (0, 14, 4), 800, (1.0, 0.35, 0.08))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.04, 0.12, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.55

# compositor: bloom 0.16 (glare) + vignette leggera via lens distortion? solo glare, vignette in finishing
scene.use_nodes = True
nt = scene.node_tree; nt.nodes.clear()
rl = nt.nodes.new('CompositorNodeRLayers')
glare = nt.nodes.new('CompositorNodeGlare'); glare.glare_type = 'FOG_GLOW'
glare.threshold = 0.75; glare.mix = -0.68  # ~bloom 0.16
comp = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl.outputs['Image'], glare.inputs['Image'])
nt.links.new(glare.outputs['Image'], comp.inputs['Image'])

scene.render.engine = 'CYCLES'; scene.cycles.samples = 6; scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.render.resolution_x = 540; scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'

from bpy_extras.object_utils import world_to_camera_view as w2c
bpy.context.view_layer.update()
boxes = {}
for nome, objs in [('aion', aion), ('rivale', rivale)]:
    mn, mx = bbox(objs); pts = []
    for x in (mn[0], mx[0]):
        for y in (mn[1], mx[1]):
            for z in (mn[2], mx[2]):
                c = w2c(scene, cam, Vector((x, y, z)))
                pts.append((c.x*540, (1-c.y)*960))
    boxes[nome] = [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)),
                   round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
ah = boxes['aion'][3]-boxes['aion'][1]; rh = boxes['rivale'][3]-boxes['rivale'][1]
gate = {'frame': '540x960', 'boxes': boxes, 'aion_h': ah, 'rivale_h': rh,
        'scale': round(rh/ah, 3), 'target': 1.615,
        'scale_pass': abs(rh/ah-1.615)/1.615 <= 0.15,
        'margini_ok': boxes['aion'][0] >= 0 and boxes['rivale'][2] <= 540,
        'shell_aion': shell_a, 'shell_rivale': shell_r}
gate['pass'] = gate['scale_pass'] and gate['margini_ok']
json.dump(gate, open(f'{YF}/aion-qualita1-v004-gate.json', 'w'), indent=2)
print('GATE', json.dumps(gate), flush=True)
scene.render.filepath = f'{YF}/aion-qualita1-v004-frame-shot2.png'
bpy.ops.render.render(write_still=True)
print('RENDER_OK v004', flush=True)
