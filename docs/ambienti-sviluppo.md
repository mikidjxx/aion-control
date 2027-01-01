# Ambienti di sviluppo gratis AION (batch 3)

Zero spese, niente carta. Adapter: `studio/dev_env_25d.py`
(`--status`, `--generate .`, `--guard "dev test QA"`).

## Batch 1 — Browser IDE: JupyterLite + Pyodide
- **JupyterLite** (BSD-3-Clause) + **Pyodide** (MPL-2.0): notebook Python
  nel browser, build statico senza server. Verificato in VM 2027-01-02:
  `jupyterlite-core 0.9.0` + kernel Pyodide installati, `jupyter lite build`
  con notebook AION ORBIT riuscito (dist ~67 MB, resta fuori dal repo).
- Build: `pip install jupyterlite-core jupyterlite-pyodide-kernel jupyter-server`
  poi `jupyter lite build --contents content --output-dir dist`.
  Notebook template: `studio/playground/aion-orbit.ipynb`.
- **WebContainers/StackBlitz**: free solo per uso open-source, licenza
  commerciale da verificare → quarantena manuale, mai incorporato.
- Riserve self-hosted sul PC: Theia (EPL-2.0), OpenVSCode Server (MIT).

## Batch 2 — Devcontainer / Nix / Podman + guard Codespaces
- `.devcontainer/devcontainer.json` (spec MIT): Python 3.12 + Node 22,
  macchina piccola 2 core (free-tier friendly), postCreate installa
  Pillow/numpy/JupyterLite.
- `flake.nix` (Nix LGPL-2.1): shell riproducibile Python/Node/ffmpeg/
  Godot/Blender con `nix develop`.
- `Containerfile.dev` (Podman Apache-2.0, rootless): equivalente Docker
  gratis, `podman build -f Containerfile.dev .`.
- **GitHub Codespaces**: account personale Free = 120 core-hours/mese +
  15 GB-month (60 ore reali su 2 core). Guard anti-abuso in codice:
  solo dev/test/QA/debug/build AION, tetto 10 core-hours/sessione,
  vietati render farm/mining/server generico/scraping. Niente carta:
  a quota finita si ferma, nessun addebito.
- DevPod (MPL-2.0): stesso devcontainer sul PC proprio, zero quota cloud.

## Batch 3 — Game dev: Godot + Blender
- **Godot 4.8** (MIT) e **Blender 4.2.9 LTS** (GPL-3.0) rilevati veri in VM
  (`~/workspace/tools`), versioni lette dai binari, mai finte.
- Template: `studio/playground/godot/project.godot` (720x1280,
  gl_compatibility) e `studio/playground/blender_headless.py`
  (Cycles CPU headless).

## Gap onesto
Ambienti di sviluppo = plumbing: non alzano da soli la qualita' grafica.
Servono a storyboard/QA nel browser, dev riproducibile ovunque e scene
Godot/Blender senza installazioni manuali. Nix/Podman non sono installati
in VM (template pronti per PC/Codespaces); JupyterLite dist non e' nel
repo per peso, si rigenera con un comando.
