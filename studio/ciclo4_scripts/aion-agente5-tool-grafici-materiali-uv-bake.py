#!/usr/bin/env python3
"""Agente5 tool grafici: preset materiali arena/personaggi + pipeline UV/bake.
Uso: blender -b --factory-startup -noaudio --python questo_file.py
CPU leggera, zero spend. Output in ~/workspace/your_files/"""
import bpy, os, math, json, statistics
from mathutils import Vector, Matrix as M

YF = os.path.expanduser('~/workspace/your_files')
OUT = 'aion-agente5-tool-grafici'

# ---------- LIBRERIA PRESET (tool grafico riusabile dal motore) ----------
# rough/metal/emission = Principled; noise/bump/var = ricetta procedurale
# (variazione colore + bump + roughness da Noise Object-coords, bakeabile in UV)
PRESETS = {
 # AION identita': squalo grigio-blu, criniera oro, smoking, 1 dente oro, cravatta gazzelle
 'aion_shark_skin': dict(rough=0.42, metal=0.0, sheen=0.35, noise=9.0, bump=0.12, var=0.10),
 'aion_belly':      dict(rough=0.55, metal=0.0, sheen=0.25, noise=7.0, bump=0.08, var=0.08),
 'aion_mane_gold':  dict(rough=0.38, metal=0.45, sheen=0.6, noise=14.0, bump=0.45, var=0.22),
 'aion_tuxedo':     dict(rough=0.72, metal=0.0, sheen=1.0, noise=22.0, bump=0.10, var=0.06),
 'aion_shirt':      dict(rough=0.65, metal=0.0, sheen=0.4, noise=18.0, bump=0.06, var=0.05),
 'aion_tie_gazelle':dict(rough=0.35, metal=0.55, sheen=0.5, noise=6.0, bump=0.08, var=0.12),
 'aion_gold':       dict(rough=0.24, metal=1.0, sheen=0.0, noise=30.0, bump=0.05, var=0.08),
 'aion_teeth':      dict(rough=0.30, metal=0.0, sheen=0.2, noise=16.0, bump=0.05, var=0.06),
 'aion_eye_amber':  dict(rough=0.12, metal=0.0, sheen=0.0, noise=4.0, bump=0.0, var=0.04, emission=0.6),
 'aion_dark':       dict(rough=0.50, metal=0.0, sheen=0.2, noise=12.0, bump=0.08, var=0.08),
 # RIVALE: pelo carbone, petto cenere, solo occhio destro rosso emissivo
 'rival_fur_charcoal': dict(rough=0.95, metal=0.0, sheen=0.5, noise=16.0, bump=0.65, var=0.20),
 'rival_chest_ash':    dict(rough=0.80, metal=0.0, sheen=0.3, noise=10.0, bump=0.35, var=0.14),
 'rival_face':         dict(rough=0.62, metal=0.0, sheen=0.25, noise=9.0, bump=0.18, var=0.10),
 'rival_scar':         dict(rough=0.55, metal=0.0, sheen=0.1, noise=8.0, bump=0.30, var=0.16),
 'rival_eye_red':      dict(rough=0.10, metal=0.0, sheen=0.0, noise=3.0, bump=0.0, var=0.0, emission=3.5),
 'rival_fang':         dict(rough=0.34, metal=0.0, sheen=0.15, noise=14.0, bump=0.08, var=0.08),
 'rival_lava_crack':   dict(rough=0.60, metal=0.0, sheen=0.0, noise=7.0, bump=0.25, var=0.25, emission=1.8),
 'rival_volcanic_plate':dict(rough=0.78, metal=0.08, sheen=0.0, noise=8.0, bump=0.55, var=0.20),
 'rival_dark':         dict(rough=0.60, metal=0.0, sheen=0.2, noise=12.0, bump=0.15, var=0.10),
 # ARENA vulcano: basalto, lava, acqua turchese, schiuma, pietra, oro, cristallo
 'arena_basalt': dict(rough=0.88, metal=0.0, sheen=0.0, noise=5.0, bump=0.70, var=0.24),
 'arena_stone':  dict(rough=0.82, metal=0.0, sheen=0.0, noise=6.0, bump=0.55, var=0.20),
 'arena_lava':   dict(rough=0.45, metal=0.0, sheen=0.0, noise=4.0, bump=0.30, var=0.35, emission=1.15),
 'arena_water':  dict(rough=0.14, metal=0.0, sheen=0.0, noise=3.0, bump=0.22, var=0.14, transmission=0.55),
 'arena_foam':   dict(rough=0.70, metal=0.0, sheen=0.3, noise=11.0, bump=0.20, var=0.16),
 'arena_gold':   dict(rough=0.30, metal=0.9, sheen=0.0, noise=18.0, bump=0.10, var=0.12),
 'arena_crystal':dict(rough=0.16, metal=0.0, sheen=0.0, noise=5.0, bump=0.10, var=0.10, transmission=0.7, emission=0.5),
 # MEGALODONTE unico
 'mega_hide':       dict(rough=0.48, metal=0.0, sheen=0.3, noise=8.0, bump=0.16, var=0.12),
 'mega_belly':      dict(rough=0.58, metal=0.0, sheen=0.2, noise=7.0, bump=0.08, var=0.08),
 'mega_glow_stripe':dict(rough=0.35, metal=0.0, sheen=0.0, noise=5.0, bump=0.05, var=0.10, emission=1.4),
 'mega_gold_tooth': dict(rough=0.26, metal=1.0, sheen=0.0, noise=24.0, bump=0.05, var=0.08),
 'mega_teeth':      dict(rough=0.32, metal=0.0, sheen=0.15, noise=14.0, bump=0.06, var=0.06),
 'mega_eye':        dict(rough=0.12, metal=0.0, sheen=0.0, noise=3.0, bump=0.0, var=0.0, emission=0.8),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(fname):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/{fname}')
    return [o for o in bpy.data.objects if o not in before]

def bbox(objs):
    pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])

