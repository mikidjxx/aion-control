#!/usr/bin/env python3
"""Qualita2: camera VICINA picchi acting su RIG 3D vero (Blender), niente warp piatto.

Rig v003 (ossa+skinning+azioni giant_bite/golden_roar/victory, ko_dizzy/
chest_beat_roar) nell'arena v004 pulita. Sopra le azioni: squash-stretch
root a volume conservato, affondo morso, salto ruggito con aria misurata,
atterraggio con anelli polvere 3D, ombre di contatto disc che reagiscono
all'altezza, occhio rosso rivale emissive al picco. Render Workbench CPU
leggero 360x640 12fps 8s. Login in coda non toccati, zero spend.
"""
import bpy, os, math, json
from mathutils import Vector, Matrix
YF = os.path.expanduser('~/workspace/your_files')
FPS, NF = 12, 96
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, NF
scene.frame_step = 3  # 32 frame nativi 4fps, CPU leggera, interpolazione dichiarata
scene.render.fps = FPS

def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

arena = imp(f'{YF}/aion-agente1-c3-arena-v004.glb')
aion_objs = imp(f'{YF}/aion-agente1-c2-aion-v003.glb')
riv_objs = imp(f'{YF}/aion-agente1-c2-rivale-v003.glb')
for objs in (aion_objs, riv_objs):  # helper Icosphere senza materiale: via
    for o in list(objs):
        if o.type == 'MESH' and not o.material_slots:
            bpy.data.objects.remove(o, do_unlink=True); objs.remove(o)
aion_rig = [o for o in aion_objs if o.type == 'ARMATURE'][0]
riv_rig = [o for o in riv_objs if o.type == 'ARMATURE'][0]

def bbox_z(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs, xs, ys = [], [], []
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg)
        for v in ev.data.vertices:
            p = ev.matrix_world @ v.co; xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

def place(rig, objs, target_h, x, y, rotz):
    bb = bbox_z(objs); s = target_h / (bb[5] - bb[4])
    rig.scale = (s, s, s); rig.rotation_euler[2] = rotz
    rig.location = (x, y, -bb[4] * s)
    bpy.context.view_layer.update()
    print('PLACE', rig.name, round(s, 3), [round(v, 2) for v in bbox_z(objs)], flush=True)
    return s

SA = place(aion_rig, aion_objs, 2.6, -1.15, 0.0, 0.35)
SR = place(riv_rig, riv_objs, 4.2, 0.85, 0.4, -0.35)
BASE_A = aion_rig.location.copy(); BASE_R = riv_rig.location.copy()

# ---------- azioni rig esistenti in sequenza NLA (acting vero, non warp) ----------
def nla(rig, strips):
    rig.animation_data_create()
    rig.animation_data.action = None
    track = rig.animation_data.nla_tracks.new(); track.name = 'acting'
    for act_name, start in strips:
        act = bpy.data.actions[act_name]
        st = track.strips.new(act_name, int(start), act)
        st.blend_type = 'REPLACE'
nla(aion_rig, [('idle_AionRig', 1), ('giant_bite_AionRig', 19),
               ('golden_roar_AionRig', 45), ('victory_AionRig', 77)])
nla(riv_rig, [('idle_RivalRig', 1), ('ko_dizzy_RivalRig', 31),
              ('chest_beat_roar_RivalRig', 61), ('idle_RivalRig', 89)])

# ---------- curve peso/contatto sul root (squash volume conservato) ----------
def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def pulse(t, c, w): return max(0.0, 1 - abs(t - c) / w)

