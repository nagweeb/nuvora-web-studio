"""The home film. Liquid titanium gathers, spikes, rises into the Nuvora N, opens, and hands over the seven websites.
   blender -b -P film.py -- <out dir> <wide|tall> <first:last:step or 1,2,3> <samples> <width>       288 frames, 24 a second
   The liquid is shaped in code (moving height fields and a distance field of the logo), it is not a fluid simulation."""
import bpy, bmesh, sys, json, math, os, random
import numpy as np, openvdb
from mathutils import Matrix, Vector, Euler, Quaternion
OUT,KIND,FR,SPP,W=sys.argv[sys.argv.index('--')+1:]; W=int(W); TALL=KIND=='tall'; H=W*16//9 if TALL else W*9//16; HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'../../src/')
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
cy=sc.cycles; cy.device='GPU'; cy.samples=int(SPP); cy.use_denoising=True; cy.max_bounces=6; cy.glossy_bounces=5; cy.seed=1; cy.sample_clamp_indirect=6
sc.render.use_persistent_data=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x,sc.render.resolution_y=W,H; sc.render.image_settings.file_format='PNG'

def ease(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return x*x*(3-2*x)
def out(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return 1-(1-x)**3
def settle(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return 1+2.5*(x-1)**3+1.5*(x-1)**2
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)

# ---------- materials
def mat(name,color,metal=0,rough=.5,emit=None,power=0,coat=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']
    for k,v in {'Base Color':(*color,1),'Metallic':metal,'Roughness':rough,'Coat Weight':coat}.items(): p.inputs[k].default_value=v
    if emit: p.inputs['Emission Color'].default_value=(*emit,1); p.inputs['Emission Strength'].default_value=power
    return m
def knob(m,name,v): m.node_tree.nodes['Principled BSDF'].inputs[name].default_value=v
def brushed(name,color,rough,angle,bend=.0,along=(1,0)):
    """Brushed metal. `bend` rolls the surface normal along a direction, the way a folded strip catches light at its ends."""
    m=mat(name,color,1,rough); n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.vector_type='TEXTURE'; mp.inputs['Rotation'].default_value=(0,0,angle); mp.inputs['Scale'].default_value=(.55,.0065,1)
    tx=n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=1; tx.inputs['Detail'].default_value=4; b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.20; b.inputs['Distance'].default_value=.006
    l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],tx.inputs[0]); l.new(tx.outputs[0],b.inputs['Height'])
    mr=n.new('ShaderNodeMapRange'); mr.inputs[3].default_value=rough-.07; mr.inputs[4].default_value=rough+.10; l.new(tx.outputs[0],mr.inputs[0]); l.new(mr.outputs[0],p.inputs['Roughness'])
    if bend:
        dot=n.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; dot.inputs[1].default_value=(*along,0); l.new(tc.outputs['Object'],dot.inputs[0])
        cu=n.new('ShaderNodeMath'); cu.operation='MULTIPLY'; cu.inputs[1].default_value=bend; l.new(dot.outputs['Value'],cu.inputs[0])
        ve=n.new('ShaderNodeVectorMath'); ve.operation='SCALE'; ve.inputs[0].default_value=(*along,0); l.new(cu.outputs[0],ve.inputs['Scale'])
        tr=n.new('ShaderNodeVectorTransform'); tr.vector_type='NORMAL'; tr.convert_from='OBJECT'; tr.convert_to='WORLD'; l.new(ve.outputs[0],tr.inputs[0])
        # the transform makes a unit vector, so its length is put back
        le=n.new('ShaderNodeVectorMath'); le.operation='SCALE'; ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(cu.outputs[0],ab.inputs[0]); l.new(tr.outputs[0],le.inputs[0]); l.new(ab.outputs[0],le.inputs['Scale'])
        ad=n.new('ShaderNodeVectorMath'); ad.operation='ADD'; l.new(b.outputs[0],ad.inputs[0]); l.new(le.outputs[0],ad.inputs[1]); no=n.new('ShaderNodeVectorMath'); no.operation='NORMALIZE'; l.new(ad.outputs[0],no.inputs[0]); l.new(no.outputs[0],p.inputs['Normal'])
    else: l.new(b.outputs[0],p.inputs['Normal'])
    return m
D=1/math.sqrt(2)
LIQ=mat('liquid',(.52,.515,.505),1,.055)
FRONT=brushed('front',(.66,.645,.62),.27,-math.pi/4,1.05,(D,-D)); SIDE=brushed('side',(.60,.585,.565),.29,math.radians(35),.75,(0,1)); FOLD=brushed('fold',(.62,.61,.585),.28,math.radians(40),1.1,(D,D))
CHROME=mat('chrome',(.46,.46,.47),1,.17); STEEL=mat('steel',(.30,.30,.31),1,.24); INK=mat('ink',(.035,.036,.042),.85,.36); GLOW=mat('glow',(0,0,0),0,.5,(.018,.075,1),0); COPPER=mat('copper',(.52,.33,.22),1,.25)
BLUE=(.018,.075,1)

# ---------- shapes
def obj(name,data,m):
    o=bpy.data.objects.new(name,data); sc.collection.objects.link(o)
    if m: data.materials.append(m)
    return o
S=1.9/763
def P(x,y): return ((x-546)*S,(903-y)*S)
def fillet(poly,steps=7):
    """Corners given as (x, y, radius) in logo pixels become arcs."""
    r_=[]; n=len(poly)
    for i,(x,y,r) in enumerate(poly):
        if r<=0: r_.append((x,y)); continue
        a=np.array(poly[i-1][:2],float)-(x,y); b=np.array(poly[(i+1)%n][:2],float)-(x,y); la,lb=np.linalg.norm(a),np.linalg.norm(b); a/=la; b/=lb
        th=math.acos(np.clip(a@b,-1,1)); d=min(r/math.tan(th/2),la*.49,lb*.49); p0=np.array((x,y))+a*d; p1=np.array((x,y))+b*d
        for k in range(steps+1):
            u=k/steps; r_.append(tuple((1-u)**2*p0+2*u*(1-u)*np.array((x,y))+u*u*p1))
    return [P(*p) for p in r_]
def plate(name,poly,y0,y1,m,bevel=.016,res=4):
    """An upright plate between depth y0 (front) and y1."""
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; s=c.splines.new('POLY'); s.points.add(len(poly)-1); s.use_cyclic_u=True
    for p,(x,z) in zip(s.points,poly): p.co=(x,z,0,1)
    c.offset=-bevel; c.extrude=max(.001,(y1-y0)/2-bevel); c.bevel_depth=bevel; c.bevel_resolution=res
    o=obj(name,c,m); o.rotation_euler.x=math.pi/2; o.location.y=(y0+y1)/2; return o
def tube(name,pts,r,m):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=2; c.use_fill_caps=True; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    return obj(name,c,m)
def disc(name,r,h,m,at,hole=0,teeth=0,seg=96):
    """A turned part facing the front."""
    bm=bmesh.new(); prof=[(hole,-h/2),(r-.008,-h/2),(r,-h/2+.008),(r,h/2-.008),(r-.008,h/2),(hole,h/2)]; rings=[]
    for k in range(seg):
        a=2*math.pi*k/seg; g=1-(.035 if teeth and (k*teeth//seg*2+(k*teeth*2//seg)%2)%2 else 0); rings.append([bm.verts.new((q*(g if q>hole+.001 else 1)*math.cos(a),y,q*(g if q>hole+.001 else 1)*math.sin(a))) for q,y in prof])
    for k in range(seg):
        A,B=rings[k],rings[(k+1)%seg]
        for j in range(5): bm.faces.new((A[j],B[j],B[j+1],A[j+1]))
        if hole: bm.faces.new((A[5],B[5],B[0],A[0]))
    if not hole: pass
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=obj(name,me,m); o.location=at; return o
def group(name,items):
    e=bpy.data.objects.new(name,None); sc.collection.objects.link(e)
    for o in items: o.parent=e
    return e

# ---------- the N, measured on the supplied logo
LEFT=[(165,350,0),(200,340,60),(280,338,60),(372,470,20),(372,903,20),(165,903,24)]
TOPFOLD=[(165,197,26),(230,200,0),(372,432,0),(330,378,0),(285,350,20),(225,340,30),(181,349,16),(165,366,4)]
FRONTBAND=[(176,199,10),(385,192,34),(912,742,6),(927,752,4),(927,903,18),(800,900,60),(757,848,30),(335,378,20)]
BACKBAND=[(225,330,0),(345,372,0),(800,895,0),(860,903,0),(648,903,26),(372,598,0),(372,470,0),(300,380,0)]
RIGHT=[(707,197,18),(927,197,20),(927,760,0),(900,748,0),(707,552,0)]
OUTLINES=[fillet(p) for p in (LEFT,TOPFOLD,FRONTBAND,BACKBAND,RIGHT)]
left=group('left',[plate('l',OUTLINES[0],-.05,.17,SIDE),plate('f',OUTLINES[1],-.135,.12,FOLD)])
front=group('front',[plate('d',OUTLINES[2],-.19,-.055,FRONT,.018,5)])
BACK=brushed('back',(.20,.20,.205),.32,-math.pi/4,.5,(D,-D))
back=group('back',[plate('b',OUTLINES[3],-.045,.10,BACK,.010)])
right=group('right',[plate('r',OUTLINES[4],-.045,.17,SIDE)])
# the blue opening, thin at both ends, and its spill on the plate behind it
a_,b_=P(232,346),P(728,852); c=bpy.data.curves.new('slit','CURVE'); c.dimensions='3D'; c.bevel_depth=.0062; s=c.splines.new('POLY'); s.points.add(24)
for i,p in enumerate(s.points):
    u=i/24; p.co=(a_[0]+(b_[0]-a_[0])*u,-.052,a_[1]+(b_[1]-a_[1])*u,1); p.radius=max(.05,math.sin(math.pi*u)**.6)
slit=obj('slit',c,GLOW); slit.parent=back
n=BACK.node_tree.nodes; l=BACK.node_tree.links; tc=n.new('ShaderNodeTexCoord'); dt=n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; nx=(b_[1]-a_[1]); nz=-(b_[0]-a_[0]); ln=math.hypot(nx,nz); nx/=ln; nz/=ln; dt.inputs[1].default_value=(nx,nz,0); l.new(tc.outputs['Object'],dt.inputs[0])
off=n.new('ShaderNodeMath'); off.operation='SUBTRACT'; off.inputs[1].default_value=a_[0]*nx+a_[1]*nz; l.new(dt.outputs['Value'],off.inputs[0]); ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(off.outputs[0],ab.inputs[0])
fa=n.new('ShaderNodeMath'); fa.operation='MULTIPLY'; fa.inputs[1].default_value=-26; l.new(ab.outputs[0],fa.inputs[0]); ex=n.new('ShaderNodeMath'); ex.operation='EXPONENT'; l.new(fa.outputs[0],ex.inputs[0]); SPILL=n.new('ShaderNodeMath'); SPILL.operation='MULTIPLY'; SPILL.inputs[1].default_value=0; l.new(ex.outputs[0],SPILL.inputs[0]); n['Principled BSDF'].inputs['Emission Color'].default_value=(*BLUE,1); l.new(SPILL.outputs[0],n['Principled BSDF'].inputs['Emission Strength'])

# ---------- the supplied artwork, laid over exactly the parts of each plate that the logo shows
LOGO=bpy.data.images.load(os.path.join(HERE,'../source/n-titanium.png')); LW=LH=1100
def poly_dist(poly,xx,zz):
    p=np.array(poly,np.float32); q=np.roll(p,-1,0); best=np.full(xx.shape,9e9,np.float32); inside=np.zeros(xx.shape,bool)
    for (x0,z0),(x1,z1) in zip(p,q):
        ex,ez=x1-x0,z1-z0; L=ex*ex+ez*ez
        if L<1e-12: continue
        u=np.clip(((xx-x0)*ex+(zz-z0)*ez)/L,0,1); best=np.minimum(best,(xx-x0-u*ex)**2+(zz-z0-u*ez)**2)
        if z0!=z1: cr=((z0>zz)!=(z1>zz)); inside^=cr&(xx<(x1-x0)*(zz-z0)/(z1-z0)+x0)
    d=np.sqrt(best); return np.where(inside,-d,d)
MX,MZ=np.meshgrid((np.arange(1100,dtype=np.float32)+.5-546)*S,(903-1100+np.arange(1100,dtype=np.float32)+.5)*S); dists={v:poly_dist(OUTLINES[i],MX,MZ)/S for v,i in ((1,4),(2,3),(3,0),(4,1),(5,2))}   # 5 lies on top
def mask_of(v):
    m=np.clip(.5-(dists[v]+1.5)/2,0,1)
    for o in range(v+1,6): m=m*np.clip(.5+(dists[o]-1)/2,0,1)
    im=bpy.data.images.new(f'mask{v}',1100,1100,alpha=False,float_buffer=True,is_data=True); im.pixels.foreach_set(np.repeat(m[...,None],4,-1).astype(np.float32).ravel()); im.update(); im.pack(); return im
TEXES=[]
def artwork(m,value,edge=0):
    """Mixes the logo art into a material: it colours the metal and, faintly, lights it, so the front view is the logo itself."""
    mi=mask_of(value)
    n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']; tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/S/LW,1/S/LH,1); mp.inputs['Location'].default_value=(546/LW,1-903/LH,0); l.new(tc.outputs['Object'],mp.inputs[0])
    im=n.new('ShaderNodeTexImage'); im.image=LOGO; im.extension='EXTEND'; mk=n.new('ShaderNodeTexImage'); mk.image=mi; mk.extension='CLIP'; l.new(mp.outputs[0],im.inputs[0]); l.new(mp.outputs[0],mk.inputs[0])
    sx=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Normal'],sx.inputs[0]); fr=n.new('ShaderNodeMapRange'); fr.inputs[1].default_value=.25; fr.inputs[2].default_value=.75; l.new(sx.outputs[2],fr.inputs[0]); fa=n.new('ShaderNodeMath'); fa.operation='MULTIPLY'; l.new(fr.outputs[0],fa.inputs[0]); l.new(mk.outputs[0],fa.inputs[1])
    base=n.new('ShaderNodeMix'); base.data_type='RGBA'; base.inputs[6].default_value=p.inputs['Base Color'].default_value; l.new(fa.outputs[0],base.inputs[0]); l.new(im.outputs[0],base.inputs[7]); l.new(base.outputs[2],p.inputs['Base Color'])
    k=n.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[1].default_value=.8; l.new(fa.outputs[0],k.inputs[0]); em=n.new('ShaderNodeEmission'); l.new(im.outputs[0],em.inputs[0]); l.new(k.outputs[0],em.inputs[1]); ad=n.new('ShaderNodeAddShader'); o_=n['Material Output']; l.new(p.outputs[0],ad.inputs[0]); l.new(em.outputs[0],ad.inputs[1]); l.new(ad.outputs[0],o_.inputs[0]); TEXES.append(k)
for m_,v_ in ((FRONT,5),(FOLD,4),(BACK,2)): artwork(m_,v_)
RSIDE=SIDE.copy(); right.children[0].data.materials[0]=RSIDE; artwork(SIDE,3); artwork(RSIDE,1)

# ---------- what is inside
def inset(poly,k,cx,cz): return [(cx+(x-cx)*k,cz+(z-cz)*k) for x,z in poly]
core=[]
for poly,k,(cx,cz) in ((OUTLINES[0],.84,P(268,640)),(OUTLINES[2],.90,P(550,548)),(OUTLINES[4],.84,P(817,430))): core.append(plate('chassis',inset(poly,k,cx,cz),.02,.07,INK,.008,3))
for x0,z0,x1,z1 in ((222,430,222,860),(318,540,318,860),(765,240,765,560),(872,240,872,680)):
    for dx in (-10,10): core.append(tube('channel',[(P(x0+dx,z0)[0],.012,P(x0,z0)[1]),(P(x1+dx,z1)[0],.012,P(x1,z1)[1])],.0045,GLOW))
for k in range(-2,3):
    o_=k*26; core.append(tube('rail',[(P(260+o_,300-o_)[0],.004,P(260,300-o_)[1]),(P(810+o_,840-o_)[0],.004,P(810,840-o_)[1])],.010 if k%2 else .0055,STEEL if k%2 else GLOW))
rotors=[]; GUN=mat('gun',(.10,.102,.11),1,.38); RACE=mat('race',(.20,.20,.205),1,.30)
for (x,y),r in (((430,430),.17),((546,548),.235),((664,668),.17)):
    cx,cz=P(x,y); parts=[disc('gear',r,.05,GUN,(0,-.03,0),r*.70,28),disc('race',r*.66,.036,RACE,(0,-.04,0),r*.50),disc('hub',r*.34,.07,INK,(0,-.04,0),r*.12),disc('lamp',r*.47,.012,GLOW,(0,-.030,0),r*.41)]
    for k in range(12): a=k*math.pi/6; parts.append(disc('ball',r*.045,.05,CHROME,(r*.60*math.cos(a),-.052,r*.60*math.sin(a)),0,0,20))
    for k in range(6): a=k*math.pi/3; parts.append(tube('spoke',[(r*.14*math.cos(a),-.05,r*.14*math.sin(a)),(r*.32*math.cos(a),-.05,r*.32*math.sin(a))],.008,CHROME))
    g=group('rotor',parts); g.location=(cx,0,cz); rotors.append(g)
for i in range(8):
    for x in (222,318): 
        if x==318 and i<2: continue
        cx,cz=P(x,440+i*56); core.append(disc('pin',.030,.06,CHROME if i%2 else COPPER,(cx,-.005,cz),.012,0,28)); core.append(disc('collar',.045,.02,STEEL,(cx,.008,cz),.031,0,28))
    if i<7:
        for x in (765,872):
            if x==765 and i>5: continue
            cx,cz=P(x,250+i*56); core.append(disc('pin',.030,.06,CHROME if i%2 else COPPER,(cx,-.005,cz),.012,0,28)); core.append(disc('collar',.045,.02,STEEL,(cx,.008,cz),.031,0,28))
for i in range(9):
    cx,cz=P(268+0,430+i*52); w=.10; core.append(plate('rib',[(cx-w,cz-.006),(cx+w,cz-.006),(cx+w,cz+.006),(cx-w,cz+.006)],.002,.03,STEEL,.002,1))
heart=group('core',core+rotors)
emblem=group('emblem',[left,front,back,right,heart])

# ---------- the liquid: one distance field for the puddle, the droplets, the needles and the rising N, so everything that touches flows together
PW=.80 if TALL else 1
VX=.0095; ax=np.arange(-1.95,1.95,VX,dtype=np.float32)*(1 if not TALL else .84); ay=np.arange(-1.12,1.12,VX,dtype=np.float32); az=np.arange(-.03,2.04,VX,dtype=np.float32); VS=np.array([ax[1]-ax[0],ay[1]-ay[0],az[1]-az[0]],np.float32)
Xg=ax[:,None,None]; Yg=ay[None,:,None]; Zg=az[None,None,:]; gx,gy=np.meshgrid(ax,ay,indexing='ij'); gxs=gx/PW
xx,zz=np.meshgrid(ax,az,indexing='ij'); d2s=np.minimum.reduce([poly_dist(p,xx,zz) for p in OUTLINES])
def soften(a,n):
    for _ in range(3):
        for axis in (0,1):
            pad=[(n,n) if i==axis else (0,0) for i in range(2)]; c_=np.cumsum(np.pad(a,pad,mode='edge'),axis,dtype=np.float64); c_=np.insert(c_,0,0,axis); a=((np.take(c_,range(2*n+1,c_.shape[axis]),axis)-np.take(c_,range(0,c_.shape[axis]-2*n-1),axis))/(2*n+1)).astype(np.float32)
    return a
# the pieces of the logo touch along seams; for the liquid they are one shape, so the seams are closed and the depth measured again
in_=d2s<.012; far=np.where(in_,1e3,0.).astype(np.float32); ix=(np.arange(len(ax))*(ax[1]-ax[0])).astype(np.float32); iz=(np.arange(len(az))*(az[1]-az[0])).astype(np.float32)
col=np.min(far[:,None,:]+np.abs(iz[None,:,None]-iz[None,None,:]),2); dep=np.stack([np.sqrt(np.min((ix-x)[:,None]**2+col**2,0)) for x in ix]); d2s=np.where(in_,np.where(dep>.024,.012-dep,np.maximum(np.minimum(d2s,.012),.012-dep)),d2s).astype(np.float32)
d2b=soften(d2s,9)-.03; d2p=soften(d2s,6)
rnd=random.Random(4)
# needles stand on a dome and fan out from it, long in the middle, short at the rim, no two alike
needles=[]
for i in range(64):
    q=math.sqrt((i+.6)/64); a=i*2.39996+rnd.uniform(-.12,.12); q=min(1,q*(1+rnd.uniform(-.04,.04)))
    needles.append((q,a,rnd.random(),rnd.random(),rnd.uniform(-.10,.10)))
# the outline of the puddle: a body and uneven lobes round it
lobes=[(.99,.16,.25,.92),(.71,.52,.23,.60),(.10,.62,.27,.70),(-.62,.47,.26,.80),(-1.08,.06,.24,.95),(-.80,-.40,.25,.72),(-.14,-.58,.24,.62),(.52,-.50,.28,.82),(1.20,-.16,.17,.70)]
drops=[(1.52,-.52,.095,10),(1.66,.22,.060,20),(1.16,.74,.075,30),(-.42,.92,.055,16),(-1.46,.50,.085,26),(-1.68,-.18,.045,8),(-1.30,-.66,.105,34),(-.36,-.86,.050,22),(.82,-.90,.070,38),(1.44,-.80,.040,30),(-1.62,-.50,.038,40)]
sprays=[(rnd.uniform(0,6.28),rnd.uniform(.25,.95),rnd.uniform(.018,.034),rnd.uniform(62,82),rnd.uniform(.45,1.15)) for _ in range(15)]
def smin(a,b,k): k=k*1.5; h_=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h_*h_*h_*k/6   # smooth to the second order, or reflections crease
def smax(a,b,k): h_=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h_+k*h_*(1-h_)
def near(cx,cyy,cz,r):
    s=[]
    for a_,c_ in ((ax,cx),(ay,cyy),(az,cz)): i0,i1=np.searchsorted(a_,(c_-r,c_+r)); s.append(slice(int(i0),int(i1)))
    return tuple(s)
def join(f,s,d,k): f[s]=smin(f[s],d.astype(np.float32),k)
def DOME(t):
    """height and half widths of the swelling the needles stand on"""
    g=ease(t,40,72); return .06+.30*g, .98-.10*g, .66-.06*g
def liquid_at(t):
    if t>172: skin.hide_render=tip.hide_render=True; return
    skin.hide_render=False
    g=ease(t,44,82); up=ease(t,88,122); gone=ease(t,124,168); sway=lambda k,s: math.sin(t*s+k)
    # --- the puddle: outline first, then a rounded lip all the way round, wider than its own foot, like mercury
    F=np.exp(-((gxs/1.04)**2+(gy/.56)**2)**1.35)*1.15
    for i,(x,y,r,a) in enumerate(lobes):
        w_=a*(1-.55*g)*(1+.10*sway(i*1.7,.055)); F=F+w_*np.exp(-(((gxs-x*(1-.12*g)-.02*sway(i,.05))/1.25)**2+(gy-y*(1-.10*g))**2)/(r*r))
    F=F-(.40+.06*up+1.1*gone**1.3); Fx,Fy=np.gradient(F,ax[1]-ax[0],ay[1]-ay[0]); d2=np.clip(-F/np.sqrt(Fx*Fx+Fy*Fy+.10*F*F+.02),-1,1)
    if t>128: d2=np.maximum(d2,-.6)
    rr=np.sqrt(gxs**2+(gy*1.5)**2); inside=smooth(-d2/.34); amp=.0035+.0065*ease(t,22,46)*(1-ease(t,64,84))
    rip=.8*amp*np.sin(rr*10-t*.27+1.5*np.sin(gx*1.7+gy*1.1+t*.03))*np.exp(-rr*1.1)+.0055*np.sin(gx*2.9+gy*1.7+t*.055)*np.sin(gy*4.1-gx*1.2-t*.048)+.003*np.sin(gx*6.3-gy*3.1-t*.08)
    T=(.135-.045*up)*(1-.75*gone); dh,dx_,dy_=DOME(t); sw=ease(t,38,70)*(1-ease(t,88,106))
    top=T+inside*rip+sw*dh*np.exp(-((gxs/(dx_*.72))**2+(gy/(dy_*.76))**2)**1.25)+inside*.02*np.exp(-rr*rr/.5)*math.sin(t*.12)*(1-g)
    R=.066*(1-.6*gone); half=np.maximum(top,.02)*.5; Rm=np.minimum(half,R); foot=.014
    lip=.19*(1-.55*gone)*(1-.35*up)*np.minimum(1,half/.05); f=np.sqrt((np.maximum(d2+lip,0)/lip*Rm)[:,:,None]**2+np.maximum(np.abs(Zg-half[:,:,None]+foot)-(half-Rm)[:,:,None],0)**2)-Rm[:,:,None]
    f=np.where(f>-.0005,f,np.maximum(np.maximum(d2[:,:,None]*.4,Zg-top[:,:,None]+foot),-.4)).astype(np.float32)
    # --- droplets roll in, lean toward the body, neck and are swallowed
    for (x,y,r,t0) in drops:
        k=ease(t,t0,t0+30)
        if k>=1: continue
        x_,y_=x*PW*(1-k*.55),y*(1-k*.62); s=near(x_,y_,r*.7,r*3); st=1+.22*math.sin(math.pi*k)
        ca,sa=x/math.hypot(x,y),y/math.hypot(x,y); u=(Xg[s[0]]-x_)*ca+(Yg[:,s[1]]-y_)*sa; v=-(Xg[s[0]]-x_)*sa+(Yg[:,s[1]]-y_)*ca
        join(f,s,np.sqrt((u/st)**2+v**2+((Zg[:,:,s[2]]-r*.70)/.80)**2)*.86-r*.86,.075)
    # --- needles
    tips.clear()
    if 52<t<118:
        for (q,a,z1,z2,bend) in needles:
            s0=54+q*13+z1*7; gr=settle(t,s0,s0+21)*(1-ease(t,86+(1-q)*3+z2*4,97+(1-q)*3+z2*3))
            if gr<=.01: continue
            bx,by=q*math.cos(a)*dx_*.86*PW,q*math.sin(a)*dy_*.90; bz=T+sw*dh*math.exp(-((bx/PW/(dx_*.72))**2+(by/(dy_*.76))**2)**1.25)-.05
            n_=Vector((.98*q*math.cos(a)+bend*.8,.80*q*math.sin(a)+bend*.6,1.02-.42*q*q)).normalized()
            L=((.86-.42*q**1.6)*(.78+.40*z2))*gr*(1+.02*math.sin(t*.55+z1*40)); r0=.070+.022*z1; 
            c=Vector((bx,by,bz))+n_*L*.5; s=near(c.x,c.y,c.z,L*.5+.12)
            px,py,pz=Xg[s[0]]-bx,Yg[:,s[1]]-by,Zg[:,:,s[2]]-bz; h_=np.clip((px*n_.x+py*n_.y+pz*n_.z)/max(L,.03),0,1); cv=.05*L*bend*8*h_*h_
            dd=np.sqrt((px-h_*L*n_.x-cv)**2+(py-h_*L*n_.y)**2+(pz-h_*L*n_.z)**2)-(r0*(1-h_)**1.02*min(1,gr*1.6)+.0045)
            bristle(Vector((bx,by,bz)),n_,L,cv0:=.05*L*bend*8,r0*min(1,gr*1.6)); join(f,s,dd*.92,.065+.05*ease(t,86,98))
    # --- the body that rises: the swelling turns into the logo from the floor up, first full and soft, then drawn tight
    if t>84:
        sharp=ease(t,108,131); d2n=d2b*(1-sharp)+d2s*sharp; deep=smooth(-d2p/.17); thick=.026*(1-sharp)+.012
        wob=(.016*(1-.72*sharp))*np.sin(Zg*4.1-t*.15+1.4*np.sin(Xg*2.2+t*.045)+Yg*2)+(.006*(1-.6*sharp))*np.sin(Zg*9.5+Xg*4.0-t*.26)
        fn=smax(d2n[:,None,:],np.abs(Yg+.01)-.185-(.115*(1-sharp)+.012*(1-ease(t,130,146)))*deep[:,None,:],.10*(1-sharp)+.03)-thick+wob
        k=smooth(((t-86)-Zg*10.5-2.6*np.sin(Xg*4.6+1.0)*np.cos(Yg*3))/(15+2*Zg)); mound=np.sqrt((Xg/PW/.95)**2+(Yg/.52)**2+((Zg-.02)/.42)**2)-1; fa=mound*.42+.10*(1-ease(t,84,92))
        body=fa*(1-k)+fn*k; dr=ease(t,131,164)
        if dr>0:
            lvl=2.05-2.35*dr; drip=.20*np.abs(np.sin(Xg*6.4+1.1+Yg*4))**2.2+.07*np.sin(Xg*15+2); body=smax(body,(Zg-lvl-drip*math.sin(math.pi*min(1,dr*1.05)))*.62,.045)
        f=smin(f,body.astype(np.float32),.13-.09*ease(t,128,156))
    # --- a few beads break off and fall back
    for (a,r,s_,t0,hh) in sprays:
        u=(t-t0)/(26+hh*13)
        if not 0<u<1: continue
        r_=r*(1-.45*smooth(u)); a_=a+u*.9; zc=.16+hh*1.02*math.sin(math.pi*u)**.85; x_,y_=r_*math.cos(a_)*1.05*PW,r_*math.sin(a_)*.62; s=near(x_,y_,zc,s_*3); join(f,s,np.sqrt((Xg[s[0]]-x_)**2+(Yg[:,s[1]]-y_)**2+((Zg[:,:,s[2]]-zc)/(1+.25*math.cos(math.pi*u)))**2)-s_,.03)
    tips_up(); f[0]=f[-1]=1; f[:,0]=f[:,-1]=1; f[:,:,-1]=1
    gr=openvdb.FloatGrid(1.0); gr.copyFromArray(np.minimum(f,1).astype(np.float32)); p,q=gr.convertToQuads(0.0)
    old=ame[0]; m=bpy.data.meshes.new('skin'); ame[0]=m
    if len(p):
        p=p*VS+np.array([ax[0],ay[0],az[0]],np.float32); q=q[:,::-1]
        m.vertices.add(len(p)); m.vertices.foreach_set('co',p.astype(np.float32).ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index',q.astype(np.int32).ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start',np.arange(len(q))*4); m.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); m.update(calc_edges=True)
    m.materials.append(LIQ); skin.data=m; bpy.data.meshes.remove(old)
tips=[]; RING=np.linspace(0,1,33)**.9; TURN=np.linspace(0,2*math.pi,20,endpoint=False)
def bristle(b,n,L,cv,r0):
    """the clean surface of one needle; its foot is lost in the field above, which makes the soft fillet"""
    u=n.orthogonal().normalized(); v=n.cross(u); rad=np.append(r0*(1-RING)**1.02+.0095,0.); h_=np.append(RING,1+.013/max(L,.05)); h_[-1]=min(h_[-1],1.4)
    c=np.outer(h_*L,np.array(n))+np.array(b); c[:,0]+=cv*h_*h_; tips.append(c[:,None,:]+rad[:,None,None]*(np.cos(TURN)[None,:,None]*np.array(u)+np.sin(TURN)[None,:,None]*np.array(v)))
tme=[bpy.data.meshes.new('tips')]; tip=obj('tips',tme[0],LIQ)
def tips_up():
    old=tme[0]; m=bpy.data.meshes.new('tips'); tme[0]=m; tip.hide_render=not tips
    if tips:
        R_,N_=tips[0].shape[:2]; one=np.arange(R_*N_).reshape(R_,N_); q=np.stack([one[:-1],np.roll(one[:-1],-1,1),np.roll(one[1:],-1,1),one[1:]],-1).reshape(-1,4); q=np.concatenate([q+i*R_*N_ for i in range(len(tips))])
        m.vertices.add(len(tips)*R_*N_); m.vertices.foreach_set('co',np.concatenate([p.reshape(-1,3) for p in tips]).astype(np.float32).ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index',q.astype(np.int32).ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start',np.arange(len(q))*4); m.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); m.update(calc_edges=True)
    m.materials.append(LIQ); tip.data=m; bpy.data.meshes.remove(old)
ame=[bpy.data.meshes.new('skin')]; skin=obj('skin',ame[0],LIQ)
sm=skin.modifiers.new('s','SMOOTH'); sm.factor=.5; sm.iterations=9; ss=skin.modifiers.new('d','SUBSURF'); ss.levels=ss.render_levels=1

# ---------- seven websites
SLUGS=['exotic-sound-tint','princess-restaurant','robs-tires','klines-restaurant','palma-cutz-studio','k-bar','village-store-diner']
panels=[]
for i,slug in enumerate(SLUGS):
    me_=bpy.data.meshes.new(slug); h_=.625/2; me_.from_pydata([(-.5,-h_,0),(.5,-h_,0),(.5,h_,0),(-.5,h_,0)],[],[(0,1,2,3)]); uv=me_.uv_layers.new(); 
    for k,c_ in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[k].uv=c_
    m=mat('p'+slug,(0,0,0),0,.22,coat=.0); n=m.node_tree.nodes; l=m.node_tree.links; im=n.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(os.path.abspath(os.path.join(SRC,f'assets/captures/{slug}-desktop.png'))); im.extension='EXTEND'; l.new(im.outputs[0],n['Principled BSDF'].inputs['Emission Color']); n['Principled BSDF'].inputs['Emission Strength'].default_value=0
    f=obj(slug,me_,m); f.location.z=.0068
    c=bpy.data.curves.new('edge','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; s=c.splines.new('POLY'); s.points.add(3); s.use_cyclic_u=True
    for p,(x,y) in zip(s.points,((-.5,-h_),(.5,-h_),(.5,h_),(-.5,h_))): p.co=(x,y,0,1)
    c.extrude=.004; c.bevel_depth=.0025; e_=obj('edge',c,STEEL); panels.append((group('panel',[f,e_]),m))

# ---------- the room
fl=bpy.data.meshes.new('floor'); fl.from_pydata([(-40,-20,0),(40,-20,0),(40,60,0),(-40,60,0)],[],[(0,1,2,3)]); FL=mat('floor',(.010,.0105,.012),0,.20,coat=.35); obj('floor',fl,FL)
# far away the floor turns into the dark of the page, so there is no horizon
n=FL.node_tree.nodes; l=FL.node_tree.links; g=n.new('ShaderNodeNewGeometry'); ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[1].default_value=1.9; mr.inputs[2].default_value=6.2
e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(.0018,.0021,.0024,1); mx=n.new('ShaderNodeMixShader'); l.new(g.outputs['Position'],ln.inputs[0]); l.new(ln.outputs['Value'],mr.inputs[0]); l.new(mr.outputs[0],mx.inputs[0]); l.new(n['Principled BSDF'].outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0015,.0017,.0020,1)
lamps=[]
def area(loc,to,sx,sy,p,col=(1,.985,.965)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=p; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; lamps.append((l,p)); return o
area((0,1.0,5.6),(0,.1,0),6.0,2.0,330).visible_glossy=False; area((-5.2,-1.4,2.6),(0,0,.8),1.0,4.6,250); area((5.2,-.4,2.8),(0,0,.8),.8,4.4,210); area((-2.4,-8.4,4.2),(.2,0,.8),4.2,2.2,210); area((3.6,-8,1.2),(0,0,.8),.5,3.2,40)
rim=area((0,4.6,1.0),(0,0,.3),5.2,.045,20,(.035,.11,1)); RIM=rim.data; RIM.shape='ELLIPSE'
only=bpy.data.collections.new('liquid only'); only.objects.link(skin); only.objects.link(tip); rim.light_linking.receiver_collection=only   # a thin blue line in the liquid, not on the floor
def card(at,to,w_,h_,power,bands):
    """A graded reflector: soft bright bands that only reflections can see. This is what makes the liquid read as metal and not as black glass."""
    me_=bpy.data.meshes.new('card'); me_.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]); m=bpy.data.materials.new('card'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    tc=n.new('ShaderNodeTexCoord'); sp_=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sp_.inputs[0]); tot=None
    for ax_,c0,wd,a_ in bands:
        d=n.new('ShaderNodeMath'); d.operation='SUBTRACT'; d.inputs[1].default_value=c0; l.new(sp_.outputs[ax_],d.inputs[0]); q=n.new('ShaderNodeMath'); q.operation='POWER'; q.inputs[1].default_value=2; ab_=n.new('ShaderNodeMath'); ab_.operation='ABSOLUTE'; l.new(d.outputs[0],ab_.inputs[0]); l.new(ab_.outputs[0],q.inputs[0]); g_=n.new('ShaderNodeMath'); g_.operation='MULTIPLY'; g_.inputs[1].default_value=-1/(wd*wd); l.new(q.outputs[0],g_.inputs[0]); e_=n.new('ShaderNodeMath'); e_.operation='EXPONENT'; l.new(g_.outputs[0],e_.inputs[0]); m_=n.new('ShaderNodeMath'); m_.operation='MULTIPLY'; m_.inputs[1].default_value=a_; l.new(e_.outputs[0],m_.inputs[0])
        if tot: s_=n.new('ShaderNodeMath'); l.new(tot.outputs[0],s_.inputs[0]); l.new(m_.outputs[0],s_.inputs[1]); tot=s_
        else: tot=m_
    # fades out toward its own edge
    for ax_ in (0,1):
        ab_=n.new('ShaderNodeMath'); ab_.operation='ABSOLUTE'; l.new(sp_.outputs[ax_],ab_.inputs[0]); mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=.28; mr.inputs[2].default_value=.5; mr.inputs[3].default_value=1; mr.inputs[4].default_value=0; l.new(ab_.outputs[0],mr.inputs[0]); s_=n.new('ShaderNodeMath'); s_.operation='MULTIPLY'; l.new(tot.outputs[0],s_.inputs[0]); l.new(mr.outputs[0],s_.inputs[1]); tot=s_
    pw=n.new('ShaderNodeMath'); pw.operation='MULTIPLY'; pw.inputs[1].default_value=power; l.new(tot.outputs[0],pw.inputs[0]); e_=n.new('ShaderNodeEmission'); e_.inputs[0].default_value=(1,.985,.965,1); l.new(pw.outputs[0],e_.inputs[1]); o_=n.new('ShaderNodeOutputMaterial'); l.new(e_.outputs[0],o_.inputs[0])
    o=obj('card',me_,m); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); o.scale=(w_,h_,1); o.visible_camera=False; o.visible_diffuse=False; o.visible_shadow=False; return pw,power
