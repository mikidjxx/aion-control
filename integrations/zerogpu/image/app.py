import os
import spaces
import gradio as gr
import torch
from diffusers import Flux2KleinPipeline

# Deployment is deliberately manual; no paid hardware or inference API.
if os.environ.get("AION_ZEROGPU_ENABLED") != "true" or os.environ.get("SPACES_ZERO_GPU") != "1":
    raise RuntimeError("ZeroGPU engine disabled pending free hardware verification")

pipe = Flux2KleinPipeline.from_pretrained(
    "black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16
).to("cuda")

@spaces.GPU(duration=30, size="large")
def generate(prompt, seed):
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 2000:
        raise gr.Error("Invalid prompt")
    seed = int(seed)
    if not 0 <= seed < 2**32:
        raise gr.Error("Invalid seed")
    return pipe(
        prompt="Cinematic detailed 2.5D cartoon, " + prompt,
        width=576, height=1024, guidance_scale=1.0,
        num_inference_steps=4,
        generator=torch.Generator(device="cuda").manual_seed(seed)
    ).images[0]

demo = gr.Interface(fn=generate, inputs=[gr.Textbox(), gr.Number(value=1, precision=0)],
                    outputs=gr.Image(), api_name="generate")
demo.queue(default_concurrency_limit=1).launch()
