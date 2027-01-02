#!/usr/bin/env python3
"""GraficaSup3: movimenti/acting superiori su rig 3D vero (Blender CPU, zero spend).

Livello acting sopra le azioni NLA esistenti (giant_bite/golden_roar/victory,
ko_dizzy/chest_beat_roar):
- anticipazione -> azione -> overshoot -> settle a molla smorzata (curve analitiche)
- secondary motion a simulazione spring: testa (lag), coda Aion, petto (respiro)
- blink programmati (Aion entrambi, rivale solo occhio destro rosso), mascella extra
- peso/contatto: squash volume conservato, aria salto, atterraggio polvere,
  ombre contatto reattive, penetrazione suolo misurata
- camera push-in unico + micro-shake solo agli impatti, margini misurati
- colori Aion via ciano (grigio-blu squalo, criniera oro)
Render nativo 270x480 12fps 8s Cycles 1 sample+denoise; output dichiarato
upscale 540x960 + minterpolate 24fps + audio sintetizzato sync -14 LUFS (post).
"""
import bpy, os, math, json
from mathutils import Vector, Matrix
YF = os.path.expanduser('~/workspace/your_files')
FPS, NF = 12, 96
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, NF
scene.render.fps = FPS

def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

arena = imp(f'{YF}/aion-agente1-c3-arena-v004.glb')
aion_objs = imp(f'{YF}/aion-agente1-c2-aion-v003.glb')
riv_objs = imp(f'{YF}/aion-agente1-c2-rivale-v003.glb')
mega_objs = imp(f'{YF}/aion-agente1-c3-megalodonte-v004-static.glb')
for objs in (aion_objs, riv_objs, mega_objs):
    for o in list(objs):
        if o.type == 'MESH' and not o.material_slots:
            bpy.data.objects.remove(o, do_unlink=True); objs.remove(o)
aion_rig = [o for o in aion_objs if o.type == 'ARMATURE'][0]
riv_rig = [o for o in riv_objs if o.type == 'ARMATURE'][0]

def bbox(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg)
        for v in ev.data.vertices:
            p = ev.matrix_world @ v.co; xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

def place(rig, objs, target_h, x, y, rotz):
    bb = bbox(objs); s = target_h / (bb[5] - bb[4])
    rig.scale = (s, s, s); rig.rotation_euler[2] = rotz
    rig.location = (x, y, -bb[4] * s)
    bpy.context.view_layer.update()
    print('PLACE', rig.name, round(s, 3), [round(v, 2) for v in bbox(objs)], flush=True)
    return s

SA = place(aion_rig, aion_objs, 2.6, -1.7, 0.0, 0.35)
SR = place(riv_rig, riv_objs, 4.2, 1.5, 0.4, -0.35)
BASE_A = aion_rig.location.copy(); BASE_R = riv_rig.location.copy()

# megalodonte unico: sfondo fossato, solo pinna/dorso emersi, bob lento
mega_root = [o for o in mega_objs if o.parent is None]
bb = bbox(mega_objs)
ms = 7.0 / max(bb[1] - bb[0], bb[3] - bb[2], 0.01)
for o in mega_root:
    o.scale = (o.scale.x * ms, o.scale.y * ms, o.scale.z * ms)
bpy.context.view_layer.update(); bb = bbox(mega_objs)
dx, dy, dz = -5.5 - (bb[0] + bb[1]) / 2, 10.5 - (bb[2] + bb[3]) / 2, -0.55 - bb[4]
for o in mega_root:
    o.location.x += dx; o.location.y += dy; o.location.z += dz
MEGA_BASE = [(o, o.location.copy()) for o in mega_root]
print('MEGA bbox', [round(v, 2) for v in bbox(mega_objs)], flush=True)

