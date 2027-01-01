"""AION Batch3-3: image-to-3D node (TripoSR / TRELLIS.2) + glTF import path.
Licenses verified 2027-01-01: TripoSR MIT code+weights, ungated (clean default).
TRELLIS.2 MIT code+weights BUT conditions on gated Meta DINOv3 and optional
NVIDIA-licensed nvdiffrast -> gate requires explicit operator acknowledgement.
No GPU here: generation ships as Kaggle/HF job package; the GLB validate ->
normalize -> Godot/Blender import path is local and really exercised."""
from __future__ import annotations
import json, struct
from dataclasses import dataclass
from pathlib import Path

BACKENDS = {
    "triposr": {"license": "MIT", "weights": "stabilityai/TripoSR", "gated_deps": [],
                "vram_gb": 8, "output": "mesh + vertex colors (no PBR/UV)", "commercial": True},
    "trellis2": {"license": "MIT (code+weights)", "weights": "microsoft/TRELLIS.2-4B",
                 "gated_deps": ["facebook/dinov3-vitl16-pretrain-lvd1689m (Meta, gated)",
                                "nvdiffrast (NVIDIA source license, optional renderer)"],
                 "vram_gb": 24, "output": "mesh + PBR materials", "commercial": True},
    "musicgen3d": {"license": "CC-BY-NC", "weights": "-", "gated_deps": [], "commercial": False},
}

def license_gate(backend: str, ack_gated_deps: bool = False) -> dict:
    b = BACKENDS.get(backend.lower())
    if b is None:
        return {"allowed": False, "reason": f"unknown backend {backend}"}
    if not b["commercial"]:
        return {"allowed": False, "reason": f"{backend}: {b['license']} non-commercial"}
    if b["gated_deps"] and not ack_gated_deps:
        return {"allowed": False, "reason": "gated/restricted deps need explicit ack + access approval",
                "gated_deps": b["gated_deps"], "license": b["license"]}
    return {"allowed": True, "license": b["license"], "weights": b["weights"],
            "vram_gb": b["vram_gb"], "output": b["output"]}

@dataclass
class Image3DJob:
    image: str
    backend: str = "triposr"
    ack_gated_deps: bool = False
    mc_resolution: int = 256          # TripoSR marching-cubes resolution
    target_height_m: float = 1.0      # normalize on import (Godot units = m)
    def validate(self):
        g = license_gate(self.backend, self.ack_gated_deps)
        if not g["allowed"]:
            raise ValueError(g["reason"])
        if not (64 <= self.mc_resolution <= 512):
            raise ValueError("mc_resolution 64..512")
        return g

def kaggle_package(job: Image3DJob, out_dir: str | Path) -> dict:
    job.validate(); out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "kernel-metadata.json").write_text(json.dumps({
        "id": f"aion/image-to-3d-{job.backend}", "title": f"AION image-to-3D {job.backend}",
        "code_file": "run_image3d.py", "language": "python", "kernel_type": "script",
        "is_private": True, "enable_gpu": True, "enable_internet": True}, indent=2))
    (out / "job.json").write_text(json.dumps(job.__dict__, indent=2))
    if job.backend == "triposr":
        body = ("# TripoSR MIT: single image -> mesh.glb (vertex colors)\n"
                "import subprocess, sys\n"
                "subprocess.check_call([sys.executable,'-m','pip','install','-q','git+https://github.com/VAST-AI-Research/TripoSR.git','trimesh','rembg'])\n"
                "subprocess.check_call([sys.executable,'-m','tsr.run',job['image'],'--output-dir','out',"
                "'--model-save-format','glb','--mc-resolution',str(job['mc_resolution'])])\n")
    else:
        body = ("# TRELLIS.2 MIT + gated DINOv3: HF token with approved access required (ack gate)\n"
                "from trellis2.pipelines import Trellis2ImageTo3DPipeline\n"
                "pipe = Trellis2ImageTo3DPipeline.from_pretrained('microsoft/TRELLIS.2-4B')\n"
                "mesh = pipe.run(job['image'])[0]\nmesh.export('out/mesh.glb')  # PBR glTF\n")
    (out / "run_image3d.py").write_text(
        '"""GPU job (Kaggle T4 for TripoSR; >=24GB for TRELLIS.2). Not run on AION VM."""\n'
        "import json\njob = json.load(open('job.json'))\n" + body +
        "print('download out/mesh.glb -> studio.image_to_3d.import_glb()')\n")
    return {"dir": str(out), "files": sorted(p.name for p in out.iterdir()),
            "backend": job.backend, "executed": False}

