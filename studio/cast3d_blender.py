"""Cast 3D toon AION in Blender (headless): astronauta, criceto, alieno,
Robotino, AION, carota. Primitive scolpite/composte con materiali definiti
(subsurface approssimato, roughness, emissive), pose parametriche (braccia/
testa/corpo ruotano come un rig a ossa semplici), espressioni (occhi/bocca/
sopracciglia scalano), mani con dita (capsule). Render Eevee software-GL su
trasparente; outline/rim toon aggiunti in compositing PIL (cast3d_toon_25d).
Uso: blender -b --python cast3d_blender.py -- <outdir> [poses]
"""
import math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/cast3d"
POSES = argv[1].split(",") if len(argv) > 1 else ["wave", "run", "wow", "dance"]
os.makedirs(OUT, exist_ok=True)

# --------------------------------------------------------------- materiali
MATS = {}
def mat(name, color, rough=0.55, sss=0.0, metallic=0.0, emission=None,
        alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*[c / 255 for c in color], 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if sss:
        try:
            bsdf.inputs["Subsurface Weight"].default_value = sss
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
            bsdf.inputs["Subsurface Scale"].default_value = 0.06
        except Exception:
            pass
    if emission:
        try:
            bsdf.inputs["Emission Color"].default_value = (
                *[c / 255 for c in emission], 1)
            bsdf.inputs["Emission Strength"].default_value = 1.6
        except Exception:
            pass
    if alpha < 1:
        # vetro/bolla veri in Cycles: mix Transparent + Principled
        nt = m.node_tree
        out = nt.nodes["Material Output"]
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(bsdf.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        m.blend_method = "BLEND"
    MATS[name] = m
    return m

WHITE = lambda: mat("suit", (245, 248, 255), 0.42, sss=0.15)
SKIN = lambda: mat("skin", (255, 205, 160), 0.6, sss=0.55)
INK = lambda: mat("ink", (28, 22, 48), 0.35)
EYEW = lambda: mat("eyewhite", (255, 255, 255), 0.25)

def _finish(ob, material, parent=None, smooth=True):
    if material:
        ob.data.materials.append(material)
    if smooth and hasattr(ob.data, "polygons"):
        for p in ob.data.polygons:
            p.use_smooth = True
    if parent:
        ob.parent = parent
    return ob

def sphere(name, loc, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18,
                                         location=loc)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    return _finish(ob, material, parent)

def box(name, loc, scale, material, parent=None, bevel=0.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    ob.rotation_euler = rot
    mod = ob.modifiers.new("bev", "BEVEL"); mod.width = bevel
    mod.segments = 3
    return _finish(ob, material, parent, smooth=False)

def cyl(name, loc, radius, depth, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius,
                                        depth=depth, location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return _finish(ob, material, parent)

def cone(name, loc, r1, r2, depth, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2,
                                    depth=depth, location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return _finish(ob, material, parent)

def torus(name, loc, major, minor, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=10,
                                     major_radius=major, minor_radius=minor,
                                     location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return _finish(ob, material, parent)

def limb(name, shoulder, length, radius, material, parent, angle_z,
         hand_mat=None, fingers=True):
    """Braccio/gamba come osso: pivot alla spalla, mano con 3 dita capsule."""
    pivot = bpy.data.objects.new(name + "_pivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = shoulder; pivot.parent = parent
    pivot.rotation_euler = (0, angle_z, 0)  # braccio lungo -Z: swing su Y
    cyl(name, (0, 0, -length / 2), radius, length, material, pivot)
    sphere(name + "_hand", (0, 0, -length), (radius * 1.5,) * 3,
           hand_mat or material, pivot)
    if fingers:
        for i, dz in enumerate((-0.5, 0.0, 0.5)):
            cyl(f"{name}_finger{i}", (dz * radius * 1.1, -radius * 0.4,
                                      -length - radius * 1.7),
                radius * 0.34, radius * 2.0, hand_mat or material, pivot,
                rot=(0.35, 0, dz * 0.5))
    return pivot

def eyes(parent, y, z, gap, r=0.075, expr="felice", look=0.0):
    big = 1.35 if expr == "wow" else 1.0
    squint = 0.45 if expr == "risata" else 1.0
    for s in (-1, 1):
        sphere("eye", (s * gap, y, z), (r, r * 0.55, r * 1.25 * big * squint),
               EYEW(), parent)
        sphere("pupil", (s * gap + look, y - r * 0.5, z),
               (r * 0.48, r * 0.3, r * 0.62 * big), INK(), parent)
        sphere("glint", (s * gap + r * 0.3, y - r * 0.72, z + r * 0.4),
               (r * 0.16,) * 3, mat("glint", (255, 255, 255), 0.1,
                                    emission=(255, 255, 255)), parent)
        brow = box("brow", (s * gap, y - r * 0.2, z + r * 1.7),
                   (r * 1.05, r * 0.24, r * 0.17), INK(), parent, bevel=0.01,
                   rot=(0, 0, s * (0.45 if expr == "determinato" else
                                   -0.25 if expr == "wow" else 0.08)))

def mouth(parent, y, z, w=0.11, expr="felice", color=(150, 60, 70)):
    if expr == "wow":
        sphere("mouth", (0, y, z), (w * 0.62, w * 0.4, w * 0.85),
               mat("mouthdark", (110, 40, 55), 0.5, sss=0.3), parent)
    else:
        # sorriso: mezza-luna schiacciata, non anello intero
        sphere("mouth", (0, y, z), (w * 1.15, w * 0.35,
               w * (0.75 if expr == "risata" else 0.42)),
               mat("lips", color, 0.5, sss=0.4), parent)
        if expr == "risata":
            box("tongue", (0, y - w * 0.1, z - w * 0.25),
                (w * 0.55, w * 0.2, w * 0.3),
                mat("tongue", (255, 130, 150), 0.6, sss=0.6), parent,
                bevel=0.02)

def cheeks(parent, y, z, gap, r=0.07):
    m = mat("cheek", (255, 150, 150), 0.8, sss=0.7,
            emission=(255, 120, 130))
    for s in (-1, 1):
        sphere("cheek", (s * gap, y, z), (r, r * 0.35, r * 0.7), m, parent)

POSE_ARM = {  # (sinistro, destro) angoli Z braccia; tilt corpo; salto
    "wave": (2.6, 0.5, 0.06, 0.0), "run": (-0.9, 0.9, 0.16, 0.05),
    "wow": (2.2, -2.2, 0.0, 0.12), "dance": (2.9, -0.7, -0.14, 0.08),
    "reach": (0.4, -1.5, 0.1, 0.0), "hesitate": (0.5, -1.15, 0.05, 0.0),
}
EXPR = {"wave": "felice", "run": "determinato", "wow": "wow",
        "dance": "risata", "reach": "wow", "hesitate": "wow"}

def root_of(name, pose):
    r = bpy.data.objects.new(name + "_root", None)
    bpy.context.collection.objects.link(r)
    _, _, tilt, jump = POSE_ARM[pose]
    r.rotation_euler = (0, 0, tilt); r.location = (0, 0, jump)
    return r

# --------------------------------------------------------------- personaggi
def build_astronauta(pose):
    r = root_of("astronauta", pose); expr = EXPR[pose]
    sphere("body", (0, 0, 0.95), (0.42, 0.34, 0.5), WHITE(), r)
    box("pack", (0, 0.36, 1.05), (0.34, 0.16, 0.44),
        mat("pack", (30, 155, 224), 0.45), r)
    sphere("head", (0, -0.02, 1.72), (0.3, 0.28, 0.32), SKIN(), r)
    sphere("hair", (0, 0.05, 1.93), (0.31, 0.28, 0.2),
           mat("hair", (91, 52, 24), 0.85), r)  # ciuffo (spring in 2.5D)
    eyes(r, -0.27, 1.76, 0.115, 0.07, expr)
    mouth(r, -0.29, 1.58, 0.085, expr); cheeks(r, -0.26, 1.62, 0.2, 0.055)
    sphere("helmet", (0, 0, 1.74), (0.44, 0.42, 0.46),
           mat("glass", (190, 235, 255), 0.08, alpha=0.22), r)
    torus("collar", (0, 0, 1.38), 0.3, 0.07,
          mat("collar", (255, 190, 60), 0.4, metallic=0.4), r)
    box("chest", (0, -0.34, 1.12), (0.2, 0.05, 0.16),
        mat("chest", (38, 198, 255), 0.35, emission=(38, 150, 255)), r)
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.42, 0, 1.22), 0.52, 0.1, WHITE(), r, la, SKIN())
    limb("armR", (0.42, 0, 1.22), 0.52, 0.1, WHITE(), r, ra, SKIN())
    for s in (-1, 1):
        limb("leg", (s * 0.19, 0, 0.52), 0.42, 0.12, WHITE(), r,
             s * (0.55 if pose == "run" else 0.14),
             mat("boot", (230, 59, 59), 0.5), fingers=False)
    cyl("antenna", (0.3, 0.1, 2.25), 0.018, 0.3, INK(), r, rot=(0, 0.3, 0))
    sphere("antball", (0.35, 0.1, 2.42), (0.05,) * 3,
           mat("ant", (255, 92, 168), 0.3, emission=(255, 92, 168)), r)
    return r

def build_criceto(pose):
    r = root_of("criceto", pose); expr = EXPR[pose]
    fur = mat("fur", (245, 160, 70), 0.9, sss=0.35)
    cream = mat("cream", (255, 240, 215), 0.9, sss=0.45)
    sphere("body", (0, 0, 0.78), (0.52, 0.46, 0.62), fur, r)
    sphere("belly", (0, -0.3, 0.66), (0.36, 0.24, 0.44), cream, r)
    for s in (-1, 1):
        sphere("ear", (s * 0.36, 0.05, 1.42), (0.17, 0.1, 0.19), fur, r)
        sphere("earin", (s * 0.36, -0.05, 1.42), (0.1, 0.05, 0.12),
               mat("pink", (255, 170, 190), 0.8, sss=0.6), r)
        sphere("foot", (s * 0.26, -0.18, 0.14), (0.17, 0.24, 0.1),
               mat("pink", (255, 170, 190), 0.8, sss=0.6), r)
    eyes(r, -0.42, 1.08, 0.19, 0.095, expr)
    sphere("nose", (0, -0.5, 0.92), (0.07, 0.05, 0.055),
           mat("nose", (240, 110, 140), 0.45, sss=0.6), r)
    box("teeth", (0, -0.47, 0.76), (0.075, 0.03, 0.09), EYEW(), r, bevel=0.015)
    cheeks(r, -0.4, 0.9, 0.34, 0.085)
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.48, -0.05, 0.92), 0.4, 0.095, fur, r, la, cream)
    limb("armR", (0.48, -0.05, 0.92), 0.4, 0.095, fur, r, ra, cream)
    sphere("bubble", (0, 0, 0.92), (0.78, 0.72, 0.82),
           mat("bubble", (190, 235, 255), 0.06, alpha=0.16), r)
    return r

def build_alieno(pose):
    r = root_of("alieno", pose); expr = EXPR[pose]
    skin = mat("alien", (120, 235, 150), 0.55, sss=0.65)
    sphere("body", (0, 0, 0.82), (0.36, 0.3, 0.52), skin, r)
    sphere("belly", (0, -0.22, 0.72), (0.24, 0.16, 0.34),
           mat("alienbelly", (215, 255, 220), 0.7, sss=0.6), r)
    sphere("head", (0, 0, 1.62), (0.42, 0.36, 0.4), skin, r)
    for i, sx in enumerate((-0.24, 0.0, 0.24)):
        cyl("stalk", (sx, 0, 2.08), 0.028, 0.34, skin, r, rot=(0, sx * 0.9, 0))
        sphere("stalkeye", (sx * 1.25, -0.05, 2.3), (0.1, 0.08, 0.12),
               EYEW(), r)
        sphere("stalkpupil", (sx * 1.25, -0.12, 2.3), (0.05, 0.035, 0.07),
               INK(), r)
    eyes(r, -0.33, 1.66, 0.16, 0.085, expr)
    mouth(r, -0.35, 1.42, 0.1, expr, color=(40, 130, 80))
    cheeks(r, -0.3, 1.5, 0.27, 0.06)
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.36, 0, 1.05), 0.56, 0.075, skin, r, la, skin)
    limb("armR", (0.36, 0, 1.05), 0.56, 0.075, skin, r, ra, skin)
    for s in (-1, 1):
        limb("leg", (s * 0.16, 0, 0.4), 0.34, 0.09, skin, r, s * 0.18,
             skin, fingers=False)
    return r

def build_robotino(pose):
    r = root_of("robotino", pose); expr = EXPR[pose]
    metal = mat("robot", (190, 205, 225), 0.32, metallic=0.75)
    dark = mat("robotdark", (70, 85, 115), 0.4, metallic=0.6)
    box("body", (0, 0, 0.88), (0.4, 0.32, 0.46), metal, r, bevel=0.09)
    box("head", (0, 0, 1.72), (0.44, 0.36, 0.36), metal, r, bevel=0.1)
    box("screen", (0, -0.35, 1.74), (0.34, 0.03, 0.26),
        mat("screen", (24, 34, 70), 0.2, emission=(30, 60, 130)), r, bevel=0.03)
    eyes(r, -0.38, 1.8, 0.15, 0.075, expr)
    mouth(r, -0.39, 1.6, 0.08, expr, color=(120, 240, 255))
    sphere("heart", (0, -0.33, 1.0), (0.13, 0.05, 0.15),
           mat("heart", (255, 209, 46), 0.3, emission=(255, 190, 40)), r)
    cyl("antenna", (0, 0, 2.22), 0.025, 0.3, dark, r)
    sphere("antball", (0, 0, 2.42), (0.07,) * 3,
           mat("ant2", (255, 92, 92), 0.3, emission=(255, 70, 70)), r)
    for s in (-1, 1):
        cyl("ear", (s * 0.48, 0, 1.72), 0.11, 0.1, dark, r,
            rot=(0, math.radians(90), 0))
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.42, 0, 1.14), 0.5, 0.085, dark, r, la, metal)
    limb("armR", (0.42, 0, 1.14), 0.5, 0.085, dark, r, ra, metal)
    for s in (-1, 1):
        limb("leg", (s * 0.19, 0, 0.46), 0.36, 0.1, dark, r, s * 0.15,
             metal, fingers=False)
    return r

