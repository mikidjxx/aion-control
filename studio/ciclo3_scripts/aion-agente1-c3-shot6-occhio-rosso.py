# Agente1 ciclo3 - frame v004 shot6 occhio rosso rivale (spec camera: 50mm, arco sud)
# camera end (2.8,-12.3,3.4) target (2.8,0.4,3.2); atteso rivale 862px @720x1280
# SKIP_RENDER=1 solo gate px. Render prima/dopo: emission occhio 0.2 -> 3.0 + rim rosso.
import bpy, os, math, json, colorsys
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(fname):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/{fname}')
    return [o for o in bpy.data.objects if o not in before]

def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            vs = list(o.data.vertices); step = max(1, len(vs)//3000)
            pts += [o.matrix_world @ v.co for v in vs[::step]]
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])

arena = imp('aion-agente1-c3-arena-v004.glb')

def place(fname, target_h, x, y, rotz=0.0):
    objs = imp(fname); bpy.context.view_layer.update()
    mn, mx = bbox(objs); s = target_h/(mx[2]-mn[2])
    for o in objs:
        o.scale = tuple(o.scale[i]*s for i in range(3)); o.rotation_euler[2] += rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    d = (x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, -mn[2])
    for o in objs: o.location = tuple(o.location[i]+d[i] for i in range(3))
    bpy.context.view_layer.update()
    print(fname, 'bbox', [[round(v,2) for v in b] for b in bbox(objs)], flush=True)
    return objs

aion = place('aion-agente1-c3-aion-v004-static.glb', 2.6, -2.2, 0.0, 0.35)
rivale = place('aion-agente1-c3-rivale-v004-static.glb', 4.2, 2.8, float(os.environ.get('RIV_Y','0.4')), float(os.environ.get('RIV_ROT','-0.35')))
mega = imp('aion-agente1-c3-megalodonte-v004-static.glb')
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for o in mega:
    o.scale = tuple(o.scale[i]*0.5 for i in range(3)); o.rotation_euler[2] += 1.35
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for o in mega:  # spec shot6: fuori quadro, count=1
    o.location = (o.location[0]+(-6.5-(mn[0]+mx[0])/2),
                  o.location[1]+(-13.5-(mn[1]+mx[1])/2), o.location[2]+(-0.7-mn[2]))

# ---- materiali v004 (da qualita1 spec) ----
def principled(mat):
    if not mat or not mat.use_nodes: return None
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)

eye_mats = []
for m in bpy.data.materials:
    p = principled(m); n = m.name.lower()
    if not p: continue
    print('MAT', m.name, [round(v,2) for v in p.inputs['Base Color'].default_value], flush=True)
    if 'gold' in n or 'mane' in n:
        p.inputs['Metallic'].default_value = 0.85; p.inputs['Roughness'].default_value = 0.32
    if 'lava' in n and 'Emission Strength' in p.inputs:
        p.inputs['Emission Strength'].default_value = 1.6
    if 'eye' in n or 'occhio' in n:
        c = p.inputs['Base Color'].default_value
        if n == 'rival_eye_red':  # colore via texture: aggancio per nome, solo destro
            eye_mats.append(m)  # solo occhio destro rosso (sinistro cicatrice, identita a monte)
print('EYE_MATS_ROSSI', [m.name for m in eye_mats], flush=True)

def set_eye(strength):
    for m in eye_mats:
        p = principled(m)
        if 'Emission Color' in p.inputs:
            p.inputs['Emission Color'].default_value = (1.0, 0.05, 0.02, 1)
        if 'Emission Strength' in p.inputs:
            p.inputs['Emission Strength'].default_value = strength

# ---- camera shot6 fine arco + luci ----
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (2.8, -12.3, 3.4); cam.data.lens = 50
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
d = Vector((2.8, 0.4, 3.2)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def light(name, typ, loc, energy, color, target=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    if target:
        o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

light('KeyWarm', 'SUN', (-8,-6,14), 3.4, (1.0,0.78,0.55), (0,0,1.5))
light('FillViolet', 'POINT', (0,-10,1.2), 260, (0.45,0.35,0.95))
rim = light('RimRedRivale', 'POINT', (7,5,4.5), 150, (1.0,0.18,0.10))
light('LavaRim', 'POINT', (0,14,4), 800, (1.0,0.35,0.08))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05,0.04,0.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.55
scene.use_nodes = True
nt = scene.node_tree; nt.nodes.clear()
rl = nt.nodes.new('CompositorNodeRLayers')
glare = nt.nodes.new('CompositorNodeGlare'); glare.glare_type = 'FOG_GLOW'
glare.threshold = 0.7; glare.mix = -0.6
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
for nome, objs in [('aion', aion), ('rivale', rivale), ('megalodonte', mega)]:
    pts = []
    for o in objs:
        if o.type != 'MESH': continue
        vs = list(o.data.vertices); step = max(1, len(vs)//4000)
        for v in vs[::step]:
            c = w2c(scene, cam, o.matrix_world @ v.co)
            if c.z > 0: pts.append((c.x*540, (1-c.y)*960))
    boxes[nome] = [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)),
                   round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
rh = boxes['rivale'][3]-boxes['rivale'][1]
atteso_540 = round(862*540/720)
gate = {'shot': 6, 'frame': '540x960', 'focale_mm': 50,
        'camera_end': [2.8,-12.3,3.4], 'target': [2.8,0.4,3.2],
        'boxes': boxes, 'rivale_h_px': rh, 'rivale_h_atteso_540': atteso_540,
        'rivale_h_equiv_720': round(rh*720/540),
        'h_pass': abs(rh-atteso_540)/atteso_540 <= 0.15,
        'testa_in_quadro': boxes['rivale'][1] >= 0,
        'margini_rivale_px': [boxes['rivale'][0], 540-boxes['rivale'][2]],
        'rivale_y': float(os.environ.get('RIV_Y','0.4')),
        'megalodonte_count': 1, 'megalodonte_stato': 'fuori quadro spec',
        'eye_mats_rossi': [m.name for m in eye_mats]}
gate['pass'] = gate['h_pass'] and gate['testa_in_quadro'] and len(eye_mats) >= 1
json.dump(gate, open(f'{YF}/aion-agente1-c3-shot6-gate.json','w'), indent=2)
print('GATE', json.dumps(gate), flush=True)

if os.environ.get('SKIP_RENDER') != '1':
    set_eye(0.2); rim.data.energy = 150
    scene.render.filepath = f'{YF}/aion-agente1-c3-shot6-prima.png'
    bpy.ops.render.render(write_still=True); print('RENDER_PRIMA_OK', flush=True)
    set_eye(3.0); rim.data.energy = 650
    scene.render.filepath = f'{YF}/aion-agente1-c3-shot6-occhio-rosso.png'
    bpy.ops.render.render(write_still=True); print('RENDER_DOPO_OK', flush=True)
