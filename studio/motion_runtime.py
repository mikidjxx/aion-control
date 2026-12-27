"""Small, dependency-free policy for the optional external CUDA laboratory."""
import argparse
import re

GIB = 1024 ** 3
MIN_FREE_VRAM = 20 * GIB  # Conservative admission floor, not a guarantee of inference fit.


def arguments(argv):
    parser = argparse.ArgumentParser(description="Animate AION scenes using local model weights.")
    parser.add_argument("model")
    parser.add_argument("folder")
    parser.add_argument("scenes", nargs="*", help="Explicit scene names to regenerate (s01, s02, ...).")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--confirm-free-gpu", action="store_true",
                        help="Operator has verified this running GPU resource cannot incur charges.")
    parser.add_argument("--max-scenes", type=int, help="Limit the scenes in this run (CUDA default: one).")
    args = parser.parse_intermixed_args(argv)
    if any(not re.fullmatch(r"s\d{2}", n) for n in args.scenes):
        parser.error("scene names must be sNN")
    if args.device == "cuda" and not args.confirm_free_gpu:
        parser.error("CUDA is disabled until --confirm-free-gpu is given")
    if args.max_scenes is not None and not 1 <= args.max_scenes <= 50:
        parser.error("--max-scenes must be between 1 and 50")
    if args.device == "cuda" and args.max_scenes is None:
        args.max_scenes = 1
    return args


def check_cuda(torch, device):
    if device == "cpu":
        return {"device": "cpu"}
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; no GPU clip started")
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("GPU lacks required bfloat16 support; no clip started")
    free, total = torch.cuda.mem_get_info()
    if free < MIN_FREE_VRAM:
        raise RuntimeError(f"CUDA has only {free / GIB:.1f} GiB free; require at least 20 GiB")
    return {"device": "cuda", "free_gib": round(free / GIB, 1),
            "total_gib": round(total / GIB, 1)}


def select_scenes(scenes, again, exists, limit=None, only_selected=False):
    """Keep completed clips unless explicitly asked to remake them."""
    if any(not re.fullmatch(r"s\d{2}", s.get("name", "")) for s in scenes):
        raise ValueError("Invalid scene name in job")
    todo = [s for s in scenes if s.get("motion") and (
        s["name"] in again or not exists(s["name"]))]
    if again and only_selected:
        todo = [s for s in todo if s["name"] in again]
    return todo if limit is None else todo[:limit]