def build_aion(pose):
    r = root_of("aion", pose); expr = EXPR[pose]
    shark = mat("shark", (110, 160, 205), 0.5, sss=0.4)
    mane = mat("mane", (245, 170, 60), 0.95)
    sphere("body", (0, 0, 0.9), (0.44, 0.36, 0.54),
           mat("tux", (32, 32, 48), 0.65), r)
    cone("shirt", (0, -0.3, 1.02), 0.2, 0.05, 0.55, EYEW(), r,
         rot=(math.radians(180), 0, 0))
    box("tie", (0, -0.38, 1.12), (0.07, 0.03, 0.2),
        mat("tie", (255, 190, 80), 0.7), r, bevel=0.02)  # cravatta gazzella
    sphere("mane", (0, 0.1, 1.78), (0.56, 0.42, 0.58), mane, r)
    sphere("head", (0, -0.14, 1.78), (0.4, 0.38, 0.42), shark, r)
    cone("snout", (0, -0.48, 1.66), 0.24, 0.1, 0.34, shark, r,
         rot=(math.radians(-90), 0, 0))
    cone("fin", (0, 0.05, 2.28), 0.16, 0.02, 0.34, shark, r, rot=(0.35, 0, 0))
    eyes(r, -0.46, 1.92, 0.16, 0.08, expr)
    mouth(r, -0.62, 1.56, 0.13, expr, color=(90, 50, 70))
    cone("goldtooth", (0.09, -0.63, 1.47), 0.045, 0.005, 0.13,
         mat("gold", (255, 205, 60), 0.25, metallic=0.9), r,
         rot=(math.radians(180), 0, 0))
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.44, 0, 1.18), 0.52, 0.11,
         mat("tux", (32, 32, 48), 0.65), r, la, shark)
    limb("armR", (0.44, 0, 1.18), 0.52, 0.11,
         mat("tux", (32, 32, 48), 0.65), r, ra, shark)
    for s in (-1, 1):
        limb("leg", (s * 0.2, 0, 0.44), 0.38, 0.12,
             mat("tux", (32, 32, 48), 0.65), r, s * 0.16, INK(),
             fingers=False)
    return r

