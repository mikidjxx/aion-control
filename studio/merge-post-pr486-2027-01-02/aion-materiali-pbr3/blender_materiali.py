# Generato da AION Materiali PBR 3 — eseguire dentro Blender (processo esterno GPL).
# Crea materiali Principled BSDF; le mappe PNG possono essere collegate ai nodi immagine.
import bpy

MATERIALI = [{'name': 'pelle-squalo-aion', 'base_color_srgb': (0.16, 0.38, 0.46), 'metallic': 0.0, 'roughness': 0.46, 'pattern': 'scales', 'clearcoat': 0.34, 'clearcoat_roughness': 0.24, 'sheen': 0.1, 'sheen_color_srgb': (0.45, 0.75, 0.85), 'sheen_roughness': 0.55, 'anisotropy': 0.0, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.24, 'subsurface_color_srgb': (0.25, 0.55, 0.65), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.34, 'ao_strength': 0.75, 'pattern_scale': 1.15, 'transmission': 0.0}, {'name': 'criniera-oro', 'base_color_srgb': (0.92, 0.58, 0.1), 'metallic': 0.18, 'roughness': 0.44, 'pattern': 'strands', 'clearcoat': 0.0, 'clearcoat_roughness': 0.25, 'sheen': 0.78, 'sheen_color_srgb': (1.0, 0.72, 0.22), 'sheen_roughness': 0.55, 'anisotropy': 0.78, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.5, 'ao_strength': 0.75, 'pattern_scale': 1.25, 'transmission': 0.0}, {'name': 'dente-oro', 'base_color_srgb': (1.0, 0.66, 0.16), 'metallic': 1.0, 'roughness': 0.17, 'pattern': 'brushed', 'clearcoat': 0.0, 'clearcoat_roughness': 0.25, 'sheen': 0.0, 'sheen_color_srgb': (1.0, 1.0, 1.0), 'sheen_roughness': 0.55, 'anisotropy': 0.42, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.12, 'ao_strength': 0.75, 'pattern_scale': 1.0, 'transmission': 0.0}, {'name': 'smoking-battaglia', 'base_color_srgb': (0.045, 0.052, 0.095), 'metallic': 0.0, 'roughness': 0.72, 'pattern': 'weave', 'clearcoat': 0.08, 'clearcoat_roughness': 0.42, 'sheen': 0.88, 'sheen_color_srgb': (0.38, 0.42, 0.78), 'sheen_roughness': 0.55, 'anisotropy': 0.24, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.3, 'ao_strength': 0.75, 'pattern_scale': 1.0, 'transmission': 0.0}, {'name': 'pelo-gorilla-rivale', 'base_color_srgb': (0.115, 0.095, 0.078), 'metallic': 0.0, 'roughness': 0.9, 'pattern': 'fur', 'clearcoat': 0.0, 'clearcoat_roughness': 0.25, 'sheen': 0.68, 'sheen_color_srgb': (0.42, 0.34, 0.26), 'sheen_roughness': 0.55, 'anisotropy': 0.58, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.55, 'ao_strength': 0.75, 'pattern_scale': 1.2, 'transmission': 0.0}, {'name': 'petto-rivale', 'base_color_srgb': (0.46, 0.31, 0.21), 'metallic': 0.0, 'roughness': 0.72, 'pattern': 'pores', 'clearcoat': 0.05, 'clearcoat_roughness': 0.48, 'sheen': 0.18, 'sheen_color_srgb': (1.0, 1.0, 1.0), 'sheen_roughness': 0.55, 'anisotropy': 0.0, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.32, 'subsurface_color_srgb': (0.72, 0.32, 0.2), 'emissive_srgb': (0.0, 0.0, 0.0), 'emissive_strength': 0.0, 'normal_scale': 0.34, 'ao_strength': 0.75, 'pattern_scale': 1.0, 'transmission': 0.0}, {'name': 'basalto-lava-arena', 'base_color_srgb': (0.07, 0.06, 0.068), 'metallic': 0.02, 'roughness': 0.9, 'pattern': 'cracks', 'clearcoat': 0.0, 'clearcoat_roughness': 0.25, 'sheen': 0.0, 'sheen_color_srgb': (1.0, 1.0, 1.0), 'sheen_roughness': 0.55, 'anisotropy': 0.0, 'anisotropy_rotation': 0.0, 'ior': 1.5, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (1.0, 0.24, 0.025), 'emissive_strength': 2.35, 'normal_scale': 1.15, 'ao_strength': 0.92, 'pattern_scale': 1.1, 'transmission': 0.0}, {'name': 'acqua-turchese-fossato', 'base_color_srgb': (0.015, 0.52, 0.56), 'metallic': 0.0, 'roughness': 0.12, 'pattern': 'waves', 'clearcoat': 1.0, 'clearcoat_roughness': 0.045, 'sheen': 0.0, 'sheen_color_srgb': (1.0, 1.0, 1.0), 'sheen_roughness': 0.55, 'anisotropy': 0.0, 'anisotropy_rotation': 0.0, 'ior': 1.333, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (0.0, 0.2, 0.22), 'emissive_strength': 0.16, 'normal_scale': 0.55, 'ao_strength': 0.75, 'pattern_scale': 1.2, 'transmission': 0.72}, {'name': 'occhio-rosso-rivale', 'base_color_srgb': (0.42, 0.012, 0.018), 'metallic': 0.0, 'roughness': 0.16, 'pattern': 'iris', 'clearcoat': 1.0, 'clearcoat_roughness': 0.035, 'sheen': 0.0, 'sheen_color_srgb': (1.0, 1.0, 1.0), 'sheen_roughness': 0.55, 'anisotropy': 0.0, 'anisotropy_rotation': 0.0, 'ior': 1.38, 'specular': 1.0, 'subsurface': 0.0, 'subsurface_color_srgb': (1.0, 0.45, 0.3), 'emissive_srgb': (1.0, 0.025, 0.018), 'emissive_strength': 1.15, 'normal_scale': 0.35, 'ao_strength': 0.75, 'pattern_scale': 1.0, 'transmission': 0.0}]


def _set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


for data in MATERIALI:
    mat = bpy.data.materials.get(data["name"]) or bpy.data.materials.new(data["name"])
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = data["base_color_srgb"]
    _set_input(bsdf, ["Base Color"], (*rgb, 1.0))
    _set_input(bsdf, ["Metallic"], data["metallic"])
    _set_input(bsdf, ["Roughness"], data["roughness"])
    _set_input(bsdf, ["IOR"], data["ior"])
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], data["clearcoat"])
    _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], data["clearcoat_roughness"])
    _set_input(bsdf, ["Sheen Weight", "Sheen"], data["sheen"])
    _set_input(bsdf, ["Sheen Roughness"], data["sheen_roughness"])
    _set_input(bsdf, ["Anisotropic", "Anisotropy"], data["anisotropy"])
    _set_input(bsdf, ["Subsurface Weight", "Subsurface"], data["subsurface"])
    _set_input(bsdf, ["Transmission Weight", "Transmission"], data["transmission"])
    _set_input(bsdf, ["Emission Color", "Emission"], (*data["emissive_srgb"], 1.0))
    _set_input(bsdf, ["Emission Strength"], data["emissive_strength"])
