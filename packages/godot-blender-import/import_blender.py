"""Blender headless import: blender -b --python this_file.py"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="hamster_prop.glb")
for o in bpy.context.scene.objects:
    o.scale = (0.740741,) * 3
    o.location = (-0.0, 0.0, 0.207407)  # glTF Y-up -> Blender Z-up
bpy.ops.wm.save_as_mainfile(filepath="aion_prop.blend")
