"""Makes the drawings of an episode move: python motion.py MODEL_FOLDER JOB_FOLDER [scene ...]

CPU is the default. For an already-running, verified free external GPU, add
--device cuda --confirm-free-gpu --max-scenes 1. No cloud resources are started by this script.

MODEL_FOLDER holds FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers (Apache 2.0) and realesr-animevideov3.pth, from the releases
of Real-ESRGAN (BSD-3). Each drawing sNN.png is where its clip starts: the characters then act as the scene says in "motion", and
every frame of sNN.mp4 is drawn by the model. "seconds", written by "workshop.py times", says how long. sNN.film.mp4 is the same film before colours and size. About twenty minutes a scene
on four cores, with 16 GB of memory. Clips already there are kept; the scenes named at the end are made again, with another seed.
"""
import gc, json, math, os, subprocess, sys, time
from contextlib import contextmanager
from motion_runtime import arguments, check_cuda, select_scenes
import cv2
import numpy as np
import torch
from torch import nn
from diffusers import AutoencoderKLWan, WanTransformer3DModel
from PIL import Image
from transformers import AutoTokenizer, UMT5EncoderModel

W, H, FPS, STEPS, KIND = 576, 1024, 24, (1000, 757, 522), torch.bfloat16
SETTLED = 5  # Frames in which the model still passes from the drawing to its own way of painting it: they are cut.


@contextmanager
def stage(model, device):
    """Only one neural model occupies CUDA memory at a time."""
    if device == "cpu":
        yield model
        return
    try:
        model.to(device)
        yield model
    finally:
        model.to("cpu")
        torch.cuda.empty_cache()


def read(model, scenes, device):
    words = AutoTokenizer.from_pretrained(os.path.join(model, "tokenizer"), local_files_only=True)
    encoder = UMT5EncoderModel.from_pretrained(os.path.join(model, "text_encoder"), torch_dtype=KIND, local_files_only=True).eval()
    with stage(encoder, device):
        for s in scenes:
            t = words([s["motion"]], padding="max_length", max_length=512, truncation=True, return_tensors="pt")
            s["words"] = encoder(t.input_ids.to(device), t.attention_mask.to(device)).last_hidden_state.cpu().clone()
            s["words"][0, int(t.attention_mask.sum()):] = 0
    del encoder
    gc.collect()
    if device == "cuda":
        torch.cuda.empty_cache()


def length(seconds):
    """Frames to paint for a scene: the model wants a multiple of four and one, and under two seconds it moves badly."""
    return min(121, max(49, math.ceil((seconds * FPS + SETTLED + 1) / 4) * 4 + 1))


