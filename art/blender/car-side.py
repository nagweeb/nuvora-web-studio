"""Side-view drawings projected onto the car: glass, seams and lamps. 1600 px per metre, x 0..4.7, z 0..1.4."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import splprep, splev, PchipInterpolator as P
K=1600; W,H=7520,2240
top=P([0,.05,.18,.45,.9,1.35,1.56,1.85,2.12,2.4,2.68,3.0,3.35,3.7,4.0,4.22,4.4,4.5,4.56],[.52,.61,.68,.74,.795,.857,.905,1.055,1.175,1.245,1.268,1.248,1.18,1.082,.99,.94,.93,.925,.88])
px=lambda p:[(x*K,H-z*K) for x,z in p]
def smooth(p,s=0,n=600):
    p=np.array(p+[p[0]]); t,_=splprep(p.T,s=s,per=True,k=3); return list(zip(*splev(np.linspace(0,1,n),t)))
def new(): return Image.new('L',(W,H))
glass=new(); g=ImageDraw.Draw(glass)
def line(p,n=200):
    p=np.array(p,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; q=np.linspace(0,d[-1],n); return list(zip(P(d,p[:,0])(q),P(d,p[:,1])(q)))
up=line([(1.800,.836),(1.98,.965),(2.16,1.072),(2.42,1.158),(2.72,1.184),(3.02,1.160),(3.30,1.085),(3.52,.990)]); down=line([(3.52,.990),(3.555,.955),(3.52,.925),(3.2,.893),(2.6,.853),(2.1,.836),(1.86,.829),(1.800,.836)])
g.polygon(px(up+down),fill=255)
xs=np.linspace(1.60,2.17,80); g.polygon(px(list(zip(xs,top(xs)+.03))+list(zip(xs[::-1],top(xs[::-1])-.030*np.clip((xs[::-1]-1.60)/.12,0,1)))),fill=255)
xs=np.linspace(3.18,4.02,80); g.polygon(px(list(zip(xs,top(xs)+.03))+list(zip(xs[::-1],top(xs[::-1])-.022))),fill=255)
seam=new(); s=ImageDraw.Draw(seam); wd=7
def draw(p,w=wd): s.line(px(line(p)),fill=255,width=w,joint='curve')
draw([(2.985,1.166),(2.99,1.02),(3.005,.882)],26)                               # pillar between the side windows
draw([(1.775,.832),(1.735,.74),(1.715,.56),(1.735,.34),(1.80,.232)]); draw([(3.008,.882),(3.03,.74),(3.03,.58),(2.965,.38),(2.86,.232)]); draw([(1.80,.232),(2.3,.226),(2.86,.232)])
draw([(.50,.690),(.525,.63),(.53,.57)]); draw([(4.05,.585),(4.10,.68),(4.30,.79)]); draw([(.52,.683),(.95,.748),(1.4,.765),(1.735,.80)],5)
trim=new(); t=ImageDraw.Draw(trim); t.line(px(down[:-2]),fill=255,width=11)       # bright line under the glass
handle=new(); ImageDraw.Draw(handle).rounded_rectangle([2.72*K,H-.752*K,2.88*K,H-.738*K],radius=10,fill=255)
lamp=new(); l=ImageDraw.Draw(lamp)
l.polygon(px(line([(.045,.560),(.18,.632),(.34,.672),(.50,.694)])+line([(.50,.683),(.34,.656),(.18,.612),(.050,.536)])),fill=255)
l.polygon(px([(4.22,.846),(4.60,.838),(4.60,.822),(4.22,.838)]),fill=255)
out=Image.merge('RGB',(glass.filter(ImageFilter.GaussianBlur(.8)),Image.fromarray(np.maximum(np.array(seam.filter(ImageFilter.GaussianBlur(1.4))),np.array(handle)//3)),lamp.filter(ImageFilter.GaussianBlur(.8))))
out.save('art/out/car-side.png'); trim.save('art/out/car-trim.png')
