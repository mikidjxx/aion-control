"""GPU job (Kaggle T4 for TripoSR; >=24GB for TRELLIS.2). Not run on AION VM."""
import json
job = json.load(open('job.json'))
# TripoSR MIT: single image -> mesh.glb (vertex colors)
import subprocess, sys
subprocess.check_call([sys.executable,'-m','pip','install','-q','git+https://github.com/VAST-AI-Research/TripoSR.git','trimesh','rembg'])
subprocess.check_call([sys.executable,'-m','tsr.run',job['image'],'--output-dir','out','--model-save-format','glb','--mc-resolution',str(job['mc_resolution'])])
print('download out/mesh.glb -> studio.image_to_3d.import_glb()')
