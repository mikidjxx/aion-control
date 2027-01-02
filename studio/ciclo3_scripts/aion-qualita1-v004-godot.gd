# AION lookdev v004 - Godot 4.8 (pronto, non eseguito in VM headless)
# Spec: aion-qualita1-lookdev-spec.json. Applicare ai GLB v003 importati.
extends Node3D

const V004 := {
	"aion_pelle": {"roughness": 0.55, "sss_finta_wrap": 0.35, "bump_scaglie": 0.18,
		"teal_sat_mult": 0.78, "teal_hue_shift": -0.015},
	"criniera": {"roughness": 0.8, "oro_sat_mult": 1.22, "oro_val_mult": 1.10,
		"shell_offsets_m": [0.004, 0.008, 0.012], "shell_alpha": [0.55, 0.35, 0.18]},
	"rivale_pelo": {"roughness": 0.92, "shell_layers": 2, "occhio_destro_emissive": 2.0},
	"arena": {"pietra_roughness": 0.85, "lava_emissive": 1.6,
		"oro_metalness": 0.85, "oro_roughness": 0.32},
	"luci": {"key_warm_3200k_alto_sx": true, "fill_violet_basso": true,
		"rim_oro_criniera": true, "rim_rosso_rivale_debole": true,
		"bloom": 0.16, "vignette": 0.28},
}

func applica_materiale(mat: StandardMaterial3D, chiave: String) -> void:
	var s: Dictionary = V004.get(chiave, {})
	if s.has("roughness"): mat.roughness = s["roughness"]
	if chiave == "aion_pelle":
		# SSS finta: wrap diffuse via subsurface scatter (Forward+) + rim warm in scena
		mat.subsurface_scatter_enabled = true
		mat.subsurface_scatter_strength = s["sss_finta_wrap"]
		mat.normal_enabled = true  # bump procedurale scaglie 256, strength 0.18
		mat.normal_scale = s["bump_scaglie"]
	if chiave == "arena":
		mat.metallic = V004["arena"]["oro_metalness"]  # solo slot oro: duplicare materiale prima
	if chiave == "rivale_pelo":
		mat.emission_enabled = true  # solo slot occhio destro rosso
		mat.emission_energy_multiplier = s["occhio_destro_emissive"]

# Shell fur: duplicare MeshInstance3D criniera/pelo, scala normale via shader
# vertex: VERTEX += NORMAL * offset; alpha fibre da texture procedurale.
const SHELL_SHADER := """
shader_type spatial;
render_mode blend_mix, depth_draw_alpha_prepass, cull_disabled;
uniform float offset_m = 0.004;
uniform float shell_alpha = 0.55;
uniform sampler2D fibre_tex;
void vertex() { VERTEX += NORMAL * offset_m; }
void fragment() {
	ALBEDO = COLOR.rgb;
	ALPHA = shell_alpha * texture(fibre_tex, UV * 24.0).r;
	ROUGHNESS = 0.8;
}
"""

func crea_shell_fur(sorgente: MeshInstance3D, offsets: Array, alphas: Array) -> void:
	for i in offsets.size():
		var dup := sorgente.duplicate() as MeshInstance3D
		dup.name = sorgente.name + "_shell%d" % i
		var sm := ShaderMaterial.new()
		var sh := Shader.new(); sh.code = SHELL_SHADER; sm.shader = sh
		sm.set_shader_parameter("offset_m", offsets[i])
		sm.set_shader_parameter("shell_alpha", alphas[i])
		dup.material_override = sm
		sorgente.get_parent().add_child(dup)

func _ready() -> void:
	# Luci v004: key warm alto-sx, fill violet basso, rim oro/rosso
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.78, 0.55); key.light_energy = 1.4
	key.rotation_degrees = Vector3(-50, -35, 0); add_child(key)
	var fill := OmniLight3D.new()
	fill.light_color = Color(0.45, 0.35, 0.95); fill.position = Vector3(0, 1.2, -10)
	add_child(fill)
	var rim_oro := OmniLight3D.new()
	rim_oro.light_color = Color(1.0, 0.72, 0.25); rim_oro.position = Vector3(-3.5, 4.5, 5)
	add_child(rim_oro)
	var rim_rosso := OmniLight3D.new()
	rim_rosso.light_color = Color(1.0, 0.18, 0.10); rim_rosso.light_energy = 0.5
	rim_rosso.position = Vector3(6, 3.5, 5); add_child(rim_rosso)
	# Environment: bloom 0.16 + vignette 0.28 (glow + adjustment)
	var we := WorldEnvironment.new(); var env := Environment.new()
	env.glow_enabled = true; env.glow_intensity = V004["luci"]["bloom"]
	env.adjustment_enabled = true
	we.environment = env; add_child(we)
	# Camera shot2: 24mm verticale, (0,-13.8,3.2) -> target (0.1,0.2,1.8), 540x960
	var cam := Camera3D.new(); cam.position = Vector3(0, 3.2, 13.8)  # Godot Y-up, Z verso camera
	cam.fov = 53.1; add_child(cam); cam.look_at(Vector3(0.1, 1.8, -0.2))
