import bpy, os, math
from mathutils import Vector
YF = os.path.expanduser('~/workspace/your_files')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def imp(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{YF}/aion-agente1-c2-{name}-v003.glb')
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    return new, roots

def bbox(objs):
    pts=[]
    for o in objs:
        if o.type=='MESH':
            vs=list(o.data.vertices); step=max(1,len(vs)//3000)
            pts += [o.matrix_world @ v.co for v in vs[::step]]
    mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
    return mn,mx

arena, arena_roots = imp('arena')
# platform height: arena verts near centre
zs=[]
for o in arena:
    if o.type=='MESH':
        for v in list(o.data.vertices)[::7]:
            p=o.matrix_world@v.co
            if math.hypot(p.x,p.y)<6: zs.append(p.z)
zs.sort(); ground = zs[int(len(zs)*0.92)] if zs else 0.0
print('GROUND_Z', round(ground,3), 'arena bbox', bbox(arena), flush=True)
# piattaforma arena gia a z~0 (verificato: lava/foam centro z 0-0.04);
# il percentile includeva schermo/raggi oro: ground corretto = 0, nessuno shift
ground = 0.0
bpy.context.view_layer.update()
print('ARENA_SHIFTED bbox', [[round(v,2) for v in b] for b in bbox(arena)], flush=True)

def place(name, target_h, x, y, rotz=0.0):
    objs, roots = imp(name)
    mn,mx = bbox(objs); h = mx[2]-mn[2]; s = target_h/h
    for r in roots:
        r.scale = (r.scale[0]*s, r.scale[1]*s, r.scale[2]*s)
        r.rotation_euler[2] += rotz
    bpy.context.view_layer.update()
    mn,mx = bbox(objs)
    dx = x-(mn[0]+mx[0])/2; dy = y-(mn[1]+mx[1])/2; dz = ground-mn[2]
    for r in roots: r.location = (r.location[0]+dx, r.location[1]+dy, r.location[2]+dz)
    bpy.context.view_layer.update()
    print(name,'scale',round(s,3),'bbox',[[round(v,2) for v in b] for b in bbox(objs)], flush=True)
    return objs

aion_objs = place('aion', 2.6, -2.6, 0.0, rotz=0.35)
rivale_objs = place('rivale', 4.2, 2.8, 0.4, rotz=-0.35)
# megalodon in front moat, fin/body above water line approx
objs, roots = imp('megalodonte')
mn,mx = bbox(objs); s=0.42
for r in roots:
    r.scale=(r.scale[0]*s,r.scale[1]*s,r.scale[2]*s); r.rotation_euler[2]+=1.35
bpy.context.view_layer.update(); mn,mx=bbox(objs)
for r in roots:
    r.location=(r.location[0]+(-6.5-(mn[0]+mx[0])/2), r.location[1]+(-13.5-(mn[1]+mx[1])/2),
                r.location[2]+((ground-0.7)-mn[2]))
print('megalodonte bbox', [[round(v,2) for v in b] for b in bbox(objs)], flush=True)

# camera + lights + world
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
scene.collection.objects.link(cam); scene.camera=cam
# Shot2 spec Agente2: truck -0.6->0.6, frame a meta corsa; 24mm sensore verticale 24mm
cam.location=(0,-13.8,3.2); cam.data.lens=24; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=24
from mathutils import Vector as _V
_dir=_V((0.1,0.2,1.8))-_V(cam.location); cam.rotation_euler=_dir.to_track_quat('-Z','Y').to_euler()
def light(name, typ, loc, energy, color, rot=(0,0,0)):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    o=bpy.data.objects.new(name,ld); scene.collection.objects.link(o)
    o.location=loc; o.rotation_euler=rot; return o
light('MoonKey','SUN',(0,0,20),3.2,(0.75,0.82,1.0),(math.radians(50),0,math.radians(-30)))
light('LavaRim','POINT',(0,14,4),900,(1.0,0.35,0.08))
light('TorchL','POINT',(-9,-6,4),350,(1.0,0.6,0.25))
light('TorchR','POINT',(9,-6,4),350,(1.0,0.6,0.25))
world=bpy.data.worlds.new('W'); scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.05,0.04,0.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.7

scene.render.engine='CYCLES'; scene.cycles.samples=8; scene.cycles.device='CPU'
scene.cycles.use_denoising=True; scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'

# box soggetti proiettati (per verifica px Agente2)
import json as _json
from bpy_extras.object_utils import world_to_camera_view as _w2c
bpy.context.view_layer.update()
_boxes={}
for _nome,_objs in [('aion',aion_objs),('rivale',rivale_objs)]:
    _mn,_mx=bbox(_objs); _pts=[]
    for _x in (_mn[0],_mx[0]):
        for _y in (_mn[1],_mx[1]):
            for _z in (_mn[2],_mx[2]):
                _c=_w2c(scene,cam,_V((_x,_y,_z))); _pts.append((_c.x*720,(1-_c.y)*1280))
    _boxes[_nome]=[round(min(p[0] for p in _pts)),round(min(p[1] for p in _pts)),
                   round(max(p[0] for p in _pts)),round(max(p[1] for p in _pts))]
open(f'{YF}/aion-agente1-c2-boxes-shot2.json','w').write(_json.dumps(_boxes))
print('BOXES',_boxes,flush=True)
# DOPO (texture v003)
scene.render.filepath=f'{YF}/aion-agente1-c2-frame-dopo-texture.png'
bpy.ops.render.render(write_still=True)
# PRIMA (stessa scena, texture scollegate = PBR piatto v002)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked:
            src=n.inputs['Base Color'].links[0].from_node
            avg=(0.5,0.5,0.5)
            if src.type=='TEX_IMAGE' and src.image:
                px=list(src.image.pixels); k=max(1,len(px)//4000)
                samp=px[::k]; avg=tuple(sum(samp[i::4])/max(1,len(samp[i::4])) for i in range(3))
            for l in list(n.inputs['Base Color'].links): m.node_tree.links.remove(l)
            n.inputs['Base Color'].default_value=(*avg,1)
scene.render.filepath=f'{YF}/aion-agente1-c2-frame-prima-piatto.png'
bpy.ops.render.render(write_still=True)
print('RENDER_OK', flush=True)
