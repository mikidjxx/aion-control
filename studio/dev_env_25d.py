#!/usr/bin/env python3
"""Ambienti di sviluppo gratuiti per AION — batch 3, zero spese, niente carta.

Batch 1: browser IDE / JupyterLite+Pyodide (BSD-3/MPL-2.0, build statico
         verificato in VM); WebContainers solo manuale (licenza commerciale
         StackBlitz da verificare: mai incorporato in automatico).
Batch 2: devcontainer (spec MIT) + Nix flake (LGPL-2.1) + Containerfile
         Podman (Apache-2.0) come equivalenti riproducibili, con guard
         anti-abuso Codespaces (solo dev/test/QA AION, mai render farm).
Batch 3: Godot 4.8 (MIT) + Blender (GPL) game-dev: detection reale dei
         binari, template progetto Godot e script Blender headless.
"""
import argparse, json, os, shutil, subprocess, sys

BATCHES = {
    1: {"titolo": "Browser IDE: JupyterLite + Pyodide", "strumenti": {
        "jupyterlite": {"license": "BSD-3-Clause", "stato": "attivo-verificato",
                        "uso": "notebook storyboard/QA nel browser, build statico senza server"},
        "pyodide": {"license": "MPL-2.0", "stato": "attivo-verificato",
                    "uso": "kernel Python WASM nel browser"},
        "webcontainers": {"license": "proprietaria StackBlitz (free solo open-source)",
                          "stato": "manuale-quarantena",
                          "uso": "mai incorporato: AION e' commerciale, serve licenza"},
        "theia": {"license": "EPL-2.0", "stato": "catalogato",
                  "uso": "IDE browser self-hosted sul PC di Mirko"},
        "openvscode-server": {"license": "MIT", "stato": "catalogato",
                              "uso": "VS Code web self-hosted, alternativa Codespaces"},
    }},
    2: {"titolo": "Devcontainer / Nix / Podman + guard Codespaces", "strumenti": {
        "devcontainers-spec": {"license": "MIT", "stato": "attivo",
                               "uso": ".devcontainer/devcontainer.json nel repo"},
        "nix": {"license": "LGPL-2.1", "stato": "attivo-template",
                "uso": "flake.nix: shell riproducibile Python/Node/ffmpeg"},
        "podman": {"license": "Apache-2.0", "stato": "attivo-template",
                   "uso": "Containerfile.dev rootless, equivalente Docker gratis"},
        "codespaces": {"license": "servizio GitHub", "stato": "manuale-guard",
                       "uso": "120 core-hours/mese account personale Free: solo dev/test/QA"},
        "devpod": {"license": "MPL-2.0", "stato": "catalogato",
                   "uso": "devcontainer su PC proprio, zero quota cloud"},
    }},
    3: {"titolo": "Game dev: Godot + Blender", "strumenti": {
        "godot": {"license": "MIT", "stato": "attivo-verificato",
                  "uso": "scene 3D cartoon, Movie Maker deterministico"},
        "blender": {"license": "GPL-3.0", "stato": "attivo-verificato",
                    "uso": "cast 3D, rig, Cycles CPU headless"},
        "defold": {"license": "Defold License (free)", "stato": "catalogato",
                   "uso": "riserva 2D leggera"},
        "bevy": {"license": "MIT/Apache-2.0", "stato": "catalogato",
                 "uso": "riserva ECS Rust per simulazioni"},
    }},
}

CODESPACES_VIETATI = ("render farm", "mining", "crypto", "server generico",
                      "proxy", "scraping", "bot", "24/7", "always-on")
CODESPACES_OK = ("dev", "test", "qa", "debug", "build", "lint", "storyboard")

def codespaces_guard(task: str, ore: float = 1.0, core: int = 2) -> dict:
    """Guard anti-abuso: Codespaces solo sviluppo AION, dentro quota free."""
    t = task.lower()
    for v in CODESPACES_VIETATI:
        if v in t:
            return {"ok": False, "motivo": f"vietato su Codespaces: {v} (anti-abuso GitHub)"}
    if not any(k in t for k in CODESPACES_OK):
        return {"ok": False, "motivo": "solo dev/test/QA/debug/build AION su Codespaces"}
    core_hours = ore * core
    if core_hours > 10:
        return {"ok": False, "motivo": f"{core_hours} core-hours: tetto AION 10/sessione (quota free 120/mese)"}
    return {"ok": True, "core_hours": core_hours,
            "quota_free_mese": "120 core-hours + 15 GB-month (account personale Free)",
            "nota": "niente carta: a quota finita si ferma, nessun addebito"}

def devcontainer() -> dict:
    return {
        "name": "AION-STUDIO dev",
        "image": "mcr.microsoft.com/devcontainers/python:3.12",
        "features": {"ghcr.io/devcontainers/features/node:1": {"version": "22"}},
        "postCreateCommand": "python3 -m pip install --user pillow numpy jupyterlite-core jupyterlite-pyodide-kernel jupyter-server && node --version && python3 --version",
        "customizations": {"vscode": {"extensions": ["ms-python.python"]}},
        "hostRequirements": {"cpus": 2, "memory": "8gb", "storage": "32gb"},
        "remoteEnv": {"AION_DEV_ENV": "devcontainer"},
    }