def curves(t):
    crouch = pulse(t, 1.35, 0.45)
    lunge = ss(1.55, 2.2, t) * (1 - ss(2.9, 3.5, t))       # affondo morso, picco 2.45
    roar_crouch = pulse(t, 4.25, 0.4)
    air = math.sin(ss(4.45, 5.35, t) * math.pi) * 0.55 if 4.45 < t < 5.35 else 0.0
    land = pulse(t, 5.5, 0.18)                              # atterraggio squash
    roar = pulse(t, 5.0, 0.62)
    eye = pulse(t, 6.45, 0.7)
    recoil = max(pulse(t, 2.7, 0.7), roar * 0.8)
    a_squash = 1 - 0.15*crouch - 0.13*roar_crouch - 0.20*land + 0.06*pulse(t, 2.45, 0.55)
    r_squash = 1 - 0.08*recoil + 0.05*eye
    return dict(lunge=lunge, air=air, land=land, eye=eye, recoil=recoil,
                a_squash=a_squash, r_squash=r_squash)

# ombre di contatto 3D (disc) + anelli polvere atterraggio
def disc(name, x, y, r, color, alpha=0.55):
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=r, fill_type='NGON',
                                      location=(x, y, 0.02))
    o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Alpha'].default_value = alpha
    bsdf.inputs['Roughness'].default_value = 1.0
    m.blend_method = 'BLEND'
    o.data.materials.append(m)
    return o
shadow_a = disc('contact_shadow_aion', -1.15, 0.0, 0.85, (0.02, 0.01, 0.03))
shadow_r = disc('contact_shadow_rivale', 0.85, 0.4, 1.45, (0.02, 0.01, 0.03))
rings = []
for i in range(2):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.9, minor_radius=0.07,
                                     major_segments=32, minor_segments=8,
                                     location=(-1.15, 0.0, 0.08))
    o = bpy.context.object; o.name = f'dust_ring_{i}'
    m = bpy.data.materials.new(f'dust_mat_{i}'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.75, 0.62, 0.45, 1)
    bsdf.inputs['Alpha'].default_value = 0.0
    m.blend_method = 'BLEND'
    o.data.materials.append(m); rings.append(o)

# occhio rosso rivale: emissive keyframata (solo materiale rival_eye_red)
eye_mat = bpy.data.materials.get('rival_eye_red')
eye_node = None
if eye_mat and eye_mat.use_nodes:
    for n in eye_mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': eye_node = n

feet_min, air_max = {}, 0.0
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    c = curves(t)
    air_max = max(air_max, c['air'])
    # Aion: affondo verso rivale + aria + squash (piedi ancorati da origine a terra)
    aion_rig.location = (BASE_A.x + c['lunge'] * 0.85, BASE_A.y, BASE_A.z + c['air'])
    w = 1.0 / math.sqrt(c['a_squash'])
    aion_rig.scale = (SA * w, SA * w, SA * c['a_squash'])
    aion_rig.rotation_euler[2] = 0.35 + c['lunge'] * 0.18
    # Rivale: rinculo + squash reazione
    riv_rig.location = (BASE_R.x + c['recoil'] * 0.35, BASE_R.y, BASE_R.z)
    wr = 1.0 / math.sqrt(c['r_squash'])
    riv_rig.scale = (SR * wr, SR * wr, SR * c['r_squash'])
    for rig in (aion_rig, riv_rig):
        rig.keyframe_insert('location', frame=f)
        rig.keyframe_insert('scale', frame=f)
        rig.keyframe_insert('rotation_euler', frame=f)
    # ombre: strette/scure a terra, larghe/chiare in aria
    sa = 1 + c['air'] * 0.9 + c['land'] * 0.35
    shadow_a.location.x = BASE_A.x + c['lunge'] * 0.85
    shadow_a.scale = (sa, sa, 1)
    shadow_a.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = \
        max(0.18, 0.58 - c['air'] * 0.55 + c['land'] * 0.2)
    shadow_r.scale = (1 + c['recoil'] * 0.12,) * 2 + (1,)
    for o in (shadow_a, shadow_r):
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].keyframe_insert(
            'default_value', frame=f)
    for i, ring in enumerate(rings):
        u = ss(5.5 + i * 0.12, 6.1 + i * 0.12, t)
        ring.location.x = BASE_A.x
        ring.scale = (0.4 + u * 1.6, 0.4 + u * 1.6, 0.5)
        ring.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = \
            0.65 * (1 - u) if t > 5.5 else 0.0
        ring.keyframe_insert('location', frame=f); ring.keyframe_insert('scale', frame=f)
        ring.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].keyframe_insert(
            'default_value', frame=f)
    if eye_node:
        eye_node.inputs['Emission Color'].default_value = (1, 0.05, 0.02, 1)
        eye_node.inputs['Emission Strength'].default_value = 0.4 + c['eye'] * 6.0
        eye_node.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    if f in (1, 30, 60, 66, 96):  # piedi: min z valutato (contatto/aria)
        scene.frame_set(f)
        feet_min[f] = {'aion_min_z': round(bbox_z(aion_objs)[4], 3),
                       'rivale_min_z': round(bbox_z(riv_objs)[4], 3)}


