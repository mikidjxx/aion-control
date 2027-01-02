import bpy, os, math, json, collections
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
stats = {}

def imp(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/aion-agente1-c2-{name}-v003.glb')
    new = [o for o in bpy.data.objects if o not in before]
    return new

def bbox(objs):
    pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
    return mn, mx

# ---------- ARENA: pulizia componenti fluttuanti ----------
arena = imp('arena'); bpy.context.view_layer.update()
removed = []
for o in [o for o in arena if o.type == 'MESH']:
    mat = o.material_slots[0].material.name if o.material_slots else ''
    me = o.data; parent = list(range(len(me.vertices)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: parent[a] = b
    comps = collections.defaultdict(list)
    for i, v in enumerate(me.vertices): comps[find(i)].append(i)
    kill = set()
    for idxs in comps.values():
        pts = [o.matrix_world @ me.vertices[i].co for i in idxs]
        mn = [min(p[k] for p in pts) for k in range(3)]; mx = [max(p[k] for p in pts) for k in range(3)]
        cx, cy = (mn[0]+mx[0])/2, (mn[1]+mx[1])/2
        # schermo oro fluttuante: componente gold alta e isolata
        if mat == 'arena_gold' and mn[2] > 6.0:
            kill.update(idxs); removed.append((mat, 'schermo_oro', [round(v,2) for v in mn], [round(v,2) for v in mx]))
        # cono sospeso far-side dietro centro + suo cristallo
        if mat in ('arena_stone', 'arena_crystal') and mn[2] > 7.5 and abs(cx-2.35) < 0.6 and cy > 12.0:
            kill.update(idxs); removed.append((mat, 'cono_sospeso', [round(v,2) for v in mn], [round(v,2) for v in mx]))
    if kill:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(kill)], context='VERTS')
        bm.to_mesh(me); bm.free()
stats['arena_componenti_rimossi'] = removed
stats['arena_oggetti'] = len([o for o in arena if o.type == 'MESH'])  # gia merged per materiale: 7
print('ARENA_RIMOSSI', removed, flush=True)

# ---------- texture identity: teal corretto + criniera forte ----------
def tweak_image(mat_name, sat, val):
    m = bpy.data.materials.get(mat_name)
    if not m or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            px = list(n.image.pixels)
            for i in range(0, len(px), 4):
                r, g, b = px[i], px[i+1], px[i+2]
                lum = 0.299*r + 0.587*g + 0.114*b
                px[i]   = min(1, max(0, (lum + (r-lum)*sat) * val))
                px[i+1] = min(1, max(0, (lum + (g-lum)*sat) * val))
                px[i+2] = min(1, max(0, (lum + (b-lum)*sat) * val))
            n.image.pixels = px; n.image.update()
            print('TWEAK', mat_name, sat, val, flush=True)

# ---------- personaggi: posa idle applicata + merge per materiale ----------
def build_static(name, action_hint, mane_boost=False):
    objs = imp(name); bpy.context.view_layer.update()
    arm = [o for o in objs if o.type == 'ARMATURE']
    act = None
    for a in bpy.data.actions:
        if action_hint in a.name and (not arm or True): act = a
    # scegli azione idle del rig giusto
    rig = arm[0].name if arm else ''
    cands = [a for a in bpy.data.actions if action_hint in a.name and rig in a.name]
    act = cands[-1] if cands else None
    frame = 1
    if arm and act:
        arm[0].animation_data_create(); arm[0].animation_data.action = act
        frame = int((act.frame_range[0] + act.frame_range[1]) / 2)
        scene.frame_set(frame)
    bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == 'MESH' and o.material_slots and o.material_slots[0].material]  # esclude Icosphere helper senza materiale
    dg = bpy.context.evaluated_depsgraph_get()
    by_mat = collections.defaultdict(list)
    for o in meshes:
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        me.transform(o.matrix_world)
        mat = o.material_slots[0].material if o.material_slots else None
        if mane_boost and mat and mat.name == 'aion_mane_gold' and o.name.startswith('mane'):
            head = Vector((0, 0, 2.32))
            for v in me.vertices:
                v.co = head + (v.co - head) * 1.22  # criniera piu forte/volume
        no = bpy.data.objects.new(f'{name}_{mat.name if mat else "none"}_part', me)
        scene.collection.objects.link(no)
        if mat: no.data.materials.append(mat)
        by_mat[mat.name if mat else 'none'].append(no)
    # rimuovi originali + rig
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    merged = []
    for mat_name, parts in by_mat.items():
        bpy.ops.object.select_all(action='DESELECT')
        for p in parts: p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1: bpy.ops.object.join()
        parts[0].name = f'{name}_{mat_name}'
        merged.append(parts[0])
    stats[name] = {'primitive_prima': len(meshes), 'oggetti_dopo_merge_materiale': len(merged),
                   'posa': act.name if act else None, 'frame_posa': frame}
    print('STATIC', name, stats[name], flush=True)
    return merged

aion = build_static('aion', 'idle', mane_boost=True)
tweak_image('aion_shark_skin', 0.55, 0.92)   # teal troppo saturo -> grigio-blu squalo
tweak_image('aion_mane_gold', 1.30, 1.12)    # criniera oro piu forte
rivale = build_static('rivale', 'idle')
mega = build_static('megalodonte', 'fin_cut')

# ---------- export v004 (arena pulita + statici merged/posati; rig resta nei v003) ----------
def export(objs, fname):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{YF}/{fname}', export_format='GLB',
                              use_selection=True, export_apply=True)
    print('EXPORT', fname, os.path.getsize(f'{YF}/{fname}'), flush=True)

