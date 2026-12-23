"""Turns the finished Blender renders in art/out into the files the site loads: photo and shop layers, five light maps, tint glass, stance layers."""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
import os
os.makedirs('src/assets/car',exist_ok=True)
L=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); S=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,0)**(1/2.4)-.055)
def rd(n,mode='RGB'): return np.asarray(Image.open(f'art/out/{n}.png').convert(mode)).astype(np.float32)/255
def wr(a,n): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'src/assets/car/{n}.png',optimize=True)
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
blur=lambda a,s:nd.gaussian_filter(a,s,mode='nearest')
def grade(p,w,v):
    """What a camera would add at night, in linear light: glow around the lamps, and red reaching across the wet floor."""
    P=lin(p); H,W=w.shape; S=W if v=='wide' else W*2; Y=np.mgrid[0:H,0:W][0]/H
    halo=blur(w,S/420)*.55+blur(w,S/130)*.62+blur(w,S/38)*.62+blur(w,S/14)*.55
    halo=halo[...,None]*np.array([.80,.90,1.])
    red=np.maximum(0,P[...,0]-1.05*P[...,1:].max(-1)); strip=red*(red>.12)
    ys=np.where(strip.sum(1)>strip.sum(1).max()*.4)[0].mean()/H
    pool=nd.gaussian_filter(strip,(S/30,S/34))*2.2+nd.gaussian_filter(strip,(S/11,S/16))*3.2
    pool*=np.clip((Y-ys+.012)/.03,0,1)
    P=P*(1-.52*np.clip((Y-ys-.012)/.05,0,1))[...,None]
    out=P+halo; out[...,0]+=pool; out[...,1]+=pool*.02; out[...,2]+=pool*.03
    return np.clip(srgb(np.minimum(out,1)),0,1),np.clip(halo.mean(-1)/(blur(out.mean(-1),S/300)+.0015),0,1)
for v in ('wide','tall'):
    lamp=rd(f'car-{v}-lamp','RGBA'); photo,halo=grade(rd(f'car-{v}-photo'),lamp[...,:3].min(-1)*lamp[...,3],v); wr(photo,v)
    Image.open(f'art/out/car-{v}-shop.png').convert('RGB').save(f'src/assets/car/{v}-shop.png',optimize=True)
    lamp=rd(f'car-{v}-lamp','RGBA'); w=lamp[...,:3].min(-1)*lamp[...,3]
    nrm=rd(f'car-{v}-normal','RGBA'); nx=(nrm[...,0]*2-1)*nrm[...,3]; ny=(nrm[...,1]*2-1)*nrm[...,3]
    H,W=w.shape; y,x=np.mgrid[0:H,0:W].astype(np.float32); X=x/W; Y=y/W
    ys,xs=np.where(w>.4); front=xs<W*.5; hx,hy=xs[front].mean()/W,ys[front].mean()/W
    print(v,'lamp',round(hx,3),round(hy,3),'x',xs[front].min()/W,xs[front].max()/W,'rear',(~front).sum())
    p=photo
    soft=np.clip(nd.gaussian_filter(np.clip(w*1.0,0,1),W/900)*1.6,0,1); soft=np.maximum(soft,np.clip(nd.gaussian_filter(w,W/160)*.9,0,1)*(p.min(-1)>.35))
    soft=np.maximum(soft,halo)
    a,b=xs[front].min()/W,xs[front].max()/W
    start=np.where(X<.5,np.clip((X-a)/(b-a),0,1)*.6,.55+.45*np.clip((X-.88)/.1,0,1))
    k=.62 if v=='tall' else 1
    turn=np.clip(.06+.80*X-.13*nx+.05*(1-ny),0,1)
    near=np.exp(-(np.hypot(X-hx,(Y-hy)*1.3)/(.17 if v=='wide' else .3))**1.4)
    red=np.maximum(0,p[...,0]-1.05*p[...,1:].max(-1)); rr=red**2; cx=(rr*X).sum()/rr.sum(); cy=(rr*Y).sum()/rr.sum(); print('red',cx,cy)
    far=np.clip(np.hypot((X-cx)*1.9,(Y-cy)*2.6)/(1. if v=='wide' else 1.35),0,1)
    m=np.concatenate([nd.gaussian_filter(q,s) for q,s in ((soft,.6),(start,3),(turn,1.4),(near,3),(far,3))],0)
    im=Image.fromarray((np.clip(m,0,1)*255+.5).astype(np.uint8)); s=W//2 if v=='wide' else W; im.resize((s,round(H*5*s/W)),Image.LANCZOS).save(f'src/assets/car/{v}-maps.png',optimize=True)
c,d=rd('car-glass-clear'),rd('car-glass-dark'); Image.fromarray((d*255).astype(np.uint8)).save('src/assets/car/tint-dark.png',optimize=True)
g=np.clip((c-d)/(1-d+1e-4),0,1); g[g.max(-1)<.012]=0; wr(g,'tint-glass')
for n in ('body','wheels'): Image.open(f'art/out/car-wide-{n}.png').save(f'src/assets/car/{n}.png',optimize=True)
Image.open('art/out/car-wide-ground.png').convert('RGB').save('src/assets/car/ground.png',optimize=True)
Image.open('art/out/sub.png').convert('RGB').save('src/assets/car/sub.png',optimize=True)
