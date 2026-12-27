"""Makes the drawings of an episode move, on the processor alone: python motion.py MODEL_FOLDER JOB_FOLDER [scene ...]

MODEL_FOLDER holds FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers (Apache 2.0). Each drawing sNN.png becomes the first
frame of sNN.mp4, moved as its scene says in "motion". About eight minutes a scene on four cores, with 16 GB of memory.
Clips already there are kept; the scenes named at the end are made again, with another seed.
"""
import gc, json, os, subprocess, sys, time
import cv2
import numpy as np
import torch
from diffusers import AutoencoderKLWan, WanTransformer3DModel
from PIL import Image
from transformers import AutoTokenizer, UMT5EncoderModel

W, H, FRAMES, STEPS, KIND = 480, 832, 41, (870, 720, 500), torch.bfloat16


def read(model, scenes):
    words = AutoTokenizer.from_pretrained(os.path.join(model, "tokenizer"))
    encoder = UMT5EncoderModel.from_pretrained(os.path.join(model, "text_encoder"), torch_dtype=KIND).eval()
    for s in scenes:
        t = words([s["motion"]], padding="max_length", max_length=512, truncation=True, return_tensors="pt")
        s["words"] = encoder(t.input_ids, t.attention_mask).last_hidden_state.clone()
        s["words"][0, int(t.attention_mask.sum()):] = 0