# colori: via ciano Aion, criniera oro satura
def set_mat(name, rgb, rough=None, emis=None, estr=None):
    m = bpy.data.materials.get(name)
    if not m or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bc = n.inputs['Base Color']
            if bc.links:
                mix = m.node_tree.nodes.new('ShaderNodeMixRGB')
                mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
                mix.inputs[2].default_value = (*(min(1.0, c*2.2) for c in rgb), 1)
                src = bc.links[0].from_socket
                m.node_tree.links.new(src, mix.inputs[1])
                m.node_tree.links.new(mix.outputs[0], bc)
            else:
                bc.default_value = (*rgb, 1)
            if rough is not None: n.inputs['Roughness'].default_value = rough
            if emis is not None:
                n.inputs['Emission Color'].default_value = (*emis, 1)
                n.inputs['Emission Strength'].default_value = estr
set_mat('aion_shark_skin', (0.16, 0.28, 0.42), 0.55)
set_mat('aion_mane_gold', (0.85, 0.52, 0.10), 0.8)
set_mat('aion_tuxedo', (0.03, 0.04, 0.10), 0.6)
set_mat('rival_fur_charcoal', (0.10, 0.07, 0.05), 0.95)
set_mat('rival_chest_ash', (0.45, 0.33, 0.24), 0.9)

def nla(rig, strips):
    rig.animation_data_create(); rig.animation_data.action = None
    track = rig.animation_data.nla_tracks.new(); track.name = 'acting'
    for act_name, start in strips:
        st = track.strips.new(act_name, int(start), bpy.data.actions[act_name])
        st.blend_type = 'REPLACE'
nla(aion_rig, [('idle_AionRig', 1), ('giant_bite_AionRig', 19),
               ('golden_roar_AionRig', 45), ('victory_AionRig', 77)])
nla(riv_rig, [('idle_RivalRig', 1), ('ko_dizzy_RivalRig', 31),
              ('chest_beat_roar_RivalRig', 61), ('idle_RivalRig', 89)])

# ---------- curve acting superiori: anticipazione/overshoot/settle ----------
def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def pulse(t, c, w): return max(0.0, 1 - abs(t - c) / w)
def ease_out_back(x, s=1.9):
    x = max(0.0, min(1.0, x)); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def settle(t, t0, amp, freq=2.6, decay=3.2):
    """Overshoot a molla smorzata dopo un impatto a t0."""
    if t < t0: return 0.0
    u = t - t0
    return amp * math.exp(-decay * u) * math.sin(2 * math.pi * freq * u)

def curves(t):
    # morso: anticipazione indietro (1.15-1.55) -> affondo overshoot picco 2.45 -> ritorno
    antic = -0.16 * pulse(t, 1.38, 0.28)
    lunge = 0.92 * ease_out_back(ss(1.55, 2.45, t)) * (1 - ss(2.95, 3.6, t))
    crouch = pulse(t, 1.38, 0.42)
    # ruggito: crouch anticipazione, salto, atterraggio squash+settle
    roar_crouch = pulse(t, 4.22, 0.38)
    air = math.sin(ss(4.45, 5.35, t) * math.pi) * 0.55 if 4.45 < t < 5.35 else 0.0
    land = pulse(t, 5.5, 0.17)
    land_settle = settle(t, 5.5, 0.05)
    roar = pulse(t, 5.0, 0.62)
    eye = pulse(t, 6.45, 0.7)
    # rivale: rinculo morso con overshoot/settle, reazione ruggito, chest-beat
    recoil = 0.42 * ease_out_back(ss(2.45, 2.95, t)) * (1 - ss(3.7, 4.4, t)) \
        + settle(t, 2.95, 0.10) + 0.22 * roar
    victory = settle(t, 7.15, 0.09, freq=3.0, decay=2.6) + 0.05 * pulse(t, 7.5, 0.5)
    a_squash = 1 - 0.16*crouch - 0.14*roar_crouch - 0.21*land + 0.07*pulse(t, 2.45, 0.55) \
        + land_settle + victory * 0.6
    r_squash = 1 - 0.09*pulse(t, 2.95, 0.6) + 0.05*eye + settle(t, 2.95, 0.04)
    jaw_a = 0.55*pulse(t, 2.3, 0.5) + 0.8*pulse(t, 5.0, 0.6)   # apertura extra
    jaw_r = 0.7*pulse(t, 6.45, 0.65) + 0.4*pulse(t, 3.0, 0.5)
    return dict(antic=antic, lunge=lunge, air=air, land=land, eye=eye, recoil=recoil,
                a_squash=a_squash, r_squash=r_squash, jaw_a=jaw_a, jaw_r=jaw_r,
                victory=victory)

