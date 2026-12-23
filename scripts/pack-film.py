"""Rendered frames to what the page downloads: python scripts/pack-film.py <wide|tall> <width> <quality>
   Frames are laid over the page's own black, faded at the edges, and packed into four files that sharpen in time:
   (Named .data: download managers such as IDM swallow .bin files in the browser.)
   every 8th frame, then the ones between, then the rest. Each file: count, then number and length of every frame, then the frames."""
import sys, io, glob, os, struct
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
kind, width, quality = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sorted(glob.glob(f'art/out/film/{kind}/[0-9]*.png')); step = 2 if kind == 'tall' else 1
PAGE = np.array([5, 5, 6], np.float32)
w0, h0 = Image.open(files[0]).size; height = round(width * h0 / w0 / 2) * 2
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
x, y = np.meshgrid((np.arange(width) + .5) / width, (np.arange(height) + .5) / height)
side = .045 if kind == 'wide' else .03
mask = (smooth(np.minimum(x, 1 - x) / side) * smooth(y / .10) * smooth((1 - y) / .16))[..., None].astype(np.float32)
def ease(n, a, b): return float(smooth((n - a) / (b - a)))
def framing(n):
    """The desktop frames are rendered at 1920, so there is room to stand closer while the liquid is the subject. Returns the part to keep."""
    if kind == 'tall': return 0, 0, 1, 1
    z = 1.2 - .13 * ease(n, 168, 200) - .07 * ease(n, 200, 236); share = 1 / z; top = (1 - share) * (.80 - .50 * ease(n, 84, 128))
    return (1 - share) / 2, top, (1 + share) / 2, top + share
def cook(f):
    im = Image.open(f).convert('RGB'); n = int(os.path.basename(f)[:3]); l, t, r, b = framing(n)
    a = np.asarray(im.resize((width, height), Image.LANCZOS, box=(max(0, l * w0), max(0, t * h0), min(w0, r * w0), min(h0, b * h0))), np.float32)
    # the picture's own black becomes the page's black
    return Image.fromarray(np.clip(PAGE + np.maximum(a - 4, 0) * (255 - 5) / 251 * mask, 0, 255).astype(np.uint8))
def one(f):
    b = io.BytesIO(); cook(f).save(b, 'WEBP', quality=quality, method=5); return int(os.path.basename(f)[:3]), b.getvalue()
with ThreadPoolExecutor(6) as pool: shots = dict(pool.map(one, files))
numbers = sorted(shots); level = {}
for i, n in enumerate(numbers):
    j = i if kind == 'wide' else i * 2
    level.setdefault(0 if j % 8 == 0 or i == len(numbers) - 1 else 1 if j % 4 == 0 else 2 if j % 2 == 0 else 3, []).append(n)
os.makedirs('public/film', exist_ok=True); total = 0
for k, group in sorted(level.items()):
    head = struct.pack('<I', len(group)) + b''.join(struct.pack('<II', n, len(shots[n])) for n in group)
    data = head + b''.join(shots[n] for n in group); open(f'public/film/{kind}-{k}.data', 'wb').write(data); total += len(data); print(kind, k, len(group), len(data))
print('total', total, 'size', width, height)
for name, i in (('first', 0), ('last', -1)): cook(files[i]).save(f'src/assets/film/{kind}-{name}.png')

# Two moments of the desktop film are used as pictures: the open N, cut closer, and the whole N.
if kind == 'wide':
    for name, n, (l, t, r, b) in (('open', 202, (.19, .0, .84, 1)), ('closed', 170, (0, 0, 1, 1))):
        im = Image.open(f'art/out/film/wide/{n:03d}.png').convert('RGB'); W, H = im.size
        im = im.crop((round(l * W), round(t * H), round(r * W), round(b * H))); a = np.asarray(im, np.float32); h, w = a.shape[:2]
        x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
        m = (smooth(np.minimum(x, 1 - x) / .16) * smooth(y / .08) * smooth((1 - y) / .2))[..., None]
        Image.fromarray(np.clip(PAGE + np.maximum(a - 4, 0) * 250 / 251 * m, 0, 255).astype(np.uint8)).save(f'src/assets/film/{name}.png')
