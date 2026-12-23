"""Rendered frames to what the page plays: python scripts/encode-film.py <folder of frames> [test]
   Two films: the opening (frames 0 to 367) and a loop of the finished picture (368 to 457) that joins it without a seam.
   Each as the whole width for screens on their side (wide) and as its middle for upright ones (mid), in two sizes, in H.264, which
   every device plays, and AV1, which is smaller. Also the first and last picture as stills, and the front bar of the open letter cut out:
   the page lays it over the websites while they come out from behind it. The bar is the frame <folder>/../lip/302.png."""
import json, os, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import imageio_ffmpeg
src = sys.argv[1]; test = 'test' in sys.argv
FF = imageio_ffmpeg.get_ffmpeg_exe(); OUT = 'public/film'; os.makedirs(OUT, exist_ok=True)
LAST, LOOP, HELD = 367, 90, 302
MID = (448, 0, 1792, 960)   # the part an upright screen gets
sizes = {'wide': {'l': (2240, 960), 's': (1494, 640)}, 'mid': {'l': (1344, 960), 's': (896, 640)}}
# The picture's own black becomes the page's black (#050506).
grade = "lutrgb=r='clip((val-4)*250/251+5,5,255)':g='clip((val-4)*250/251+5,5,255)':b='clip((val-4)*249/251+6,6,255)'"
def film(job):
    kind, part, size, codec = job; w, h = sizes[kind][size]; name = f'{OUT}/{kind}-{part}-{size}-{codec}.mp4'
    first, count = (0, LAST + 1) if part == 'film' else (LAST + 1, LOOP)
    cut = f'crop={MID[2] - MID[0]}:960:{MID[0]}:0,' if kind == 'mid' else ''
    # A trace of grain keeps the dark gradients from banding.
    look = ['-vf', f'{cut}{grade},scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,noise=c0s=2:c0f=t,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    how = {'h264': ['-c:v', 'libx264', '-preset', 'veryfast' if test else 'slow', '-crf', '21' if size == 'l' else '22', '-aq-mode', '3', '-maxrate', '6M', '-bufsize', '9M', '-g', '60'],
           'av1': ['-c:v', 'libaom-av1', '-crf', '30', '-b:v', '0', '-cpu-used', '5', '-row-mt', '1', '-tiles', '2x1', '-g', '90']}[codec]
    subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', str(first), '-i', f'{src}/%03d.png', '-frames:v', str(count), *look, *how, '-an', '-movflags', '+faststart', name], check=True); return name, os.path.getsize(name)
floor = np.array([5, 5, 6], np.float32); onto = lambda a: np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 + floor, 0, 255).astype(np.uint8)
picture = lambda frame: Image.fromarray(onto(np.asarray(Image.open(f'{src}/{frame:03d}.png').convert('RGB'), np.float32)))
for frame, name in ((0, 'first'), (LAST, 'last')):
    whole = picture(frame); whole.save(f'src/assets/film/wide-{name}.png'); whole.crop(MID).save(f'src/assets/film/mid-{name}.png')
# the bar: its colours from the film, its outline from a render of the bar alone
edge = Image.open(f'{src}/../lip/{HELD}.png').getchannel('A'); l, t, r, b = edge.point(lambda v: 255 * (v > 8)).getbbox(); bar = picture(HELD).convert('RGBA'); bar.putalpha(edge); bar.crop((l, t, r, b)).save('src/assets/film/bar.png')
json.dump({'fps': 30, 'held': [287, 318], 'bar': {'left': l / 2240, 'top': t / 960, 'width': (r - l) / 2240, 'height': (b - t) / 960}, 'mid': {'left': MID[0] / 2240, 'width': (MID[2] - MID[0]) / 2240}}, open('src/data/film.json', 'w'), indent=1)
with ThreadPoolExecutor(3) as pool:
    for name, size in pool.map(film, [(k, p, s, c) for k in sizes for p in ('film', 'loop') for s in ('l', 's') for c in (['h264'] if test else ['h264', 'av1'])]): print(name, round(size / 1024), 'KB')
# one moment of the film, cut closer and faded at the edges, closes the home page
a = np.asarray(Image.open(f'{src}/096.png').convert('RGB').crop((360, 90, 1960, 960)), np.float32); h, w = a.shape[:2]
s = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1)); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
m = (s(np.minimum(x, 1 - x) / .16) * s(y / .08) * s((1 - y) / .3))[..., None]
Image.fromarray(np.clip(np.maximum(a - 4, 0) * (255 - floor) / 251 * m + floor, 0, 255).astype(np.uint8)).save('src/assets/film/metal.png')
