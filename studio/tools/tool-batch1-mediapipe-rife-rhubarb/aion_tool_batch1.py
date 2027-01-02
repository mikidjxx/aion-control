#!/usr/bin/env python3
"""AION tool batch1: MediaPipe + RIFE + Rhubarb wrappers (zero spend, CPU).
Install root: ~/workspace/aion-tool-batch1 (venv, bin/, models/, egl/).
- MediaPipe 1.5.0 Tasks: face 478/blendshapes, pose 33, hands 21x2 (.task models)
- RIFE ncnn-vulkan 20221029 rife-v4.6 + rife-anime, CPU -g -1.
  RULE: pad frames to multiple of 32 or CPU output corrupts (stripes verified).
- Rhubarb Lip Sync 1.13.0: wav -> mouth cues A-H/X JSON for viseme acting.
"""
import json, os, subprocess
ROOT = os.path.expanduser('~/workspace/aion-tool-batch1')
RIFE = f'{ROOT}/bin/rife-dist/rife-ncnn-vulkan-20221029-ubuntu/rife-ncnn-vulkan'
RHUBARB = f'{ROOT}/bin/rhubarb-dist/Rhubarb-Lip-Sync-1.13.0-Linux/rhubarb'

def rife_midpoint(in0, in1, out, model='rife-v4.6'):
    subprocess.run([RIFE,'-0',in0,'-1',in1,'-o',out,
                    '-m',f'{ROOT}/bin/rife-dist/rife-ncnn-vulkan-20221029-ubuntu/{model}',
                    '-g','-1','-j','1:4:1'],check=True)
    return out

def rhubarb_cues(wav, out_json):
    subprocess.run([RHUBARB,'-f','json','-o',out_json,wav],check=True)
    return json.load(open(out_json))['mouthCues']

def mediapipe_env():
    os.environ['LD_LIBRARY_PATH'] = f'{ROOT}/egl/usr/lib/x86_64-linux-gnu:' + os.environ.get('LD_LIBRARY_PATH','')
