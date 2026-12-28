"""Provider research results. A documented API is not a verified account or runtime."""
APIS = [
 {"id":"polyhaven","purpose":"3D/texture/HDRI catalog for stylized scenery","status":"adapter_tested_mock","cost":"free live API; visible source credit and project User-Agent required","docs":"https://polyhaven.com/our-api","priority":1},
 {"id":"ambientcg-v3","purpose":"CC0 textures, materials, terrain, HDRI and props","status":"research","cost":"CC0 assets; review API conditions and response schema","docs":"https://docs.ambientcg.com/api/v3/assets/","priority":1},
 {"id":"gemini-video-qa","purpose":"review original short, temporal continuity, timestamped defects","status":"research","cost":"select a confirmed free-tier model/account; no paid fallback; review privacy terms","docs":"https://aistudio.google.com/docs/video-understanding","priority":1},
 {"id":"openrouter-vision","purpose":"review selected frames with a current :free image-capable model","status":"existing_provider_new_capability","cost":"shared D1 quota, enforce max_price=0; verify model support","docs":"https://openrouter.ai/collections/free-models/","priority":1},
 {"id":"comfyui-loopback","purpose":"workflow inference on owned hardware","status":"adapter_tested_mock","cost":"local hardware; verified offline worker and license required","docs":"https://github.com/Comfy-Org/docs/blob/main/development/comfyui-server/comms_routes.mdx","priority":1},
 {"id":"grounded-sam2-local","purpose":"track named original characters and build masks","status":"research","cost":"local models, verify exact checkpoints; do not activate paid DINO-X API","docs":"https://github.com/IDEA-Research/Grounded-SAM-2","priority":1},
 {"id":"huggingface-zerogpu","purpose":"short GPU experiments in permitted Spaces","status":"existing_provider_quota_check","cost":"free account 5 minutes daily according to docs; queue/terms/account limits","docs":"https://huggingface.co/docs/hub/spaces-zerogpu","priority":2},
 {"id":"kaggle-notebooks","purpose":"controlled interactive GPU benchmark, not permanent backend","status":"research_test_only","cost":"published weekly quota varies; verify account/terms before use","docs":"https://www.kaggle.com/docs/efficient-gpu-usage","priority":3},
 {"id":"hf-inference-providers","purpose":"hosted model inference","status":"blocked","cost":"current official docs list no monthly credits for free users","docs":"https://huggingface.co/docs/inference-providers/pricing","priority":9},
 {"id":"modal-model-apis","purpose":"hosted token APIs","status":"blocked","cost":"token API billed from first request; compute credits are separate","docs":"https://modal.com/pricing","priority":9},
 {"id":"modal-compute","purpose":"external GPU/CPU jobs","status":"blocked_until_hard_cap_verified","cost":"Starter includes compute credits, but overage is billed","docs":"https://modal.com/pricing","priority":3}
]
def list_apis():
    return sorted(APIS,key=lambda a:(a["priority"],a["id"]))