def build_carota(pose):
    r = root_of("carota", pose); expr = EXPR[pose]
    orange = mat("carrot", (250, 130, 40), 0.6, sss=0.5)
    cone("body", (0, 0, 0.95), 0.42, 0.05, 1.5, orange, r,
         rot=(math.radians(180), 0, 0))
    for i, z in enumerate((1.35, 1.05, 0.72)):
        torus("ring", (0, 0, z), 0.4 - i * 0.09, 0.028,
              mat("carrotring", (215, 95, 25), 0.7), r)
    leaf = mat("leaf", (70, 200, 90), 0.8, sss=0.35)
    for i, a in enumerate((-0.55, -0.2, 0.2, 0.55)):
        cone("leaf", (a * 0.45, 0, 1.95), 0.11, 0.015, 0.62, leaf, r,
             rot=(0, a, 0))
    eyes(r, -0.36, 1.32, 0.15, 0.08, expr)
    mouth(r, -0.38, 1.12, 0.09, expr, color=(150, 70, 30))
    cheeks(r, -0.34, 1.18, 0.25, 0.06)
    cyl("whistle", (0.16, -0.42, 0.98), 0.045, 0.12,
        mat("whistle", (255, 209, 46), 0.3, metallic=0.5), r,
        rot=(math.radians(90), 0, 0))
    la, ra, _, _ = POSE_ARM[pose]
    limb("armL", (-0.38, 0, 1.15), 0.46, 0.075, orange, r, la, orange)
    limb("armR", (0.38, 0, 1.15), 0.46, 0.075, orange, r, ra, orange)
    for s in (-1, 1):
        sphere("foot", (s * 0.16, -0.1, 0.16), (0.13, 0.2, 0.09),
               mat("shoe", (60, 60, 90), 0.55), r)
    return r

