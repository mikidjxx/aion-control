import os
import tempfile
import gradio as gr
import spaces
import torch
from PIL import ImageOps
from diffusers import LTXImageToVideoPipeline
from diffusers.utils import export_to_video

if os.getenv("AION_ZEROGPU_ENABLED") != "true" or os.getenv("SPACES_ZERO_GPU") != "1":
    raise RuntimeError("ZeroGPU not verified")
if os.getenv("AION_MOTION_LICENSE_VERIFIED") != "true":
    raise RuntimeError("Model license review required")

pipe = LTXImageToVideoPipeline.from_pretrained(
    "Lightricks/LTX-Video", torch_dtype=torch.bfloat16
).to("cuda")

@spaces.GPU(duration=90)
def animate(image, prompt, seed):
    if image is None or not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 2000:
        raise gr.Error("Invalid scene")
    seed = int(seed)
    if not 0 <= seed < 2**32:
        raise gr.Error("Invalid seed")
    image = ImageOps.fit(image.convert("RGB"), (288, 512))
    frames = pipe(image=image, prompt=prompt,
                  negative_prompt="distorted characters, jitter, flicker",
                  width=288, height=512, num_frames=49,
                  num_inference_steps=20,
                  generator=torch.Generator(device="cuda").manual_seed(seed)).frames[0]
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        path = f.name
    export_to_video(frames, path, fps=24)
    return path

demo = gr.Interface(animate, [gr.Image(type="pil"), gr.Textbox(), gr.Number(value=1, precision=0)],
                    gr.Video(), api_name="animate", delete_cache=(3600, 3600))
demo.queue(default_concurrency_limit=1).launch()