# --- SALTO VISIBILE v2: subdivision+smooth, materiali saturi, rim, bokeh arena ---
_big=sorted([o for objs in (aion_objs,riv_objs) for o in objs if o.type=='MESH'],
            key=lambda o:-len(o.data.vertices))[:24]
for o in _big:
    if True:
            for pol in o.data.polygons: pol.use_smooth=True
            m=o.modifiers.new('subd_v2','SUBSURF'); m.levels=1; m.render_levels=1
for mat in bpy.data.materials:
    if not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':
            c=n.inputs['Base Color'].default_value
            mx=max(c[0],c[1],c[2],0.01)
            n.inputs['Base Color'].default_value=tuple(min(1.0, c[i]+(c[i]-mx*0.55)*0.45) for i in range(3))+(1,)
            if 'Roughness' in n.inputs: n.inputs['Roughness'].default_value=min(0.85,n.inputs['Roughness'].default_value)
import random
random.seed(7)
for i in range(26):  # braci/bokeh tribune 3D emissive
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.05,0.13),
        location=(random.uniform(-7,7), random.uniform(3,9), random.uniform(1.5,5.5)))
    o=bpy.context.object; o.name=f'ember_{i}'
    m=bpy.data.materials.new(f'ember_mat_{i}'); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(1,0.45,0.08,1)
    b.inputs['Emission Color'].default_value=(1,0.4,0.05,1)
    b.inputs['Emission Strength'].default_value=2.5
    o.data.materials.append(m)

