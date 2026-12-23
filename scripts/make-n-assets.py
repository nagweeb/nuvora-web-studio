"""The titanium N: a small transparent mark for the header, and light maps so the same engine that lights the car can light it."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import os
im=Image.open('art/source/n-titanium.png').convert('RGB'); a=np.asarray(im).astype(np.float32)/255
m=a.max(-1); solid=nd.binary_fill_holes(nd.binary_closing(m>.07,iterations=5)); solid=nd.binary_opening(solid,iterations=4)
alpha=nd.gaussian_filter(solid.astype(np.float32),1.2); alpha=np.maximum(alpha,np.clip((m-.05)*5,0,1)*0)
c=a[160:1090,160:1090]; al=alpha[160:1090,160:1090]
b=np.clip(c**.8*1.18,0,1); Image.fromarray((np.dstack([b,al])*255).astype(np.uint8)).resize((360,360),Image.LANCZOS).save('src/assets/brand/n-small.png',optimize=True)
im.crop((60,60,1194,1194)).save('src/assets/brand/n.png',optimize=True)
p=np.asarray(Image.open('src/assets/brand/n.png')).astype(np.float32)/255; H,W=p.shape[:2]; y,x=np.mgrid[0:H,0:W].astype(np.float32); X,Y=x/W,y/H
blue=np.clip((p[...,2]-1.25*p[...,0]-.04)*3.2,0,1); w=nd.gaussian_filter(blue,1)
g=p.mean(-1); shop=np.clip(nd.gaussian_filter(g,2)**.75*.75,0,1)*(1-w); Image.fromarray((np.dstack([shop*1.0,shop*.99,shop*.97])*255).astype(np.uint8)).save('src/assets/brand/n-shop.png',optimize=True)
start=np.clip((X+Y-.45)/1.1,0,1); turn=np.clip(.08+.62*X+.22*Y-.12*(nd.gaussian_filter(g,14)-.25),0,1); near=np.exp(-np.abs((X-Y)*3.2+.05)**1.5)*.6; far=np.clip(np.hypot(X-.5,Y-.5)*1.4,0,1)
q=np.concatenate([w,start,turn,near,far],0); Image.fromarray((np.clip(q,0,1)*255).astype(np.uint8)).resize((W//2,H//2*5),Image.LANCZOS).save('src/assets/brand/n-maps.png',optimize=True)
os.makedirs('public',exist_ok=True)
t=Image.new('RGB',(180,180),(6,7,8)); n=Image.open('src/assets/brand/n-small.png').resize((150,150),Image.LANCZOS); t.paste(n,(15,15),n); t.save('public/apple-touch-icon.png',optimize=True)
