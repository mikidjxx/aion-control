# Agente1 ciclo3 v005 - cartoon 3D vero shot6: rig/skinning v003 + acting chest-beat,
# morph rage/roar, subdivision forme arrotondate, materiali/luci veri. Niente compositing.
# Correzione identita: occhio rosso destro anatomico = sinistra schermo (mirror mesh occhio/socket/cicatrice).
import bpy, os, math, json
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(fname):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/{fname}')
    return [o for o in bpy.data.objects if o not in before]

def bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type == 'MESH' and o.material_slots and o.material_slots[0].material:
            ev = o.evaluated_get(dg); vs = list(ev.data.vertices)
            step = max(1, len(vs)//3000)
            pts += [ev.matrix_world @ v.co for v in vs[::step]]
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])

arena = imp('aion-agente1-c3-arena-v004.glb')
rivale = imp('aion-agente1-c3-rivale-v004-static.glb')  # placeholder rimosso sotto
for o in rivale: bpy.data.objects.remove(o, do_unlink=True)
rivale = imp('aion-agente1-c2-rivale-v003.glb')  # rig/skinning vero
aion = imp('aion-agente1-c3-aion-v004-static.glb')
mega = imp('aion-agente1-c3-megalodonte-v004-static.glb')

# ---- correzione identita occhio: mirror X mesh occhio/socket/cicatrice ----
mirrored = []
for o in rivale:
    if o.type == 'MESH' and any(k in o.name for k in
            ('right_eye_red', 'left_eye_missing', 'scar_left')):
        for v in o.data.vertices: v.co.x *= -1
        o.data.flip_normals(); mirrored.append(o.name)
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks:
                for p in kb.data: p.co.x *= -1
print('EYE_MIRRORED', mirrored, flush=True)
_eye = bpy.data.objects['right_eye_red']
_c = sum((v.co for v in _eye.data.vertices), Vector())/len(_eye.data.vertices)
for v in _eye.data.vertices:
    v.co = _c + (v.co-_c)*1.15; v.co.y -= 0.03  # occhio leggibile in ECU, non puntino
if _eye.data.shape_keys:
    for kb in _eye.data.shape_keys.key_blocks:
        for pt in kb.data: pt.co = _c + (pt.co-_c)*1.15; pt.co.y -= 0.03

for o in rivale + aion:  # helper Icosphere senza materiale: mai in render/bbox
    if o.type == 'MESH' and not (o.material_slots and o.material_slots[0].material):
        o.hide_render = True; print('HELPER_HIDDEN', o.name, flush=True)
# ---- acting: azione chest_beat_roar picco + morph ----
arm = [o for o in rivale if o.type == 'ARMATURE'][0]
act = bpy.data.actions['chest_beat_roar_RivalRig']
arm.animation_data_create(); arm.animation_data.action = act
scene.frame_set(10)  # mani al petto, picco acting leggibile
morphs = {}
for o in rivale:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            if kb.name == 'rage': kb.value = 1.0; morphs[o.name] = 'rage=1'
            if kb.name == 'roar_open': kb.value = 0.75; morphs[o.name] = 'roar_open=0.75'
            if kb.name == 'blink_red_eye': kb.value = 0.0
bpy.context.view_layer.update()
print('ACTING', act.name, 'frame16', morphs, flush=True)

# ---- subdivision forme arrotondate (escludi crest/fang/occhio/cicatrice) ----
subdiv = 0
for o in rivale:  # Aion fuori quadro shot6: niente subdiv, risparmio RAM
    if o.type != 'MESH': continue
    if any(k in o.name.lower() for k in ('crest', 'fang', 'eye', 'scar', 'claw', 'tooth')):
        continue
    if len(o.data.vertices) < 200: continue  # solo forme grandi: RAM VM limitata
    for p in o.data.polygons: p.use_smooth = True
    mod = o.modifiers.new('subdiv_cartoon', 'SUBSURF')
    mod.levels = 1; mod.render_levels = 1; subdiv += 1
print('SUBDIV_MESH', subdiv, flush=True)

def place(objs, target_h, x, y, rotz=0.0):
    bpy.context.view_layer.update()
    mn, mx = bbox(objs); s = target_h/(mx[2]-mn[2])
    roots = [o for o in objs if o.parent is None]
    for r in roots:
        r.scale = tuple(r.scale[i]*s for i in range(3)); r.rotation_euler[2] += rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    d = (x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, -mn[2])
    for r in roots: r.location = tuple(r.location[i]+d[i] for i in range(3))
    bpy.context.view_layer.update()
    print('PLACE', x, y, 'bbox', [[round(v,2) for v in b] for b in bbox(objs)], flush=True)
    return objs

place(aion, 2.6, -2.2, 0.0, 0.35)
place(rivale, 4.2, 2.8, 1.4, -0.2)
bpy.context.view_layer.update(); mn, mx = bbox(mega)
roots = [o for o in mega if o.parent is None]
for r in roots:
    r.scale = tuple(r.scale[i]*0.5 for i in range(3)); r.rotation_euler[2] += 1.35
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for r in roots:
    r.location = (r.location[0]+(-6.5-(mn[0]+mx[0])/2),
                  r.location[1]+(-13.5-(mn[1]+mx[1])/2), r.location[2]+(-0.7-mn[2]))

# ---- materiali veri v004/v005 ----
def principled(mat):
    if not mat or not mat.use_nodes: return None
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)

