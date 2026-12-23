"""Nuvora lettering outlines from Inter Tight ExtraBold (SIL OFL), set to match the banner. Writes src/data/wordmark.json and art/out/wordmark.svg."""
import sys, json; sys.path.insert(0, '.pylib')
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
f = instantiateVariableFont(TTFont('node_modules/@fontsource-variable/inter-tight/files/inter-tight-latin-wght-normal.woff2'), {'wght': 800})
gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
CAP = f['OS/2'].sCapHeight
gap = {'N': .034, 'u': .012, 'v': .012, 'o': .034, 'r': .012, 'a': .036}   # visible space after each letter, in cap heights
x, letters = 0, []
for ch in 'Nuvora.':
    g = gs[cmap[ord(ch)]]; b = BoundsPen(gs); g.draw(b); x0, y0, x1, y1 = b.bounds
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')); g.draw(TransformPen(pen, (1, 0, 0, -1, x - x0, CAP)))
    letters.append(dict(ch=ch, d=pen.getCommands(), x0=x, x1=x + x1 - x0, y0=CAP - y1, y1=CAP - y0))
    x += x1 - x0 + gap.get(ch, 0) * CAP
w = letters[-1]['x1']; print('width', w, 'cap', CAP, 'ratio', w / CAP)
low = max(l['y1'] for l in letters)
json.dump(dict(width=w, cap=CAP, letters=letters), open('src/data/wordmark.json', 'w'))
open('art/out/wordmark.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {CAP}">' + ''.join(f'<path d="{l["d"]}"/>' for l in letters) + '</svg>')