CARDS=[card((0,1.2,5.4),(0,.1,0),11,6,1.9,[(1,.10,.16,1),(1,-.22,.07,.30)]),card((0,-9.5,2.6),(0,0,.9),17,9,1,[(0,-.17,.075,.62),(0,.02,.05,.16),(0,.20,.045,.42),(1,.22,.10,.30)]),card((0,8,3.6),(0,0,.3),16,6,.24,[(1,.0,.20,1)]),card((-7,0,2.4),(0,0,.8),9,6,.6,[(0,.0,.16,1)]),card((7,0,2.4),(0,0,.8),9,6,.5,[(0,.0,.16,1)])]
blues=[]
for x,y in ((-.62,.10),(-.2,-.18),(.22,.16),(.62,-.10),(0,.02)):
    l=bpy.data.lights.new('b','POINT'); l.color=(.06,.14,1); l.shadow_soft_size=.16; l.energy=0; o=bpy.data.objects.new('b',l); sc.collection.objects.link(o); o.location=(x*PW,y,.30); blues.append(l)
SL=bpy.data.lights.new('slit','AREA'); SL.shape='RECTANGLE'; SL.size=1.5; SL.size_y=.03; SL.color=(.05,.13,1); SL.energy=0; so=bpy.data.objects.new('slit',SL); sc.collection.objects.link(so); so.parent=back; so.location=(-.02,-.075,.75); so.rotation_euler=Euler((math.radians(-78),math.radians(45),0)); so.visible_camera=False

