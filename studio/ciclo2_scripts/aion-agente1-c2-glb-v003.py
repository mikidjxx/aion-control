#!/usr/bin/env python3
"""Agente1 ciclo2: GLB v003 = UV box-projection + texture procedurali embedded
+ arena scalata 180 -> 42 m (0.23333). Solo stdlib + PIL/numpy."""
import json, struct, io, hashlib, math, os
import numpy as np
from PIL import Image, ImageFilter

SRC = {
 "aion": "~/workspace/aion-asset-library/arena-vulcano-1v1/mesh/aion_fighter_v002.glb",
 "rivale": "~/workspace/aion-asset-library/arena-vulcano-1v1/mesh/rivale_gorilla_v002.glb",
 "megalodonte": "~/workspace/aion-asset-library/arena-vulcano-1v1/mesh/megalodonte_v002.glb",
 "arena": "~/workspace/your_files/aion-render10-02-arena-merged-lod0.glb",
}
OUT = "~/workspace/your_files"
ARENA_SCALE = 42.0/180.0

def read_glb(path):
    d = open(os.path.expanduser(path),'rb').read()
    assert d[:4]==b'glTF'
    ln, typ = struct.unpack('<I4s', d[12:20]); js = json.loads(d[20:20+ln])
    off = 20+ln; ln2, typ2 = struct.unpack('<I4s', d[off:off+8])
    return js, bytearray(d[off+8:off+8+ln2])

def write_glb(path, js, binb):
    jb = json.dumps(js, separators=(',',':')).encode()
    jb += b' ' * ((4-len(jb)%4)%4)
    bb = bytes(binb); bb += b'\0'*((4-len(bb)%4)%4)
    total = 12+8+len(jb)+8+len(bb)
    with open(os.path.expanduser(path),'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<I4s', len(jb), b'JSON')); f.write(jb)
        f.write(struct.pack('<I4s', len(bb), b'BIN\0')); f.write(bb)

CT = {5126:('f',4),5123:('H',2),5125:('I',4),5121:('B',1),5122:('h',2)}
NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def accessor_data(js, binb, idx):
    a = js['accessors'][idx]; bv = js['bufferViews'][a['bufferView']]
    fmt, sz = CT[a['componentType']]; n = NC[a['type']]
    stride = bv.get('byteStride', sz*n)
    base = bv.get('byteOffset',0)+a.get('byteOffset',0)
    out = np.empty((a['count'],n), dtype=np.float64)
    for i in range(a['count']):
        out[i] = struct.unpack_from('<'+fmt*n, binb, base+i*stride)
    return out

