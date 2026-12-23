"""The out-of-focus diner behind the shake, painted in code: wood panelling, a burgundy booth, two warm lamps."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
W,H=2400,1200; r=np.random.default_rng(5); y,x=np.mgrid[0:H,0:W].astype(np.float32)
def noise(sx,sy): return nd.gaussian_filter(r.standard_normal((H//4,W//4)).astype(np.float32),(sy/4,sx/4)).repeat(4,0).repeat(4,1)
n=lambda a:(a-a.mean())/a.std()
wood=np.array([.36,.135,.036])*(1+.16*n(noise(14,190))+.10*n(noise(5,120)))[...,None]
for p in (380,985,1545,2110): wood*= (1-.75*np.exp(-((x-p)/9)**2)+.25*np.exp(-((x-p-15)/7)**2))[...,None]
light=.10+1.0*np.exp(-(((x-1980)/760)**2+((y-180)/520)**2))+.5*np.exp(-(((x-1150)/520)**2+((y-120)/420)**2))
img=wood*light[...,None]
rail=np.exp(-((y-560)/17)**2)[...,None]*np.array([.62,.27,.09])*light[...,None]*1.15; img=img*(1-np.exp(-((y-560)/24)**2)[...,None]*.7)+rail
booth=np.array([.135,.010,.018])*(.30+1.0*np.exp(-((y-650)/95)**2))[...,None]*(.42+light*.75)[...,None]*(1+.07*n(noise(40,40)))[...,None]
for p in (760,1330,1900,2330): booth*=(1-.55*np.exp(-((x-p)/16)**2))[...,None]
t=np.clip((y-592)/22,0,1)[...,None]; img=img*(1-t)+booth*t
for a,b,s,k in ((2010,170,70,3.2),(1180,150,46,1.7)):
    d=np.hypot(x-a,(y-b)*1.15); img+=np.clip((s-d)/14,0,1)[...,None]*np.array([1,.62,.27])*k*.42; img+=np.exp(-(d/(s*3.1))**2)[...,None]*np.array([.5,.21,.06])*k*.22
img=nd.gaussian_filter(img,(7,7,0)); np.save('art/out/diner.npy',img.astype(np.float32)); s=np.clip(img,0,1)**(1/2.2); Image.fromarray((s*255).astype(np.uint8)).save('art/out/diner.png')