BUILDERS = {"astronauta": build_astronauta, "criceto": build_criceto,
            "alieno": build_alieno, "robotino": build_robotino,
            "aion": build_aion, "carota": build_carota}

# --------------------------------------------------------------- scena
def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.curves):
        pass

def setup():
    scene = bpy.context.scene
    # Eevee bloccato in VM (libEGL assente, verificato): Cycles CPU toon-ish
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU"
    scene.render.resolution_x = 384
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds["World"] if "World" in bpy.data.worlds else \
        bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.55, 0.65, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.28
    # camera fotografica: focale ritratto, DOF leggero
    cam = bpy.data.cameras.new("cam"); cam.lens = 62
    cam.dof.use_dof = True; cam.dof.focus_distance = 6.2
    cam.dof.aperture_fstop = 5.6
    co = bpy.data.objects.new("cam", cam)
    bpy.context.collection.objects.link(co)
    co.location = (0.55, -6.2, 1.45)
    co.rotation_euler = (math.radians(88), 0, math.radians(5))
    scene.camera = co
    # rig luci key/fill/rim
    for name, loc, energy, color in (
            ("key", (-3.2, -4.5, 4.2), 240, (1.0, 0.95, 0.88)),
            ("fill", (3.4, -3.5, 1.6), 80, (0.75, 0.85, 1.0)),
            ("rim", (2.2, 3.2, 3.6), 320, (0.55, 0.9, 1.0))):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy; ld.color = color; ld.shape = "DISK"; ld.size = 2.4
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = Vector((0, 0, 1.15)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def main():
    for name, builder in BUILDERS.items():
        for pose in POSES:
            clear(); setup(); builder(pose)
            bpy.context.scene.render.filepath = os.path.join(
                OUT, f"{name}_{pose}.png")
            bpy.ops.render.render(write_still=True)
            print("RENDERED", name, pose, flush=True)

if __name__ == "__main__":
    main()
