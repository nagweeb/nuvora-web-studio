"""Turns the lettering into a surface: a crisp chamfer, an almost flat face, and brushed grain. Saved as src/assets/brand/wordmark-surface.png
R, G = slope of the metal; B = which letter (0 = none, then one step per letter). The shader in src/scripts/titanium.ts lights it."""
import json, numpy as np, subprocess
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import sys; sys.path.insert(0,'.pylib')
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
w = json.load(open('src/data/wordmark.json')); SS, OUT = 3, 2400
PAD = 24                                       # pixels of the saved picture round the lettering
k = (OUT - 2 * PAD) / w['width'] * SS
H = round((w['cap'] * 1.0 + max(l['y1'] for l in w['letters']) - w['cap']) * k / SS) + 2 * PAD
def fill(d):
    pen = RecordingPen(); parse_path(d, pen)
    polys, cur = [], []
    q = lambda a, b, c, n=40: [tuple((1-t)**2*np.array(a)+2*(1-t)*t*np.array(b)+t*t*np.array(c)) for t in np.linspace(0, 1, n)[1:]]
    cb = lambda a, b, c, d, n=50: [tuple((1-t)**3*np.array(a)+3*(1-t)**2*t*np.array(b)+3*(1-t)*t*t*np.array(c)+t**3*np.array(d)) for t in np.linspace(0, 1, n)[1:]]
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op == 'qCurveTo':
            pts = list(a)
            for i in range(len(pts) - 1):
                end = pts[-1] if i == len(pts) - 2 else tuple((np.array(pts[i]) + np.array(pts[i + 1])) / 2)
                cur += q(cur[-1], pts[i], end)
        elif op == 'curveTo': cur += cb(cur[-1], *a)
        else: polys.append(cur)
    wind = np.zeros((H * SS, OUT * SS), np.int8)
    for p in polys:
        xy = [(x * k + PAD * SS, y * k + PAD * SS) for x, y in p]; area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1]))
        im = Image.new('1', (OUT * SS, H * SS)); ImageDraw.Draw(im).polygon(xy, fill=1); wind += np.array(im, np.int8) * (1 if area > 0 else -1)
    return wind != 0
letter = np.zeros((H * SS, OUT * SS), np.uint8); gx = np.zeros(letter.shape, np.float32); gy = gx.copy()
CH = 5.2 * SS                                  # chamfer width
for i, l in enumerate(w['letters']):
    m = fill(l['d']); letter[m] = i + 1
    ys, xs = np.where(m); box = np.s_[ys.min()-9:ys.max()+9, xs.min()-9:xs.max()+9]
    d = nd.distance_transform_edt(m[box]).astype(np.float32)
    # chamfer, then a shallow shoulder that keeps falling away, so the face is never dead flat
    h = np.where(d < CH, d * .95, CH * .95 + (d - CH) * .05 - (np.minimum(d, 60*SS) - CH) ** 2 * .05 / (120 * SS))
    h = nd.gaussian_filter(h, 1.1 * SS); a, b = np.gradient(h); a[~m[box]] = 0; b[~m[box]] = 0
    gx[box] += b; gy[box] += a
# brushed along the N's diagonal: long thin streaks
rng = np.random.default_rng(4); yy, xx = np.mgrid[0:H*SS:SS, 0:OUT*SS:SS].astype(np.float32) / SS
ang = np.deg2rad(38); u = xx * np.cos(ang) + yy * np.sin(ang); v = -xx * np.sin(ang) + yy * np.cos(ang)
g = 0
for su, sv, amp in ((130, 1.5, .5), (60, 1.0, .35), (260, 3.2, .35), (500, 9, .22)):
    n = rng.standard_normal((900, 900)).astype(np.float32); g = g + amp * nd.map_coordinates(n, [(v / sv) % 899, (u / su) % 899], order=1, mode='wrap')
g /= g.std()
small = lambda z: z.reshape(H, SS, OUT, SS).mean((1, 3))
sx, sy = small(gx), small(gy); cov = small((letter > 0).astype(np.float32)); idx = letter[SS // 2::SS, SS // 2::SS].astype(np.float32)
idx = np.where(cov > 0, np.maximum(idx, nd.maximum_filter(idx, 3)), 0)
R = np.clip(.5 + sx * .45, 0, 1); G = np.clip(.5 + sy * .45, 0, 1)
a = np.stack([R, G, np.clip(.5 + g * .13, 0, 1), cov], -1)
edges = [((l['x0'] * k / SS + PAD) / OUT, (l['x1'] * k / SS + PAD) / OUT) for l in w['letters']]
rgb = Image.fromarray((np.stack([R, G, np.clip(.5 + g * .13, 0, 1)], -1) * 255 + .5).astype(np.uint8)); mask = Image.fromarray((cov * 255 + .5).astype(np.uint8)).convert('RGB')
sheet = Image.new('RGB', (OUT, H * 2)); sheet.paste(rgb, (0, 0)); sheet.paste(mask, (0, H))
import os; os.makedirs('src/assets/brand', exist_ok=True)
sheet.save('src/assets/brand/wordmark-surface.png'); sheet.resize((1200, H), Image.LANCZOS).save('src/assets/brand/wordmark-surface-small.png')
json.dump(dict(width=OUT, height=H, pad=PAD, edges=edges, baseline=(w['cap'] * k / SS + PAD) / H), open('src/data/wordmark-surface.json', 'w')); print(H, edges)