def move(painter, words, first, frames, seed):
    device = first.device
    words = words.to(device)
    chance = torch.Generator(device=device).manual_seed(seed)
    shape = (1, first.shape[1], (frames - 1) // 4 + 1, *first.shape[-2:])
    # From noise alone: with some of the drawing left under it, the characters stayed still and only hair and smoke moved.
    z = torch.randn(shape, generator=chance, device=device)
    for i, t in enumerate(STEPS):
        # The drawing is the first frame: it stays clean, and the model is told so.
        z[:, :, :1] = first
        times = torch.full((shape[2], shape[3] // 2, shape[4] // 2), float(t), device=device)
        times[0] = 0
        v = painter(hidden_states=z.to(KIND), timestep=times.flatten()[None], encoder_hidden_states=words, return_dict=False)[0].float()
        z = z - t / 1000 * v
        if i + 1 < len(STEPS):
            k = STEPS[i + 1] / 1000
            z = (1 - k) * z + k * torch.randn(shape, generator=chance, device=device)
    z[:, :, :1] = first
    return z


def colours(film, still):
    """The model redraws light and colours just after the first frame. One correction for the whole clip brings them near those
    of the drawing: measured frame by frame, a camera that turns would make the colours swing."""
    lab = lambda x: cv2.cvtColor(x.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    look = lambda x: (x.reshape(-1, 3).mean(0), x.reshape(-1, 3).std(0))
    (mean, spread), (to_mean, to_spread) = look(lab(film[0])), look(lab(still))
    gain, out = np.clip(to_spread / np.maximum(spread, 1e-3), 0.6, 1.3), []
    for f in film:
        x = lab(f)
        x += ((x - mean) * gain + to_mean - x) * 0.8
        out.append((np.clip(cv2.cvtColor(x.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255).astype(np.uint8))
    return out


class Sharper(nn.Module):
    """realesr-animevideov3 (Real-ESRGAN, BSD-3): redraws a frame of animation four times as large."""

    def __init__(self, weights, wide=64, deep=16):
        super().__init__()
        layers = [nn.Conv2d(3, wide, 3, 1, 1), nn.PReLU(wide)]
        for _ in range(deep):
            layers += [nn.Conv2d(wide, wide, 3, 1, 1), nn.PReLU(wide)]
        self.body = nn.ModuleList(layers + [nn.Conv2d(wide, 48, 3, 1, 1)])
        self.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)["params"])
        self.eval().to(KIND).to(memory_format=torch.channels_last)

    def forward(self, frame):
        x = first = torch.from_numpy(frame).permute(2, 0, 1)[None].to(KIND).div(255).to(memory_format=torch.channels_last)
        for layer in self.body:
            x = layer(x)
        x = nn.functional.pixel_shuffle(x, 4) + nn.functional.interpolate(first, scale_factor=4)
        big = (x.float().clamp(0, 1) * 255).byte()[0].permute(1, 2, 0).numpy()
        return cv2.resize(big, (1080, 1920), interpolation=cv2.INTER_AREA)


def save(film, path):
    # Written aside first: a clip cut short would look finished.
    part = path + ".part.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % film.shape[2:0:-1], "-r", str(FPS), "-i", "-",
                    "-crf", "12", "-pix_fmt", "yuv420p", part], input=film.tobytes(), check=True)
    os.replace(part, path)


def main(model, folder, again, device="cpu", limit=None):
    with open(os.path.join(folder, "job.json")) as f:
        job = json.load(f)
    path = lambda s, kind: os.path.join(folder, s["name"] + kind)
    todo = select_scenes(job["scenes"], again, lambda name: os.path.exists(os.path.join(folder, name + ".mp4")), limit, only_selected=device == "cuda")
    if not todo:
        return
    print(json.dumps({"runtime": check_cuda(torch, device), "scenes": len(todo)}), flush=True)
    torch.set_num_threads(os.cpu_count() or 4)
    with torch.inference_mode():
        read(model, todo, device)
        gc.collect()
        eye = AutoencoderKLWan.from_pretrained(os.path.join(model, "vae"), torch_dtype=KIND, local_files_only=True).eval()
        mean, spread = (torch.tensor(x).view(1, -1, 1, 1, 1) for x in (eye.config.latents_mean, eye.config.latents_std))
        painter = WanTransformer3DModel.from_pretrained(os.path.join(model, "transformer"), torch_dtype=KIND, low_cpu_mem_usage=True, local_files_only=True).eval()
        sharper = Sharper(os.path.join(model, "realesr-animevideov3.pth"))
        for s in todo:
            began = time.time()
            still = np.array(Image.open(path(s, ".png")).convert("RGB").resize((W, H), Image.LANCZOS))
            x = torch.from_numpy(still).permute(2, 0, 1)[None, :, None].to(KIND) / 127.5 - 1
            offset, scale = mean.to(device), spread.to(device)
            with stage(eye, device):
                first = (eye.encode(x.to(device)).latent_dist.mode().float() - offset) / scale
            with stage(painter, device):
                z = move(painter, s["words"], first, length(s.get("seconds", 3)), job["episode"] * 100 + int(s["name"][1:]) + (5000 if s["name"] in again else 0))
            del first
            with stage(eye, device):
                film = eye.decode((z * scale + offset).to(KIND), return_dict=False)[0][0].float()
                raw = ((film.clamp(-1, 1) + 1) * 127.5).byte().permute(1, 2, 3, 0).contiguous().cpu().numpy()
            del z, film, offset, scale
            if device == "cuda":
                torch.cuda.empty_cache()
            save(raw, path(s, ".film.mp4"))
            save(np.stack([sharper(f) for f in colours(raw[SETTLED:], still)]), path(s, ".mp4"))
            print(s["name"], round(time.time() - began), "s", flush=True)


if __name__ == "__main__":
    args = arguments(sys.argv[1:])
    main(args.model, args.folder, set(args.scenes), args.device, args.max_scenes)

