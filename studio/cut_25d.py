"""Splits one drawing into the layers of puppet_25d.py, on the processor: python studio/cut_25d.py MODELS drawing.png FOLDER

Writes figure.png (the characters, transparent around), background.png (the place, painted again behind them) and depth.png.
MODELS holds three files, all free also for commercial use; nothing is downloaded from here:
isnet-anime.onnx  github.com/danielgatis/rembg, release v0.0.0 (SkyTNT anime-segmentation, Apache 2.0)
lama.onnx         huggingface.co/Carve/LaMa-ONNX, lama_fp32.onnx (LaMa, Apache 2.0)
depth.onnx        huggingface.co/onnx-community/depth-anything-v2-small, onnx/model.onnx (the Small model alone is Apache 2.0)
Look at the three pictures before animating: a light that spills around a character stays in the place unless "lights" names it.
"""
import sys
from pathlib import Path
import cv2
import numpy as np


def engine(models, name):
    import onnxruntime
    path = Path(models) / name
    if not path.is_file():
        raise SystemExit("Missing model: " + name)
    run = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    return lambda *inputs: run.run(None, dict(zip([i.name for i in run.get_inputs()], inputs)))[0]


def matte(models, picture, size=1024):
    h, w = picture.shape[:2]
    k = size / max(h, w)
    a, b = round(h * k), round(w * k)
    y, x = (size - a) // 2, (size - b) // 2
    board = np.zeros((size, size, 3), np.float32)
    board[y:y + a, x:x + b] = cv2.resize(picture[..., ::-1], (b, a), interpolation=cv2.INTER_AREA) / 255
    found = engine(models, "isnet-anime.onnx")(board.transpose(2, 0, 1)[None]).squeeze()[y:y + a, x:x + b]
    found = (found - found.min()) / max(1e-6, float(found.max() - found.min()))
    return cv2.resize(found, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def solid(alpha, largest=.0006):
    """A pale part of a character must not let the place through: small holes inside it are closed."""
    alpha = np.clip((alpha - .1) / .5, 0, 1)
    count, label, stats, _ = cv2.connectedComponentsWithStats((alpha <= .5).astype(np.uint8))
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] < largest * alpha.size:
            alpha[label == i] = 1
    return alpha


def behind(models, picture, alpha, lights=()):
    h, w = picture.shape[:2]
    wide = max(3, round(w * .033)) | 1
    hole = cv2.dilate((alpha > .05).astype(np.uint8), np.ones((wide, wide), np.uint8))
    for x, y, r in lights:
        cv2.circle(hole, (round(x), round(y)), round(r), 1, -1)
    small = cv2.resize(picture[..., ::-1], (512, 512), interpolation=cv2.INTER_AREA).transpose(2, 0, 1)[None].astype(np.float32) / 255
    new = engine(models, "lama.onnx")(small, (cv2.resize(hole, (512, 512), interpolation=cv2.INTER_NEAREST) > 0)[None, None].astype(np.float32))[0]
    new = new.transpose(1, 2, 0)[..., ::-1]
    new = cv2.resize(new if new.max() > 2 else new * 255, (w, h), interpolation=cv2.INTER_CUBIC)
    edge = np.maximum(cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 3), hole)[..., None]
    return (new * edge + picture * (1 - edge)).clip(0, 255).astype(np.uint8)


def distance(models, picture):
    h, w = picture.shape[:2]
    size = tuple(max(14, round(v * 518 / min(h, w) / 14) * 14) for v in (w, h))
    x = (cv2.resize(picture[..., ::-1], size, interpolation=cv2.INTER_CUBIC) / 255 - [.485, .456, .406]) / [.229, .224, .225]
    d = engine(models, "depth.onnx")(x.transpose(2, 0, 1)[None].astype(np.float32)).squeeze()
    return cv2.resize(((d - d.min()) / max(1e-6, float(d.max() - d.min())) * 255).astype(np.uint8), (w, h))


def cut(models, drawing, folder, lights=()):
    picture = cv2.imread(str(drawing), cv2.IMREAD_COLOR)
    if picture is None:
        raise SystemExit("Unreadable drawing")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    alpha = solid(matte(models, picture))
    place = behind(models, picture, alpha, lights)
    for name, layer in (("figure", np.dstack([picture, (alpha * 255).astype(np.uint8)])), ("background", place), ("depth", distance(models, place))):
        cv2.imwrite(str(folder / (name + ".png")), layer)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        raise SystemExit(__doc__ + "Lights: x,y,radius after the folder, one for each light.")
    cut(*sys.argv[1:4], [tuple(map(float, a.split(","))) for a in sys.argv[4:]])
