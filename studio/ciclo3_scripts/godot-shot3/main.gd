
extends Node3D
var mode := "beauty"
var aion: Node3D
var jaw: Node3D
var rival: Node3D
var eye_mat: StandardMaterial3D
var cam: Camera3D
var fin: Node3D
# id: 1 aion 2 rivale 3 megalodonte 4 pubblico 5 foreground 6 piattaforma/arena
func mat(color: Color, id: int, depth_g: float) -> StandardMaterial3D:
    var m := StandardMaterial3D.new()
    if mode == "id":
        var cols = {1:Color(1,0,0),2:Color(0,1,0),3:Color(0,0,1),4:Color(1,1,0),5:Color(1,0,1),6:Color(0.25,0.25,0.25)}
        m.albedo_color = cols[id]; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    elif mode == "depth":
        m.albedo_color = Color(depth_g,depth_g,depth_g); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    else:
        m.albedo_color = color; m.roughness = 0.85
    return m
func add(parent: Node, mesh: Mesh, pos: Vector3, color: Color, id: int, dg: float, rot := Vector3.ZERO, scl := Vector3.ONE) -> MeshInstance3D:
    var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.position = pos; mi.rotation = rot; mi.scale = scl
    mi.material_override = mat(color,id,dg); parent.add_child(mi); return mi
func box(s: Vector3) -> BoxMesh:
    var m := BoxMesh.new(); m.size = s; return m
func sph(r: float) -> SphereMesh:
    var m := SphereMesh.new(); m.radius = r; m.height = r*2.0; m.radial_segments = 20; m.rings = 12; return m
func cap(r: float, h: float) -> CapsuleMesh:
    var m := CapsuleMesh.new(); m.radius = r; m.height = h; m.radial_segments = 16; return m
func cyl(rt: float, rb: float, h: float) -> CylinderMesh:
    var m := CylinderMesh.new(); m.top_radius = rt; m.bottom_radius = rb; m.height = h; m.radial_segments = 36; return m
func tor(ri: float, ro: float) -> TorusMesh:
    var m := TorusMesh.new(); m.inner_radius = ri; m.outer_radius = ro; m.rings = 24; m.ring_segments = 10; return m