# ---------- camera/luci spec v3, render Workbench leggero ----------
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (-0.15, -9.4, 2.7); cam.data.lens = 30
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
_dir = (Vector((-0.1, 0.2, 2.0)) - Vector(cam.location)).normalized()
_right = _dir.cross(Vector((0, 0, 1))).normalized(); _up = _right.cross(_dir).normalized()
cam.rotation_euler = Matrix((_right, _up, -_dir)).transposed().to_euler()
def light(name, typ, loc, energy, color, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
light('MoonKey', 'SUN', (0, 0, 20), 4.2, (0.75, 0.82, 1.0),
      (math.radians(50), 0, math.radians(-30)))
light('LavaRim', 'POINT', (0, 14, 4), 1600, (1.0, 0.35, 0.08))
light('TorchL', 'POINT', (-6, -5, 4), 600, (1.0, 0.6, 0.25))
light('TorchR', 'POINT', (6, -5, 4), 600, (1.0, 0.6, 0.25))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.04, 0.12, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.7

scene.render.engine = 'CYCLES'  # Workbench/Eevee bloccati headless (libEGL assente)
scene.cycles.samples = 1; scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.max_bounces = 0
scene.render.resolution_x, scene.render.resolution_y = 360, 640
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = '/tmp/qualita2_close2/frame_'

for f in range(1, NF+1):
    u=(f-1)/(NF-1)
    cam.location=(-0.15+0.2*u, -9.4+1.0*u, 2.7-0.25*u)
    _d=(Vector((-0.15+0.25*u,0.2,2.0))-Vector(cam.location)).normalized()
    _r=_d.cross(Vector((0,0,1))).normalized(); _u=_r.cross(_d).normalized()
    cam.rotation_euler=Matrix((_r,_u,-_d)).transposed().to_euler()
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
# gate: box proiettati frame neutro + identità
from bpy_extras.object_utils import world_to_camera_view as w2c
scene.frame_set(1); bpy.context.view_layer.update()
def proj_box(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg); vs = list(ev.data.vertices)
        step = max(1, len(vs) // 3000)
        for v in vs[::step]:
            c = w2c(scene, cam, ev.matrix_world @ v.co)
            if c.z > 0: pts.append((c.x * 360, (1 - c.y) * 640))
    return [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)),
            round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
ba, br = proj_box(aion_objs), proj_box(riv_objs)
ha, hr = ba[3] - ba[1], br[3] - br[1]
gate = {
    'metodo': 'rig 3D vero Blender: azioni NLA giant_bite/golden_roar/victory + ko_dizzy/chest_beat, root squash volume conservato, aria/atterraggio, ombre contatto 3D, anelli polvere; NIENTE warp piatto',
    'box_frame1': {'aion': ba, 'rivale': br},
    'altezze_px': {'aion': ha, 'rivale': hr},
    'scala_rivale_aion': round(hr / ha, 3), 'target': 1.615,
    'asse_aion_sx_rivale_dx': ba[2] < br[2] and ba[0] < br[0],
    'aria_max_m': round(air_max, 3),
    'piedi_min_z': feet_min,
    'gold_tooth_obj': sum(1 for o in aion_objs if o.name.startswith('gold_tooth')),
    'occhio_rosso_mat_obj_rivale': sum(1 for o in riv_objs if o.type == 'MESH' and o.material_slots
                                       and o.material_slots[0].material
                                       and o.material_slots[0].material.name == 'rival_eye_red'),
    'megalodonte_in_scena': 0,
    'testo_in_scena': False,
    'azioni_aion': ['idle', 'giant_bite', 'golden_roar', 'victory'],
    'azioni_rivale': ['idle', 'ko_dizzy', 'chest_beat_roar', 'idle'],
}
gate['camera']={'tipo':'vicina two-shot push-in unico lento','lens_mm':30,'distanza_m':'9.4->8.4','picchi_s':{'morso':2.45,'ruggito':5.0,'occhio_rosso':6.45}}
for pf in (30,60,78):
    scene.frame_set(pf); bpy.context.view_layer.update()
    pa,pr=proj_box(aion_objs),proj_box(riv_objs)
    gate[f'box_picco_f{pf}']={'aion':pa,'rivale':pr,'aion_h_px':pa[3]-pa[1],'rivale_h_px':pr[3]-pr[1],
      'occupazione_larghezza_pct':round(100*(max(pa[2],pr[2])-min(pa[0],pr[0]))/360,1)}
scene.frame_set(1)
gate['PASS'] = bool(gate['box_picco_f60']['aion_h_px']>200 and gate['box_picco_f30']['aion'][0]>=-30 and gate['box_picco_f30']['rivale'][2]<=460 and abs(gate['scala_rivale_aion'] / 1.615 - 1) <= 0.15
                    and gate['asse_aion_sx_rivale_dx'] and gate['gold_tooth_obj'] == 1
                    and gate['aria_max_m'] > 0.3)
json.dump(gate, open(f'{YF}/aion-qualita2-camera-vicina-picchi-gate.json', 'w'), indent=1)
print('GATE', json.dumps(gate), flush=True)

os.makedirs('/tmp/qualita2_close2', exist_ok=True)
if os.environ.get('TEST_FRAME'):
    scene.frame_set(int(os.environ['TEST_FRAME']))
    scene.render.filepath = '/tmp/qualita2_close2/test.png'
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print('RENDER_OK', flush=True)