export([o for o in arena if o.type == 'MESH'], 'aion-agente1-c3-arena-v004.glb')
export(aion, 'aion-agente1-c3-aion-v004-static.glb')
export(rivale, 'aion-agente1-c3-rivale-v004-static.glb')
export(mega, 'aion-agente1-c3-megalodonte-v004-static.glb')

# ---------- placement shot2 spec v3 ----------
def place(objs, target_h, x, y, rotz=0.0, ground=0.0):
    mn, mx = bbox(objs); s = target_h / (mx[2]-mn[2])
    for o in objs:
        o.scale = (s, s, s); o.rotation_euler[2] = rotz
    bpy.context.view_layer.update(); mn, mx = bbox(objs)
    dx, dy, dz = x-(mn[0]+mx[0])/2, y-(mn[1]+mx[1])/2, ground-mn[2]
    for o in objs: o.location = (o.location[0]+dx, o.location[1]+dy, o.location[2]+dz)
    bpy.context.view_layer.update()
    print('PLACE', objs[0].name, round(s,3), [[round(v,2) for v in b] for b in bbox(objs)], flush=True)

place(aion, 2.6, -2.2, 0.0, rotz=0.35)  # verso centro: margine gate
place(rivale, 4.2, 2.15, 0.4, rotz=-0.35)  # verso centro: braccio non croppato, gate margine
# megalodonte: pinna fossato lontano sx spec v3 (-5.8,14.2), corpo sommerso
mn, mx = bbox(mega); s = 0.5
for o in mega: o.scale = (s, s, s); o.rotation_euler[2] = 1.35
bpy.context.view_layer.update(); mn, mx = bbox(mega)
for o in mega:
    o.location = (o.location[0]+(-5.0-(mn[0]+mx[0])/2),
                  o.location[1]+(14.2-(mn[1]+mx[1])/2),
                  o.location[2]+((3.4-(mx[2]-mn[2]))-mn[2]))  # pinna sopra anelli tribuna, corpo nascosto
bpy.context.view_layer.update()
print('MEGA bbox', [[round(v,2) for v in b] for b in bbox(mega)], flush=True)

# ---------- camera/luci spec v3 shot2 meta truck ----------
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, -12.8, 3.4); cam.data.lens = 20
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
_dir = (Vector((0.1, 0.2, 1.7)) - Vector(cam.location)).normalized()  # target +0.3 vs spec v3 per margine dx
from mathutils import Matrix as _M
_right = _dir.cross(Vector((0, 0, 1))).normalized(); _up = _right.cross(_dir).normalized()
cam.rotation_euler = _M((_right, _up, -_dir)).transposed().to_euler()
def light(name, typ, loc, energy, color, rot=(0,0,0)):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
light('MoonKey','SUN',(0,0,20),3.2,(0.75,0.82,1.0),(math.radians(50),0,math.radians(-30)))
light('LavaRim','POINT',(0,14,4),900,(1.0,0.35,0.08))
light('TorchL','POINT',(-9,-6,4),350,(1.0,0.6,0.25))
light('TorchR','POINT',(9,-6,4),350,(1.0,0.6,0.25))
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05,0.04,0.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
scene.render.engine = 'CYCLES'; scene.cycles.samples = 6; scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.render.resolution_x = 720; scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'

from bpy_extras.object_utils import world_to_camera_view as w2c
bpy.context.view_layer.update(); bpy.context.evaluated_depsgraph_get().update()
print('CAM', list(cam.location), list(cam.rotation_euler), cam.data.lens, flush=True)
boxes = {}
for nome, objs in [('aion', aion), ('rivale', rivale), ('megalodonte', mega)]:
    pts = []  # proiezione vertici reali, non angoli bbox (sovrastima con rotazione)
    for o in objs:
        vs = list(o.data.vertices); step = max(1, len(vs)//4000)
        for v in vs[::step]:
            c = w2c(scene, cam, o.matrix_world @ v.co)
            if c.z > 0: pts.append((c.x*720, (1-c.y)*1280))
    boxes[nome] = [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)),
                   round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
ha = boxes['aion'][3]-boxes['aion'][1]; hr = boxes['rivale'][3]-boxes['rivale'][1]
gate = {'boxes': boxes, 'altezze_px': {'aion': ha, 'rivale': hr},
        'scala_rivale_aion': round(hr/ha, 3), 'target_scala': 1.615, 'tol': 0.15,
        'margine_sx_px': boxes['aion'][0], 'margine_dx_px': 720-boxes['rivale'][2],
        'attesi_spec_v3': {'aion_h': 217, 'rivale_h': 339}}
gate['pass'] = bool(abs(gate['scala_rivale_aion']/1.615-1) <= 0.15
                    and gate['margine_sx_px'] >= 24 and gate['margine_dx_px'] >= 24
                    and abs(ha/217-1) <= 0.15 and abs(hr/339-1) <= 0.15)
stats['gate_shot2_v3'] = gate
json.dump(stats, open(f'{YF}/aion-agente1-c3-boxes-gate.json','w'), indent=1)
print('GATE', json.dumps(gate), flush=True)

assert all(-300 < v < 1600 for b in boxes.values() for v in b), boxes
scene.render.filepath = f'{YF}/aion-agente1-c3-frame-shot2-v3.png'
if not os.environ.get('SKIP_RENDER'): bpy.ops.render.render(write_still=True)
print('RENDER_OK', flush=True)
