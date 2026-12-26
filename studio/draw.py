"""Draws an episode on the processor alone: python draw.py MODEL_FOLDER JOB_FOLDER [scene ...]

MODEL_FOLDER holds black-forest-labs/FLUX.2-klein-4B (Apache 2.0). JOB_FOLDER comes from "workshop.py sketch".
Pictures already there are kept; the scenes named at the end are drawn again, with another seed.
Needs torch, diffusers and transformers. The text encoder and the painter are never in memory together: 15 GB are enough.
"""
import gc, json, os, sys, time
import torch
from diffusers import Flux2KleinPipeline
from PIL import Image


def main(model, folder, again):
    with open(os.path.join(folder, "job.json")) as f:
        job = json.load(f)
    path = lambda name: os.path.join(folder, name + ".png")
    seeds_file = os.path.join(folder, "tries.json")
    tries = json.load(open(seeds_file)) if os.path.exists(seeds_file) else {}
    todo = [dict(name="ref-" + p["name"], prompt=p["prompt"], refs=[], size=(496, 496)) for p in job["portraits"]]
    todo += [dict(name=s["name"], prompt=s["prompt"], refs=["ref-" + w for w in s["who"]], size=(768, 1360)) for s in job["scenes"]]
    todo = [t for t in todo if t["name"] in again or not os.path.exists(path(t["name"]))]
    if not todo:
        return
    with torch.no_grad():
        writer = Flux2KleinPipeline.from_pretrained(model, transformer=None, vae=None, torch_dtype=torch.bfloat16)
        for t in todo:
            t["words"] = writer.encode_prompt(prompt=t["prompt"])[0]
        del writer
        gc.collect()
        painter = Flux2KleinPipeline.from_pretrained(model, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
        for t in todo:
            began, n = time.time(), tries.get(t["name"], 0)
            seed = job["episode"] * 100000 + sum(map(ord, t["name"])) * 10 + n
            refs = [Image.open(path(r)).convert("RGB") for r in t["refs"]]
            if "close-up" in t["prompt"]:  # a whole figure as reference would give a whole figure: show only head and shoulders
                refs = [r.crop((r.width // 4, 0, r.width * 3 // 4, r.height // 2)).resize(r.size, Image.LANCZOS) for r in refs]
            painter(prompt_embeds=t["words"], image=refs or None, width=t["size"][0], height=t["size"][1], num_inference_steps=4,
                    generator=torch.Generator().manual_seed(seed)).images[0].save(path(t["name"]))
            tries[t["name"]] = n + 1
            with open(seeds_file, "w") as f:
                json.dump(tries, f)
            print(t["name"], round(time.time() - began), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
