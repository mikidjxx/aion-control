extends Node3D
## AION ORBIT beat template (Godot 4) — episodio parametrico da episode.json.
## Formula: teleport arrival -> absurd rule -> escalation -> twist ->
## cliffhanger (clandestino + teleport via). Niente voci, niente testo in
## scena. Quality pass: set blueprint per pianeta (props con scopo, non forme
## random), profondita' reale fg/mid/bg + prospettiva atmosferica (fog),
## superfici definite (pattern procedurale + specular band), toon 5 bande +
## rim + core shadow, ombre di contatto, acting facciale (sguardo, bocca,
## sopracciglia, blink). Camera: whip/push/orbit/shake/tracking da shot list.
## Uso: godot --path . --write-movie out.avi --fixed-fps 60 -- \
##        episode=res://episode.json camlog=/abs/camlog.txt
## Still QA: -- t=7.0 shot=/abs/frame.png episode=res://episode.json

var ep: Dictionary = {}
var DUR := 24.0
var FPS := 60.0
var BOOST := 1.0
var KIND := "snail"
var PAL := {}
var t := 0.0
var frame := 0
var still_t := -1.0
var shot_path := ""
var camlog: FileAccess = null
var rng := RandomNumberGenerator.new()
var cam: Camera3D
var hero: Dictionary = {}
var critters: Array = []
var scroll_props: Array = []   # {n, speed, span} props che scorrono (parallasse)
var wavers: Array = []         # {n, ph, amp} bandiere/coriandoli ambiente
var bobbers: Array = []        # {n, base, ph, amp}
var speed_lines: Array = []
var teleport_fx: Array = []    # CPUParticles3D spirale arrivo/partenza
var confetti: CPUParticles3D
var dust: CPUParticles3D
var hero_shadow: MeshInstance3D
var critter_shadows: Array = []

const OUTLINE := Color(0.10, 0.07, 0.22)
const CRITTER_COLS := [Color(1, 0.59, 0.24), Color(1, 0.35, 0.63),
    Color(0.31, 0.86, 0.78), Color(1, 0.82, 0.27), Color(0.67, 0.51, 1),
    Color(0.47, 0.9, 0.47)]

func pal(name: String) -> Color:
    var v: Array = PAL.get(name, [128, 128, 128])
    return Color(v[0] / 255.0, v[1] / 255.0, v[2] / 255.0)

# ------------------------------------------------------------ materials
## Toon 5 bande: core shadow / shadow / mid / light / highlight + rim +
## specular band + pattern superficiale procedurale (checker/stripes/dots)
## in world-space: superfici definite (pista, gelatina, formaggio, metallo).
var _mat_cache := {}
func toon(c: Color, alpha := 1.0, emis := 0.0, rim := 0.35,
        pattern := 0, pat_col := Color(1, 1, 1), pat_scale := 2.0,
        spec := 0.25) -> ShaderMaterial:
    var key = "%s_%f_%f_%f_%d_%s_%f_%f" % [c.to_html(), alpha, emis, rim,
        pattern, pat_col.to_html(), pat_scale, spec]
    if _mat_cache.has(key):
        return _mat_cache[key]
    var sh := Shader.new()
    sh.code = """
shader_type spatial;
render_mode specular_disabled%s;
uniform vec4 albedo : source_color;
uniform vec4 pat_color : source_color;
uniform float emis;
uniform float rim_s;
uniform float spec_s;
uniform int pattern;
uniform float pat_scale;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
    vec3 base = albedo.rgb;
    if (pattern == 1) { // checker (traguardo/cordolo)
        float ch = mod(floor(wp.x * pat_scale) + floor(wp.z * pat_scale)
            + floor(wp.y * pat_scale), 2.0);
        base = mix(base, pat_color.rgb, ch);
    } else if (pattern == 2) { // stripes (corsie/calzini)
        float st = step(0.5, fract(wp.z * pat_scale));
        base = mix(base, pat_color.rgb, st * 0.85);
    } else if (pattern == 3) { // dots (gelatina/formaggio)
        vec3 g = fract(wp * pat_scale) - 0.5;
        float d = smoothstep(0.34, 0.26, length(g.xz));
        base = mix(base, pat_color.rgb, d * 0.7);
    } else if (pattern == 4) { // grain (asfalto/roccia)
        float n = fract(sin(dot(floor(wp.xz * pat_scale * 8.0),
            vec2(12.9898, 78.233))) * 43758.5453);
        base *= 0.93 + n * 0.14;
    }
    ALBEDO = base;
    ALPHA = albedo.a;
    float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
    EMISSION = base * emis + vec3(1.0, 0.62, 0.85) * fr * rim_s;
    SPECULAR = spec_s;
    ROUGHNESS = 0.85;
}
void light() {
    float ndl = dot(NORMAL, LIGHT);
    float band = 0.30
        + 0.22 * smoothstep(-0.30, -0.12, ndl)   // tono 1 core -> tono 2 ombra
        + 0.26 * smoothstep(0.22, 0.40, ndl)     // tono 2 -> tono 3 base
        + 0.22 * smoothstep(0.72, 0.88, ndl);    // tono 3 -> tono 4 highlight
    DIFFUSE_LIGHT += LIGHT_COLOR * band * ATTENUATION;
    vec3 hv = normalize(LIGHT + VIEW);
    float sp = pow(clamp(dot(NORMAL, hv), 0.0, 1.0), 42.0);
    SPECULAR_LIGHT += LIGHT_COLOR * smoothstep(0.62, 0.85, sp) * spec_s * 0.30 * ATTENUATION;
}
""" % (", blend_mix, depth_draw_never" if alpha < 1.0 else "")
    var m := ShaderMaterial.new()
    m.shader = sh
    m.set_shader_parameter("albedo", Color(c.r, c.g, c.b, alpha))
    m.set_shader_parameter("pat_color", pat_col)
    m.set_shader_parameter("emis", emis)
    m.set_shader_parameter("rim_s", rim)
    m.set_shader_parameter("spec_s", spec)
    m.set_shader_parameter("pattern", pattern)
    m.set_shader_parameter("pat_scale", pat_scale)
    _mat_cache[key] = m
    return m

var _outline_mat: ShaderMaterial
func outline_mat() -> ShaderMaterial:
    if _outline_mat:
        return _outline_mat
    var sh := Shader.new()
    sh.code = """
shader_type spatial;
render_mode cull_front, unshaded, depth_draw_opaque;
uniform float width = 0.022;
void vertex() { VERTEX += NORMAL * width; }
void fragment() { ALBEDO = vec3(0.10, 0.07, 0.22); }
"""
    _outline_mat = ShaderMaterial.new()
    _outline_mat.shader = sh
    return _outline_mat

func std(c: Color, alpha := 1.0, emis := 0.0, rough := 0.55,
        metallic := 0.0) -> StandardMaterial3D:
    var m := StandardMaterial3D.new()
    m.albedo_color = Color(c.r, c.g, c.b, alpha)
    m.roughness = rough
    m.metallic = metallic
    if alpha < 1.0:
        m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    if emis > 0.0:
        m.emission_enabled = true
        m.emission = c
        m.emission_energy_multiplier = emis
    return m

# ------------------------------------------------------------ mesh utils
func _sphere() -> SphereMesh:
    var s := SphereMesh.new(); s.radius = 0.5; s.height = 1.0
    s.radial_segments = 18; s.rings = 12; return s
func _capsule(r: float, h: float) -> CapsuleMesh:
    var c := CapsuleMesh.new(); c.radius = r; c.height = h
    c.radial_segments = 14; c.rings = 6; return c
func _box(sx: float, sy: float, sz: float) -> BoxMesh:
    var b := BoxMesh.new(); b.size = Vector3(sx, sy, sz); return b
func _cyl(rt: float, rb: float, h: float, seg := 24) -> CylinderMesh:
    var c := CylinderMesh.new(); c.top_radius = rt; c.bottom_radius = rb
    c.height = h; c.radial_segments = seg; return c
func _torus(inner: float, outer: float) -> TorusMesh:
    var tm := TorusMesh.new(); tm.inner_radius = inner; tm.outer_radius = outer
    tm.rings = 28; tm.ring_segments = 10; return tm
func _prism(sx: float, sy: float, sz: float) -> PrismMesh:
    var p := PrismMesh.new(); p.size = Vector3(sx, sy, sz); return p

