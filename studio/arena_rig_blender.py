"""AION Arena cast rig in Blender (headless, Cycles CPU, zero spend).

Original characters matching the existing arena cast (arena_city_25d):
turquoise monster (cream horns/belly, glow eyes, claws, fur shells),
white/orange robot (hamster-ear antennae, chest core + opening doors
revealing a mini hamster pilot), hamster pilot (glass helmet/headphones).

Each character gets a REAL Armature (root/spine/head/arm.L/arm.R/
forearm.L/forearm.R/leg.L/leg.R; hamster simpler, no forearms) and every
mesh is parented to a bone (parent_type='BONE', world transform preserved
at rest via matrix_parent_inverse). Poses are bone-rotation dicts (degrees,
bone-local XYZ euler; verified empirically: vertical bones X+=bow toward
camera, Z+=tilt screen-left; arm X+=raise sideways, arm.L Z-/arm.R Z+=
swing forward; leg X-=foot forward, leg.L Z-/leg.R Z+=splay outward).
lerp_pose() interpolates two pose dicts (bone eulers, root loc/scale,
chest_open); the discrete expression swaps at t>=0.5.

Usage:
  blender -b --python studio/arena_rig_blender.py [-- --out DIR]
          [--only SUBSTR] [--samples N]
Default out: ~/workspace/aion-arena-rig-library/ (transparent PNG 448x560,
Cycles CPU, samples<=16, denoise) + rig_manifest.json there.
"""
import json, math, os, sys, time
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def _arg(flag, default):
    return argv[argv.index(flag) + 1] if flag in argv else default
OUT = os.path.expanduser(_arg("--out", "~/workspace/aion-arena-rig-library"))
ONLY = _arg("--only", "")
SAMPLES = min(16, int(_arg("--samples", "12")))
os.makedirs(OUT, exist_ok=True)
D = math.radians

# ------------------------------------------------------------------ scene
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras,
             bpy.data.lights):
    pass  # orphans are harmless headless
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 8
scene.render.resolution_x, scene.render.resolution_y = 448, 560
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.15
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.80, 1.0, 1)
bg.inputs[1].default_value = 0.35

def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat(
        "-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 52
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -6.7, 1.40); look_at(cam, (0, 0, 1.22))
scene.camera = cam

def area(name, loc, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy
    ld.shape = "DISK"; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob)
    ob.location = loc; look_at(ob, (0, 0, 1.1)); return ob

area("key", (-3.2, -5.0, 4.2), 380, 4.0, (1.0, 0.96, 0.88))
area("fill", (3.4, -4.5, 1.6), 150, 4.0, (0.85, 0.92, 1.0))
area("rim", (2.6, 3.2, 4.0), 340, 3.0, (0.55, 0.95, 1.0))
sun_data = bpy.data.lights.new("sun", "SUN"); sun_data.energy = 0.7
sun_data.angle = 0.35
sun = bpy.data.objects.new("sun", sun_data); scene.collection.objects.link(sun)
sun.rotation_euler = (D(48), D(-12), D(-28))

