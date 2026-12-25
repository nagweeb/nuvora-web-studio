"""The metal F for the About page and its light maps, so the same engine that lights the car can light it, and the files made from the brand kit.
   python scripts/make-logo.py     Run it from the project folder. It reads art/source/f-titanium.png and art/source/brand-kit."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
im = Image.open('art/source/f-titanium.png').convert('RGB'); B = 'src/assets/brand/'; K = 'art/source/brand-kit/'
save = lambda a, name: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(name, optimize=True)
# the picture, and its light: where it is blue, where the light starts, which way the metal faces, how near it is
im.crop((60, 60, 1194, 1194)).save(B + 'f.png', optimize=True)
p = np.asarray(Image.open(B + 'f.png'), np.float32) / 255; H, W = p.shape[:2]; y, x = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = x / W, y / H
blue = nd.gaussian_filter(np.clip((p[..., 2] - 1.25 * p[..., 0] - .04) * 3.2, 0, 1), 1); g = p.mean(-1); shop = np.clip(nd.gaussian_filter(g, 2) ** .75 * .75, 0, 1) * (1 - blue)
save(np.dstack([shop, shop * .99, shop * .97]), B + 'f-shop.png')
start = np.clip((X + Y - .45) / 1.1, 0, 1); turn = np.clip(.08 + .62 * X + .22 * Y - .12 * (nd.gaussian_filter(g, 14) - .25), 0, 1); near = np.exp(-np.abs((Y - .35) * 3.2) ** 1.5) * .6; far = np.clip(np.hypot(X - .5, Y - .5) * 1.4, 0, 1)
Image.fromarray((np.clip(np.concatenate([blue, start, turn, near, far], 0), 0, 1) * 255).astype(np.uint8)).resize((W // 2, H // 2 * 5), Image.LANCZOS).save(B + 'f-maps.png', optimize=True)
# The phone's icon without see-through corners (iPhones round it themselves), and the share picture. The other icons are the kit's own files.
flat = lambda name: (lambda p: Image.alpha_composite(Image.new('RGBA', p.size, (6, 7, 11, 255)), p).convert('RGB'))(Image.open(K + name).convert('RGBA'))
flat('apple-touch-icon.png').save('public/apple-touch-icon.png', optimize=True); flat('fairmore-share.png').save('public/og/home.jpg', quality=92)