func part(parent: Node3D, mesh: Mesh, mat: Material, pos: Vector3,
        scl := Vector3.ONE, rot := Vector3.ZERO, outline := false) -> MeshInstance3D:
    var mi := MeshInstance3D.new()
    mi.mesh = mesh
    mi.material_override = mat
    mi.position = pos
    mi.scale = scl
    mi.rotation_degrees = rot
    parent.add_child(mi)
    if outline:
        var o := MeshInstance3D.new()
        o.mesh = mesh
        o.material_override = outline_mat()
        mi.add_child(o)
    return mi

func node3d(parent: Node, pos := Vector3.ZERO) -> Node3D:
    var n := Node3D.new(); n.position = pos; parent.add_child(n); return n

func blob_shadow(parent: Node, r: float) -> MeshInstance3D:
    var m := part(parent, _cyl(r, r, 0.02, 28),
        std(Color(0.04, 0.03, 0.12), 0.30, 0, 1.0), Vector3(0, 0.02, 0))
    m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    return m

# ------------------------------------------------------------ environment
## Blueprint: BG (cielo gradiente, pianeta+anello, montagne atmosferiche) ->
## MID (arco/props del pianeta, colline) -> pista/suolo -> FG (sagome che
## scorrono, occlusione). Fog = prospettiva atmosferica reale.
func build_env() -> void:
    var deep := pal("deep"); var acc := pal("accent"); var ground := pal("ground")
    var we := WorldEnvironment.new()
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = deep.darkened(0.45)
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = acc.lightened(0.35)
    env.ambient_light_energy = 0.20
    env.fog_enabled = true
    env.fog_light_color = deep.lightened(0.25)
    env.fog_density = 0.010
    env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    env.adjustment_enabled = true
    env.adjustment_saturation = 1.12
    env.adjustment_contrast = 1.05
    we.environment = env
    add_child(we)
    # luci: key calda con ombre, fill fredda, rim rosa, practical accent
    var key := DirectionalLight3D.new()
    key.rotation_degrees = Vector3(-52, -32, 0)
    key.light_color = Color(1, 0.92, 0.8); key.light_energy = 0.80
    key.shadow_enabled = false  # llvmpipe: ombre di contatto blob, niente shadow map
    key.directional_shadow_max_distance = 40.0
    add_child(key)
    var fill := DirectionalLight3D.new()
    fill.rotation_degrees = Vector3(-30, 55, 0)
    fill.light_color = Color(0.55, 0.75, 1); fill.light_energy = 0.22
    add_child(fill)
    var rim := DirectionalLight3D.new()
    rim.rotation_degrees = Vector3(-18, 168, 0)
    rim.light_color = Color(1, 0.55, 0.85); rim.light_energy = 0.16
    add_child(rim)
    var prac := OmniLight3D.new()  # practical morbida dietro arco
    prac.position = Vector3(0, 4.6, -4.2)
    prac.light_color = acc; prac.light_energy = 0.22
    prac.omni_range = 7.0
    add_child(prac)
    # cupola cielo gradiente (shader, niente texture)
    var dome_sh := Shader.new()
    dome_sh.code = """
shader_type spatial;
render_mode unshaded, cull_front, depth_draw_never, fog_disabled;
uniform vec4 top_c : source_color;
uniform vec4 mid_c : source_color;
uniform vec4 hor_c : source_color;
varying float h;
void vertex() { h = normalize(VERTEX).y; }
void fragment() {
    vec3 c = h > 0.25 ? mix(mid_c.rgb, top_c.rgb, smoothstep(0.25, 0.85, h))
        : mix(hor_c.rgb, mid_c.rgb, smoothstep(-0.08, 0.25, h));
    ALBEDO = c;
}
"""
    var dome_mat := ShaderMaterial.new(); dome_mat.shader = dome_sh
    dome_mat.set_shader_parameter("top_c", Color(0.03, 0.05, 0.20))
    dome_mat.set_shader_parameter("mid_c", deep.lerp(Color(0.10,0.10,0.38),0.45))
    dome_mat.set_shader_parameter("hor_c", deep.lerp(Color(0.20,0.72,0.82),0.38).lightened(0.05))
    var dome := part(self, _sphere(), dome_mat, Vector3(0, 2, -6),
        Vector3(90, 90, 90))
    dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    # stelle BG
    var star_mat := std(Color.WHITE, 1, 1.6, 1)
    for i in 80:
        var a := rng.randf_range(-1.15, 1.15)
        var y := rng.randf_range(3.5, 17.0)
        var s := part(self, _sphere(), star_mat,
            Vector3(sin(a) * 30.0, y, -26.0 + cos(a) * 4.0),
            Vector3.ONE * rng.randf_range(0.05, 0.16))
        s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        bobbers.append({"n": s, "base": s.position, "ph": rng.randf() * 6.28,
            "amp": 0.05})
    # pianeta con anello BG (deriva lenta)
    var planet := node3d(self, Vector3(5.9, 9.6, -18))
    part(planet, _sphere(), toon(acc.lightened(0.15), 1, 0.10, 0.5, 3,
        Color.WHITE, 0.55, 0.4), Vector3.ZERO, Vector3.ONE * 5.2)
    part(planet, _torus(3.1, 4.1), toon(Color(1, 0.86, 0.5), 1, 0.25, 0.4),
        Vector3.ZERO, Vector3(1, 1, 0.32), Vector3(72, 0, -14))
    bobbers.append({"n": planet, "base": planet.position, "ph": 0.0, "amp": 0.22})
    # montagne atmosferiche BG (desaturate verso il cielo) + colline MID
    for i in 7:
        var x := -12.0 + i * 4.0 + rng.randf_range(-0.8, 0.8)
        var h := rng.randf_range(4.2, 6.8)
        part(self, _cyl(0.05, rng.randf_range(2.2, 3.6), h, 7),
            toon(Color(0.20,0.16,0.46).lerp(deep,0.20), 1, 0.04, 0.30),
            Vector3(x, h / 2 - 0.2, -10.5 - (i % 3) * 1.4))
        part(self, _sphere(), toon(Color(0.04,0.32,0.27).lerp(ground,0.35), 1, 0, 0.25, 3,
            ground.lightened(0.3), 0.8),
            Vector3(x * 0.82, -0.7, -8.2 - (i % 2) * 1.2),
            Vector3(6.5, 3.0, 4.0))
    # suolo principale con superficie definita per pianeta
    var pat := 4
    var pat_col := ground.lightened(0.35)
    if KIND == "jelly_blob" or KIND == "mouse":
        pat = 3
    elif KIND == "bubble_fish" or KIND == "mirror_twin":
        pat = 0
    part(self, _box(46, 0.4, 40),
        toon(ground, 1, 0, 0.18, pat, pat_col, 1.1, 0.30 if pat == 0 else 0.05),
        Vector3(0, -0.2, -6))
    match KIND:
        "snail": build_race_set(acc, ground)
        "bubble_fish": build_bubble_set(acc)
        "gravity_prop": build_gravity_set(acc, ground)
        _: build_generic_set(acc, ground)
    # FG: sagome scure che scorrono vicino camera (occlusione + parallasse)
    var fg_mat := toon(deep.lerp(Color(0.02,0.02,0.08),0.72), 1, 0, 0.05)
    for i in 6:
        var x := -10.5 + i * 4.2
        var fg := part(self, _cyl(0.02, 0.34, rng.randf_range(1.0, 1.7), 7),
            fg_mat, Vector3(x, 0.35, 5.4 + (i % 2) * 0.9))
        scroll_props.append({"n": fg, "speed": 2.6, "span": 25.2})
    # speed lines FG
    var sl_mat := std(Color.WHITE, 0.55, 0.8, 1)
    for i in 18:
        var sl := part(self, _box(1.1, 0.035, 0.035), sl_mat,
            Vector3(rng.randf_range(-7, 7), rng.randf_range(0.4, 4.6),
                rng.randf_range(1.5, 4.2)))
        sl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        speed_lines.append(sl)
    _no_shadow(self)  # ombre solo dai personaggi + blob shadow

func _no_shadow(n: Node) -> void:
    if n is GeometryInstance3D:
        (n as GeometryInstance3D).cast_shadow = \
            GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for c in n.get_children():
        _no_shadow(c)

