"""Rendered frames to what the page plays: python scripts/encode-film.py <wide|tall> <folder of frames> [fps] [test]
   Two films per size: the opening (frames 0 to 378) and a loop of the finished picture (379 to 468) that joins it without a seam.
   Each in H.264, which every device plays, and AV1, which is smaller. Also the first and last picture as stills, and where the seven sites stand."""
import json, os, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import imageio_ffmpeg
kind, src = sys.argv[1], sys.argv[2]; test = 'test' in sys.argv
FF = imageio_ffmpeg.get_ffmpeg_exe(); OUT = 'public/film'; os.makedirs(OUT, exist_ok=True)
LAST = 378; step = 2 if test else 1
sizes = {'wide': {'l': (2240, 960), 's': (1494, 640)}, 'tall': {'l': (1040, 1664), 's': (720, 1152)}}[kind]
# The picture's own black becomes the page's black (#050506).
grade = "lutrgb=r='clip((val-4)*250/251+5,5,255)':g='clip((val-4)*250/251+5,5,255)':b='clip((val-4)*249/251+6,6,255)'"
def film(job):
    part, size, codec = job; w, h = sizes[size]; name = f'{OUT}/{kind}-{part}-{size}-{codec}.mp4'
    first, count = (0, LAST + 1) if part == 'film' else (LAST + 1, 90)
    if test: source = ['-framerate', '15', '-i', f'{src}/t%03d.png'] if part == 'film' else ['-loop', '1', '-t', '1', '-framerate', '15', '-i', f'{src}/{LAST}.png']
    else: source = ['-framerate', '30', '-start_number', str(first), '-i', f'{src}/%03d.png', '-frames:v', str(count)]
    # A trace of grain keeps the dark gradients from banding.
    look = ['-vf', f'{grade},scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,noise=c0s=2:c0f=t,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    how = {'h264': ['-c:v', 'libx264', '-preset', 'slow', '-crf', '21' if size == 'l' else '22', '-aq-mode', '3', '-maxrate', '6M', '-bufsize', '9M', '-g', '60'],
           'av1': ['-c:v', 'libaom-av1', '-crf', '30', '-b:v', '0', '-cpu-used', '5', '-row-mt', '1', '-tiles', '2x1', '-g', '90']}[codec]
    subprocess.run([FF, '-y', '-loglevel', 'error', *source, *look, *how, '-an', '-movflags', '+faststart', name], check=True); return name, os.path.getsize(name)
def still(frame, name):
    a = np.asarray(Image.open(f'{src}/{frame:03d}.png').convert('RGB'), np.float32); floor = np.array([5, 5, 6], np.float32)
    Image.fromarray(np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 + floor, 0, 255).astype(np.uint8)).save(f'src/assets/film/{kind}-{name}.png')
if test:
    names = sorted(f for f in os.listdir(src) if f[0].isdigit() and f.endswith('.png'))
    for i, f in enumerate(names): os.path.exists(f'{src}/t{i:03d}.png') or os.link(f'{src}/{f}', f'{src}/t{i:03d}.png')
codecs = ['h264'] if test else ['h264', 'av1']
with ThreadPoolExecutor(3) as pool:
    for name, size in pool.map(film, [(p, s, c) for p in ('film', 'loop') for s in sizes for c in codecs]): print(name, round(size / 1024), 'KB')
if kind == 'wide':   # one moment of the film, cut closer and faded at the edges, closes the home page
    a = np.asarray(Image.open(f'{src}/096.png').convert('RGB').crop((360, 90, 1960, 960)), np.float32); h, w = a.shape[:2]
    s = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1)); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    m = (s(np.minimum(x, 1 - x) / .16) * s(y / .08) * s((1 - y) / .3))[..., None]; floor = np.array([5, 5, 6], np.float32)
    Image.fromarray(np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 * m + floor, 0, 255).astype(np.uint8)).save('src/assets/film/metal.png')
still(0, 'first'); still(LAST, 'last')
where = json.load(open('src/data/film.json')) if os.path.exists('src/data/film.json') else {}
where = {k: v for k, v in where.items() if k in ('wide', 'tall') and isinstance(v, dict) and 'k-bar' in v}
where[kind] = json.load(open(f'{src}/rest.json')); where.setdefault('wide' if kind == 'tall' else 'tall', where[kind])
json.dump(where, open('src/data/film.json', 'w'), indent=1)