# jerk: curva lineare a tratti (prima) vs curve acting (dopo), stesso affondo
def jerk_of(fn, n=480):
    xs = [fn(i / n * 8.0) for i in range(n + 1)]
    dt = 8.0 / n
    return sum(abs((xs[i+2] - 2*xs[i+1] + xs[i]) / dt**2 -
                   (xs[i+1] - 2*xs[i] + xs[i-1]) / dt**2) for i in range(1, n - 1))
def lunge_linear(t):
    pts = [(0, 0), (1.55, 0), (2.45, 0.92), (2.95, 0.92), (3.6, 0), (8, 0)]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1: return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return 0.0
JERK_PRIMA = jerk_of(lunge_linear)
JERK_DOPO = jerk_of(lambda t: curves(t)['antic'] + curves(t)['lunge'])

# ---------- secondary spring sim (testa lag, coda, respiro) ----------
class Spring:
    def __init__(self, k=55.0, c=7.5):
        self.x = 0.0; self.v = 0.0; self.k = k; self.c = c
    def step(self, target, dt):
        a = self.k * (target - self.x) - self.c * self.v
        self.v += a * dt; self.x += self.v * dt
        return self.x
head_a, head_r = Spring(70, 9), Spring(45, 7)
tail_a = Spring(35, 4.5)
prev_ax = prev_rx = 0.0
sec = []  # per frame: dict secondary
for f in range(1, NF + 1):
    t = (f - 1) / FPS; c = curves(t); dt = 1.0 / FPS
    ax = c['antic'] + c['lunge']; rx = c['recoil']
    vax, vrx = (ax - prev_ax) / dt, (rx - prev_rx) / dt
    prev_ax, prev_rx = ax, rx
    breath_a = 0.012 * math.sin(2 * math.pi * 0.55 * t)          # respiro Aion
    breath_r = 0.016 * math.sin(2 * math.pi * 0.38 * t + 1.2)    # respiro rivale lento
    sec.append(dict(
        head_a=head_a.step(-0.10 * vax - 0.25 * c['jaw_a'], dt),
        head_r=head_r.step(0.08 * vrx + 0.30 * c['eye'], dt),
        tail_a=tail_a.step(0.35 * math.sin(2 * math.pi * 0.9 * t) - 0.25 * vax, dt),
        breath_a=breath_a, breath_r=breath_r,
        gaze_a=0.10 * math.sin(2 * math.pi * 0.22 * t) + 0.15 * pulse(t, 2.45, 0.8),
    ))

# blink: Aion t=0.9/3.85/7.0, rivale solo occhio destro t=1.6/5.9 (mai ai picchi)
def blink(t, centers):
    return max([pulse(t, c, 0.09) for c in centers] + [0.0])
aion_eyes = [o for o in aion_objs if o.type == 'MESH' and o.material_slots
             and o.material_slots[0].material
             and o.material_slots[0].material.name == 'aion_eye_amber']
riv_eye_red = [o for o in riv_objs if o.type == 'MESH' and o.material_slots
               and o.material_slots[0].material
               and o.material_slots[0].material.name == 'rival_eye_red']
eye_base = {o.name: o.scale.copy() for o in aion_eyes + riv_eye_red}

# azione secondaria additiva su pose bones
def secondary_action(rig, name, bone_curves):
    act = bpy.data.actions.new(name)
    rig.animation_data_create()
    track = rig.animation_data.nla_tracks.new(); track.name = 'grafica_sup3'
    # keyframe via pose bones con action temporanea
    old = rig.animation_data.action
    rig.animation_data.action = act
    for bone_name, fn in bone_curves.items():
        pb = rig.pose.bones.get(bone_name)
        if not pb: continue
        pb.rotation_mode = 'XYZ'
        for f in range(1, NF + 1):
            t = (f - 1) / FPS
            rot, loc = fn(t, f - 1)
            pb.rotation_euler = rot; pb.location = loc
            pb.keyframe_insert('rotation_euler', frame=f)
            pb.keyframe_insert('location', frame=f)
    rig.animation_data.action = old
    st = track.strips.new(name, 1, act)
    st.blend_type = 'ADD'
    return track