func build_race_set(acc: Color, ground: Color) -> void:
    # BLUEPRINT PISTA: asfalto definito, corsie, cordolo a scacchi,
    # arco traguardo con bandierine, coni, gomme, tribuna con pubblico.
    part(self, _box(6.4, 0.14, 34), toon(Color(0.16, 0.17, 0.24), 1, 0, 0.1,
        4, Color(0.3, 0.32, 0.42), 1.1, 0.1), Vector3(0, 0.07, -5))
    for lx in [-1.6, 0.0, 1.6]:  # linee corsia che scorrono (velocita' letta)
        for i in 9:
            var dash := part(self, _box(0.16, 0.03, 1.5),
                toon(Color(0.96, 0.97, 1), 1, 0.12, 0.1),
                Vector3(lx, 0.16, 6.0 - i * 3.4))
            scroll_props.append({"n": dash, "speed": 5.2, "span": 30.6,
                "axis_z": true})
    for sx in [-3.45, 3.45]:  # cordoli checker
        part(self, _box(0.55, 0.22, 34),
            toon(Color(0.08, 0.08, 0.12), 1, 0, 0.1, 1, Color.WHITE, 1.6),
            Vector3(sx, 0.11, -5))
    # arco traguardo MID
    var arch := node3d(self, Vector3(0, 0, -4.6))
    for sx in [-3.25, 3.25]:
        part(arch, _cyl(0.30, 0.38, 5.6, 18),
            toon(Color(0.30, 0.38, 0.62), 1, 0, 0.3, 0,
                Color.WHITE, 1.0, 0.5),
            Vector3(sx, 2.8, 0), Vector3.ONE, Vector3.ZERO, true)
        part(arch, _sphere(), toon(acc, 1, 0.55, 0.5),
            Vector3(sx, 5.85, 0), Vector3.ONE * 0.85, Vector3.ZERO, true)
    part(arch, _box(7.6, 1.05, 0.42),
        toon(Color(0.07, 0.07, 0.11), 1, 0, 0.15, 1, Color.WHITE, 2.4),
        Vector3(0, 5.35, 0), Vector3.ONE, Vector3.ZERO, true)
    for i in 9:  # bandierine
        var fx := -3.2 + i * 0.8
        var flag := part(arch, _prism(0.62, 0.5, 0.05),
            toon(CRITTER_COLS[i % CRITTER_COLS.size()], 1, 0.1, 0.3),
            Vector3(fx, 4.55, 0), Vector3.ONE, Vector3(0, 0, 180))
        wavers.append({"n": flag, "ph": i * 1.3, "amp": 0.5})
    # coni + pile di gomme ai bordi
    for i in 6:
        var side := -1.0 if i % 2 == 0 else 1.0
        var cone := node3d(self, Vector3(side * 3.85, 0, 3.5 - i * 2.9))
        part(cone, _cyl(0.03, 0.30, 0.78, 16), toon(Color(1, 0.47, 0.16),
            1, 0.05, 0.3), Vector3(0, 0.39, 0), Vector3.ONE, Vector3.ZERO, true)
        part(cone, _cyl(0.17, 0.22, 0.2, 16), toon(Color.WHITE, 1, 0.1, 0.3),
            Vector3(0, 0.4, 0))
        scroll_props.append({"n": cone, "speed": 5.2, "span": 17.4,
            "axis_z": true})
        var tires := node3d(self, Vector3(-side * 4.45, 0, 2.0 - i * 3.1))
        for k in 3:
            part(tires, _torus(0.30, 0.52),
                toon(Color(0.14, 0.15, 0.22), 1, 0, 0.15, 4,
                    Color(0.35, 0.37, 0.48), 3.0),
                Vector3(0, 0.28 + k * 0.42, 0), Vector3.ONE,
                Vector3.ZERO, true)
        part(tires, _torus(0.30, 0.52), toon(acc, 1, 0.1, 0.3),
            Vector3(0, 1.54, 0), Vector3.ONE, Vector3.ZERO, true)
        scroll_props.append({"n": tires, "speed": 5.2, "span": 18.6,
            "axis_z": true})
    for i in 8:  # pali bandiera lungo pista (midground che scorre)
        var side2 := -1.0 if i % 2 == 0 else 1.0
        var pole := node3d(self, Vector3(side2 * 4.3, 0, 2.5 - i * 2.6))
        part(pole, _cyl(0.05, 0.07, 3.4, 10), toon(Color(0.85, 0.88, 0.95),
            1, 0, 0.3, 0, Color.WHITE, 1, 0.5), Vector3(0, 1.7, 0),
            Vector3.ONE, Vector3.ZERO, true)
        var fl := part(pole, _prism(0.95, 0.62, 0.05),
            toon(CRITTER_COLS[i % CRITTER_COLS.size()], 1, 0.12, 0.35),
            Vector3(-side2 * 0.48, 3.05, 0), Vector3.ONE, Vector3(0, 0, 90))
        wavers.append({"n": fl, "ph": i * 1.7, "amp": 0.7, "flag": true})
        scroll_props.append({"n": pole, "speed": 5.2, "span": 20.8,
            "axis_z": true})
    # tribuna con pubblico che salta (MID, lato sinistro)
    var stand := node3d(self, Vector3(6.1, 0, -7.6))
    stand.rotation_degrees.y = -26
    for row in 4:
        part(stand, _box(5.6, 0.5, 0.9),
            toon(Color(0.36, 0.30, 0.62).lightened(row * 0.06), 1, 0, 0.2),
            Vector3(0, 0.5 + row * 0.72, -row * 0.85))
        for i in 8:
            var fan := part(stand, _sphere(),
                toon(CRITTER_COLS[(i + row) % CRITTER_COLS.size()], 1, 0.08, 0.3),
                Vector3(-2.4 + i * 0.68, 1.05 + row * 0.72, -row * 0.85),
                Vector3(0.42, 0.52, 0.42), Vector3.ZERO, true)
            bobbers.append({"n": fan, "base": fan.position,
                "ph": rng.randf() * 6.28, "amp": 0.13})
    # colline-guscio a spirale BG/MID
    for i in 4:
        var sx := -8.2 + i * 5.4
        var hill := node3d(self, Vector3(sx, 0, -10.5 - (i % 2) * 1.8))
        part(hill, _sphere(), toon(ground.lerp(pal("deep"), 0.3), 1, 0, 0.2, 3,
            ground.lightened(0.3), 0.7), Vector3(0, -0.4, 0),
            Vector3(5.6, 3.4, 4.2))
        for k in 3:
            part(hill, _torus(0.5 + k * 0.55, 0.72 + k * 0.55),
                toon(Color(1, 0.55, 0.75).darkened(k * 0.12), 1, 0, 0.25),
                Vector3(0.9, 1.15, 1.55), Vector3.ONE, Vector3(12, 0, 0))

func build_bubble_set(acc: Color) -> void:
    for i in 7:
        var x := -8.5 + i * 2.9
        var dome := part(self, _sphere(),
            std(Color(0.75, 0.95, 1), 0.20, 0.15, 0.08),
            Vector3(x, 0.1, -6.5 - (i % 3) * 1.7),
            Vector3(2.6, 2.2, 2.6))
        dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        part(self, _cyl(0.05, 0.34, rng.randf_range(1.0, 1.9), 9),
            toon(CRITTER_COLS[i % CRITTER_COLS.size()], 1, 0.12, 0.35),
            Vector3(x + 0.8, 0.6, -4.2 - (i % 2) * 1.5),
            Vector3.ONE, Vector3(0, 0, rng.randf_range(-14, 14)), true)

func build_gravity_set(acc: Color, ground: Color) -> void:
    for i in 6:  # isole rovesciate fluttuanti
        var x := -10.0 + i * 4.1
        var isl := node3d(self, Vector3(x, 3.4 + (i % 3) * 1.3, -7.5 - (i % 2) * 2.0))
        part(isl, _cyl(1.7, 0.15, 2.0, 9), toon(ground.lerp(pal("deep"), 0.35),
            1, 0, 0.2, 4, ground.lightened(0.3), 1.6),
            Vector3(0, -1.0, 0), Vector3.ONE, Vector3.ZERO, true)
        part(isl, _cyl(1.75, 1.75, 0.34, 9), toon(ground, 1, 0, 0.2, 3,
            ground.lightened(0.35), 0.9), Vector3(0, 0.12, 0))
        bobbers.append({"n": isl, "base": isl.position, "ph": i * 1.7,
            "amp": 0.30})
    for i in 8:  # frecce di gravita' in orbita lenta
        var ar := node3d(self, Vector3.ZERO)
        part(ar, _cyl(0.09, 0.09, 0.7, 10), toon(Color(1, 0.86, 0.35), 1, 0.5, 0.4),
            Vector3(0, 0.2, 0))
        part(ar, _cyl(0.30, 0.02, 0.5, 12), toon(Color(1, 0.86, 0.35), 1, 0.5, 0.4),
            Vector3(0, -0.4, 0))
        wavers.append({"n": ar, "ph": i * 0.79, "amp": 1.0, "orbit": true})

