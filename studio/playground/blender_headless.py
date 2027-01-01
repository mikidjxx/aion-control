import bpy
# AION cast 3D headless: Cycles CPU, niente GPU richiesta
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.cycles.device = 'CPU'
bpy.context.scene.render.resolution_x = 720
bpy.context.scene.render.resolution_y = 1280
print('AION Blender headless pronto')