track_a = secondary_action(aion_rig, 'sup3_secondary_aion', {
    'head': lambda t, i: ((sec[i]['head_a'] * 0.6, sec[i]['gaze_a'] * 0.5, sec[i]['head_a']), (0, 0, 0)),
    'jaw': lambda t, i: ((curves(t)['jaw_a'] * 0.45, 0, 0), (0, 0, 0)),
    'chest': lambda t, i: ((sec[i]['breath_a'], 0, 0), (0, 0, sec[i]['breath_a'] * 0.4)),
    'tail': lambda t, i: ((0, sec[i]['tail_a'], sec[i]['tail_a'] * 0.5), (0, 0, 0)),
    'hips': lambda t, i: ((0, 0, 0.03 * math.sin(2 * math.pi * 0.3 * t)), (0, 0, 0)),
})
track_r = secondary_action(riv_rig, 'sup3_secondary_rivale', {
    'head': lambda t, i: ((-sec[i]['head_r'] * 0.5, 0, -sec[i]['head_r']), (0, 0, 0)),
    'jaw': lambda t, i: ((curves(t)['jaw_r'] * 0.5, 0, 0), (0, 0, 0)),
    'chest': lambda t, i: ((sec[i]['breath_r'], 0, 0), (0, 0, sec[i]['breath_r'] * 0.4)),
})

# ombre contatto + anelli polvere (come qualita2, riuso pattern)
def disc(name, x, y, r, alpha=0.55):
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=r, fill_type='NGON',
                                      location=(x, y, 0.02))
    o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.02, 0.01, 0.03, 1)
    bsdf.inputs['Alpha'].default_value = alpha
    bsdf.inputs['Roughness'].default_value = 1.0
    m.blend_method = 'BLEND'; o.data.materials.append(m)
    return o
shadow_a = disc('contact_shadow_aion', -1.7, 0.0, 0.85)
shadow_r = disc('contact_shadow_rivale', 1.5, 0.4, 1.45)
rings = []
for i in range(2):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.9, minor_radius=0.07,
                                     major_segments=32, minor_segments=8,
                                     location=(-1.7, 0.0, 0.08))
    o = bpy.context.object; o.name = f'dust_ring_{i}'
    m = bpy.data.materials.new(f'dust_mat_{i}'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.75, 0.62, 0.45, 1)
    bsdf.inputs['Alpha'].default_value = 0.0
    m.blend_method = 'BLEND'; o.data.materials.append(m); rings.append(o)

eye_node = None
em = bpy.data.materials.get('rival_eye_red')
if em and em.use_nodes:
    for n in em.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': eye_node = n