groups = {
 'aion': imp('aion-agente1-c3-aion-v004-static.glb'),
 'rivale': imp('aion-agente1-c3-rivale-v004-static.glb'),
 'arena': imp('aion-agente1-c3-arena-v004.glb'),
 'megalodonte': imp('aion-agente1-c3-megalodonte-v004-static.glb'),
}
bpy.context.view_layer.update()

# ---------- UV AUDIT + RIPARAZIONE (box-project se degeneri) ----------
uv_report = {}
for gname, objs in groups.items():
    for o in [x for x in objs if x.type == 'MESH']:
        me = o.data
        mat = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else o.name
        if not me.uv_layers:
            me.uv_layers.new(name='UVMap')
        uv = me.uv_layers.active.data
        degen = 0; area = 0.0
        for p in me.polygons:
            pts = [uv[li].uv for li in p.loop_indices]
            a = 0.0
            for i in range(1, len(pts) - 1):
                a += abs((pts[i].x-pts[0].x)*(pts[i+1].y-pts[0].y) -
                         (pts[i+1].x-pts[0].x)*(pts[i].y-pts[0].y)) / 2
            area += a
            if a < 1e-10: degen += 1
        frac = degen / max(1, len(me.polygons))
        repaired = False
        if frac > 0.5:  # UV inutilizzabili: box projection dall'oggetto
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.cube_project(cube_size=1.0)
            bpy.ops.object.mode_set(mode='OBJECT')
            repaired = True
        uv_report[mat] = dict(mesh=o.name, polys=len(me.polygons),
                              uv_area=round(area, 4), degenerate_pct=round(100*frac, 2),
                              repaired=repaired)