func build_generic_set(acc: Color, ground: Color) -> void:
    for i in 8:  # cristalli/props nella palette, con scopo scenico
        var x := -10.5 + i * 3.0
        var cr := part(self, _cyl(0.02, rng.randf_range(0.3, 0.55),
            rng.randf_range(1.2, 2.6), 6),
            toon(acc, 1, 0.30, 0.5, 0, Color.WHITE, 1.0, 0.6),
            Vector3(x, 0.8, -5.6 - (i % 3) * 1.6), Vector3.ONE,
            Vector3(rng.randf_range(-10, 10), 0, rng.randf_range(-16, 16)), true)
        bobbers.append({"n": cr, "base": cr.position, "ph": i * 1.1, "amp": 0.08})
    var arch := node3d(self, Vector3(0, 0, -4.8))
    for sx in [-3.4, 3.4]:
        part(arch, _cyl(0.32, 0.42, 5.2, 16), toon(ground.lightened(0.12),
            1, 0, 0.3, 3, ground.lightened(0.4), 1.0),
            Vector3(sx, 2.6, 0), Vector3.ONE, Vector3.ZERO, true)
    part(arch, _torus(3.1, 3.65), toon(acc, 1, 0.22, 0.45),
        Vector3(0, 5.0, 0), Vector3(1, 1, 0.4), Vector3.ZERO, true)

# ------------------------------------------------------------ characters
## Eroe rubber-hose proporzioni Ep1: casco grande, silhouette definita,
## costume completo (zaino bombole, pannello petto, cintura, stivali rossi,
## telecomando al polso), faccia che recita (pupille, sopracciglia, bocca).
func build_astronaut(scale_f := 1.0) -> Dictionary:
    var root := node3d(self)
    var body := node3d(root)
    var suit := toon(Color(0.90, 0.93, 1.0), 1, 0, 0.30, 0, Color.WHITE, 1, 0.35)
    var skin := toon(Color(0.97, 0.71, 0.50), 1, 0, 0.22)
    var dark := toon(Color(0.08, 0.05, 0.18), 1, 0, 0.1)
    var legs := {}; var arms := {}; var pupils := {}; var brows := {}
    for side in ["L", "R"]:
        var sx := -0.19 if side == "L" else 0.19
        var hip := node3d(body, Vector3(sx, 0.62, 0))
        part(hip, _capsule(0.115, 0.52), suit, Vector3(0, -0.22, 0),
            Vector3.ONE, Vector3.ZERO, true)
        part(hip, _sphere(), toon(Color(0.90, 0.23, 0.23), 1, 0.06, 0.35, 0,
            Color.WHITE, 1, 0.5), Vector3(0, -0.52, 0.08),
            Vector3(0.30, 0.20, 0.46), Vector3.ZERO, true)  # stivale rosso
        part(hip, _box(0.30, 0.07, 0.48), toon(Color(0.45, 0.10, 0.14)),
            Vector3(0, -0.60, 0.08))  # suola definita
        part(hip, _sphere(), toon(Color.WHITE, 1, 0.05, 0.35),
            Vector3(0, -0.52, 0.27), Vector3(0.28, 0.18, 0.20))  # punta sneaker
        legs[side] = hip
    # zaino azzurro + bombole colorate (dietro: occlusione reale)
    part(body, _box(0.72, 0.92, 0.36), toon(Color(0.12, 0.61, 0.88), 1, 0.05,
        0.35, 2, Color(0.7, 0.9, 1), 2.2, 0.45), Vector3(0, 1.12, -0.42),
        Vector3.ONE, Vector3.ZERO, true)
    for i in 2:
        part(body, _capsule(0.13, 0.62),
            toon(CRITTER_COLS[i * 2], 1, 0.15, 0.4, 0, Color.WHITE, 1, 0.55),
            Vector3(-0.19 + i * 0.38, 1.30, -0.66), Vector3.ONE,
            Vector3.ZERO, true)
    # torso con pannello petto e cintura
    part(body, _sphere(), suit, Vector3(0, 1.08, 0), Vector3(1.02, 1.18, 0.86),
        Vector3.ZERO, true)
    part(body, _box(0.52, 0.42, 0.16), toon(Color(1, 0.55, 0.14), 1, 0.10,
        0.35, 0, Color.WHITE, 1, 0.4), Vector3(0, 1.22, 0.40),
        Vector3.ONE, Vector3(-8, 0, 0), true)
    for i in 3:
        part(body, _sphere(), toon(CRITTER_COLS[i], 1, 0.7, 0.4),
            Vector3(-0.15 + i * 0.15, 1.30, 0.50), Vector3.ONE * 0.11)
    part(body, _torus(0.34, 0.44), toon(Color(0.20, 0.25, 0.37), 1, 0, 0.3),
        Vector3(0, 0.74, 0), Vector3(1, 1, 0.82), Vector3(90, 0, 0))
    part(body, _box(0.20, 0.16, 0.08), toon(Color(1, 0.79, 0.12), 1, 0.35, 0.5,
        0, Color.WHITE, 1, 0.7), Vector3(0, 0.68, 0.47), Vector3.ONE,
        Vector3.ZERO, true)
    for side in ["L", "R"]:
        var sx := -0.56 if side == "L" else 0.56
        var sh := node3d(body, Vector3(sx, 1.42, 0.04))
        part(sh, _capsule(0.115, 0.52), suit, Vector3(0, -0.26, 0),
            Vector3.ONE, Vector3.ZERO, true)
        part(sh, _sphere(), toon(Color.WHITE, 1, 0, 0.3), Vector3(0, -0.60, 0.02),
            Vector3.ONE * 0.30, Vector3.ZERO, true)  # guanto
        part(sh, _torus(0.10, 0.17), toon(Color(0.90, 0.93, 1), 1, 0, 0.3),
            Vector3(0, -0.46, 0.01), Vector3.ONE, Vector3(90, 0, 0), true)
        if side == "R":  # telecomando teleport: pulsante rosso pulsante
            part(sh, _box(0.20, 0.13, 0.20), toon(Color(0.20, 0.25, 0.37),
                1, 0, 0.3, 0, Color.WHITE, 1, 0.5), Vector3(0, -0.50, 0.10),
                Vector3.ONE, Vector3.ZERO, true)
            var btn := part(sh, _sphere(), std(Color(1, 0.17, 0.17), 1, 2.2, 0.3),
                Vector3(0, -0.42, 0.10), Vector3.ONE * 0.11)
            bobbers.append({"n": btn, "base": btn.position, "ph": 0.0,
                "amp": 0.012, "pulse": true})
        arms[side] = sh
    # testa: faccia, ciuffo, occhi pie-cut con pupille mobili, guance, bocca
    var head := node3d(body, Vector3(0, 1.86, 0))
    part(head, _sphere(), skin, Vector3(0, 0.02, 0), Vector3(0.78, 0.84, 0.74),
        Vector3.ZERO, true)
    part(head, _sphere(), toon(Color(0.25, 0.12, 0.05), 1, 0, 0.2),
        Vector3(0.06, 0.34, -0.06), Vector3(0.80, 0.46, 0.74),
        Vector3(-12, 0, -8))  # ciuffo marrone
    for lk in 3:
        part(head, _sphere(), toon(Color(0.27, 0.13, 0.06), 1, 0.05, 0.25),
            Vector3(-0.20 + lk * 0.20, 0.52 - absf(lk - 1) * 0.07, 0.02),
            Vector3(0.34, 0.26, 0.34), Vector3(-18, 0, -14 + lk * 14))
    for side in ["L", "R"]:
        var sx := -0.17 if side == "L" else 0.17
        part(head, _sphere(), toon(Color.WHITE, 1, 0.25, 0.15),
            Vector3(sx, 0.06, 0.32), Vector3(0.25, 0.33, 0.11))
        var pup := part(head, _sphere(), toon(Color(0.30,0.15,0.07),1,0.15,0.2), Vector3(sx, 0.04, 0.41),
            Vector3(0.125, 0.175, 0.06))
        part(pup, _sphere(), std(Color.WHITE, 1, 1.2, 0.4),
            Vector3(0.35, 0.35, 0.6), Vector3.ONE * 0.32)
        pupils[side] = pup
        var brow := part(head, _box(0.24, 0.06, 0.05),
            toon(Color(0.36, 0.20, 0.09)), Vector3(sx, 0.27, 0.36))
        brows[side] = brow
        part(head, _sphere(), toon(Color(1, 0.62, 0.62), 1, 0.15, 0.2),
            Vector3(sx * 1.9, -0.14, 0.30), Vector3(0.15, 0.09, 0.06))
        for fk in 3:  # lentiggini Livello 2
            part(head, _sphere(), toon(Color(0.72, 0.42, 0.24), 1, 0.05, 0.1),
                Vector3(sx * 1.9 + (fk - 1) * 0.07, -0.10 - (fk % 2) * 0.05, 0.345),
                Vector3.ONE * 0.028)
    var mouth := part(head, _torus(0.10, 0.17), toon(Color(0.48, 0.17, 0.11)),
        Vector3(0, -0.20, 0.35), Vector3(1, 1, 0.5), Vector3(90, 0, 0))
    part(head, _sphere(), toon(Color(0.95, 0.45, 0.55), 1, 0.15, 0.3),
        Vector3(0, -0.27, 0.35), Vector3(0.13, 0.07, 0.05))  # lingua
    # casco vetro + anello + riflesso + antenna a molla
    var glass := part(head, _sphere(),
        std(Color(0.75, 0.92, 1), 0.20, 0.10, 0.05, 0.1),
        Vector3(0, 0.08, 0), Vector3.ONE * 1.18)
    glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    part(head, _torus(0.44, 0.55), toon(Color(1, 0.79, 0.12), 1, 0.25, 0.5, 0,
        Color.WHITE, 1, 0.65), Vector3(0, -0.42, 0), Vector3.ONE,
        Vector3(90, 0, 0), true)
    var ant := node3d(head, Vector3(0.38, 0.52, 0))
    part(ant, _cyl(0.018, 0.018, 0.42, 8), toon(Color(1, 0.86, 0.35), 1, 0.3, 0.4),
        Vector3(0.08, 0.18, 0), Vector3.ONE, Vector3(0, 0, -24))
    part(ant, _sphere(), std(Color(1, 0.31, 0.55), 1, 1.4, 0.35),
        Vector3(0.17, 0.40, 0), Vector3.ONE * 0.17)
    root.scale = Vector3.ONE * scale_f
    return {"root": root, "body": body, "head": head, "legs": legs,
        "arms": arms, "pupils": pupils, "brows": brows, "mouth": mouth,
        "antenna": ant}