air_max, min_z_a, min_z_r = 0.0, 9e9, 9e9
for f in range(1, NF + 1):
    t = (f - 1) / FPS; c = curves(t)
    air_max = max(air_max, c['air'])
    ax = BASE_A.x + c['antic'] + c['lunge']
    aion_rig.location = (ax, BASE_A.y, BASE_A.z + c['air'] + max(0.0, c['victory']))
    w = 1.0 / math.sqrt(max(0.5, c['a_squash']))
    aion_rig.scale = (SA * w, SA * w, SA * c['a_squash'])
    aion_rig.rotation_euler[2] = 0.35 + c['lunge'] * 0.16 - c['antic'] * 0.3
    riv_rig.location = (BASE_R.x + c['recoil'], BASE_R.y, BASE_R.z)
    wr = 1.0 / math.sqrt(max(0.5, c['r_squash']))
    riv_rig.scale = (SR * wr, SR * wr, SR * c['r_squash'])
    riv_rig.rotation_euler[2] = -0.35 - c['recoil'] * 0.10
    for rig in (aion_rig, riv_rig):
        rig.keyframe_insert('location', frame=f)
        rig.keyframe_insert('scale', frame=f)
        rig.keyframe_insert('rotation_euler', frame=f)
    sa = 1 + c['air'] * 0.9 + c['land'] * 0.35
    shadow_a.location.x = ax; shadow_a.scale = (sa, sa, 1)
    shadow_a.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = \
        max(0.18, 0.58 - c['air'] * 0.55 + c['land'] * 0.2)
    shadow_r.location.x = BASE_R.x + c['recoil']
    shadow_r.scale = (1 + abs(c['recoil']) * 0.15,) * 2 + (1,)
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
        eye_node.inputs['Emission Strength'].default_value = 0.4 + c['eye'] * 7.0
        eye_node.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    ba_ = blink(t, [0.9, 3.85, 7.0]); br_ = blink(t, [1.6, 5.9])
    for o in aion_eyes:
        b = eye_base[o.name]
        o.scale = (b.x, b.y, b.z * (1 - 0.88 * ba_))
        o.keyframe_insert('scale', frame=f)
    for o in riv_eye_red:
        b = eye_base[o.name]
        o.scale = (b.x, b.y, b.z * (1 - 0.88 * br_))
        o.keyframe_insert('scale', frame=f)
    for o, base in MEGA_BASE:
        o.location.z = base.z + 0.18 * math.sin(2 * math.pi * 0.16 * t)
        o.location.x = base.x + 0.5 * math.sin(2 * math.pi * 0.05 * t)
        o.keyframe_insert('location', frame=f)
    if f % 6 == 1:  # penetrazione suolo misurata su mesh valutate
        scene.frame_set(f)
        if curves(t)['air'] < 0.02:
            min_z_a = min(min_z_a, bbox(aion_objs)[4])
        min_z_r = min(min_z_r, bbox(riv_objs)[4])

# camera: push-in unico 11.5 -> 8.8, target animato, micro-shake impatti
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens = 24; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
target = bpy.data.objects.new('CamTarget', None)
scene.collection.objects.link(target)
con = cam.constraints.new('TRACK_TO'); con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    dist = 13.1 - 1.6 * ss(0.0, 8.0, t)
    shake = 0.05 * settle(t, 2.45, 1.0, freq=9, decay=9) \
        + 0.07 * settle(t, 5.5, 1.0, freq=9, decay=9)
    cam.location = (0.45 + shake, -dist, 2.9 - 0.5 * ss(0, 8, t) + shake * 0.6)
    target.location = (0.45 + 0.3 * pulse(t, 2.45, 1.2), 0.2, 1.75)
    cam.keyframe_insert('location', frame=f)
    target.keyframe_insert('location', frame=f)

