"""Run on Kaggle GPU (T4) or local CUDA PC. NOT run on the AION VM (no GPU)."""
import json, subprocess, sys
job = json.load(open('job.json'))
subprocess.check_call([sys.executable,'-m','pip','install','-q','ace-step'])
# ACE-Step v1 CLI/API: tags + lyrics + duration -> wav; then AION loudnorm -14 LUFS
from acestep.pipeline_ace_step import ACEStepPipeline
pipe = ACEStepPipeline(checkpoint_dir=None, dtype='bfloat16')
pipe(format='wav', audio_duration=job['duration_s'], prompt=job['tags'],
     lyrics=job['lyrics'], infer_step=60, guidance_scale=15.0,
     manual_seeds=str(job['seed']), save_path='ace_out.wav')
print('saved ace_out.wav -> download, then studio.ace_step_music.finish_audio()')