def nix_flake() -> str:
    return """{
  description = "AION-STUDIO dev shell (gratis, riproducibile)";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-24.11";
  outputs = { self, nixpkgs }: let
    pkgs = nixpkgs.legacyPackages.x86_64-linux;
  in {
    devShells.x86_64-linux.default = pkgs.mkShell {
      packages = [ pkgs.python312 pkgs.nodejs_22 pkgs.ffmpeg pkgs.godot_4 pkgs.blender ];
      shellHook = "echo AION dev shell: python/node/ffmpeg/godot/blender pronti";
    };
  };
}
"""

def containerfile() -> str:
    return """# Podman/Docker equivalente gratis (Podman Apache-2.0, rootless)
FROM docker.io/library/python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg nodejs npm git \\
 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pillow numpy jupyterlite-core jupyterlite-pyodide-kernel jupyter-server
WORKDIR /workspace
CMD ["python3", "studio/dev_env_25d.py", "--status"]
"""

def playground_notebook() -> dict:
    src = ["# AION ORBIT playground (Pyodide nel browser)\n",
           "beats = ['teleport', 'absurd planet', 'escalation', 'twist', 'cliffhanger']\n",
           "for i, b in enumerate(beats):\n    print(i, b)\n"]
    return {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {},
                       "outputs": [], "source": src}],
            "metadata": {"kernelspec": {"display_name": "Python (Pyodide)",
                                        "language": "python", "name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}

def jupyterlite_build_command(content="content", out="dist") -> list:
    return ["jupyter", "lite", "build", "--contents", content, "--output-dir", out]

def _find(candidates):
    for c in candidates:
        p = shutil.which(c) if "/" not in c else (c if os.path.exists(c) else None)
        if p:
            return p
    return None

def game_env_status(workspace_tools=None) -> dict:
    tools = workspace_tools or os.path.expanduser("~/workspace/tools")
    godot = _find(["godot", os.path.join(tools, "godot/Godot_v4.8-stable_linux.x86_64")])
    blender = _find(["blender", os.path.join(tools, "blender-4.2.9/blender")])
    out = {}
    for name, path in (("godot", godot), ("blender", blender)):
        version = None
        if path:
            try:
                r = subprocess.run([path, "--version"], capture_output=True,
                                   text=True, timeout=30)
                version = (r.stdout or r.stderr).strip().splitlines()[0]
            except Exception as e:  # onesto: mai fingere
                version = f"errore: {e}"
        out[name] = {"installed": bool(path), "path": path, "version": version}
    return out

def godot_project_template(name="AION ORBIT") -> str:
    return ("; Engine configuration file (Godot 4.8, MIT)\n"
            "config_version=5\n\n[application]\n"
            f'config/name="{name}"\n\n[display]\n'
            "window/size/viewport_width=720\nwindow/size/viewport_height=1280\n"
            "window/stretch/mode=\"canvas_items\"\n\n[rendering]\n"
            'renderer/rendering_method="gl_compatibility"\n')

def blender_headless_script() -> str:
    return ("import bpy\n"
            "# AION cast 3D headless: Cycles CPU, niente GPU richiesta\n"
            "bpy.context.scene.render.engine = 'CYCLES'\n"
            "bpy.context.scene.cycles.device = 'CPU'\n"
            "bpy.context.scene.render.resolution_x = 720\n"
            "bpy.context.scene.render.resolution_y = 1280\n"
            "print('AION Blender headless pronto')\n")

def status() -> dict:
    return {"batches": {str(k): {"titolo": v["titolo"],
                                 "strumenti": v["strumenti"]}
                        for k, v in BATCHES.items()},
            "game_env": game_env_status(),
            "codespaces": codespaces_guard("dev test QA motore", 2, 2),
            "zero_spese": True, "carta": "mai"}

def generate(root=".") -> list:
    files = {
        ".devcontainer/devcontainer.json": json.dumps(devcontainer(), indent=2) + "\n",
        "flake.nix": nix_flake(),
        "Containerfile.dev": containerfile(),
        "studio/playground/aion-orbit.ipynb": json.dumps(playground_notebook(), indent=1) + "\n",
        "studio/playground/godot/project.godot": godot_project_template(),
        "studio/playground/blender_headless.py": blender_headless_script(),
    }
    written = []
    for rel, content in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(rel)
    return written

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ambienti sviluppo AION gratis")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--generate", metavar="ROOT", nargs="?", const=".")
    ap.add_argument("--guard", metavar="TASK")
    a = ap.parse_args()
    if a.generate is not None:
        print(json.dumps({"generati": generate(a.generate)}, indent=2))
    elif a.guard:
        print(json.dumps(codespaces_guard(a.guard), indent=2, ensure_ascii=False))
    else:
        print(json.dumps(status(), indent=2, ensure_ascii=False))