def move(painter, words, first, seed):
    chance = torch.Generator().manual_seed(seed)
    shape = (1, first.shape[1], (FRAMES - 1) // 4 + 1, *first.shape[-2:])
    # Starting from the drawing under a lot of noise, not from noise alone, keeps faces and places as they were drawn.
    z = (1 - STEPS[0] / 1000) * first + STEPS[0] / 1000 * torch.randn(shape, generator=chance)
    for i, t in enumerate(STEPS):
        # The drawing is the first frame: it stays clean, and the model is told so.
        z[:, :, :1] = first
        times = torch.full((shape[2], shape[3] // 2, shape[4] // 2), float(t))
        times[0] = 0
        v = painter(hidden_states=z.to(KIND), timestep=times.flatten()[None], encoder_hidden_states=words, return_dict=False)[0].float()
        z = z - t / 1000 * v
        if i + 1 < len(STEPS):
            k = STEPS[i + 1] / 1000
            z = (1 - k) * z + k * torch.randn(shape, generator=chance)
    z[:, :, :1] = first
    return z


def keep_colours(film, still):
    """The model brightens what it moves: every frame goes back to the average colours of the drawing."""
    lab = lambda x: cv2.cvtColor(x.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    look = lambda x: np.stack([x[::4, ::4].reshape(-1, 3).mean(0), x[::4, ::4].reshape(-1, 3).std(0)])
    want, have, out = look(lab(still)), np.stack([look(lab(f)) for f in film]), [still]
    for i in range(1, len(film)):
        # Measured over a few neighbours, so that a flash of light in the scene stays a flash.
        mean, spread = have[max(1, i - 3): i + 4].mean(0) if i > 4 else have[i]
        x = (lab(film[i]) - mean) * np.clip(want[1] / np.maximum(spread, 1e-3), 0.5, 1.5) + want[0]
        out.append((np.clip(cv2.cvtColor(x.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255).astype(np.uint8))
    return np.stack(out)


def settled(film):
    """The model redraws light and colours in the first frames: the frame from which they
    stay nearly as they are. No later than needed: what that frame already shows, such as an open mouth, is not added again."""
    soft = [cv2.GaussianBlur(cv2.resize(f, (120, 208), interpolation=cv2.INTER_AREA), (0, 0), 6).astype(np.float32) for f in film]
    apart = [np.abs(f - np.mean(soft[len(soft) // 2:], 0)).mean() for f in soft]
    limit = np.median(apart[len(apart) // 2:]) + 8
    return next((k for k in range(6, 16) if apart[k] <= limit), 16)


def keep_drawing(film, still, ref=0):
    """The film gives the movement, the drawing gives lines and colours: the full-size drawing is bent along the optical flow
    of the film, and only what the flow cannot explain (an opening mouth, smoke, sparks) is added from the film itself."""
    ref = ref or settled(film)
    (h, w), (H2, W2) = film[0].shape[:2], still.shape[:2]
    gray = lambda f: cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
    grid = lambda a, b: np.meshgrid(np.arange(a, dtype=np.float32), np.arange(b, dtype=np.float32))
    bend = lambda x, xy, f: cv2.remap(x, xy[0] + f[..., 0], xy[1] + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    small, large, flow = grid(w, h), grid(W2, H2), cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    # The film stands a few pixels away from the drawing: it is first laid over it, or an open mouth would land on a cheek.
    little = cv2.resize(still, (w, h), interpolation=cv2.INTER_AREA)
    off = cv2.GaussianBlur(flow.calc(gray(little), gray(film[ref]), None), (0, 0), 8)
    film = [bend(x, small, off) for x in film]
    # The model redraws everything just after the first frame: the clip starts from the frame where it has settled. Measuring the
    # frames before it too would move the drawing backwards first.
    base, out = film[ref], [still]
    # Where the film shows something else than the drawing, its differences would only leave stains: they are left out.
    apart = np.abs(little.astype(np.float32) - base).mean(2)
    alike = np.clip(1.6 - cv2.GaussianBlur(apart, (0, 0), 5) / 30, 0, 1)[..., None]
    for k in range(ref + 1, len(film)):
        f = cv2.GaussianBlur(flow.calc(gray(film[k]), gray(base), None), (0, 0), 2)
        new = cv2.GaussianBlur(film[k].astype(np.float32) - bend(base, small, f).astype(np.float32), (0, 0), 1.2)
        new *= np.clip((np.abs(new).max(2, keepdims=True) - 12) / 25, 0, 1) * bend(alike, small, f)[..., None]
        full = (cv2.resize(f, (W2, H2)) * [W2 / w, H2 / h]).astype(np.float32)
        out.append(np.clip(bend(still, large, full) + cv2.resize(new, (W2, H2)), 0, 255).astype(np.uint8))
    return np.stack(out)


def save(film, path):
    # Written aside first: a clip cut short would look finished.
    part = path + ".part.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % film.shape[2:0:-1], "-r", "24", "-i", "-",
                    "-crf", "12", "-pix_fmt", "yuv420p", part], input=film.tobytes(), check=True)
    os.replace(part, path)


def main(model, folder, again):
    with open(os.path.join(folder, "job.json")) as f:
        job = json.load(f)
    path = lambda s, kind: os.path.join(folder, s["name"] + kind)
    todo = [s for s in job["scenes"] if s.get("motion") and (s["name"] in again or not os.path.exists(path(s, ".mp4")))]
    if not todo:
        return
    torch.set_num_threads(os.cpu_count() or 4)
    with torch.inference_mode():
        read(model, todo)
        gc.collect()
        eye = AutoencoderKLWan.from_pretrained(os.path.join(model, "vae"), torch_dtype=KIND).eval()
        mean, spread = (torch.tensor(x).view(1, -1, 1, 1, 1) for x in (eye.config.latents_mean, eye.config.latents_std))
        painter = WanTransformer3DModel.from_pretrained(os.path.join(model, "transformer"), torch_dtype=KIND, low_cpu_mem_usage=True).eval()
        for s in todo:
            began = time.time()
            still = np.array(Image.open(path(s, ".png")).convert("RGB").resize((W, H), Image.LANCZOS))
            x = torch.from_numpy(still).permute(2, 0, 1)[None, :, None].to(KIND) / 127.5 - 1
            first = (eye.encode(x).latent_dist.mode().float() - mean) / spread
            z = move(painter, s["words"], first, job["episode"] * 100 + int(s["name"][1:]) + (5000 if s["name"] in again else 0))
            film = eye.decode((z * spread + mean).to(KIND), return_dict=False)[0][0].float()
            raw = ((film.clamp(-1, 1) + 1) * 127.5).byte().permute(1, 2, 3, 0).contiguous().numpy()
            raw = keep_colours(raw, still)
            save(raw, path(s, ".film.mp4"))
            save(keep_drawing(raw, np.array(Image.open(path(s, ".png")).convert("RGB"))), path(s, ".mp4"))
            print(s["name"], round(time.time() - began), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