func build_critter(kind: String, col: Color) -> Dictionary:
    var root := node3d(self)
    var body := node3d(root)
    var dark := toon(Color(0.08, 0.05, 0.18))
    var eyes: Array = []
    match kind:
        "snail":  # guscio spirale definito, casco, peduncoli, scia
            part(body, _capsule(0.30, 1.15), toon(col, 1, 0.06, 0.35, 3,
                col.lightened(0.35), 2.4, 0.35), Vector3(0, 0.30, 0),
                Vector3.ONE, Vector3(0, 0, 90), true)
            var shell := node3d(body, Vector3(-0.28, 0.72, 0))
            for k in 4:
                var r := 0.58 - k * 0.13
                part(shell, _torus(r - 0.13, r),
                    toon(Color(1, 0.35, 0.63).darkened(k * 0.13), 1, 0.08, 0.4,
                        0, Color.WHITE, 1, 0.45),
                    Vector3(0, 0, k * 0.05), Vector3.ONE, Vector3(90, 0, 0), k == 0)
            part(shell, _sphere(), toon(Color(1, 0.82, 0.27), 1, 0.2, 0.45),
                Vector3(0, 0, 0.22), Vector3.ONE * 0.24, Vector3.ZERO, true)
            var head := node3d(body, Vector3(0.62, 0.48, 0))
            part(head, _sphere(), toon(col, 1, 0.06, 0.35), Vector3.ZERO,
                Vector3(0.55, 0.62, 0.55), Vector3.ZERO, true)
            part(head, _sphere(), toon(Color(1, 0.82, 0.27), 1, 0.12, 0.45, 0,
                Color.WHITE, 1, 0.55), Vector3(-0.04, 0.20, 0),
                Vector3(0.62, 0.42, 0.62), Vector3.ZERO, true)  # casco
            part(head, _box(0.14, 0.30, 0.64), toon(Color(0.90, 0.23, 0.23),
                1, 0.1, 0.4), Vector3(-0.04, 0.26, 0))
            for side in [-1.0, 1.0]:
                var stalk := node3d(head, Vector3(0.10, 0.34, side * 0.16))
                part(stalk, _capsule(0.045, 0.42), toon(col, 1, 0.06, 0.3),
                    Vector3(0.06, 0.20, 0), Vector3.ONE, Vector3(0, 0, -18))
                part(stalk, _sphere(), toon(Color.WHITE, 1, 0.25, 0.2),
                    Vector3(0.14, 0.46, 0), Vector3.ONE * 0.20, Vector3.ZERO, true)
                var pup := part(stalk, _sphere(), dark, Vector3(0.20, 0.46, 0.06),
                    Vector3.ONE * 0.09)
                eyes.append(pup)
            part(head, _torus(0.05, 0.09), toon(Color(0.48, 0.17, 0.11)),
                Vector3(0.26, -0.12, 0.10), Vector3(1, 1, 0.5),
                Vector3(90, 35, 0))
        "bubble_fish":
            var bub := part(body, _sphere(), std(Color(0.75, 0.95, 1), 0.18,
                0.12, 0.06), Vector3.ZERO, Vector3.ONE * 1.7)
            bub.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            part(body, _sphere(), toon(col, 1, 0.10, 0.4, 3,
                col.lightened(0.4), 2.6, 0.4), Vector3.ZERO,
                Vector3(1.05, 0.72, 0.62), Vector3.ZERO, true)
            part(body, _prism(0.55, 0.8, 0.12), toon(col.darkened(0.18), 1,
                0.08, 0.35), Vector3(-0.68, 0, 0), Vector3.ONE, Vector3(0, 0, 90))
            for side in [-1.0, 1.0]:
                part(body, _sphere(), toon(Color.WHITE, 1, 0.25, 0.2),
                    Vector3(0.34, 0.12, side * 0.30), Vector3.ONE * 0.22)
                eyes.append(part(body, _sphere(), dark,
                    Vector3(0.42, 0.12, side * 0.36), Vector3.ONE * 0.10))
        "sock":
            part(body, _capsule(0.34, 1.05), toon(col, 1, 0.06, 0.35, 2,
                Color.WHITE, 2.6, 0.25), Vector3(0, 0.55, 0), Vector3.ONE,
                Vector3.ZERO, true)
            part(body, _capsule(0.32, 0.85), toon(col, 1, 0.06, 0.35, 2,
                Color.WHITE, 2.6, 0.25), Vector3(0.34, 0.16, 0), Vector3.ONE,
                Vector3(0, 0, 90), true)
            for side in [-1.0, 1.0]:
                part(body, _sphere(), toon(Color.WHITE, 1, 0.25, 0.2),
                    Vector3(side * 0.14, 0.78, 0.30), Vector3.ONE * 0.17)
                eyes.append(part(body, _sphere(), dark,
                    Vector3(side * 0.14, 0.78, 0.40), Vector3.ONE * 0.08))
        "jelly_blob":
            part(body, _sphere(), toon(col, 0.92, 0.18, 0.5, 3,
                col.lightened(0.45), 2.2, 0.6), Vector3(0, 0.45, 0),
                Vector3(1.05, 0.9, 1.05), Vector3.ZERO, true)
            for i in 5:
                var a := i * TAU / 5.0
                part(body, _capsule(0.07, 0.6), toon(col.darkened(0.1), 0.9,
                    0.15, 0.4), Vector3(cos(a) * 0.34, -0.05, sin(a) * 0.34))
            for side in [-1.0, 1.0]:
                eyes.append(part(body, _sphere(), dark,
                    Vector3(side * 0.20, 0.55, 0.48), Vector3.ONE * 0.10))
        "gravity_prop":
            part(body, _sphere(), toon(col, 1, 0, 0.25, 4,
                col.lightened(0.4), 2.4, 0.2), Vector3.ZERO,
                Vector3(1.0, 0.85, 0.9), Vector3(20, 30, 0), true)
            eyes.append(part(body, _sphere(), dark, Vector3(0.15, 0.12, 0.42),
                Vector3.ONE * 0.13))
        "tooth":
            part(body, _sphere(), toon(Color(1, 0.97, 0.92), 1, 0.05, 0.4, 0,
                Color.WHITE, 1, 0.55), Vector3(0, 0.55, 0),
                Vector3(1.05, 1.0, 0.9), Vector3.ZERO, true)
            for side in [-1.0, 1.0]:
                part(body, _cyl(0.20, 0.05, 0.62, 12),
                    toon(Color(1, 0.97, 0.92), 1, 0.05, 0.4),
                    Vector3(side * 0.30, -0.05, 0), Vector3.ONE,
                    Vector3.ZERO, true)
                eyes.append(part(body, _sphere(), dark,
                    Vector3(side * 0.22, 0.68, 0.44), Vector3.ONE * 0.10))
        "mouse":
            part(body, _sphere(), toon(col, 1, 0.05, 0.35, 3,
                col.lightened(0.35), 2.4, 0.3), Vector3.ZERO,
                Vector3(1.05, 0.9, 0.9), Vector3.ZERO, true)
            for side in [-1.0, 1.0]:
                part(body, _sphere(), toon(col, 1, 0.05, 0.35),
                    Vector3(-0.1, 0.52, side * 0.38), Vector3(0.42, 0.42, 0.16),
                    Vector3.ZERO, true)
                part(body, _sphere(), toon(Color(1, 0.67, 0.75), 1, 0.12, 0.3),
                    Vector3(-0.06, 0.52, side * 0.44), Vector3(0.26, 0.26, 0.08))
                eyes.append(part(body, _sphere(), dark,
                    Vector3(0.42, 0.14, side * 0.24), Vector3.ONE * 0.10))
            var helm := part(body, _sphere(), std(Color(0.75, 0.92, 1), 0.18,
                0.1, 0.06), Vector3(0.05, 0.12, 0), Vector3.ONE * 1.45)
            helm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        "echo_ghost":
            for k in 3:
                var g := part(body, _sphere(),
                    std(Color(0.63, 0.94, 0.88), 0.42 - k * 0.13, 0.5, 0.4),
                    Vector3(-k * 0.55, 0.45, 0), Vector3(0.8, 1.0, 0.8))
                g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            eyes.append(part(body, _sphere(), dark, Vector3(0.1, 0.6, 0.36),
                Vector3.ONE * 0.11))
        "mirror_twin":
            var mini := build_astronaut(0.62)
            remove_child(mini.root)
            body.add_child(mini.root)
            mini.root.position = Vector3(0, -0.4, 0)
            var frame_m := part(body, _torus(0.85, 1.0),
                toon(Color(0.78, 0.94, 1), 1, 0.35, 0.6, 0, Color.WHITE, 1, 0.8),
                Vector3(0, 0.55, -0.1), Vector3(1, 1.25, 0.4), Vector3.ZERO, true)
            frame_m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        _:  # question / fallback: punto interrogativo di forme
            part(body, _torus(0.30, 0.52), toon(col, 1, 0.25, 0.5, 0,
                Color.WHITE, 1, 0.5), Vector3(0, 0.85, 0), Vector3.ONE,
                Vector3.ZERO, true)
            part(body, _capsule(0.11, 0.5), toon(col, 1, 0.25, 0.5),
                Vector3(0.28, 0.42, 0), Vector3.ONE, Vector3(0, 0, 28), true)
            part(body, _sphere(), toon(col, 1, 0.3, 0.5), Vector3(0.05, -0.05, 0),
                Vector3.ONE * 0.34, Vector3.ZERO, true)
            eyes.append(part(body, _sphere(), dark, Vector3(0, 0.9, 0.42),
                Vector3.ONE * 0.11))
    return {"root": root, "body": body, "eyes": eyes}