cam=bpy.data.cameras.new('c'); C=bpy.data.objects.new('c',cam); sc.collection.objects.link(C); sc.camera=C; cam.sensor_fit='HORIZONTAL'; cam.lens=86 if TALL else 45; FW=36/cam.lens
def camera_at(t):
    k=ease(t,0,150); o_=ease(t,178,212)*(1-ease(t,228,266)); e=ease(t,218,280); r=(7.1+.15*k if TALL else 6.15+1.1*k)-.75*o_-.3*e; a=math.radians(-9*(1-k)+7*o_); z=1.50-.35*k+.45*o_-.15*e+(.25 if TALL else 0)*(1-k)
    look=Vector((0,0,.40+.48*k-.02*e)); C.location=(r*math.sin(a),-r*math.cos(a),z); C.rotation_euler=(look-C.location).to_track_quat('-Z','Y').to_euler()

# ---------- where the seven come to rest, as shares of the frame: left, top, width
if TALL: REST=[(.12,.170,.76)]+[(.12 if i%2==0 else .51,.462+(i//2)*.150,.37) for i in range(6)]
else:
    w3,g=.276,.016; w4=(3*w3+2*g-3*g)/4; x0=(1-3*w3-2*g)/2; REST=[(x0+i*(w3+g),.135,w3) for i in range(3)]+[(x0+i*(w4+g),.135+w3*.625*16/9+g*16/9+.055,w4) for i in range(4)]
def emblem_at(t):
    o_=out(t,180,210)*(1-.45*ease(t,220,250)); spin=ease(t,174,222)
    emblem.hide_render=t<129
    for ch in emblem.children_recursive: ch.hide_render=t<129
    hover=.10*ease(t,176,206); away=ease(t,222,276)
    emblem.matrix_world=Matrix.Translation((0,1.9*away,hover+.16*away))@Matrix.Rotation(math.radians(-34*math.sin(math.pi*min(1,spin*.86))-6*spin+18*away),4,'Z')@Matrix.Rotation(math.radians(-5*o_),4,'X')
    front.location=(.02*o_,-.62*o_,.05*o_); left.location=(-.26*o_,-.16*o_,0); right.location=(.26*o_,-.10*o_,.03*o_); back.location=(0,-.24*o_,.0); heart.location=(0,.06*o_,0)
    front.rotation_euler.y=math.radians(3*o_)
    for i,g_ in enumerate(rotors): g_.rotation_euler.y=(1 if i%2 else -1)*(ease(t,180,262)*5.2)*(1.3 if i!=1 else 1); g_.location.y=.052*(1-ease(t,180,194))-.10*o_*(1+.6*(i==1))   # closed, they rest behind the back plate
    on=ease(t,138,160); pulse=1+.35*math.sin(t*.16)*o_; dim=1-.84*away
    knob(GLOW,'Emission Strength',9*on*pulse*dim); SPILL.inputs[1].default_value=(.5+2.1*ease(t,178,200))*on*dim; SL.energy=2.2*on*dim*(1-min(1,o_*1.6))
    for i,l_ in enumerate(blues): l_.energy=9*ease(t,66+i*2,84+i*2)*(1-ease(t,82,97))
    RIM.energy=7*(1+.6*ease(t,60,84))*(1-ease(t,96,130))
    for l_,p in lamps[:5]: l_.energy=p*(1-.80*away)*(1-.45*ease(t,126,160))
    for pw,p in CARDS: pw.inputs[1].default_value=p*(1-.80*away)*(1-.5*ease(t,140,166))
    for k_ in TEXES: k_.inputs[1].default_value=.80*(1-.86*away)*(.25+.75*ease(t,134,160))
def panels_at(t):
    cq=C.matrix_world.to_quaternion(); cp=C.matrix_world.translation; right_=cq@Vector((1,0,0)); up_=cq@Vector((0,1,0)); fwd=cq@Vector((0,0,-1)); dist=2.55 if TALL else 3.4; fw=FW*dist; fh=fw*H/W
    for i,(p,m) in enumerate(panels):
        # They leave in order from left to right. The three of the top row stand between the four of the bottom row, so no two paths cross.
        slot=(1,3,5,0,2,4,6)[i] if not TALL else (0,1,2,3,4,5,6)[i]; a=205+slot*2.5; u=ease(t,a,a+30); fwd_=ease(t,a+7,a+33); t1=(241+slot*1.2 if TALL else (241 if i<3 else 249)+abs(slot-3)*1.1); v=ease(t,t1,t1+31); vs=ease(t,t1+(4 if TALL or i>2 else 9),t1+33); hide=t<a
        p.hide_render=hide
        for ch in p.children: ch.hide_render=hide
        if hide: continue
        x,y,ww=REST[i]; rest=cp+fwd*dist+right_*((x+ww/2-.5)*fw)+up_*((.5-y-ww*.625/2*W/H)*fh)
        if TALL:   # a smaller, deeper version of the wall
            deep=4.6; f_=FW*deep; fan=cp+fwd*deep+right_*((x+ww/2-.5)*f_*.92)+up_*(((.5-y-ww*.625/2*W/H)*f_*H/W)*.80); yaw=-14*(x+ww/2-.5)*2; big=ww*f_*.70
        else:      # a curved row that wraps round the viewer, evenly spaced across the frame
            sx=(slot-3)*.128; deep=4.45-.9*abs((slot-3)/3)**2; f_=FW*deep; fan=cp+fwd*deep+right_*(sx*f_)+up_*((.5-.665)*f_*H/W); yaw=-(slot-3)*7.5; big=.115*f_
        # each one waits upright behind the folded band, slides out from under its edge, then comes toward the viewer
        E=emblem.matrix_world; start=E@Vector((-.44+.145*slot,-.40,1.38-.155*slot))
        mid=Vector((start.x+(fan.x-start.x)*u,start.y+(fan.y-start.y)*fwd_,start.z+(fan.z-start.z)*ease(t,a+3,a+33))); mid.z+=.05*math.sin(math.pi*u); loc=mid.lerp(rest,v)-fwd*(.22*math.sin(math.pi*v))
        qs=E.to_quaternion()@Euler((math.radians(90),0,0)).to_quaternion(); qf=cq@Euler((0,math.radians(yaw),0)).to_quaternion(); q_=qs.slerp(qf,ease(t,a+2,a+32)).slerp(cq,v)
        sw=(.29+(big-.29)*ease(t,a+5,a+32))*(1-vs)+ww*fw*vs
        p.matrix_world=Matrix.Translation(loc)@q_.to_matrix().to_4x4()@Matrix.Scale(sw,4)
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=(.15+.65*ease(t,a+4,a+30))*(1-v)+1.0*v
frames=[int(v) for v in FR.split(',')] if ':' not in FR else list(range(*[int(v) for v in FR.split(':')]))
if not TALL or True: json.dump(REST,open(os.path.join(OUT,'rest.json'),'w'))
for t in frames:
    path=os.path.join(OUT,f'{t:03d}.png')
    if os.path.exists(path): continue
    liquid_at(t); camera_at(t); bpy.context.view_layer.update(); emblem_at(t); panels_at(t); bpy.context.view_layer.update()
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
