"""Operator-run Blender mesh deformation smoke test (not a finished character).
Run: blender -b -t 2 -noaudio --python studio/blender_rig_probe.py -- OUTPUT_DIR
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1])
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
# A tapered multi-segment mesh in the XZ plane, proof of joint blending.
verts=[]; faces=[]; rings=9
for i in range(rings):
    x=i*.25; w=.27*(1-i/(rings+1))
    verts.extend([(x,0,-w),(x,0,w)])
for i in range(rings-1): faces.append((2*i,2*i+1,2*i+3,2*i+2))
mesh=bpy.data.meshes.new("TailMesh");mesh.from_pydata(verts,[],faces);mesh.update()
obj=bpy.data.objects.new("TailMesh",mesh);bpy.context.collection.objects.link(obj)
arm=bpy.data.armatures.new("RaptorProbe");rig=bpy.data.objects.new("RaptorProbe",arm)
bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
parent=None
for i in range(3):
    bone=arm.edit_bones.new("tail_"+str(i));bone.head=(i*2/3,0,0);bone.tail=((i+1)*2/3,0,0)
    if parent: bone.parent=parent;bone.use_connect=True
    parent=bone
bpy.ops.object.mode_set(mode="OBJECT")
groups=[obj.vertex_groups.new(name="tail_"+str(i)) for i in range(3)]
for i in range(rings):
    x=i*.25; t=max(0,min(2,x/(2/3)-.5));a=int(t);b=min(a+1,2);blend=t-a
    groups[a].add([2*i,2*i+1],1-blend,"REPLACE")
    if blend: groups[b].add([2*i,2*i+1],blend,"REPLACE")
mod=obj.modifiers.new("Weighted armature","ARMATURE");mod.object=rig;obj.parent=rig
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=24;scene.render.fps=24
for frame,angles in [(1,(0,0,0)),(12,(10,-30,48)),(24,(0,0,0))]:
    for i,angle in enumerate(angles):
        bone=rig.pose.bones["tail_"+str(i)];bone.rotation_mode="XYZ";bone.rotation_euler=(0,0,math.radians(angle));bone.keyframe_insert(data_path="rotation_euler",frame=frame)
def points(f):
    scene.frame_set(f);bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    p=[v.co.copy() for v in m.vertices];ev.to_mesh_clear();return p
a,b=points(1),points(12)
displacements=[(x-y).length for x,y in zip(a,b)]
result={"status":"pass" if max(displacements)>.20 and min(displacements)<.01 else "fail","mesh_vertices":len(a),"bones":len(arm.bones),"max_vertex_displacement":round(max(displacements),4),"root_displacement":round(min(displacements),4),"renderer":"Blender "+bpy.app.version_string,"note":"synthetic weighted tail; not full dinosaur rig"}
# Preserve an editable fixture; no video or claim of improved finished footage.
bpy.ops.wm.save_as_mainfile(filepath=str(out/"weighted_tail.blend"))
(out/"rig_probe.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result));sys.exit(0 if result["status"]=="pass" else 2)