# --------------------------------------------------------------- materials
MATS = {}
def mat(name, color, rough=0.55, sss=0.0, metallic=0.0, emission=None,
        estr=1.6, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (
        *[c / 255 for c in color], 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
        bsdf.inputs["Subsurface Scale"].default_value = 0.05
    if emission:
        bsdf.inputs["Emission Color"].default_value = (
            *[c / 255 for c in emission], 1)
        bsdf.inputs["Emission Strength"].default_value = estr
    if alpha < 1.0:  # true Cycles transparency: mix Transparent+Principled
        nt = m.node_tree
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(bsdf.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0],
                     nt.nodes["Material Output"].inputs[0])
    MATS[name] = m
    return m

def fur_shell_mat(layer, alpha):
    """Layered fur shell: noise-striped alpha, sparser/fainter outward."""
    name = f"fur_shell_{layer}"
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (16/255, 122/255, 112/255, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.85
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    lo = 0.38 + layer * 0.09          # outer shells keep fewer strands
    ramp.color_ramp.elements[0].position = lo
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = min(0.95, lo + 0.22)
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = alpha
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
    MATS[name] = m
    return m

# palette sampled from arena_city_25d (original AION cast)
MON_BODY = lambda: mat("mon_body", (18, 166, 148), 0.62, sss=0.38)
MON_DEEP = lambda: mat("mon_deep", (24, 126, 116), 0.68, sss=0.3)
MON_DARK = lambda: mat("mon_dark", (20, 92, 88), 0.6, sss=0.2)
CREAM = lambda: mat("cream", (252, 231, 188), 0.55, sss=0.45)
HORN = lambda: mat("horn", (255, 238, 200), 0.42, sss=0.25)
INK = lambda: mat("ink", (27, 19, 51), 0.4)
EYEW = lambda: mat("eyewhite", (242, 255, 242), 0.22, sss=0.2)
MON_EYE = lambda: mat("mon_eye", (90, 230, 80), 0.25,
                      emission=(120, 255, 90), estr=2.2)
MOUTH = lambda: mat("mouth", (88, 20, 36), 0.5, sss=0.35)
TONGUE = lambda: mat("tongue", (245, 110, 140), 0.55, sss=0.5)
TOOTH = lambda: mat("tooth", (255, 252, 240), 0.3, sss=0.2)
ARMOR = lambda: mat("armor", (250, 252, 255), 0.32, metallic=0.15)
SHADE = lambda: mat("armor_shade", (185, 200, 228), 0.36, metallic=0.35)
RDARK = lambda: mat("robot_dark", (52, 62, 92), 0.42, metallic=0.6)
ORANGE = lambda: mat("orange", (255, 118, 18), 0.42, metallic=0.05)
TEAL_GLOW = lambda: mat("teal_glow", (30, 215, 205), 0.25,
                        emission=(30, 230, 215), estr=3.2)
CYAN_GLOW = lambda: mat("cyan_glow", (90, 240, 255), 0.2,
                        emission=(90, 240, 255), estr=3.4)
VISOR = lambda: mat("visor", (24, 34, 58), 0.16, metallic=0.4)
PINK = lambda: mat("pink", (255, 170, 190), 0.6, sss=0.5)
FUR = lambda: mat("ham_fur", (238, 156, 76), 0.72, sss=0.42)
FUR_DEEP = lambda: mat("ham_deep", (222, 142, 66), 0.75, sss=0.35)
HAM_CREAM = lambda: mat("ham_cream", (255, 240, 214), 0.65, sss=0.5)
CHEEK = lambda: mat("cheek", (255, 150, 150), 0.8, sss=0.6,
                    emission=(255, 120, 130), estr=0.35)
GLASS = lambda: mat("helmet_glass", (190, 235, 255), 0.08, metallic=0.1,
                    alpha=0.14)
GLINT = lambda: mat("glint", (255, 255, 255), 0.1,
                    emission=(255, 255, 255), estr=2.0)

# ------------------------------------------------------------ mesh helpers
class Char:
    def __init__(self, name):
        self.name = name; self.parts = []      # (obj, bone)
        self.objs = {}; self.groups = {}; self.base = {}
    def reg(self, ob, bone, key=None, group=None):
        self.parts.append((ob, bone))
        if key: self.objs[key] = ob
        if group: self.groups.setdefault(group, []).append(ob)
        return ob
    def finish(self, bone_defs):
        self.arm = make_armature(self.name + "_rig", bone_defs)
        self.bone_defs = bone_defs
        bpy.context.view_layer.update()
        # Rigid skinning: one vertex group (weight 1) per mesh + Armature
        # modifier. (parent_type="BONE" was tried first: rest pose was
        # preserved but pose motion pivoted around the wrong point and
        # limbs detached from the body; vertex groups pivot correctly.)
        for ob, bone in self.parts:
            vg = ob.vertex_groups.new(name=bone)
            vg.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
            mod = ob.modifiers.new("rig", "ARMATURE")
            mod.object = self.arm
            ob.parent = self.arm
        for key, ob in self.objs.items():
            self.base[key] = (tuple(ob.location), tuple(ob.rotation_euler),
                              tuple(ob.scale))
        self.arm.hide_render = True
        return self
    def delete(self):
        for ob, _ in self.parts:
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.objects.remove(self.arm, do_unlink=True)

def make_armature(name, bone_defs):
    data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, head, tail, parent in bone_defs:
        b = data.edit_bones.new(bname); b.head = head; b.tail = tail
        if parent:
            b.parent = data.edit_bones[parent]; b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm

def _fin(ob, material, smooth=True):
    if material: ob.data.materials.append(material)
    if smooth:
        for p in ob.data.polygons: p.use_smooth = True
    return ob

def sphere(ch, name, loc, scale, material, bone, key=None, group=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=26, ring_count=18,
                                         location=loc)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    return ch.reg(_fin(ob, material), bone, key, group)

def box(ch, name, loc, scale, material, bone, key=None, group=None,
        bevel=0.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    ob.rotation_euler = rot
    if bevel:
        mod = ob.modifiers.new("bev", "BEVEL"); mod.width = bevel
        mod.segments = 3
    return ch.reg(_fin(ob, material, smooth=False), bone, key, group)

def cyl(ch, name, loc, radius, depth, material, bone, key=None, group=None,
        rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius,
                                        depth=depth, location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return ch.reg(_fin(ob, material), bone, key, group)

def cone(ch, name, loc, r1, depth, material, bone, key=None, group=None,
         rot=(0, 0, 0), r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2,
                                    depth=depth, location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return ch.reg(_fin(ob, material), bone, key, group)

def torus(ch, name, loc, major, minor, material, bone, key=None, group=None,
          rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=30, minor_segments=10,
                                     major_radius=major, minor_radius=minor,
                                     location=loc)
    ob = bpy.context.object; ob.name = name; ob.rotation_euler = rot
    return ch.reg(_fin(ob, material), bone, key, group)

def limb(ch, name, p1, p2, radius, material, bone):
    """Capsule-ish limb segment between two points (cylinder + joint)."""
    a, b = Vector(p1), Vector(p2); mid = (a + b) / 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius,
                                        depth=(b - a).length, location=mid)
    ob = bpy.context.object; ob.name = name
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(
        (b - a).normalized())
    # store as euler so base-transform restore stays simple
    ob.rotation_mode = "XYZ"
    return ch.reg(_fin(ob, material), bone)

def joint(ch, name, loc, r, material, bone):
    return sphere(ch, name, loc, (r, r, r), material, bone)

SHELL_SCALES = [1.02, 1.05, 1.08, 1.10]
SHELL_ALPHAS = [0.85, 0.65, 0.45, 0.28]

# ----------------------------------------------------------------- monster
MON_BONES = [
    ("root", (0, 0, 0.50), (0, 0, 0.82), None),
    ("spine", (0, 0, 0.82), (0, 0, 1.30), "root"),
    ("head", (0, 0, 1.30), (0, 0, 1.82), "spine"),
    ("arm.L", (0.60, 0, 1.30), (0.96, 0, 1.00), "spine"),
    ("forearm.L", (0.96, 0, 1.00), (1.12, 0, 0.60), "arm.L"),
    ("arm.R", (-0.60, 0, 1.30), (-0.96, 0, 1.00), "spine"),
    ("forearm.R", (-0.96, 0, 1.00), (-1.12, 0, 0.60), "arm.R"),
    ("leg.L", (0.32, 0, 0.62), (0.48, 0, 0.10), "root"),
    ("leg.R", (-0.32, 0, 0.62), (-0.48, 0, 0.10), "root"),
]

def build_monster():
    ch = Char("monster")
    # legs + feet + toe claws
    for s, side in ((1, "L"), (-1, "R")):
        joint(ch, f"hip{side}", (s*0.32, 0, 0.62), 0.23, MON_DEEP(),
              f"leg.{side}")
        limb(ch, f"leg{side}", (s*0.32, 0, 0.66), (s*0.48, 0, 0.16),
             0.175, MON_DEEP(), f"leg.{side}")
        sphere(ch, f"foot{side}", (s*0.48, -0.09, 0.10), (0.24, 0.31, 0.11),
               MON_BODY(), f"leg.{side}")
        for i in (-1, 0, 1):
            cone(ch, f"toe{side}{i}", (s*0.48 + i*0.13, -0.40, 0.07),
                 0.045, 0.16, HORN(), f"leg.{side}", rot=(D(96), 0, 0))
    # tail + back spikes
    cone(ch, "tail", (0, 0.52, 0.72), 0.20, 0.85, MON_DEEP(), "root",
         rot=(D(-118), 0, 0))
    for i, z in enumerate((1.62, 1.34, 1.06)):
        cone(ch, f"spike{i}", (0, 0.50, z), 0.11, 0.34, MON_DARK(),
             "spine" if z < 1.5 else "head", rot=(D(-72), 0, 0))
    # arms: upper / forearm / fist / claws
    for s, side in ((1, "L"), (-1, "R")):
        joint(ch, f"shoulder{side}", (s*0.60, 0, 1.30), 0.24, MON_BODY(),
              f"arm.{side}")
        limb(ch, f"upper{side}", (s*0.60, 0, 1.30), (s*0.96, 0, 1.00),
             0.20, MON_BODY(), f"arm.{side}")
        joint(ch, f"elbow{side}", (s*0.96, 0, 1.00), 0.19, MON_BODY(),
              f"forearm.{side}")
        limb(ch, f"fore{side}", (s*0.96, 0, 1.00), (s*1.12, 0, 0.60),
             0.175, MON_BODY(), f"forearm.{side}")
        sphere(ch, f"fist{side}", (s*1.12, -0.02, 0.56), (0.20, 0.19, 0.20),
               MON_BODY(), f"forearm.{side}")
        for i in (-1, 0, 1):
            cone(ch, f"claw{side}{i}", (s*1.12 + i*0.11, -0.13, 0.40),
                 0.042, 0.17, HORN(), f"forearm.{side}", rot=(D(160), 0, 0))
    # body + fur shells + belly + spots
    sphere(ch, "body", (0, 0, 1.08), (0.76, 0.60, 0.86), MON_BODY(), "spine")
    for i, (sc, al) in enumerate(zip(SHELL_SCALES, SHELL_ALPHAS)):
        sphere(ch, f"fur_shell_{i}", (0, 0, 1.08),
               (0.76*sc, 0.60*sc, 0.86*sc), fur_shell_mat(i, al), "spine")
    sphere(ch, "belly", (0, -0.34, 0.84), (0.43, 0.29, 0.47), CREAM(),
           "spine")
    for i, (x, y, z, r) in enumerate(((0.58, -0.30, 1.52, 0.11),
                                      (-0.62, -0.26, 1.30, 0.13),
                                      (0.64, -0.18, 1.02, 0.09),
                                      (-0.55, -0.34, 1.68, 0.08))):
        sphere(ch, f"spot{i}", (x, y, z), (r, r*0.55, r*0.8), MON_DEEP(),
               "head" if z > 1.45 else "spine")
    # horns, cheek spikes, head tufts
    for s, side in ((1, "L"), (-1, "R")):
        cone(ch, f"horn{side}", (s*0.44, 0.02, 2.04), 0.135, 0.66, HORN(),
             "head", rot=(0, s*D(24), 0))
        cone(ch, f"cheekspike{side}", (s*0.72, -0.08, 1.42), 0.09, 0.34,
             MON_DEEP(), "head", rot=(0, s*D(104), 0))
    for i in range(7):
        a = D(-66 + i * 22)
        cone(ch, f"tuft{i}", (math.sin(a)*0.52, -0.05,
                              1.08 + math.cos(a)*0.86), 0.07, 0.26,
             MON_DEEP(), "head", rot=(0, -a, 0))
    # eyes / brows (expression-scaled)
    for s, side in ((1, "L"), (-1, "R")):
        sphere(ch, f"eye{side}", (s*0.26, -0.52, 1.50), (0.135, 0.075, 0.155),
               EYEW(), "head", key=f"eye{side}")
        sphere(ch, f"iris{side}", (s*0.26, -0.585, 1.50),
               (0.088, 0.042, 0.100), MON_EYE(), "head", key=f"iris{side}")
        sphere(ch, f"pupil{side}", (s*0.26, -0.615, 1.50),
               (0.044, 0.022, 0.056), INK(), "head", key=f"pupil{side}")
        sphere(ch, f"glint{side}", (s*0.23, -0.63, 1.56),
               (0.02, 0.012, 0.02), GLINT(), "head", key=f"glint{side}")
        torus(ch, f"spiral{side}", (s*0.26, -0.60, 1.50), 0.075, 0.016,
              MON_DARK(), "head", key=f"spiral{side}", rot=(D(90), 0, 0))
        torus(ch, f"spiral2{side}", (s*0.26, -0.605, 1.50), 0.038, 0.014,
              MON_DARK(), "head", key=f"spiral2{side}", rot=(D(90), 0, 0))
        box(ch, f"brow{side}", (s*0.27, -0.55, 1.71), (0.14, 0.035, 0.03),
            INK(), "head", key=f"brow{side}", bevel=0.015)
    # mouths (one group visible per expression)
    sphere(ch, "mouth_grin", (0, -0.60, 1.28), (0.27, 0.09, 0.10),
           MOUTH(), "head", group="mouth_grin")
    for s in (1, -1):
        cone(ch, f"fang{s}", (s*0.17, -0.66, 1.21), 0.05, 0.18, TOOTH(),
             "head", group="mouth_grin", rot=(D(180), 0, 0))
    sphere(ch, "mouth_roar", (0, -0.58, 1.24), (0.31, 0.11, 0.27),
           MOUTH(), "head", group="mouth_roar")
    sphere(ch, "tongue", (0, -0.64, 1.10), (0.19, 0.07, 0.11), TONGUE(),
           "head", group="mouth_roar")
    for i in range(-2, 3):
        cone(ch, f"tooth{i}", (i*0.11, -0.66, 1.42), 0.045, 0.17, TOOTH(),
             "head", group="mouth_roar", rot=(D(180), 0, 0))
    for s in (1, -1):
        cone(ch, f"lowfang{s}", (s*0.20, -0.66, 1.06), 0.045, 0.15,
             TOOTH(), "head", group="mouth_roar")
    sphere(ch, "mouth_o", (0, -0.62, 1.26), (0.115, 0.065, 0.14), MOUTH(),
           "head", group="mouth_o")
    sphere(ch, "mouth_smile", (0, -0.61, 1.30), (0.23, 0.075, 0.085),
           MOUTH(), "head", group="mouth_smile")
    cone(ch, "smile_fang", (0.13, -0.66, 1.24), 0.045, 0.15, TOOTH(),
         "head", group="mouth_smile", rot=(D(180), 0, 0))
    return ch.finish(MON_BONES)

def monster_expr(ch, expr, chest):
    mouth = {"charge": "mouth_grin", "swing": "mouth_grin",
             "roar": "mouth_roar", "hit": "mouth_o", "dizzy": "mouth_o",
             "sit": "mouth_smile", "wave": "mouth_smile"}.get(expr,
                                                              "mouth_grin")
    for g, obs in ch.groups.items():
        for ob in obs:
            ob.hide_render = ob.hide_viewport = (g != mouth)
    angry = expr in ("charge", "roar", "swing")
    closed = expr in ("sit", "wave")
    dizzy = expr == "dizzy"
    for s, side in ((1, "L"), (-1, "R")):
        for part in ("eye", "iris", "pupil", "glint"):
            ob = ch.objs[part + side]; base = ch.base[part + side]
            ob.scale = (base[2][0], base[2][1],
                        base[2][2] * (0.16 if closed else 1.0))
            ob.hide_render = ob.hide_viewport = (
                dizzy and part in ("iris", "pupil", "glint"))
        for part in ("spiral", "spiral2"):
            ob = ch.objs[part + side]
            ob.hide_render = ob.hide_viewport = not dizzy
        brow = ch.objs["brow" + side]
        brow.rotation_euler = (0, 0, s * D(30 if angry else -8))
        brow.location = (ch.base["brow" + side][0][0],
                         ch.base["brow" + side][0][1],
                         ch.base["brow" + side][0][2]
                         - (0.045 if angry else 0.0))

MONSTER_POSES = {
    "charge": {"_expr": "charge", "_loc": (-0.06, -0.07, 0),
               "spine": (20, 0, 6), "head": (-10, 0, 0),
               "arm.L": (-38, 0, -18), "forearm.L": (42, 0, 0),
               "arm.R": (16, 0, 14), "forearm.R": (44, 0, 0),
               "leg.L": (-42, 0, -8), "leg.R": (34, 0, 10)},
    "roar": {"_expr": "roar", "_loc": (0, 0.03, 0), "_scl": (1.05, 1.05, 1.05),
             "spine": (-6, 0, 0), "head": (-9, 0, 0),
             "arm.L": (68, 0, -50), "forearm.L": (24, 0, -16),
             "arm.R": (68, 0, 50), "forearm.R": (24, 0, 16),
             "leg.L": (0, 0, -14), "leg.R": (0, 0, 14)},
    "swing": {"_expr": "swing", "_loc": (0.08, -0.04, 0),
              "spine": (12, -22, 16), "head": (-6, 0, 8),
              "arm.L": (70, 0, -72), "forearm.L": (8, 0, -22),
              "arm.R": (-44, 0, 14), "forearm.R": (30, 0, 0),
              "leg.L": (-24, 0, -12), "leg.R": (18, 0, 14)},
    "hit": {"_expr": "hit", "_loc": (-0.10, 0.06, 0),
            "spine": (-14, 0, 24), "head": (-8, 0, 18),
            "arm.L": (55, 0, -52), "forearm.L": (30, 0, -20),
            "arm.R": (42, 0, 46), "forearm.R": (50, 0, 20),
            "leg.L": (-30, 0, -6), "leg.R": (12, 0, 20)},
    "dizzy": {"_expr": "dizzy", "_loc": (0.04, -0.06, 0),
              "spine": (8, 0, -15), "head": (14, 0, -22),
              "arm.L": (-16, 0, 0), "forearm.L": (18, 0, 0),
              "arm.R": (-10, 0, 0), "forearm.R": (24, 0, 0),
              "leg.L": (6, 0, -18), "leg.R": (-8, 0, 18)},
    "sit": {"_expr": "sit", "_loc": (0, -0.34, 0),
            "spine": (7, 0, 0), "head": (-6, 0, 6),
            "arm.L": (-24, 0, 0), "forearm.L": (14, 0, 0),
            "arm.R": (-24, 0, 0), "forearm.R": (14, 0, 0),
            "leg.L": (-58, 0, -30), "leg.R": (-58, 0, 30)},
    "wave": {"_expr": "wave", "_loc": (0, 0, 0),
             "spine": (2, 0, -6), "head": (-4, 0, -9),
             "arm.L": (72, 0, -72), "forearm.L": (0, 0, -40),
             "arm.R": (-12, 0, 0), "forearm.R": (16, 0, 0),
             "leg.L": (0, 0, -9), "leg.R": (0, 0, 9)},
}

# ------------------------------------------------------------------- robot
ROB_BONES = [
    ("root", (0, 0, 0.72), (0, 0, 1.00), None),
    ("spine", (0, 0, 1.00), (0, 0, 1.56), "root"),
    ("head", (0, 0, 1.56), (0, 0, 2.06), "spine"),
    ("arm.L", (0.58, 0, 1.48), (0.88, 0, 1.12), "spine"),
    ("forearm.L", (0.88, 0, 1.12), (0.98, 0, 0.74), "arm.L"),
    ("arm.R", (-0.58, 0, 1.48), (-0.88, 0, 1.12), "spine"),
    ("forearm.R", (-0.88, 0, 1.12), (-0.98, 0, 0.74), "arm.R"),
    ("leg.L", (0.28, 0, 0.84), (0.48, 0, 0.12), "root"),
    ("leg.R", (-0.28, 0, 0.84), (-0.48, 0, 0.12), "root"),
]

def build_robot():
    ch = Char("robot")
    for s, side in ((1, "L"), (-1, "R")):
        limb(ch, f"thigh{side}", (s*0.28, 0, 0.86), (s*0.40, 0, 0.48),
             0.175, ARMOR(), f"leg.{side}")
        joint(ch, f"knee{side}", (s*0.40, -0.05, 0.48), 0.155, ORANGE(),
              f"leg.{side}")
        limb(ch, f"shin{side}", (s*0.40, 0, 0.48), (s*0.48, 0, 0.16),
             0.15, SHADE(), f"leg.{side}")
        box(ch, f"foot{side}", (s*0.48, -0.07, 0.10), (0.23, 0.33, 0.095),
            ARMOR(), f"leg.{side}", bevel=0.05)
        box(ch, f"sole{side}", (s*0.48, -0.07, 0.035), (0.24, 0.34, 0.04),
            ORANGE(), f"leg.{side}", bevel=0.03)
    box(ch, "pelvis", (0, 0, 0.88), (0.42, 0.32, 0.17), RDARK(), "root",
        bevel=0.07)
    # torso + waist + panel dots
    box(ch, "torso", (0, 0, 1.32), (0.58, 0.37, 0.50), ARMOR(), "spine",
        bevel=0.13)
    box(ch, "torso_shade", (0.47, 0.02, 1.32), (0.13, 0.36, 0.48), SHADE(),
        "spine", bevel=0.10)
    box(ch, "waist", (0, 0, 0.96), (0.56, 0.38, 0.09), RDARK(), "spine",
        bevel=0.04)
    for i in range(4):
        sphere(ch, f"dot{i}", (-0.36 + i*0.24, -0.39, 0.96),
               (0.035, 0.02, 0.035), TEAL_GLOW(), "spine")
    # chest cavity + mini hamster pilot (revealed when doors open)
    box(ch, "cavity", (0, -0.37, 1.36), (0.35, 0.07, 0.39),
        mat("cavity", (40, 48, 78), 0.5, metallic=0.3), "spine",
        group="cavity", bevel=0.08)
    torus(ch, "cavity_ring", (0, -0.45, 1.36), 0.33, 0.028, TEAL_GLOW(),
          "spine", group="cavity", rot=(D(90), 0, 0))
    sphere(ch, "mini_head", (0, -0.44, 1.34), (0.25, 0.17, 0.23), FUR(),
           "spine", group="cavity")
    sphere(ch, "mini_muzzle", (0, -0.57, 1.24), (0.16, 0.09, 0.12),
           HAM_CREAM(), "spine", group="cavity")
    for s in (1, -1):
        sphere(ch, f"mini_ear{s}", (s*0.18, -0.40, 1.56), (0.09, 0.06, 0.10),
               FUR(), "spine", group="cavity")
        sphere(ch, f"mini_inner{s}", (s*0.18, -0.46, 1.56),
               (0.05, 0.03, 0.06), PINK(), "spine", group="cavity")
        sphere(ch, f"mini_eye{s}", (s*0.10, -0.60, 1.40),
               (0.038, 0.02, 0.05 if s < 0 else 0.012), INK(), "spine",
               group="cavity")
        sphere(ch, f"mini_cheek{s}", (s*0.19, -0.58, 1.26),
               (0.06, 0.025, 0.045), CHEEK(), "spine", group="cavity")
    sphere(ch, "mini_nose", (0, -0.65, 1.30), (0.035, 0.02, 0.028), PINK(),
           "spine", group="cavity")
    box(ch, "mini_tooth", (0, -0.64, 1.18), (0.035, 0.015, 0.045), TOOTH(),
        "spine", group="cavity", bevel=0.008)
    # opening doors (orange panels) + glowing core discs on the seam
    for s, side in ((1, "L"), (-1, "R")):
        box(ch, f"door{side}", (s*0.16, -0.43, 1.36), (0.155, 0.05, 0.35),
            ORANGE(), "spine", key=f"door{side}", bevel=0.05)
        box(ch, f"door_stripe{side}", (s*0.16, -0.49, 1.36),
            (0.05, 0.02, 0.30), ARMOR(), "spine", key=f"door_stripe{side}",
            bevel=0.015)
    for i, (r, m) in enumerate(((0.27, ORANGE()), (0.21, RDARK()),
                                (0.155, TEAL_GLOW()),
                                (0.07, mat("core_white", (255, 255, 255),
                                           0.2, emission=(255, 255, 255),
                                           estr=3.0)))):
        cyl(ch, f"core{i}", (0, -0.50 - i*0.012, 1.36), r, 0.07, m,
            "spine", key=f"core{i}", group="core", rot=(D(90), 0, 0))
    # arms
    for s, side in ((1, "L"), (-1, "R")):
        joint(ch, f"shoulder{side}", (s*0.58, 0, 1.48), 0.21, ORANGE(),
              f"arm.{side}")
        limb(ch, f"upper{side}", (s*0.58, 0, 1.48), (s*0.88, 0, 1.12),
             0.155, ARMOR(), f"arm.{side}")
        joint(ch, f"elbow{side}", (s*0.88, 0, 1.12), 0.135, RDARK(),
              f"forearm.{side}")
        limb(ch, f"fore{side}", (s*0.88, 0, 1.12), (s*0.98, 0, 0.74),
             0.145, SHADE(), f"forearm.{side}")
        box(ch, f"fist{side}", (s*0.98, -0.02, 0.66), (0.175, 0.175, 0.20),
            ARMOR(), f"forearm.{side}", bevel=0.06)
        for i in (-1, 0, 1):
            box(ch, f"groove{side}{i}", (s*0.98 + i*0.09, -0.20, 0.74),
                (0.016, 0.012, 0.09), RDARK(), f"forearm.{side}",
                bevel=0.005)
    # head: helmet, hamster-ear antennae, visor glow eyes
    cyl(ch, "neck", (0, 0, 1.62), 0.16, 0.18, RDARK(), "head")
    box(ch, "head", (0, 0, 1.92), (0.43, 0.35, 0.35), ARMOR(), "head",
        bevel=0.15)
    box(ch, "head_shade", (0.35, 0.02, 1.92), (0.10, 0.34, 0.33), SHADE(),
        "head", bevel=0.09)
    box(ch, "head_stripe", (0, -0.10, 2.20), (0.41, 0.27, 0.065), ORANGE(),
        "head", bevel=0.04)
    for s, side in ((1, "L"), (-1, "R")):
        sphere(ch, f"ear{side}", (s*0.35, -0.02, 2.37), (0.185, 0.11, 0.20),
               ARMOR(), "head")
        sphere(ch, f"ear_inner{side}", (s*0.35, -0.11, 2.37),
               (0.095, 0.04, 0.115), PINK(), "head")
        cyl(ch, f"antenna{side}", (s*0.35, 0, 2.60), 0.018, 0.14, RDARK(),
            "head")
        sphere(ch, f"ant_tip{side}", (s*0.35, 0, 2.70), (0.05, 0.05, 0.05),
               CYAN_GLOW(), "head")
    box(ch, "visor", (0, -0.33, 1.94), (0.34, 0.08, 0.175), VISOR(), "head",
        bevel=0.07)
    for s, side in ((1, "L"), (-1, "R")):
        sphere(ch, f"eye{side}", (s*0.15, -0.40, 1.94), (0.082, 0.04, 0.115),
               CYAN_GLOW(), "head", key=f"eye{side}")
        sphere(ch, f"glint{side}", (s*0.12, -0.44, 2.00),
               (0.025, 0.012, 0.025), GLINT(), "head", key=f"glint{side}")
    sphere(ch, "mouth", (0, -0.36, 1.70), (0.09, 0.03, 0.035), RDARK(),
           "head")
    return ch.finish(ROB_BONES)

def robot_expr(ch, expr, chest):
    open_ = chest >= 0.5
    for ob in ch.groups.get("cavity", []):
        ob.hide_render = ob.hide_viewport = not open_
    for ob in ch.groups.get("core", []):
        ob.hide_render = ob.hide_viewport = open_
    for s, side in ((1, "L"), (-1, "R")):
        for part in ("door", "door_stripe"):
            ob = ch.objs[part + side]; base = ch.base[part + side]
            ob.location = (base[0][0] + s * 0.34 * chest,
                           base[0][1] + 0.10 * chest, base[0][2])
            ob.rotation_euler = (0, -s * D(62) * chest, 0)
        happy = expr in ("hero", "wave")
        eye = ch.objs["eye" + side]; base = ch.base["eye" + side]
        eye.scale = (base[2][0] * (1.25 if happy else 1.0), base[2][1],
                     base[2][2] * (0.22 if happy else 1.0))
        ch.objs["glint" + side].hide_render = happy
        ch.objs["glint" + side].hide_viewport = happy

ROBOT_POSES = {
    "stance": {"_expr": "stance", "_loc": (0, -0.05, 0),
               "spine": (7, 14, 0), "head": (-4, 0, 0),
               "arm.L": (34, 0, -20), "forearm.L": (58, 0, 0),
               "arm.R": (20, 0, 20), "forearm.R": (66, 0, 0),
               "leg.L": (-14, 0, -13), "leg.R": (12, 0, 13)},
    "land": {"_expr": "land", "_loc": (0, -0.24, 0),
             "spine": (24, 0, 0), "head": (-12, 0, 0),
             "arm.L": (-38, 0, 0), "forearm.L": (12, 0, 0),
             "arm.R": (-38, 0, 0), "forearm.R": (12, 0, 0),
             "leg.L": (-20, 0, -24), "leg.R": (-20, 0, 24)},
    "dodge": {"_expr": "dodge", "_loc": (0.0, -0.10, 0),
              "spine": (10, 0, -20), "head": (-4, 0, 12),
              "arm.L": (44, 0, -40), "forearm.L": (30, 0, -14),
              "arm.R": (-34, 0, 26), "forearm.R": (44, 0, 0),
              "leg.L": (-36, 0, -16), "leg.R": (22, 0, 8)},
    "punch": {"_expr": "punch", "_loc": (0.06, -0.06, 0),
              "spine": (9, -24, 10), "head": (-4, 0, 0),
              "arm.L": (64, 0, -26), "forearm.L": (16, 0, 0),
              "arm.R": (-28, 0, 18), "forearm.R": (54, 0, 0),
              "leg.L": (-26, 0, -12), "leg.R": (20, 0, 16)},
    "hero": {"_expr": "hero", "_chest": 1.0, "_loc": (0, 0.02, 0),
             "spine": (-7, 0, 0), "head": (-9, 0, 0),
             "arm.L": (16, 0, 0), "forearm.L": (0, 0, 48),
             "arm.R": (16, 0, 0), "forearm.R": (0, 0, -48),
             "leg.L": (0, 0, -15), "leg.R": (0, 0, 15)},
    "wave": {"_expr": "wave", "_chest": 1.0, "_loc": (0, 0, 0),
             "spine": (2, 0, -6), "head": (-4, 0, -9),
             "arm.L": (72, 0, -72), "forearm.L": (0, 0, -40),
             "arm.R": (-14, 0, 0), "forearm.R": (18, 0, 0),
             "leg.L": (0, 0, -10), "leg.R": (0, 0, 10)},
}

# ----------------------------------------------------------------- hamster
HAM_BONES = [
    ("root", (0, 0, 0.35), (0, 0, 0.62), None),
    ("spine", (0, 0, 0.62), (0, 0, 0.98), "root"),
    ("head", (0, 0, 0.98), (0, 0, 1.42), "spine"),
    ("arm.L", (0.46, 0, 0.94), (0.72, 0, 0.60), "spine"),
    ("arm.R", (-0.46, 0, 0.94), (-0.72, 0, 0.60), "spine"),
    ("leg.L", (0.26, 0, 0.42), (0.38, 0, 0.10), "root"),
    ("leg.R", (-0.26, 0, 0.42), (-0.38, 0, 0.10), "root"),
]

def build_hamster():
    ch = Char("hamster")
    for s, side in ((1, "L"), (-1, "R")):
        limb(ch, f"leg{side}", (s*0.26, 0, 0.44), (s*0.38, 0, 0.14),
             0.14, FUR_DEEP(), f"leg.{side}")
        sphere(ch, f"foot{side}", (s*0.38, -0.10, 0.09), (0.17, 0.24, 0.09),
               HAM_CREAM(), f"leg.{side}")
        limb(ch, f"arm{side}", (s*0.46, 0, 0.94), (s*0.72, 0, 0.60),
             0.135, FUR(), f"arm.{side}")
        sphere(ch, f"paw{side}", (s*0.73, -0.02, 0.56), (0.14, 0.13, 0.14),
               HAM_CREAM(), f"arm.{side}")
    sphere(ch, "body", (0, 0, 0.78), (0.58, 0.48, 0.60), FUR(), "spine")
    sphere(ch, "belly", (0, -0.30, 0.70), (0.40, 0.28, 0.46), HAM_CREAM(),
           "spine")
    torus(ch, "scarf", (0, -0.02, 0.98), 0.44, 0.115,
          mat("scarf", (30, 180, 190), 0.7, sss=0.3), "spine",
          rot=(D(14), 0, 0))
    box(ch, "scarf_tail", (0.34, -0.42, 0.78), (0.11, 0.045, 0.24),
        mat("scarf", (30, 180, 190), 0.7, sss=0.3), "spine", bevel=0.04,
        rot=(0, 0, D(-14)))
    # head
    sphere(ch, "head", (0, 0, 1.30), (0.53, 0.45, 0.49), FUR(), "head")
    sphere(ch, "head_patch", (0.30, -0.30, 1.52), (0.24, 0.20, 0.24),
           FUR_DEEP(), "head")
    for s, side in ((1, "L"), (-1, "R")):
        sphere(ch, f"ear{side}", (s*0.37, 0.02, 1.74), (0.175, 0.09, 0.19),
               FUR(), "head")
        sphere(ch, f"ear_inner{side}", (s*0.37, -0.07, 1.74),
               (0.10, 0.04, 0.115), PINK(), "head")
        sphere(ch, f"cheek_pouch{side}", (s*0.35, -0.32, 1.14),
               (0.22, 0.16, 0.20), HAM_CREAM(), "head")
        sphere(ch, f"cheek{side}", (s*0.40, -0.44, 1.20),
               (0.10, 0.04, 0.07), CHEEK(), "head")
        sphere(ch, f"eye{side}", (s*0.20, -0.43, 1.42),
               (0.078, 0.04, 0.105), INK(), "head", key=f"eye{side}")
        sphere(ch, f"glint{side}", (s*0.17, -0.47, 1.48),
               (0.026, 0.012, 0.026), GLINT(), "head", key=f"glint{side}")
    sphere(ch, "muzzle", (0, -0.40, 1.16), (0.28, 0.18, 0.20), HAM_CREAM(),
           "head")
    sphere(ch, "nose", (0, -0.56, 1.26), (0.055, 0.035, 0.045),
           mat("nose", (240, 110, 130), 0.45, sss=0.5), "head")
    sphere(ch, "mouth", (0, -0.55, 1.13), (0.10, 0.035, 0.05), MOUTH(),
           "head")
    box(ch, "tooth", (0, -0.56, 1.04), (0.05, 0.02, 0.06), TOOTH(), "head",
        bevel=0.012)
    # glass helmet + band + headphones + mic boom
    sphere(ch, "helmet_glass", (0, 0.03, 1.32), (0.61, 0.55, 0.57), GLASS(),
           "head")
    torus(ch, "helmet_band", (0, 0, 1.32), 0.575, 0.065, ARMOR(), "head",
          rot=(D(90), 0, 0))
    box(ch, "helmet_stripe", (0, -0.10, 1.90), (0.16, 0.30, 0.07), ORANGE(),
        "head", bevel=0.03)
    for s, side in ((1, "L"), (-1, "R")):
        cyl(ch, f"headphone{side}", (s*0.58, 0, 1.30), 0.17, 0.11, ORANGE(),
            "head", rot=(0, D(90), 0))
        cyl(ch, f"hp_core{side}", (s*0.64, 0, 1.30), 0.08, 0.05, TEAL_GLOW(),
            "head", rot=(0, D(90), 0))
    limb(ch, "mic_boom", (0.58, -0.06, 1.16), (0.30, -0.47, 1.04), 0.028,
         RDARK(), "head")
    sphere(ch, "mic", (0.27, -0.49, 1.03), (0.055, 0.05, 0.055), RDARK(),
           "head")
    # sunglasses (group, toggled)
    for s, side in ((1, "L"), (-1, "R")):
        box(ch, f"shade{side}", (s*0.21, -0.48, 1.44), (0.185, 0.05, 0.14),
            mat("shades", (26, 30, 48), 0.15, metallic=0.4), "head",
            group="sunglasses", bevel=0.05)
        limb(ch, f"temple{side}", (s*0.38, -0.46, 1.48), (s*0.58, -0.05, 1.42),
             0.025, RDARK(), "head")
        ch.groups.setdefault("sunglasses", []).append(
            ch.parts[-1][0])
    box(ch, "shade_bridge", (0, -0.49, 1.48), (0.09, 0.04, 0.035), RDARK(),
        "head", group="sunglasses", bevel=0.015)
    box(ch, "shade_shine", (-0.24, -0.54, 1.47), (0.10, 0.012, 0.03),
        GLINT(), "head", group="sunglasses", bevel=0.008, rot=(0, 0, D(24)))
    return ch.finish(HAM_BONES)

def hamster_expr(ch, expr, chest):
    shades = expr == "sunglasses"
    for ob in ch.groups.get("sunglasses", []):
        ob.hide_render = ob.hide_viewport = not shades
    for s, side in ((1, "L"), (-1, "R")):
        eye = ch.objs["eye" + side]; base = ch.base["eye" + side]
        wink = expr == "wink" and side == "L"
        eye.scale = (base[2][0] * (1.3 if wink else 1.0), base[2][1],
                     base[2][2] * (0.15 if wink else 1.0))
        eye.hide_render = eye.hide_viewport = shades
        gl = ch.objs["glint" + side]
        gl.hide_render = gl.hide_viewport = shades or wink

HAMSTER_POSES = {
    "pilot": {"_expr": "pilot", "_loc": (0, 0, 0),
              "spine": (6, 0, 0), "head": (-3, 0, 0),
              "arm.L": (6, 0, -36), "arm.R": (6, 0, 36),
              "leg.L": (-16, 0, -10), "leg.R": (-16, 0, 10)},
    "wink": {"_expr": "wink", "_loc": (0, 0.02, 0),
             "spine": (2, 0, -7), "head": (-4, 0, -11),
             "arm.L": (72, 0, -72), "arm.R": (-14, 0, 30),
             "leg.L": (0, 0, -9), "leg.R": (0, 0, 9)},
    "sunglasses": {"_expr": "sunglasses", "_loc": (0, 0, 0),
                   "spine": (-6, 0, 7), "head": (-10, 0, 6),
                   "arm.L": (60, 0, -62), "arm.R": (-18, 0, 0),
                   "leg.L": (0, 0, -12), "leg.R": (0, 0, 12)},
}

# ------------------------------------------------------- pose apply / lerp
def apply_pose(ch, pose, expr_fn):
    for pb in ch.arm.pose.bones:
        pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for bone, eul in pose.items():
        if bone.startswith("_"):
            continue
        ch.arm.pose.bones[bone].rotation_euler = tuple(D(v) for v in eul)
    root = ch.arm.pose.bones["root"]
    # root bone-local axes: X=world X, Y=world up, Z=world -Y (toward cam)
    root.location = pose.get("_loc", (0, 0, 0))
    root.scale = pose.get("_scl", (1, 1, 1))
    expr_fn(ch, pose.get("_expr", ""), pose.get("_chest", 0.0))
    bpy.context.view_layer.update()

def lerp_pose(a, b, t):
    """Interpolate two pose dicts; expression swaps at t>=0.5."""
    out = {"_expr": a.get("_expr") if t < 0.5 else b.get("_expr")}
    for k in set(a) | set(b):
        if k == "_expr":
            continue
        va, vb = a.get(k), b.get(k)
        if k in ("_loc", "_scl"):
            va = va or ((0, 0, 0) if k == "_loc" else (1, 1, 1))
            vb = vb or ((0, 0, 0) if k == "_loc" else (1, 1, 1))
            out[k] = tuple(va[i] + (vb[i] - va[i]) * t for i in range(3))
        elif k == "_chest":
            out[k] = (va or 0.0) + ((vb or 0.0) - (va or 0.0)) * t
        else:
            va = va or (0, 0, 0); vb = vb or (0, 0, 0)
            out[k] = tuple(va[i] + (vb[i] - va[i]) * t for i in range(3))
    return out

# ------------------------------------------------------------------- render
CHARACTERS = [
    ("monster", build_monster, MONSTER_POSES, monster_expr,
     [("monster_charge_roar_25", "charge", "roar", 0.25),
      ("monster_charge_roar_50", "charge", "roar", 0.50),
      ("monster_charge_roar_75", "charge", "roar", 0.75)]),
    ("robot", build_robot, ROBOT_POSES, robot_expr,
     [("robot_stance_punch_50", "stance", "punch", 0.50)]),
    ("hamster", build_hamster, HAMSTER_POSES, hamster_expr, []),
]

manifest = {
    "generator": "studio/arena_rig_blender.py (Blender Cycles CPU)",
    "render": {"size": [448, 560], "samples": SAMPLES, "denoise": True,
               "film_transparent": True, "view_transform": "AgX Punchy"},
    "pose_format": "bone -> [x,y,z] degrees, bone-local XYZ euler; "
                   "_loc root bone-local (x, up, toward-camera); "
                   "_scl root scale; _chest robot door opening 0..1 "
                   "(cavity/core swap at >=0.5); _expr expression name, "
                   "swaps at lerp t>=0.5",
    "fur_shell": {"layers": len(SHELL_SCALES), "scales": SHELL_SCALES,
                  "alphas": SHELL_ALPHAS,
                  "material": "noise-striped alpha (ColorRamp threshold "
                              "rises per layer) mixed with Transparent "
                              "BSDF over subsurface turquoise Principled; "
                              "copies of monster body parented to spine"},
    "materials": {"monster": "subsurface turquoise/cream, emissive green "
                             "iris, fur shells",
                  "robot": "metallic white/orange armor, emissive cyan "
                           "visor eyes + teal chest core",
                  "hamster": "subsurface fur, glass helmet (Transparent+"
                             "Principled mix, alpha 0.14), emissive "
                             "headphone cores"},
    "characters": {}, "files": [], "interpolations": [],
}
t0 = time.time()
for name, builder, poses, expr_fn, interps in CHARACTERS:
    ch = builder()
    manifest["characters"][name] = {
        "bones": [{"name": b, "parent": p, "head": list(h), "tail": list(t)}
                  for b, h, t, p in ch.bone_defs],
        "mesh_parenting": "rigid vertex-group skinning (weight 1) + Armature modifier for every mesh "
                          f"({len(ch.parts)} meshes)",
        "poses": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv)
                      for kk, vv in v.items()} for k, v in poses.items()},
    }
    jobs = [(f"{name}_{p}", poses[p]) for p in poses]
    for fname, pa, pb, t in interps:
        jobs.append((fname, lerp_pose(poses[pa], poses[pb], t)))
        manifest["interpolations"].append(
            {"file": fname + ".png", "from": pa, "to": pb, "t": t})
    for fname, pose in jobs:
        if ONLY and ONLY not in fname:
            continue
        apply_pose(ch, pose, expr_fn)
        path = os.path.join(OUT, fname + ".png")
        scene.render.filepath = path
        ts = time.time()
        bpy.ops.render.render(write_still=True)
        manifest["files"].append(fname + ".png")
        print(f"RENDER {fname}.png {time.time()-ts:.1f}s", flush=True)
    ch.delete()

manifest["render_seconds_total"] = round(time.time() - t0, 1)
if not ONLY:
    with open(os.path.join(OUT, "rig_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
print(f"DONE {len(manifest['files'])} sprites in "
      f"{manifest['render_seconds_total']}s -> {OUT}")