func _ready() -> void:
    var args = OS.get_cmdline_user_args()
    if args.size() > 0: mode = args[0]
    var we := WorldEnvironment.new(); var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color(0.08,0.05,0.16) if mode=="beauty" else (Color(0,0,0) if mode=="id" else Color(0.05,0.05,0.05))
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color(0.55,0.5,0.7); env.ambient_light_energy = 0.9
    we.environment = env; add_child(we)
    var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-45,-30,0); sun.light_energy = 1.6; add_child(sun)
    var fill := OmniLight3D.new(); fill.position = Vector3(-4,4,6); fill.light_color = Color(1,0.75,0.4); fill.light_energy = 1.2; add_child(fill)
    # arena: piattaforma r13 scalata scena, fossato, vulcano fondo, pubblico
    add(self, cyl(7.5,7.5,0.4), Vector3(0,-0.2,-1), Color(0.45,0.3,0.22), 6, 0.45)
    add(self, tor(7.6,8.6), Vector3(0,0.02,-1), Color(0.1,0.35,0.5), 6, 0.35)
    add(self, cyl(0.2,5.0,6.0), Vector3(0,3.0,-14), Color(0.3,0.16,0.2), 6, 0.12)
    add(self, sph(0.55), Vector3(0,6.1,-14), Color(1,0.4,0.08), 6, 0.12)
    for i in range(14):
        var x = -7.8 + i*1.2
        add(self, sph(0.32), Vector3(x,1.0,-8.5), Color(0.5,0.35,0.6), 4, 0.2)
        add(self, cap(0.28,0.9), Vector3(x,0.45,-8.5), Color(0.35,0.25,0.5), 4, 0.2)
    # megalodonte: pinna unica nel fossato lontano
    fin = Node3D.new(); fin.position = Vector3(-4.3,0.55,-6.0); add_child(fin)
    add(fin, cyl(0.02,0.55,1.1), Vector3.ZERO, Color(0.25,0.45,0.6), 3, 0.25, Vector3(0,0,0.35), Vector3(1,1,0.35))
    # AION sinistra 2.6m, profilo verso destra
    aion = Node3D.new(); aion.position = Vector3(-1.7,0,0.6); add_child(aion)
    var teal = Color(0.1,0.65,0.65); var gold = Color(0.95,0.7,0.15); var dark = Color(0.08,0.08,0.14)
    add(aion, cap(0.42,1.5), Vector3(0,1.05,0), dark, 1, 0.72)               # smoking
    add(aion, box(Vector3(0.16,0.7,0.5)), Vector3(0.38,1.25,0), Color(0.95,0.93,0.85), 1, 0.72) # camicia
    add(aion, box(Vector3(0.1,0.55,0.18)), Vector3(0.48,1.2,0), Color(0.75,0.2,0.25), 1, 0.72)  # cravatta
    add(aion, cap(0.16,1.0), Vector3(0.45,1.15,0.35), dark, 1, 0.72, Vector3(0,0,-0.7))  # braccio
    add(aion, cap(0.18,1.0), Vector3(-0.15,0.45,0.25), dark, 1, 0.72, Vector3(0,0,0.25)) # gamba
    add(aion, cap(0.18,1.0), Vector3(0.25,0.45,-0.25), dark, 1, 0.72, Vector3(0,0,-0.3))
    add(aion, tor(0.42,0.72), Vector3(-0.08,2.18,0), gold, 1, 0.72, Vector3(PI/2,0,0))    # criniera
    add(aion, sph(0.46), Vector3(0.12,2.2,0), teal, 1, 0.72)                  # testa squalo
    add(aion, box(Vector3(0.75,0.28,0.5)), Vector3(0.62,2.32,0), teal, 1, 0.72) # muso
    add(aion, box(Vector3(0.09,0.22,0.09)), Vector3(0.88,2.08,0.12), gold, 1, 0.72) # 1 dente oro
    add(aion, sph(0.09), Vector3(0.42,2.42,0.4), Color(0.95,0.65,0.1), 1, 0.72) # occhio ambra
    jaw = Node3D.new(); jaw.position = Vector3(0.25,2.05,0); aion.add_child(jaw)
    add(jaw, box(Vector3(0.8,0.16,0.44)), Vector3(0.38,-0.08,0), teal, 1, 0.72)
    for i in range(5):
        add(jaw, cyl(0.01,0.05,0.16), Vector3(0.12+i*0.16,0.06,0.14), Color(1,1,1), 1, 0.72)
    add(aion, cyl(0.02,0.3,0.7), Vector3(-0.55,1.7,0), teal, 1, 0.72, Vector3(0,0,0.9), Vector3(1,1,0.3)) # coda/pinna
    # RIVALE destra 4.2m, profilo verso sinistra, occhio dx rosso, sx cicatrice
    rival = Node3D.new(); rival.position = Vector3(2.05,0,-1.4); add_child(rival)
    var fur = Color(0.23,0.18,0.16); var chest = Color(0.55,0.45,0.38)
    add(rival, cap(0.85,2.6), Vector3(0,1.9,0), fur, 2, 0.5)
    add(rival, sph(0.78), Vector3(-0.25,2.2,0), chest, 2, 0.5, Vector3.ZERO, Vector3(0.8,1.1,0.9))
    add(rival, cap(0.34,2.2), Vector3(-0.95,1.6,0.55), fur, 2, 0.5, Vector3(0,0,0.5))
    add(rival, cap(0.34,2.2), Vector3(0.8,1.5,-0.5), fur, 2, 0.5, Vector3(0,0,-0.35))
    add(rival, cap(0.4,1.6), Vector3(-0.45,0.7,0.4), fur, 2, 0.5, Vector3(0,0,0.2))
    add(rival, cap(0.4,1.6), Vector3(0.55,0.7,-0.4), fur, 2, 0.5, Vector3(0,0,-0.2))
    add(rival, sph(0.72), Vector3(-0.1,3.65,0), fur, 2, 0.5)
    add(rival, box(Vector3(0.8,0.55,0.8)), Vector3(-0.72,3.45,0), chest, 2, 0.5) # muso
    add(rival, box(Vector3(0.5,0.1,0.1)), Vector3(-0.55,3.95,0.62), Color(0.75,0.55,0.5), 2, 0.5, Vector3(0,0,0.6)) # cicatrice
    var eye = add(rival, sph(0.13), Vector3(-0.62,3.85,0.55), Color(1,0.05,0.05), 2, 0.5)
    eye_mat = eye.material_override
    if mode == "beauty":
        eye_mat.emission_enabled = true; eye_mat.emission = Color(1,0,0); eye_mat.emission_energy_multiplier = 1.5
    # foreground occludente ancorato bordi bassi
    add(self, sph(0.7), Vector3(-1.3,-0.15,7.6), Color(0.16,0.1,0.14), 5, 0.95)
    add(self, sph(0.58), Vector3(1.4,-0.25,7.6), Color(0.16,0.1,0.14), 5, 0.95)
    cam = Camera3D.new(); cam.fov = 48.0; add_child(cam)
    _capture()
func set_t(t: float) -> void:
    var peak = exp(-pow((t-0.62)/0.22, 2.0))  # picco morso 3.67s
    aion.position.x = -1.7 + 0.85*peak + 0.15*t
    aion.position.y = 0.18*peak
    aion.rotation.z = -0.12*peak
    jaw.rotation.z = -(0.12 + 0.75*peak)
    rival.position.x = 2.05 + 0.3*peak
    rival.rotation.z = 0.08*peak
    fin.position.x = -4.3 + 1.7*t
    if eye_mat and mode == "beauty": eye_mat.emission_energy_multiplier = 1.0 + 2.5*peak
    var cz = lerpf(13.0, 12.0, t)  # push-in ~8% unico movimento
    cam.position = Vector3(0.25, 3.0, cz)
    cam.look_at(Vector3(0.3,2.0,-0.4), Vector3.UP)
func _capture() -> void:
    var n = 17
    for i in range(n):
        set_t(float(i)/float(n-1))
        await RenderingServer.frame_post_draw
        await RenderingServer.frame_post_draw
        var img = get_viewport().get_texture().get_image()
        img.save_png("res://frames/" + mode + "_" + str(i).pad_zeros(3) + ".png")
    get_tree().quit()