# --- GLB validate / inspect / normalize (pure stdlib) ----------------------
def parse_glb(path: str | Path) -> dict:
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("not a GLB (bad magic)")
    version, length = struct.unpack_from("<II", data, 4)
    if length != len(data):
        raise ValueError(f"GLB length mismatch {length} != {len(data)}")
    clen, ctype = struct.unpack_from("<II", data, 12)
    if ctype != 0x4E4F534A:  # 'JSON'
        raise ValueError("first chunk is not JSON")
    gltf = json.loads(data[20:20 + clen])
    meshes = gltf.get("meshes", []); mats = gltf.get("materials", [])
    prims = [p for m in meshes for p in m.get("primitives", [])]
    tris = 0; mins, maxs = [1e9]*3, [-1e9]*3
    for p in prims:
        acc = gltf["accessors"][p["attributes"]["POSITION"]]
        if "min" in acc:
            mins = [min(a, b) for a, b in zip(mins, acc["min"])]
            maxs = [max(a, b) for a, b in zip(maxs, acc["max"])]
        idx = gltf["accessors"][p["indices"]] if "indices" in p else acc
        tris += idx["count"] // 3
    return {"version": version, "bytes": len(data), "meshes": len(meshes),
            "primitives": len(prims), "materials": len(mats), "triangles": tris,
            "bbox_min": [round(v, 4) for v in mins], "bbox_max": [round(v, 4) for v in maxs],
            "pbr": any("pbrMetallicRoughness" in m for m in mats),
            "generator": gltf.get("asset", {}).get("generator", "?")}

def import_plan(glb: str | Path, target_height_m: float = 1.0) -> dict:
    """Scale/grounding plan so Godot and Blender place the prop identically."""
    info = parse_glb(glb)
    h = info["bbox_max"][1] - info["bbox_min"][1]
    if h <= 0:
        raise ValueError("degenerate bbox height")
    scale = target_height_m / h
    return {**info, "scale": round(scale, 6),
            "ground_offset_y": round(-info["bbox_min"][1] * scale, 6),
            "center_xz": [round(-(info["bbox_min"][i] + info["bbox_max"][i]) / 2 * scale, 6)
                          for i in (0, 2)]}

def godot_scene(glb_name: str, plan: dict, node: str = "AionProp") -> str:
    s, cx, cz = plan["scale"], plan["center_xz"][0], plan["center_xz"][1]
    return (f'[gd_scene load_steps=2 format=3]\n\n'
            f'[ext_resource type="PackedScene" path="res://assets/props/{glb_name}" id="1"]\n\n'
            f'[node name="{node}" type="Node3D"]\n\n'
            f'[node name="Mesh" parent="." instance=ExtResource("1")]\n'
            f'transform = Transform3D({s}, 0, 0, 0, {s}, 0, 0, 0, {s}, '
            f'{cx}, {plan["ground_offset_y"]}, {cz})\n')

def blender_script(glb_name: str, plan: dict) -> str:
    return (f'"""Blender headless import: blender -b --python this_file.py"""\n'
            f'import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\n'
            f'bpy.ops.import_scene.gltf(filepath="{glb_name}")\n'
            f'for o in bpy.context.scene.objects:\n'
            f'    o.scale = ({plan["scale"]},) * 3\n'
            f'    o.location = ({plan["center_xz"][0]}, {-plan["center_xz"][1]}, '
            f'{plan["ground_offset_y"]})  # glTF Y-up -> Blender Z-up\n'
            f'bpy.ops.wm.save_as_mainfile(filepath="aion_prop.blend")\n')

def write_import_bundle(glb: str | Path, out_dir: str | Path, target_height_m: float = 1.0) -> dict:
    plan = import_plan(glb, target_height_m)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    name = Path(glb).name
    (out / "aion_prop.tscn").write_text(godot_scene(name, plan))
    (out / "import_blender.py").write_text(blender_script(name, plan))
    (out / "import_plan.json").write_text(json.dumps(plan, indent=2))
    return {"plan": plan, "files": sorted(p.name for p in out.iterdir())}