def add_bump(mat, strength, scale):
    p = principled(mat)
    if not p or p.inputs['Normal'].is_linked: return
    nt = mat.node_tree
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 4.0
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.03
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])

eye_mats = []
for m in bpy.data.materials:
    p = principled(m); n = m.name.lower()
    if not p: continue
    if 'fur' in n or 'charcoal' in n:
        p.inputs['Roughness'].default_value = 0.92; add_bump(m, 0.25, 28.0)
    if 'chest' in n or 'face' in n or 'belly' in n:
        p.inputs['Roughness'].default_value = 0.65; add_bump(m, 0.12, 14.0)
        if 'Subsurface Weight' in p.inputs: p.inputs['Subsurface Weight'].default_value = 0.25
    if 'gold' in n or 'mane' in n:
        p.inputs['Metallic'].default_value = 0.85; p.inputs['Roughness'].default_value = 0.32
    if 'lava' in n and 'Emission Strength' in p.inputs:
        p.inputs['Emission Strength'].default_value = 1.6
    if n == 'rival_eye_red':
        eye_mats.append(m)
        if 'Emission Color' in p.inputs:
            p.inputs['Emission Color'].default_value = (1.0, 0.04, 0.01, 1)
        if 'Emission Strength' in p.inputs:
            p.inputs['Emission Strength'].default_value = 3.5

# ---- camera shot6 spec + luci ----
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (2.8, -12.3, 3.4); cam.data.lens = 50
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
cam.rotation_euler = (Vector((2.8, 0.4, 2.7))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()

def light(name, typ, loc, energy, color, target=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    if target:
        o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

light('KeyWarm', 'SUN', (-8,-6,14), 3.6, (1.0,0.78,0.55), (0,0,1.5))
light('FillViolet', 'POINT', (0,-10,1.2), 300, (0.45,0.35,0.95))
light('RimRedRivale', 'POINT', (7,5,4.5), 700, (1.0,0.18,0.10))
light('EyeGlow', 'POINT', (2.45, 0.2, 3.75), 14, (1.0,0.08,0.03))
light('LavaRim', 'POINT', (0,14,4), 800, (1.0,0.35,0.08))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05,0.04,0.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.55
scene.use_nodes = True
nt = scene.node_tree; nt.nodes.clear()
rl = nt.nodes.new('CompositorNodeRLayers')
glare = nt.nodes.new('CompositorNodeGlare'); glare.glare_type = 'FOG_GLOW'
glare.threshold = 0.65; glare.mix = -0.55
comp = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl.outputs['Image'], glare.inputs['Image'])
nt.links.new(glare.outputs['Image'], comp.inputs['Image'])
scene.render.engine = 'CYCLES'; scene.cycles.samples = 4; scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.render.resolution_x = 540; scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'

from bpy_extras.object_utils import world_to_camera_view as w2c
bpy.context.view_layer.update()
boxes = {}
for nome, objs in [('aion', aion), ('rivale', rivale)]:
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type != 'MESH' or not (o.material_slots and o.material_slots[0].material): continue
        ev = o.evaluated_get(dg); vs = list(ev.data.vertices)
        step = max(1, len(vs)//4000)
        for v in vs[::step]:
            c = w2c(scene, cam, ev.matrix_world @ v.co)
            if c.z > 0: pts.append((c.x*540, (1-c.y)*960))
    boxes[nome] = [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)),
                   round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
# centro occhio rosso proiettato: deve stare a sinistra del centro testa
eye = bpy.data.objects['right_eye_red']; dg = bpy.context.evaluated_depsgraph_get()
ev = eye.evaluated_get(dg)
pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
cen = sum(pts, Vector())/len(pts)
c = w2c(scene, cam, cen); eye_px = [round(c.x*540), round((1-c.y)*960)]
rh = boxes['rivale'][3]-boxes['rivale'][1]; atteso = round(862*540/720)
gate = {'shot': 6, 'versione': 'v005-3d-vero', 'frame': '540x960', 'focale_mm': 50,
        'camera_end': [2.8,-12.3,3.4], 'target': [2.8,0.4,2.7],
        'boxes': boxes, 'rivale_h_px': rh, 'rivale_h_atteso_540': atteso,
        'rivale_h_equiv_720': round(rh*720/540),
        'h_pass': abs(rh-atteso)/atteso <= 0.15,
        'testa_in_quadro': boxes['rivale'][1] >= 0,
        'margini_rivale_px': [boxes['rivale'][0], 540-boxes['rivale'][2]],
        'occhio_rosso_px': eye_px,
        'occhio_rosso_sinistra_schermo': eye_px[0] < (boxes['rivale'][0]+boxes['rivale'][2])/2,
        'eye_mirrored': mirrored, 'subdiv_mesh': subdiv,
        'acting': 'chest_beat_roar frame10 + rage=1 roar_open=0.75',
        'megalodonte_count': 1}
gate['pass'] = gate['h_pass'] and gate['testa_in_quadro'] and gate['occhio_rosso_sinistra_schermo']
json.dump(gate, open(f'{YF}/aion-agente1-c3-shot6-v005-gate.json','w'), indent=2)
print('GATE', json.dumps(gate), flush=True)
if os.environ.get('SKIP_RENDER') != '1':
    scene.render.filepath = f'{YF}/aion-agente1-c3-shot6-v005-3dvero.png'
    bpy.ops.render.render(write_still=True); print('RENDER_V005_OK', flush=True)