# ---------- APPLICA PRESET (nodi procedurali sopra il materiale esistente) ----------
applied, missing = [], []
for mat_name, pr in PRESETS.items():
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        missing.append(mat_name); continue
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        missing.append(mat_name); continue
    bsdf.inputs['Roughness'].default_value = pr['rough']
    bsdf.inputs['Metallic'].default_value = pr['metal']
    if 'Sheen Weight' in bsdf.inputs: bsdf.inputs['Sheen Weight'].default_value = pr.get('sheen', 0)
    if 'Transmission Weight' in bsdf.inputs: bsdf.inputs['Transmission Weight'].default_value = pr.get('transmission', 0)
    if pr.get('emission'):
        ec = bsdf.inputs['Emission Color']
        if not ec.links and tuple(ec.default_value[:3]) == (0.0, 0.0, 0.0):
            base = bsdf.inputs['Base Color'].default_value
            ec.default_value = (base[0], base[1], base[2], 1)
        bsdf.inputs['Emission Strength'].default_value = pr['emission']
    # ricetta procedurale: Noise(Object) -> variazione colore / bump / roughness
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-900, 0)
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.location = (-700, 0)
    noise.inputs['Scale'].default_value = pr['noise']
    noise.inputs['Detail'].default_value = 4.0
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-480, 120)
    v = pr['var']
    ramp.color_ramp.elements[0].color = (1-v, 1-v, 1-v, 1)
    ramp.color_ramp.elements[1].color = (1+v*0.6, 1+v*0.6, 1+v*0.6, 1)
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 1.0; mix.location = (-240, 120)
    bc = bsdf.inputs['Base Color']
    if bc.links:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        nt.links.new(src, mix.inputs['Color1'])
    else:
        mix.inputs['Color1'].default_value = tuple(bc.default_value)
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], bc)
    if pr['bump'] > 0:
        bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-240, -160)
        bump.inputs['Strength'].default_value = pr['bump']
        bump.inputs['Distance'].default_value = 0.06
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    applied.append(mat_name)

# ---------- BAKE PIPELINE (diffuse procedurale -> texture UV 256px) ----------
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
scene.cycles.samples = 1; scene.cycles.use_denoising = False
scene.render.bake.margin = 4
bake_targets = ['aion_mane_gold', 'rival_fur_charcoal', 'arena_basalt', 'arena_lava']
bake_report = {}
for mat_name in bake_targets:
    obj = next(o for objs in groups.values() for o in objs if o.type == 'MESH'
               and o.material_slots and o.material_slots[0].material
               and o.material_slots[0].material.name == mat_name)
    # UV originali = tiling box-projection fuori 0-1 (bake nero): layer dedicato 0-1
    me = obj.data
    if 'BakeUV' not in me.uv_layers: me.uv_layers.new(name='BakeUV')
    me.uv_layers.active = me.uv_layers['BakeUV']
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new(f'bake_{mat_name}', 256, 256, alpha=False)
    nt = bpy.data.materials[mat_name].node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.location = (-240, -420)
    nt.nodes.active = tex
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    path = f'{YF}/{OUT}-bake-{mat_name}.png'
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    px = list(img.pixels)
    lum = [0.2126*px[i] + 0.7152*px[i+1] + 0.0722*px[i+2] for i in range(0, len(px), 16)]
    bake_report[mat_name] = dict(file=os.path.basename(path), size=os.path.getsize(path),
                                 lum_mean=round(statistics.mean(lum), 4),
                                 lum_std=round(statistics.pstdev(lum), 4))
    nt.nodes.remove(tex)

# ---------- PLACEMENT + FRAME PROOF (shot2 spec v3, leggero) ----------
def place(objs, target_h, x, y, rotz=0.0):
    mn, mx = bbox(objs); s = target_h / (mx[2]-mn[2])
    for o in objs: o.scale = (s, s, s); o.rotation_euler[2] = rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    dx, dy, dz = x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, -mn[2]
    for o in objs: o.location = (o.location[0]+dx, o.location[1]+dy, o.location[2]+dz)
    bpy.context.view_layer.update()