# ------------------------------------------------------------ FX
func make_particles(amount: int, col: Color, lifetime := 0.9,
        spread := 180.0, vel := 2.4, grav := Vector3(0, -2.5, 0),
        size := 0.09) -> CPUParticles3D:
    var p := CPUParticles3D.new()
    p.amount = int(amount * BOOST)
    p.lifetime = lifetime
    p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
    p.emission_sphere_radius = 0.35
    p.direction = Vector3(0, 1, 0)
    p.spread = spread
    p.initial_velocity_min = vel * 0.5
    p.initial_velocity_max = vel
    p.gravity = grav
    p.scale_amount_min = size * 0.6
    p.scale_amount_max = size * 1.4
    var mesh := _sphere()
    var mm := std(col, 0.92, 1.1, 0.6)
    mesh.material = mm
    p.mesh = mesh
    p.emitting = false
    add_child(p)
    return p

func build_fx() -> void:
    var acc := pal("accent")
    for i in 2:  # spirale teleport arrivo/partenza
        var tp := make_particles(64, Color(0.55, 0.94, 1), 0.8, 180, 3.2,
            Vector3(0, 1.2, 0), 0.06)
        teleport_fx.append(tp)
    confetti = make_particles(130, acc, 1.6, 70, 4.2, Vector3(0, -3.4, 0), 0.08)
    confetti.position = Vector3(0, 4.6, -1)
    dust = make_particles(30, Color(0.92, 0.94, 1), 0.55, 55, 1.1,
        Vector3(0, 0.6, 0), 0.075)
    var ambient := make_particles(90, acc, 3.2, 180, 0.35, Vector3(0, 0.25, 0),
        0.055)
    ambient.position = Vector3(0, 1.6, -2)
    ambient.emission_sphere_radius = 5.5
    ambient.emitting = true

# ------------------------------------------------------------ choreography
func c01(x: float) -> float: return clampf(x, 0.0, 1.0)
func ss(a: float, b: float, x: float) -> float:
    var u := c01((x - a) / (b - a)); return u * u * (3.0 - 2.0 * u)
func pulse(at: float, w: float, x: float) -> float:
    return exp(-pow((x - at) * w, 2.0))

## Posizione eroe per fase (stessa coreografia provata Ep4, in 3D):
## ritorna [pos, run, squash, arm_up, mouth, look]
func hero_pose(x: float) -> Array:
    var g := 0.14  # suolo pista
    if x < 2.0:
        var p := ss(0, 2, x)
        return [Vector3(lerpf(0.3, -0.2, p), lerpf(4.6, g, p * p), 0), 0.0,
            1.0 + 0.22 * sin(x * 9), 1.0, 1.0, 0.6]
    if x < 4.0:
        var b := absf(sin((x - 2) * PI * 2.2))
        return [Vector3(-0.2, g + 0.85 * b, 0), 0.0,
            1.0 - 0.34 * exp(-(x - 2) * 3) * absf(cos((x - 2) * 7)), 0.6, 0.9, 0.8]
    if x < 6.0:
        return [Vector3(lerpf(-0.2, 0.4, ss(4, 6, x)), g, 0), 1.0, 1.0, 0.0, 0.5, 1.0]
    if x < 8.0:
        return [Vector3(lerpf(-1.6, 1.6, (x - 6) / 2),
            g + absf(sin((x - 6) * PI * 3)) * 0.35, 0.3), 1.0,
            1.0 + 0.10 * sin(x * 18), 0.0, 0.4, 1.0]
    if x < 10.0:
        var p := (x - 8) / 2
        return [Vector3(lerpf(-1.9, 1.9, p),
            g + 0.2 + absf(sin(p * PI * 3)) * 1.5, -0.2), 0.2, 1.0, 1.0, 0.7, 0.8]
    if x < 12.0:
        return [Vector3(lerpf(-1.4, 1.5, (x - 10) / 2),
            g + 0.8 + absf(sin((x - 10) * PI * 2)) * 0.5, 0.2), 0.0, 1.0, 1.0, 0.9, 0.4]
    if x < 14.0:
        return [Vector3(lerpf(1.5, -1.4, (x - 12) / 2),
            g + 0.7 + absf(sin((x - 12) * PI * 2.5)) * 0.8, -0.3), 0.0, 1.0, 1.0, 0.9, -0.6]
    if x < 16.0:
        var p := (x - 14) / 2
        return [Vector3(lerpf(-1.4, 0.6, p), g + 2.6 * sin(p * PI), 0), 0.0,
            1.0 + 0.18 * sin(x * 14), 1.0, 0.8, 0.8]
    if x < 18.0:  # slow-mo poi SNAP
        var p := (x - 16) / 2; var pp := p * p * p
        return [Vector3(lerpf(0.6, 0.0, pp), g + 1.5 - pp * 1.5, 0), 0.0, 1.0,
            1.0, 1.0, 1.0]
    if x < 20.0:  # danza twist
        return [Vector3(sin((x - 18) * PI * 2) * 0.55,
            g + absf(sin((x - 18) * PI * 4)) * 0.5, 0), 0.0,
            1.0 + 0.14 * sin(x * 16), 1.0, 0.0, -0.4]
    if x < 22.0:
        return [Vector3(0, g + absf(sin((x - 20) * PI * 2)) * 0.3, 0), 0.0, 1.0,
            1.0, 0.0, 0.2]
    var p2 := (x - 22) / 2
    return [Vector3(0, lerpf(g, 4.4, ss(0, 1, p2)), 0), 0.0, 1.0, 1.0, 0.5, 0.4]