def add_buffer(js, binb, data: bytes):
    while len(binb)%4: binb.append(0)
    off = len(binb); binb.extend(data)
    js['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
    return len(js['bufferViews'])-1

def texture_png(base_rgb, name, size=256):
    """Procedural: speckle + fibre streaks + soft blotches, tinted around base color.
    Pattern chosen by material-name keywords (fur/mane, lava, stone, metal/gold...)."""
    seed = int(hashlib.md5(name.encode()).hexdigest()[:8],16)
    rng = np.random.default_rng(seed)
    base = np.array(base_rgb[:3], dtype=np.float64)
    # multi-scale blotches
    img = np.zeros((size,size))
    for cells, amp in [(4,0.16),(8,0.12),(16,0.08),(32,0.05)]:
        small = rng.random((cells,cells))
        im = Image.fromarray((small*255).astype(np.uint8)).resize((size,size), Image.BICUBIC)
        img += (np.asarray(im)/255.0-0.5)*2*amp
    n = name.lower()
    yy, xx = np.mgrid[0:size,0:size]
    if any(k in n for k in ['fur','mane','criniera','pelo','hair','tie','cravatta']):
        streak = np.sin((xx*0.9 + 18*np.sin(yy*0.05) + rng.random()*6))*0.5+0.5
        img += (streak-0.5)*0.22
    elif any(k in n for k in ['lava','magma','fire','ember','glow']):
        veins = np.abs(np.sin(xx*0.08+yy*0.05+3*np.sin(xx*0.02)))
        img += (veins**6)*0.55
    elif any(k in n for k in ['stone','rock','basalt','arena','ground','wall','pietra']):
        img += (rng.random((size,size))-0.5)*0.20
        img += ((xx//32+yy//32)%2-0.5)*0.06
    elif any(k in n for k in ['gold','metal','oro']):
        img += np.sin((xx+yy)*0.25)*0.05
    else:  # skin/suit/generic speckle
        img += (rng.random((size,size))-0.5)*0.10
    lum = np.clip(1.0+img, 0.45, 1.7)
    rgb = np.clip(base[None,None,:]*lum[:,:,None], 0, 1)
    # slight hue variation
    rgb[:,:,0] = np.clip(rgb[:,:,0]*(1+img*0.25),0,1)
    rgb[:,:,2] = np.clip(rgb[:,:,2]*(1-img*0.20),0,1)
    im = Image.fromarray((rgb*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    buf = io.BytesIO(); im.save(buf,'PNG',optimize=True)
    return buf.getvalue()

def box_uv(pos, nor, scale=0.35):
    ax = np.argmax(np.abs(nor), axis=1)
    uv = np.zeros((len(pos),2))
    for a,(u,v) in enumerate([(2,1),(0,2),(0,1)]):
        m = ax==a
        uv[m,0] = pos[m,u]*scale; uv[m,1] = pos[m,v]*scale
    return uv.astype(np.float32)

report = {}
for key, src in SRC.items():
    js, binb = read_glb(src)
    mats = js.get('materials',[])
    # 1) UVs where missing
    uv_added = 0
    for mesh in js.get('meshes',[]):
        for prim in mesh['primitives']:
            if 'TEXCOORD_0' not in prim['attributes'] and 'POSITION' in prim['attributes']:
                pos = accessor_data(js,binb,prim['attributes']['POSITION'])
                nor = accessor_data(js,binb,prim['attributes']['NORMAL']) if 'NORMAL' in prim['attributes'] else np.tile([0,0,1],(len(pos),1))
                uv = box_uv(pos, nor, scale=0.06 if key=='arena' else 0.45)
                bv = add_buffer(js, binb, uv.tobytes())
                js['accessors'].append({'bufferView':bv,'componentType':5126,'count':len(uv),
                    'type':'VEC2','min':uv.min(0).tolist(),'max':uv.max(0).tolist()})
                prim['attributes']['TEXCOORD_0'] = len(js['accessors'])-1
                uv_added += 1
    # 2) procedural baseColor texture per material (dedup by name+color)
    js.setdefault('images',[]); js.setdefault('textures',[]); js.setdefault('samplers',[])
    if not js['samplers']:
        js['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
    cache = {}
    for i,m in enumerate(mats):
        pbr = m.setdefault('pbrMetallicRoughness',{})
        base = pbr.get('baseColorFactor',[1,1,1,1])
        name = m.get('name', f'mat{i}')
        ck = (name, tuple(round(c,3) for c in base[:3]))
        if ck not in cache:
            png = texture_png(base, name)
            bv = add_buffer(js, binb, png)
            js['images'].append({'bufferView':bv,'mimeType':'image/png','name':f'proc_{name}'})
            js['textures'].append({'sampler':0,'source':len(js['images'])-1,'name':f'proc_{name}'})
            cache[ck] = len(js['textures'])-1
        pbr['baseColorTexture'] = {'index':cache[ck]}
        pbr['baseColorFactor'] = [1,1,1,base[3] if len(base)>3 else 1]
    # 3) arena scale node 180 -> 42 m
    extra = {}
    if key=='arena':
        scene = js['scenes'][js.get('scene',0)]
        roots = scene['nodes']
        js['nodes'].append({'name':'AION_ARENA_SCALE_42M','scale':[ARENA_SCALE]*3,'children':roots,
            'extras':{'aion_arena_diameter_m':42,'source_diameter_units':180,'scale':ARENA_SCALE}})
        scene['nodes'] = [len(js['nodes'])-1]
        extra = {'arena_scale_applied':ARENA_SCALE,'diameter_m':42.0}
    js['buffers'][0]['byteLength'] = len(binb)
    js.setdefault('asset',{}).setdefault('extras',{}).update(
        {'aion_v003':'procedural textures embedded + box UVs','aion_cycle':'agente1-ciclo2'})
    out = f"{OUT}/aion-agente1-c2-{key}-v003.glb"
    write_glb(out, js, binb)
    # verify reparse
    js2, bin2 = read_glb(out)
    report[key] = {'out':out,'bytes':os.path.getsize(os.path.expanduser(out)),
        'materials':len(mats),'textures':len(js2.get('textures',[])),'images':len(js2.get('images',[])),
        'uv_primitives_added':uv_added,'meshes':len(js2.get('meshes',[])),
        'material_names':[m.get('name') for m in mats], **extra}
    print(key, report[key]['bytes'], 'tex', report[key]['textures'], 'uv+', uv_added, extra)

json.dump(report, open(os.path.expanduser(f"{OUT}/aion-agente1-c2-glb-v003-report.json"),'w'), indent=1)
print('OK')
