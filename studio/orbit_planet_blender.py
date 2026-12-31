"""Pianeta gelatina hero AION ORBIT: Blender Cycles CPU headless.

Uso: blender -b --factory-startup -noaudio --python studio/orbit_planet_blender.py
Output: ~/workspace/tools/orbit-planet.png (512px, trasparente).
Misurato 2026-12-31: 32 samples + denoise = ~38s su questa VM.
Eevee/Workbench non usabili qui (libEGL assente): Cycles e' la via vera.
"""
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.render.resolution_x=512; sc.render.resolution_y=512; sc.render.film_transparent=True
sc.render.filepath='/home/hatch/workspace/tools/orbit-planet.png'
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6, location=(0,0,0))
ob=bpy.context.object; bpy.ops.object.shade_smooth()
def mat(name,c,rough=0.25,sss=0.6):
 m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough
 try:
  b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,0.4,0.6)
 except Exception: pass
 return m
ob.data.materials.append(mat('jelly',(0.95,0.22,0.55)))
# jelly blobs on surface
import random; random.seed(7)
for i in range(26):
    th=random.uniform(0,6.28); ph=random.uniform(0.3,2.6)
    x=1.58*math.sin(ph)*math.cos(th); y=1.58*math.sin(ph)*math.sin(th); z=1.58*math.cos(ph)
    if y>0.4: continue
    bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.12,0.3), location=(x,y,z))
    o=bpy.context.object; bpy.ops.object.shade_smooth()
    mm=mat('b',(1,0.5,0.78) if i%2 else (1,0.79,0.16))
    o.data.materials.append(mm)
# ring
bpy.ops.mesh.primitive_torus_add(major_radius=2.5, minor_radius=0.09, location=(0,0,0), rotation=(math.radians(16),0,math.radians(-14)))
o=bpy.context.object; mm=mat('ring',(1,0.79,0.16),0.35,0); o.data.materials.append(mm)
bpy.ops.object.light_add(type='SUN', location=(4,-6,6), rotation=(0.9,0.3,0.5))
bpy.context.object.data.energy=4
bpy.ops.object.light_add(type='POINT', location=(-5,-4,2))
bpy.context.object.data.energy=120; bpy.context.object.data.color=(0.5,0.7,1)
bpy.ops.object.camera_add(location=(0,-8.5,1.2), rotation=(math.radians(82),0,0))
sc.camera=bpy.context.object
bpy.ops.render.render(write_still=True)
print('DONE')
