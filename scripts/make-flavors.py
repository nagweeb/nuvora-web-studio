"""The four flavors from the Princess menu: python scripts/make-flavors.py. Each is the same render with another color in the glass
   (art/blender/shake.py -- <folder> <flavor> 128), graded like the still and cut so that it lies exactly over it."""
import os, numpy as np
from PIL import Image
LEFT, WIDTH = 1400, 482   # where the glass stands in the still, 2400 pixels wide
def grade(a):   # as in make-shake.py
    a = np.clip(a.astype(np.float32) / 255 * np.array([1.05, 1.01, .95]), 0, 1); g = a.mean(-1, keepdims=True); a = np.clip(g + (a - g) * 1.12, 0, 1)
    return (np.clip(a * .88 + .17 * a * a * (3 - 2 * a), 0, 1) * 255 + .5).astype(np.uint8)
still = np.asarray(Image.open('src/assets/princess/shake.png').convert('RGB'))
under = still[:, LEFT:LEFT + WIDTH].astype(np.float32)
soft = np.minimum(1, np.minimum(np.arange(WIDTH), np.arange(WIDTH)[::-1]) / 24)[None, :, None]   # the sides melt into the still
os.makedirs('src/assets/princess/flavors', exist_ok=True)
for name in ('chocolate', 'vanilla', 'cherry', 'strawberry'):
    glass = grade(np.asarray(Image.open(f'art/out/flavors/{name}.png').convert('RGB'))[:, :WIDTH]); glass = (glass * soft + under * (1 - soft) + .5).astype(np.uint8)
    Image.fromarray(glass).save(f'src/assets/princess/flavors/{name}.png', optimize=True)
    if name == 'chocolate': whole = still.copy(); whole[:, LEFT:LEFT + WIDTH] = glass; Image.fromarray(whole).save('src/assets/princess/chocolate.png', optimize=True)
