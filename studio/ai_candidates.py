"""Research catalog: discovery does not activate a model or approve a license."""
CANDIDATES = {
 "wan-vace-1.3b":{"task":"controlled-video","status":"candidate","priority":1,"purpose":"reference, masks, motion-guided video edits; 480p","source":"https://github.com/ali-vilab/VACE","gate":"review exact weights license and benchmark local GPU"},
 "wan-vace-14b":{"task":"controlled-video","status":"candidate","priority":3,"purpose":"reference and masked edits at 720p","source":"https://github.com/ali-vilab/VACE","gate":"larger GPU, exact license and quota"},
 "cotracker3":{"task":"point-tracking","status":"candidate","priority":1,"purpose":"track body landmarks across a clip; not a generator","source":"https://github.com/facebookresearch/co-tracker","gate":"verify model license and landmark accuracy"},
 "sleap":{"task":"animal-pose","status":"candidate","priority":2,"purpose":"train pose estimates from labeled animal/reference clips","source":"https://docs.sleap.ai/","gate":"labeled original/authorized footage; benchmark; license"},
 "ltx-2.5":{"task":"video","status":"candidate","priority":3,"purpose":"video-only cinematic keyframe/camera experiments","source":"https://github.com/Lightricks/LTX-2","gate":"exact community model license, hardware, zero-cost runtime; do not generate music"},
 "wan2.2-ti2v-5b":{"task":"video","status":"candidate","priority":2,"purpose":"720p text/image-to-video; existing family, alternate local backend","source":"https://github.com/Wan-Video/Wan2.2","gate":"24GB reference GPU, exact license, budget"},
 "hunyuanvideo-1.5":{"task":"video","status":"blocked","priority":9,"purpose":"not under community license in EU","source":"https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/blob/main/LICENSE","gate":"do not use in EU without applicable separate rights"},
 "lama":{"task":"inpainting","status":"blocked","priority":9,"purpose":"fill disocclusion holes behind the foreground","source":"https://github.com/advimman/lama/issues/365","gate":"pretrained weights licensing clarification needed; code license alone insufficient"},
}
def list_candidates():
    return [{"model":model,**meta} for model,meta in sorted(CANDIDATES.items(),key=lambda x:(x[1]["priority"],x[0]))]