func apply_hero(x: float) -> Vector3:
    var pose := hero_pose(x)
    var pos: Vector3 = pose[0]
    var run: float = pose[1]; var squash: float = pose[2]
    var arm_up: float = pose[3]; var mouth: float = pose[4]
    var look: float = pose[5]
    var root: Node3D = hero.root
    root.position = pos
    root.rotation_degrees.y = clampf(look, -1, 1) * 16.0 \
        + (sin(x * 9) * 7.0 * run)
    if x >= 14.0 and x < 16.0:
        root.rotation_degrees.z = sin((x - 14) * PI) * 300.0 * BOOST
    elif x >= 22.0:
        root.rotation_degrees.z = (x - 22) * 160.0
    else:
        root.rotation_degrees.z = sin(x * 9) * 4.0 * run
    var body: Node3D = hero.body
    body.scale = Vector3(1.0 / sqrt(squash), squash, 1.0 / sqrt(squash))
    body.position.y = absf(sin(x * 9)) * 0.07 * run
    for side in ["L", "R"]:
        var ph := x * 9.0 + (0.0 if side == "L" else PI)
        var leg: Node3D = hero.legs[side]
        leg.rotation_degrees.x = sin(ph) * 52.0 * run \
            + sin(x * 3.1 + (0.0 if side == "L" else 2.0)) * 6.0
        var arm: Node3D = hero.arms[side]
        var base_z := 14.0 if side == "L" else -14.0
        arm.rotation_degrees.x = sin(ph + PI) * 46.0 * run
        arm.rotation_degrees.z = base_z + (128.0 if side == "L" else -128.0) \
            * arm_up + sin(x * 7.0 + (0.0 if side == "L" else PI)) * 12.0
    # acting: sguardo, blink, sopracciglia, bocca
    var blink := 0.12 if fmod(x, 2.7) < 0.09 else 1.0
    for side in ["L", "R"]:
        var pup: Node3D = hero.pupils[side]
        var sx := -0.17 if side == "L" else 0.17
        pup.position = Vector3(sx + look * 0.05, 0.04 + mouth * 0.02, 0.41)
        pup.scale = Vector3(0.125, 0.175 * blink, 0.06)
        var brow: Node3D = hero.brows[side]
        brow.position.y = 0.27 + mouth * 0.07
        brow.rotation_degrees.z = (18.0 if side == "L" else -18.0) * mouth
    var m: Node3D = hero.mouth
    m.scale = Vector3(1.0 - mouth * 0.35, 0.55 + mouth * 0.95, 0.5)
    var ant: Node3D = hero.antenna
    ant.rotation_degrees.z = sin(x * 11.0) * 16.0 * (0.4 + run)
    # ombra contatto ancorata
    hero_shadow.position = Vector3(pos.x, 0.16, pos.z)
    var hgt := clampf(pos.y - 0.14, 0.0, 4.0)
    var sscl := clampf(1.15 - hgt * 0.16, 0.4, 1.15)
    hero_shadow.scale = Vector3(sscl, 1, sscl)
    dust.position = Vector3(pos.x, 0.25, pos.z + 0.2)
    dust.emitting = run > 0.5 or (x > 1.8 and x < 2.6)
    return pos

func apply_critters(x: float, hero_pos: Vector3) -> void:
    for i in critters.size():
        var c: Dictionary = critters[i]
        var root: Node3D = c.root
        var ph := i * 1.13
        var pos := Vector3.ZERO
        var face := 0.0
        if KIND == "snail" and x >= 6.0 and x < 16.0:
            # gara: sfrecciano oltre camera/eroe, corsie diverse
            var lane := -2.6 + (i % 4) * 1.7
            var zz := fmod(i * 4.1 - x * 6.2 * BOOST, 19.0) - 11.0
            pos = Vector3(lane + sin(x * 6 + ph) * 0.14, 0.14, zz)
            face = 180.0  # muso verso camera (corrono verso di noi)
            root.rotation_degrees = Vector3(0, face + sin(x * 10 + ph) * 4, 0)
        elif x < 4.0:
            var a := x * 1.4 + ph
            pos = hero_pos + Vector3(cos(a) * (3.1 + (i % 3) * 0.8),
                0.4 + sin(x * 1.9 + ph) * 0.6, sin(a) * 1.3 - 0.9)
            root.rotation_degrees.y = -rad_to_deg(a) + 90
        elif x < 16.0:
            pos = hero_pos + Vector3(-1.5 - i * 0.42 + sin(x * 5 + ph) * 0.3,
                0.5 + sin(x * 6 + ph) * 0.65 - (i % 3) * 0.25,
                -0.5 - (i % 3) * 0.55)
            root.rotation_degrees.y = 62.0 + sin(x * 8 + ph) * 10
        elif x < 20.0:
            var a2 := x * 2.2 + ph
            pos = Vector3(cos(a2) * 3.0, 1.0 + sin(a2) * 0.75, sin(a2) * 1.3 - 0.4)
            root.rotation_degrees.y = -rad_to_deg(a2)
        elif x < 20.5 or x >= 22.0:
            pos = Vector3(-2.6 + i * 0.65, 0.75 + sin(x * 6 + ph) * 0.35, -0.8)
            root.rotation_degrees.y = 18.0
        else:  # clandestino: il primo sale sullo zaino
            if i == 0:
                pos = hero_pos + Vector3(-0.55, 1.75 + sin(x * 8) * 0.06, -0.35)
                root.scale = Vector3.ONE * 0.55
            else:
                pos = Vector3(-2.6 + i * 0.65, 0.75 + sin(x * 6 + ph) * 0.35, -0.8)
            root.rotation_degrees.y = 24.0
        if not (x >= 20.5 and x < 22.0 and i == 0):
            root.scale = Vector3.ONE * (0.66 + (i % 4) * 0.10)
        root.position = pos
        var body: Node3D = c.body
        body.position.y = absf(sin(x * 9 + ph)) * 0.10
        body.rotation_degrees.z = sin(x * 9 + ph) * 6.0
        var sh: MeshInstance3D = critter_shadows[i]
        sh.position = Vector3(pos.x, 0.16, pos.z)
        var hgt := clampf(pos.y - 0.14, 0.0, 3.0)
        var sscl := clampf(0.95 - hgt * 0.18, 0.35, 0.95)
        sh.scale = Vector3(sscl, 1, sscl)

