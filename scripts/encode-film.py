"""Rendered frames to what the page plays: python scripts/encode-film.py <folder> [test]
   The folder holds wide/ and mid/ (a film each for screens on their side and upright ones) and lip-wide/ and lip-mid/, one frame each.
   Every film is the opening (frames 0 to 239) and a loop of the finished picture (240 to 479) that joins it without a seam, in two sizes,
   in H.264, which every device plays, and AV1, which is smaller. Also the first and last picture as stills, and the raised plate of the
   open letter cut out: the page lays it over the websites while they come out from under it."""
import json, os, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import imageio_ffmpeg
src = sys.argv[1]; test = 'test' in sys.argv
FF = imageio_ffmpeg.get_ffmpeg_exe(); OUT = 'public/film'; os.makedirs(OUT, exist_ok=True)
LAST, LOOP, HELD = 239, 240, 170
HOLD = [156, 191]   # frames in which the open letter does not move
sizes = {'wide': {'l': (2240, 960), 's': (1494, 640)}, 'mid': {'l': (1344, 960), 's': (896, 640)}}
# The picture's own black becomes the page's black (#06070b).
grade = "lutrgb=r='clip((val-4)*249/251+6,6,255)':g='clip((val-4)*248/251+7,7,255)':b='clip((val-4)*244/251+11,11,255)'"
def film(job):
    kind, part, size, codec = job; w, h = sizes[kind][size]; name = f'{OUT}/{kind}-{part}-{size}-{codec}.mp4'
    first, count = (0, LAST + 1) if part == 'film' else (LAST + 1, LOOP)
    # A trace of grain keeps the dark gradients from banding.
    look = ['-vf', f'{grade},scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,noise=c0s=2:c0f=t,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    how = {'h264': ['-c:v', 'libx264', '-preset', 'veryfast' if test else 'slow', '-crf', '21' if size == 'l' else '22', '-aq-mode', '3', '-maxrate', '6M', '-bufsize', '9M', '-g', '60'],
           'av1': ['-c:v', 'libaom-av1', '-crf', '30', '-b:v', '0', '-cpu-used', '5', '-row-mt', '1', '-tiles', '2x1', '-g', '90']}[codec]
    subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', str(first), '-i', f'{src}/{kind}/%03d.png', '-frames:v', str(count), *look, *how, '-an', '-movflags', '+faststart', name], check=True); return name, os.path.getsize(name)
floor = np.array([6, 7, 11], np.float32); onto = lambda a: np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 + floor, 0, 255).astype(np.uint8)
picture = lambda kind, frame: Image.fromarray(onto(np.asarray(Image.open(f'{src}/{kind}/{frame:03d}.png').convert('RGB'), np.float32)))
info = {'fps': 30, 'held': HOLD}
for kind in sizes:
    for frame, name in ((0, 'first'), (LAST, 'last')): picture(kind, frame).save(f'src/assets/film/{kind}-{name}.png')
    # the raised plate: its colours from the film, its outline from a render of the bar alone
    edge = Image.open(f'{src}/lip-{kind}/{HELD}.png').getchannel('A'); w, h = edge.size; l, t, r, b = edge.point(lambda v: 255 * (v > 8)).getbbox()
    bar = picture(kind, HELD).convert('RGBA'); bar.putalpha(edge); bar.crop((l, t, r, b)).save(f'src/assets/film/bar-{kind}.png')
    # the line the websites start from: just under its lower edge, from the left to the right end
    a = np.asarray(edge) > 128; xs = np.nonzero(a.any(0))[0]; ends = [xs[0] + (xs[-1] - xs[0]) * k for k in (.14, .80)]; line = [(float(x / w), float((np.nonzero(a[:, int(x)])[0][-1] + (b - t) * .1) / h)) for x in ends]
    info[kind] = {'bar': {'left': l / w, 'top': t / h, 'width': (r - l) / w, 'height': (b - t) / h}, 'line': [round(float(v), 4) for p in line for v in p]}
json.dump(info, open('src/data/film.json', 'w'), indent=1)
with ThreadPoolExecutor(3) as pool:
    for name, size in pool.map(film, [(k, p, s, c) for k in sizes for p in ('film', 'loop') for s in ('l', 's') for c in (['h264'] if test else ['h264', 'av1'])]): print(name, round(size / 1024), 'KB')
# the finished letter, cut closer and faded at the edges, closes the home page
a = np.asarray(Image.open(f'{src}/wide/{LAST}.png').convert('RGB').crop((360, 10, 1960, 880)), np.float32); h, w = a.shape[:2]
s = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1)); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
m = (s(np.minimum(x, 1 - x) / .16) * s(y / .08) * s((1 - y) / .3))[..., None]
Image.fromarray(np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 * m + floor, 0, 255).astype(np.uint8)).save('src/assets/film/metal.png')
