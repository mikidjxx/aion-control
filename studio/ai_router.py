"""Planning router: only verified, licensed, zero-cost runtimes are eligible."""
MODELS={
"tooncrafter":"animation","rife":"interpolation","sam2":"segmentation","depth-anything-v2":"depth","controlnet":"pose","ip-adapter":"identity","charai":"animation","liveportrait":"face","mimicmotion":"motion","animatediff":"animation","framepack":"video","real-esrgan":"upscale","musetalk":"lipsync","whisper":"transcription","demucs":"audio-separation","musicgen":"music","florence-2":"vision","qwen-vl":"vision"}
def route(task,runtimes,commercial=True):
    eligible=[]
    for r in runtimes:
        if MODELS.get(r.get("model"))!=task: continue
        if not all(r.get(k) is True for k in ("verified","zero_cost","hard_budget_cap")): continue
        if commercial and r.get("commercial_license_verified") is not True: continue
        if r.get("remaining",0)<=0: continue
        eligible.append(r)
    return sorted(eligible,key=lambda r:(-r.get("quality",0),r.get("latency",1e9)))
def plan(task,runtimes,commercial=True):
    candidates=route(task,runtimes,commercial)
    return {"task":task,"status":"ready" if candidates else "blocked","candidates":candidates}