# ------------------------------------------------------------ camera
## Shot list da episode.json: whip/push/orbit/shake/tracking, transizioni
## whip 0.17s con FOV punch + roll, respiro handheld: mai un frame fermo.
func shot_pose(idx: int, x: float, hero_pos: Vector3) -> Dictionary:
    var shots: Array = ep.get("camera_shots", [])
    var shot: Dictionary = shots[idx] if idx < shots.size() else {}
    var t0 := float(shot.get("t0", idx * 2.0))
    var t1 := float(shot.get("t1", t0 + 2.0))
    var move := String(shot.get("move", "push"))
    var zoom := float(shot.get("zoom", 1.0))
    var u := c01((x - t0) / maxf(t1 - t0, 0.01))
    var e := u * u * (3 - 2 * u) * 0.35 + u * 0.65
    var dist := 7.4 / zoom
    var ang := 0.0; var height := 2.5; var fov := 54.0
    match move:
        "push":
            dist = lerpf(8.2, 5.6, e) / zoom; height = lerpf(2.9, 2.1, e)
            fov = lerpf(56, 48, e)
        "orbit":
            ang = lerpf(-0.62, 0.62, e) * BOOST; height = 2.7 + sin(e * PI) * 0.8
        "whip":
            ang = lerpf(-0.45, 0.45, e) * BOOST; dist = 6.8 / zoom
            height = lerpf(1.6, 3.1, e); fov = 58.0
        "shake":
            dist = 6.3 / zoom; height = 2.0; ang = sin(x * 2.2) * 0.16
        "tracking":
            dist = 7.1 / zoom; height = 2.3; ang = clampf(hero_pos.x * 0.10,
                -0.4, 0.4)
    var look := Vector3(hero_pos.x * 0.72, 1.55 + hero_pos.y * 0.30,
        hero_pos.z * 0.4)
    var pos := look + Vector3(sin(ang) * dist, height - 1.55, cos(ang) * dist)
    pos.x += 0.045 * sin(x * 2.3) * BOOST
    pos.y += 0.04 * sin(x * 3.1 + 1.0) * BOOST
    look.y += 0.03 * sin(x * 2.7)
    return {"pos": pos, "look": look, "fov": fov, "t0": t0}

func update_camera(x: float, hero_pos: Vector3) -> void:
    var shots: Array = ep.get("camera_shots", [])
    var idx := maxi(shots.size() - 1, 0)
    for i in shots.size():
        if x < float(shots[i].get("t1", (i + 1) * 2.0)):
            idx = i
            break
    var cur := shot_pose(idx, x, hero_pos)
    var pos: Vector3 = cur.pos; var look: Vector3 = cur.look
    var fov: float = cur.fov
    var roll := 1.6 * sin(x * 1.9) * BOOST
    var whip := 0.17
    if idx > 0 and x - float(cur.t0) < whip:
        var prev := shot_pose(idx - 1, float(cur.t0) - 0.001, hero_pos)
        var u := c01((x - float(cur.t0)) / whip)
        var e := 1.0 - pow(1.0 - u, 3.0)
        pos = (prev.pos as Vector3).lerp(pos, e)
        look = (prev.look as Vector3).lerp(look, e)
        fov = lerpf(float(prev.fov), fov, e) + 13.0 * sin(PI * u) * BOOST
        roll += 7.0 * sin(PI * u) * (1.0 if idx % 2 == 0 else -1.0) * BOOST
    var shake := (0.055 * pulse(2.0, 5.0, x) + 0.07 * pulse(10.0, 5.0, x)
        + 0.08 * pulse(14.0, 5.0, x) + 0.11 * pulse(17.9, 4.5, x)
        + 0.06 * pulse(22.0, 5.0, x)) * BOOST
    var sx := sin(x * 97.0) * shake
    var sy := cos(x * 121.0) * shake * 0.75
    pos += Vector3(sx, sy, 0)
    look += Vector3(sx * 0.6, sy * 0.6, 0)
    cam.position = pos
    cam.fov = fov
    cam.look_at(look, Vector3.UP)
    cam.rotate_object_local(Vector3(0, 0, 1), deg_to_rad(roll))
    if camlog:
        camlog.store_line("%.3f %.3f %.3f %.3f %.2f %d" % [x, pos.x, pos.y,
            pos.z, fov, idx])

# ------------------------------------------------------------ step / main
func _step(x: float) -> void:
    var hero_pos := apply_hero(x)
    apply_critters(x, hero_pos)
    # props che scorrono: parallasse reale (FG veloce, pista media)
    var scroll_speed := (5.2 if x >= 6.0 and x < 16.0 else 1.6) * BOOST
    for s in scroll_props:
        var n: Node3D = s.n
        if s.get("axis_z", false):
            n.position.z = fmod(n.position.z + scroll_speed / FPS + 15.3,
                float(s.span)) - 15.3
        else:
            n.position.x = fmod(n.position.x - scroll_speed * 0.55 / FPS
                + float(s.span) / 2, float(s.span)) - float(s.span) / 2
    for w in wavers:
        var n: Node3D = w.n
        if w.get("orbit", false):
            var a := x * 0.9 + float(w.ph)
            n.position = Vector3(cos(a) * 3.6, 2.2 + sin(a * 2.0) * 1.1,
                sin(a) * 1.6 - 1.2)
            n.rotation_degrees.z = rad_to_deg(a) + 90.0
        elif w.get("flag", false):
            n.rotation_degrees.y = sin(x * 8.0 + float(w.ph)) * 30.0
            n.rotation_degrees.z = 90.0 + sin(x * 10.0 + float(w.ph)) * 8.0
        else:
            n.rotation_degrees.y = sin(x * 7.0 + float(w.ph)) * 34.0 * float(w.amp)
            n.rotation_degrees.z = 180.0 + sin(x * 9.0 + float(w.ph)) * 9.0
    for b in bobbers:
        var n: Node3D = b.n
        var base: Vector3 = b.base
        n.position.y = base.y + sin(x * 2.4 + float(b.ph)) * float(b.amp)
        if b.get("pulse", false):
            var s := 0.11 * (1.0 + 0.35 * sin(x * 10.0))
            n.scale = Vector3.ONE * s
    var sl_on := (x >= 6.0 and x < 16.0) or x >= 22.0
    for i in speed_lines.size():
        var sl: Node3D = speed_lines[i]
        sl.visible = sl_on
        if sl_on:
            sl.position.x = fmod(sl.position.x - 13.0 * BOOST / FPS + 8.0,
                16.0) - 8.0
    teleport_fx[0].position = Vector3(-0.2, 1.6, 0)
    teleport_fx[0].emitting = x < 1.6
    teleport_fx[1].position = Vector3(0, 1.8, 0)
    teleport_fx[1].emitting = x >= 21.8
    confetti.emitting = (x >= 14.0 and x < 16.0) or (x >= 18.0 and x < 20.0)
    update_camera(x, hero_pos)

func _ready() -> void:
    var ep_path := "res://episode.json"
    var camlog_path := ""
    for arg in OS.get_cmdline_user_args():
        if arg.begins_with("episode="):
            ep_path = arg.substr(8)
        elif arg.begins_with("t="):
            still_t = arg.substr(2).to_float()
        elif arg.begins_with("shot="):
            shot_path = arg.substr(5)
        elif arg.begins_with("camlog="):
            camlog_path = arg.substr(7)
    var f := FileAccess.open(ep_path, FileAccess.READ)
    if f:
        var parsed = JSON.parse_string(f.get_as_text())
        if parsed is Dictionary:
            ep = parsed
    DUR = float(ep.get("duration_s", 24.0))
    FPS = float(ep.get("fps", 60))
    BOOST = float(ep.get("boost", 1.0))
    KIND = String(ep.get("critter_kind", "snail"))
    PAL = ep.get("palette", {})
    rng.seed = int(ep.get("seed", 1555))
    if camlog_path != "":
        camlog = FileAccess.open(camlog_path, FileAccess.WRITE)
    cam = Camera3D.new()
    cam.fov = 54.0
    cam.position = Vector3(0, 2.6, 8.4)
    add_child(cam)
    build_env()
    hero = build_astronaut()
    hero_shadow = blob_shadow(self, 0.62)
    for i in 9:
        var c := build_critter(KIND, CRITTER_COLS[i % CRITTER_COLS.size()])
        critters.append(c)
        critter_shadows.append(blob_shadow(self, 0.5))
    build_fx()
    if still_t >= 0.0:
        var steps := int(still_t * FPS)
        for i in steps:
            _step(i / FPS)
        t = still_t
        _step(t)

func _process(delta: float) -> void:
    frame += 1
    if still_t >= 0.0:
        if frame >= 6:
            var img := get_viewport().get_texture().get_image()
            img.save_png(shot_path)
            get_tree().quit()
        return
    t += delta
    _step(t)
    if t >= DUR:
        if camlog:
            camlog.close()
        get_tree().quit()