def light(name, typ, loc, energy, color, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
light('MoonKey', 'SUN', (0, 0, 20), 3.4, (0.75, 0.82, 1.0),
      (math.radians(50), 0, math.radians(-30)))
light('LavaRim', 'POINT', (0, 14, 4), 1000, (1.0, 0.35, 0.08))
light('TorchL', 'POINT', (-9, -6, 4), 400, (1.0, 0.6, 0.25))
light('TorchR', 'POINT', (9, -6, 4), 400, (1.0, 0.6, 0.25))
light('GoldRoar', 'POINT', (-1.7, -2.5, 3.2), 0, (1.0, 0.72, 0.25))
gold = bpy.data.objects['GoldRoar']
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    gold.data.energy = 900 * pulse(t, 5.0, 0.65)
    gold.data.keyframe_insert('energy', frame=f)
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.04, 0.12, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.75

scene.render.engine = 'CYCLES'
scene.cycles.samples = 1; scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.max_bounces = 1
scene.cycles.use_adaptive_sampling = False
scene.render.resolution_x, scene.render.resolution_y = 270, 480
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
outdir = f'{YF}/aion-graficasup3-frames'
os.makedirs(outdir, exist_ok=True)
scene.render.filepath = f'{outdir}/frame_'

from bpy_extras.object_utils import world_to_camera_view as w2c
def proj_box(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg); vs = list(ev.data.vertices)
        step = max(1, len(vs) // 3000)
        for v in vs[::step]:
            cc = w2c(scene, cam, ev.matrix_world @ v.co)
            if cc.z > 0: pts.append((cc.x * 540, (1 - cc.y) * 960))
    xs = sorted(p[0] for p in pts); ys = sorted(p[1] for p in pts)
    q = lambda a, f: a[min(len(a)-1, max(0, int(f*len(a))))]
    return [round(q(xs,0.005)), round(q(ys,0.005)), round(q(xs,0.995)), round(q(ys,0.995))]
boxes = {}
for f in (1, 30, 60, 78, 96):
    scene.frame_set(f)
    boxes[f] = {'aion': proj_box(aion_objs), 'rivale': proj_box(riv_objs)}
ba, br = boxes[1]['aion'], boxes[1]['rivale']
ha, hr = ba[3] - ba[1], br[3] - br[1]
marg_sx = min(v['aion'][0] for v in boxes.values())
marg_dx = min(540 - v['rivale'][2] for v in boxes.values())
gate = {
    'metodo': 'acting superiore: anticipazione/overshoot/settle molla, secondary spring testa/coda/respiro, blink, mascella extra, squash volume conservato, camera push-in+shake impatti, audio sync post',
    'box_picchi_540x960': boxes,
    'altezze_px_frame1': {'aion': ha, 'rivale': hr},
    'scala_rivale_aion': round(hr / ha, 3), 'target': 1.615,
    'asse_aion_sx_rivale_dx': ba[2] < br[2] and ba[0] < br[0],
    'margini_px': {'sinistra_min': marg_sx, 'destra_min': marg_dx},
    'aria_max_m': round(air_max, 3),
    'penetrazione_suolo_m': {'aion_min_z': round(min_z_a, 3), 'rivale_min_z': round(min_z_r, 3)},
    'jerk_affondo': {'prima_lineare': round(JERK_PRIMA), 'dopo_acting': round(JERK_DOPO),
                     'riduzione_pct': round(100 * (1 - JERK_DOPO / JERK_PRIMA), 1)},
    'blink': {'aion': 3, 'rivale_solo_occhio_destro': 2, 'occhi_aion_obj': len(aion_eyes),
              'occhio_rosso_obj': len(riv_eye_red)},
    'gold_tooth_obj': sum(1 for o in aion_objs if o.name.startswith('gold_tooth')),
    'megalodonte_in_scena': 1,
    'testo_in_scena': False,
    'nativo': '270x480 12fps 96 frame Cycles 1 sample+OIDN',
}
gate['PASS_scena'] = bool(abs(gate['scala_rivale_aion'] / 1.615 - 1) <= 0.15
                          and gate['asse_aion_sx_rivale_dx'] and gate['gold_tooth_obj'] == 1
                          and gate['aria_max_m'] > 0.3 and marg_sx >= 8 and marg_dx >= 8
                          and min_z_a > -0.06 and min_z_r > -0.06)
json.dump(gate, open(f'{YF}/aion-graficasup3-movimenti-acting-gate-scena.json', 'w'), indent=1)
print('GATE_SCENA', json.dumps(gate), flush=True)

mode = os.environ.get('MODE', 'anim')
if mode == 'prima':      # stesso frame picco morso, secondary OFF
    track_a.mute = True; track_r.mute = True
    scene.frame_set(30)
    scene.render.filepath = f'{outdir}/prima.png'
    bpy.ops.render.render(write_still=True)
elif mode == 'dopo':
    scene.frame_set(30)
    scene.render.filepath = f'{outdir}/dopo.png'
    bpy.ops.render.render(write_still=True)
elif mode == 'single':
    f = int(os.environ['FRAME_N']); scene.frame_set(f)
    scene.render.filepath = f'{outdir}/frame_{f:04d}.png'
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print('RENDER_OK', mode, flush=True)