mn, mx = bbox(groups['arena'])
s = 42.0 / max(mx[0]-mn[0], mx[1]-mn[1])
for o in groups['arena']: o.scale = (s, s, s)
bpy.context.view_layer.update(); mn, mx = bbox(groups['arena'])
for o in groups['arena']:
    o.location = (o.location[0]-(mn[0]+mx[0])/2, o.location[1]-(mn[1]+mx[1])/2,
                  o.location[2])  # piattaforma gia' a z=0 nel GLB v004: non toccare Z
bpy.context.view_layer.update()
place(groups['aion'], 2.6, -2.2, 0.0, rotz=0.35)
place(groups['rivale'], 4.2, 2.15, 0.4, rotz=-0.35)
mn, mx = bbox(groups['megalodonte']); s = 0.5
for o in groups['megalodonte']: o.scale = (s, s, s); o.rotation_euler[2] = 1.35
bpy.context.view_layer.update(); mn, mx = bbox(groups['megalodonte'])
for o in groups['megalodonte']:
    o.location = (o.location[0]+(-5.0-(mn[0]+mx[0])/2),
                  o.location[1]+(14.2-(mn[1]+mx[1])/2),
                  o.location[2]+((3.4-(mx[2]-mn[2]))-mn[2]))
bpy.context.view_layer.update()

cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, -12.8, 3.4); cam.data.lens = 20
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
_dir = (Vector((0.1, 0.2, 1.7)) - Vector(cam.location)).normalized()
_right = _dir.cross(Vector((0, 0, 1))).normalized(); _up = _right.cross(_dir).normalized()
cam.rotation_euler = M((_right, _up, -_dir)).transposed().to_euler()
def light(name, typ, loc, energy, color, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
light('MoonKey', 'SUN', (0, 0, 20), 3.2, (0.75, 0.82, 1.0), (math.radians(50), 0, math.radians(-30)))
light('LavaRim', 'POINT', (0, 14, 4), 900, (1.0, 0.35, 0.08))
light('TorchL', 'POINT', (-9, -6, 4), 350, (1.0, 0.6, 0.25))
light('TorchR', 'POINT', (9, -6, 4), 350, (1.0, 0.6, 0.25))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.04, 0.12, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
scene.cycles.samples = 4; scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.render.resolution_x = 360; scene.render.resolution_y = 640
scene.view_settings.view_transform = 'Standard'
scene.render.filepath = f'{YF}/{OUT}-proof-frame.png'
bpy.ops.render.render(write_still=True)

# ---------- GATE ----------
ha = bbox(groups['aion']); hr = bbox(groups['rivale'])
h_aion = ha[1][2]-ha[0][2]; h_riv = hr[1][2]-hr[0][2]
gate = {
 'preset_totali': len(PRESETS), 'preset_applicati': len(applied), 'preset_mancanti': missing,
 'uv_mesh': len(uv_report),
 'uv_degeneri_max_pct': max(r['degenerate_pct'] for r in uv_report.values()),
 'uv_riparati': [k for k, r in uv_report.items() if r['repaired']],
 'bake': bake_report,
 'bake_std_min': min(b['lum_std'] for b in bake_report.values()),
 'scala_rivale_aion': round(h_riv/h_aion, 3), 'scala_target': 1.615,
 'aion_sinistra': (ha[0][0]+ha[1][0])/2 < (hr[0][0]+hr[1][0])/2,
 'dente_oro_aion': 'aion_gold' in applied,
 'occhio_rosso_rivale_emission': PRESETS['rival_eye_red']['emission'],
 'proof_frame': f'{OUT}-proof-frame.png',
}
gate['PASS'] = (len(applied) == len(PRESETS) and not missing
                and gate['bake_std_min'] > 0.01
                and abs(gate['scala_rivale_aion'] - 1.615) < 0.05
                and gate['aion_sinistra'])
with open(f'{YF}/{OUT}-preset-libreria.json', 'w') as f:
    json.dump({'preset': PRESETS, 'uv_audit': uv_report}, f, indent=1)
with open(f'{YF}/{OUT}-gate.json', 'w') as f:
    json.dump(gate, f, indent=1)
print('GATE', json.dumps(gate))
