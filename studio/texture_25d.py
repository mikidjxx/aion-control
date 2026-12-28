from PIL import Image
import random
def grain(size,seed=42,strength=20):
    if not 0<=strength<=127: raise ValueError("strength")
    r=random.Random(seed);im=Image.new("L",size)
    im.putdata([128+r.randint(-strength,strength) for _ in range(size[0]*size[1])])
    return im
