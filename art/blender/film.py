"""The opening film. Liquid titanium gathers, answers a moving magnet, stands up as the Nuvora N, opens, lets the seven websites out (they are links on the page, not part of this film), closes and stands in thin water.
   blender -b -P film.py -- <out dir> <wide|tall> <first:last:step or 1,2,3> <samples> <width>       30 a second
   Frames 0 to 367 are the film, 368 to 457 a loop of the finished scene, in which only water and reflections move. wide is 7:3 (its middle 16:9 holds everything), tall is 5:8 (its middle half-as-wide-as-high holds everything).
   The liquid is shaped in code (moving height fields and distance fields), it is not a fluid simulation."""
import bpy, bmesh, sys, json, math, os, random
import numpy as np, openvdb
from mathutils import Matrix, Vector, Euler, Quaternion
OUT,KIND,FR,SPP,W,*MORE=sys.argv[sys.argv.index('--')+1:]; LIP='lip' in MORE;  OUT=os.path.abspath(OUT); W=int(W); TALL=KIND=='tall'; H=W*8//5 if TALL else round(W*3/7/2)*2; HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'../../src/')
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
cy=sc.cycles; cy.device='GPU'; cy.samples=int(SPP); cy.use_denoising=True; cy.max_bounces=6; cy.glossy_bounces=5; cy.seed=1; cy.sample_clamp_indirect=6; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.02; cy.adaptive_min_samples=6; cy.denoising_use_gpu=True
sc.render.use_persistent_data=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x,sc.render.resolution_y=W,H; sc.render.image_settings.file_format='PNG'

def ease(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return x*x*(3-2*x)
def out(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return 1-(1-x)**3
def settle(t,a,b):
    x=min(1,max(0,(t-a)/(b-a))); return 1+2.5*(x-1)**3+1.5*(x-1)**2
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)

CLOSE=297; LAST=405; LOOP=LAST/1.2   # when the letter closes again, where the film ends and what follows is the finished scene, breathing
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
LIQ=mat('liquid',(.56,.555,.545),1,.055)
def lifting(m):
    n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']; g=n.new('ShaderNodeNewGeometry'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],sp.inputs[0])
    tx=n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=2.6; tx.inputs['Detail'].default_value=3; mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.3,1.3,.45); l.new(g.outputs['Position'],mp.inputs[0]); l.new(mp.outputs[0],tx.inputs[0])
    a=n.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.42; a.inputs[2].default_value=-.21; l.new(tx.outputs[0],a.inputs[0]); b=n.new('ShaderNodeMath'); b.operation='ADD'; l.new(sp.outputs[2],b.inputs[0]); l.new(a.outputs[0],b.inputs[1])
    mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[3].default_value=0; mr.inputs[4].default_value=1; l.new(b.outputs[0],mr.inputs[0]); t=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader'); ax_=n.new('ShaderNodeMath'); ax_.operation='ABSOLUTE'; l.new(sp.outputs[0],ax_.inputs[0]); near_=n.new('ShaderNodeMapRange'); near_.interpolation_type='SMOOTHSTEP'; near_.inputs[1].default_value=1.06; near_.inputs[2].default_value=1.22; near_.inputs[3].default_value=1; near_.inputs[4].default_value=0; l.new(ax_.outputs[0],near_.inputs[0])   # beads thrown out to the side stay solid
    both=n.new('ShaderNodeMath'); both.operation='MULTIPLY'; l.new(mr.outputs[0],both.inputs[0]); l.new(near_.outputs[0],both.inputs[1]); l.new(both.outputs[0],mx.inputs[0]); l.new(p.outputs[0],mx.inputs[1]); l.new(t.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0]); return mr
LINE=lifting(LIQ)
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
rods=[]
for x,y in ((250,262),(452,452),(640,640),(840,824)):   # guides of the front band, along the depth
    cx,cz=P(x,y); a_=disc('sleeve',.040,1,STEEL,(cx,0,cz),.026,0,40); b_=disc('piston',.023,1,CHROME,(cx,0,cz),0,0,40); rods.append((a_,b_,'y'))
for x,y,k in ((330,560,-1),(330,790,-1),(742,300,1),(742,480,1)):   # guides of the two legs, sideways
    cx,cz=P(x,y); a_=disc('sleeve',.034,1,STEEL,(cx,.06,cz),.022,0,40); b_=disc('piston',.019,1,CHROME,(cx,.06,cz),0,0,40); rods.append((a_,b_,k))
heart=group('core',core+rotors+[o for a,b,_ in rods for o in (a,b)])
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
# spikes sit in the loose honeycomb a ferrofluid makes: thick ones, and thin ones in the gaps between them
spikes=[]
for j in range(-5,6):
    for i in range(-7,8):
        x_=(i+.5*(j%2))*.185+rnd.uniform(-.030,.030); y_=j*.175+rnd.uniform(-.026,.026)
        if x_*x_+y_*y_<.94: spikes.append((x_,y_,rnd.random(),rnd.random(),True))
        x_+=.0925+rnd.uniform(-.02,.02); y_+=.060+rnd.uniform(-.02,.02)
        if x_*x_+y_*y_<1.0 and rnd.random()<.62: spikes.append((x_,y_,rnd.random(),rnd.random(),False))
CX=0.
# the outline of the puddle: a body and uneven lobes round it
lobes=[(.92,.10,.34,.95),(.58,.44,.26,.45),(-.10,.52,.34,.60),(-.70,.34,.30,.80),(-.98,-.10,.20,.62),(-.62,-.42,.34,.80),(.06,-.50,.22,.42),(.60,-.36,.30,.70)]
# x, y, radius, when it sets off, how long it is on its way: a few heavy ones, some small ones, none alike
drops=[(1.50,-.56,.200,-6,30),(-1.52,.10,.155,4,30),(-1.02,-.74,.105,14,26),(1.62,.34,.085,10,28),(.44,-.96,.060,20,24),(-1.70,-.46,.050,22,26),(1.20,.80,.110,2,30),(-.58,.92,.075,8,28),(1.06,-.92,.036,30,20),(-1.34,-.86,.030,30,20)]
hits=[(x*.62,y*.62,r,t0+n*.72) for x,y,r,t0,n in drops]   # where and when each one lands, which sends a ring across the surface
sprays=[(rnd.uniform(0,6.28),rnd.uniform(.25,.95),rnd.uniform(.014,.040),rnd.uniform(84,96),rnd.uniform(.35,1.0)) for _ in range(9)]
jets=[(-1.20,-.06,.52,.042,122,46,-.10),(1.24,.02,.60,.048,131,50,.42),(-1.48,.16,.30,.028,146,36,-.35),(1.02,-.34,.30,.030,157,34,.20),(-1.12,.10,.44,.040,166,44,-.22),(1.42,.10,.36,.034,176,38,.30),(-.98,-.38,.24,.026,184,28,.1)]
sprays+=[(3.35,1.42,.030,128,.55),(2.95,1.25,.020,133,.42),(.18,1.45,.034,140,.62),(-.20,1.30,.018,146,.40),(3.25,1.50,.026,170,.50),(.05,1.40,.024,180,.48)]
def smin(a,b,k): k=k*1.5; h_=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h_*h_*h_*k/6   # smooth to the second order, or reflections crease
def smax(a,b,k): h_=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h_+k*h_*(1-h_)
def near(cx,cyy,cz,r):
    s=[]
    for a_,c_ in ((ax,cx),(ay,cyy),(az,cz)): i0,i1=np.searchsorted(a_,(c_-r,c_+r)); s.append(slice(int(i0),int(i1)))
    return tuple(s)
def join(f,s,d,k): f[s]=smin(f[s],d.astype(np.float32),k)
def DOME(t):
    """height and half widths of the swelling the spikes stand on"""
    g=ease(t,40,72); return .05+.20*g, .98-.06*g, .66-.02*g
def poles(t):
    """two magnets under the floor. They wander, so the crown leans, thins out on one side and comes back on the other"""
    u=ease(t,48,92); return (-.46+.78*u+.05*math.sin(t*.11),.06*math.sin(t*.09),1.0*ease(t,46,62)),(.52-.30*u,-.10+.12*u,.82*ease(t,60,80))
def liquid_at(t):
    if t>232: skin.hide_render=tip.hide_render=True; return
    skin.hide_render=False
    g=ease(t,40,80); up=ease(t,90,122); gone=ease(t,203,231); wide_=ease(t,112,146); LINE.inputs[1].default_value=2.7-2.62*ease(t,134,172)-.3*gone; LINE.inputs[2].default_value=LINE.inputs[1].default_value+.62; sway=lambda k,s: math.sin(t*s+k)
    calm=ease(t,112,140)*(1-ease(t,150,176)); LIQ.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.055+.10*calm
    # --- the body of liquid: an uneven outline, a rounded lip wider than its own foot like mercury, and real height
    gs=1+.46*wide_*(1-.4*gone); gxs=gx/PW/(gs+.22*wide_*(1-.4*gone)*(not TALL)); gys=gy/gs
    F=np.exp(-((gxs/.98)**2+(gys/.54)**2)**1.25)*1.2
    for i,(x,y,r,a) in enumerate(lobes):
        w_=a*(1-.55*g)*(1+(.16+.5*wide_*(i%3==1))*sway(i*1.7,.060)); F=F+w_*np.exp(-(((gxs-x*(1-.10*g)-.04*sway(i,.05))/1.2)**2+(gys-y*(1-.08*g)-.02*sway(i*2,.045))**2)/(r*r))
    F=F+wide_*.17*(np.sin(gxs*4.1+gys*3.0+t*.021)*np.cos(gys*6.3-gxs*1.9-t*.017)+.7*np.sin(gxs*7.7-gys*5.1-t*.026)*np.exp(-gxs**2*.4))
    F=F-(.42+.34*up*(1-wide_)+1.15*gone**1.3); Fx,Fy=np.gradient(F,ax[1]-ax[0],ay[1]-ay[0]); d2=np.clip(-F/np.sqrt(Fx*Fx+Fy*Fy+.10*F*F+.02)*gs,-1,1); gxs=gx/PW
    inside=smooth(-d2/.42); full=smooth(-d2/.62)
    # slow swells under the skin, and one ring for every droplet that lands
    rip=.017*np.sin(gx*2.3+gy*1.5+t*.075)*np.sin(gy*3.3-gx*1.1-t*.060)+.007*np.sin(gx*5.2-gy*2.7-t*.12)
    for hx,hy,hr,th in hits:
        a=t-th
        if 0<a<44: rr=np.sqrt((gxs-hx)**2+((gy-hy)*1.25)**2); w0=.030*a; rip=rip+min(.034,.20*hr)*math.exp(-a/15)*smooth(np.array(a/4.))*np.cos((rr-w0)*17)*np.exp(-((rr-w0*.8)/.26)**2)
    if wide_>0:   # once the letter stands, the pool works: long folded waves running outward from its feet
        w1=gx*4.4+1.3*np.sin(gy*3.1+t*.05)-t*.13*np.sign(gx+1e-6); fold=1-np.abs(np.sin(w1*.5+.8*np.sin(gy*5+gx*1.3+t*.04))); fold2=1-np.abs(np.sin(gx*3.1-gy*6.2+t*.085+1.1*np.sin(gx*2+t*.03)))
        rip=rip*(1-.4*wide_)+wide_*(.092*fold**2.0+.066*fold2**2.2-.028)*(.40+.60*smooth((np.abs(gx)-.2)/.9))*(1-.8*gone)
    T=(.155-.050*up-.030*wide_)*(1-.75*gone); dh,dx_,dy_=DOME(t); sw=ease(t,38,68)*(1-ease(t,96,114))
    heave=.075*(1-g)*(1-up)*np.exp(-((gxs-.30*math.sin(t*.050-.6))**2/.42+(gy+.05)**2/.16))
    top=T+inside*rip*(1-.8*gone)+full*.055*(1-up)+heave*inside+sw*dh*np.exp(-((gxs/(dx_*.72))**2+(gy/(dy_*.76))**2)**1.25)
    R=.078*(1-.6*gone); half=np.maximum(top,.02)*.5; Rm=np.minimum(half,R); foot=.014
    lip=.21*(1-.55*gone)*(1-.35*up)*np.minimum(1,half/.05); qe=((d2+lip)/lip*Rm)[:,:,None]; qz=np.abs(Zg-half[:,:,None]+foot)-(half-Rm)[:,:,None]
    f=(np.sqrt(np.maximum(qe,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qe,qz),0)-Rm[:,:,None]).astype(np.float32); f=np.maximum(f,-.4)
    # --- droplets roll in, slow at first, then pulled: they stretch, neck and are swallowed
    for (x,y,r,t0,n) in drops:
        k=min(1,max(0,(t-t0)/n)); k=k**2.1
        if t>=t0+n: continue
        x_,y_=x*PW*(1-k*.50),y*(1-k*.50); s=near(x_,y_,r*.7,r*3.2); st=1+.45*k*(1-k)*2; ca,sa=x/math.hypot(x,y),y/math.hypot(x,y); u=(Xg[s[0]]-x_)*ca+(Yg[:,s[1]]-y_)*sa; v=-(Xg[s[0]]-x_)*sa+(Yg[:,s[1]]-y_)*ca
        flat=.80-.55*max(0,r-.06)+.05*math.sin(t*.33+x*5)*(r/.2); sink=r*(1-.6*k**3)
        join(f,s,np.sqrt((u/st)**2+(v*(1+.10*k))**2+((Zg[:,:,s[2]]-sink*flat*.92)/flat)**2)*.86-sink*.86,.05+.09*min(1,r/.12))
    # --- spikes: height, girth and lean all come from the two moving magnets
    tips.clear()
    if 46<t<120:
        P2=poles(t); drop=1-ease(t,88,103); sx=dx_*.92; sy=dy_*.95
        for (qx,qy,z1,z2,big) in spikes:
            m=[a_*math.exp(-(((qx-px_)/.50)**2+((qy-py_)/.40)**2)) for px_,py_,a_ in P2]; now=m[0]+m[1]
            late=[a_*math.exp(-(((qx-px_)/.50)**2+((qy-py_)/.40)**2)) for px_,py_,a_ in poles(t-3-4*z1)]; now=.45*now+.55*sum(late)
            gr=max(0,now-.09-.14*z2*(1-big))/.70; gr=min(1.12,gr)*drop
            if gr<=.02: continue
            L=((.30+.50*z1**1.4) if big else (.10+.13*z1))*gr**.85*(1+.03*math.sin(t*.42+z1*40)); r0=(.074+.050*z2 if big else .034+.018*z2)*min(1,gr*2.2)*(1+.25*gr)
            bx,by=qx*sx*PW,qy*sy; bz=T+sw*dh*math.exp(-((bx/PW/(dx_*.72))**2+(by/(dy_*.76))**2)**1.25)-.045
            tot=m[0]+m[1]+.05; lx=sum(a*(qx-q[0]) for a,q in zip(m,P2))/tot; ly=sum(a*(qy-q[1]) for a,q in zip(m,P2))/tot   # away from the nearest pole, as field lines run
            n_=Vector((1.05*lx+.16*(z2-.5),.9*ly+.14*(z1-.5),1.0)).normalized(); bend=(z2-.5)*.9+.5*lx
            c=Vector((bx,by,bz))+n_*L*.5; s=near(c.x,c.y,c.z,L*.5+.16); cv0=.16*L*bend
            px,py,pz=Xg[s[0]]-bx,Yg[:,s[1]]-by,Zg[:,:,s[2]]-bz; h_=np.clip((px*n_.x+py*n_.y+pz*n_.z)/max(L,.03),0,1); cv=cv0*h_*h_
            dd=np.sqrt((px-h_*L*n_.x-cv)**2+(py-h_*L*n_.y)**2+(pz-h_*L*n_.z)**2)-(r0*(1-h_)**1.35+.006)
            bristle(Vector((bx,by,bz)),n_,L,cv0,r0); join(f,s,dd*.90,.075+.06*ease(t,90,104))
    # --- the body: the mass draws together into one block, stands up, and the two openings of the letter are pressed in from both sides
    if t>86:
        rise=ease(t,91,121); sharp=ease(t,116,141); hgt=.16+(1.775-.16)*rise; wd=.52+.43*ease(t,92,117); wob=(.020*(1-ease(t,112,138)))*np.sin(Zg*3.6-t*.17+1.2*np.sin(Xg*2.0+t*.05)+Yg*2)
        rad=(.46-.20*ease(t,100,118))*(1-sharp)+.035; rad=min(rad,max(.08,hgt*.62)); belly=.12*(1-ease(t,96,128))*np.exp(-((Zg-.25)/.4)**2)
        qx_=np.abs(Xg/(PW+(1-PW)*ease(t,92,118))-CX)-(wd+belly-rad); qz_=np.maximum(Zg-(hgt-rad)-.05*(1-sharp)*np.cos(Xg*1.7),-9); d_block=np.sqrt(np.maximum(qx_,0)**2+np.maximum(qz_,0)**2)+np.minimum(np.maximum(qx_,qz_),0)-rad
        press=ease(t,101,130)
        # how thick the metal may be where the letter has its openings: from full to nothing, with a soft shoulder that tightens
        gap=smooth((d2p[:,None,:]+.055*(1-sharp))/(.20-.145*sharp)); th=.185+(.10+.20*(1-ease(t,96,118)))*(1-sharp)*smooth(-d_block/.62)+.012*(1-ease(t,140,158)); th=th*(1-gap)+(.30*(1-press)-.10*press)*gap
        body=smax(d_block,(np.abs(Yg+.01)-th)*(.80 if sharp<1 else 1),(.10+.10*(1-ease(t,100,118)))*(1-sharp)+.03)-.012
        if sharp>0: exact=smax(d2s[:,None,:],np.abs(Yg+.01)-.185-.012*(1-ease(t,140,158)),.03)-.012; body=body*(1-sharp)+exact*sharp
        body=body+wob; body=body+.34*(1-ease(t,87,98)); dr=0
        if t>140: body=smax(body,(Zg-(2.2-1.12*ease(t,150,176)-1.33*gone))*.8,.10)   # above the soft line nothing is left to see
        flare=ease(t,126,150)*(1-ease(t,200,220))
        if flare>0: body=body-flare*np.exp(-np.maximum(Zg-.08,0)/.15)*(.080+.030*np.sin(Xg*8.3+1.3*np.sin(Zg*5-t*.09)+t*.03)+.012*np.sin(Xg*17+Yg*6+t*.02))   # the metal runs down into its own pool
        f=smin(f,body.astype(np.float32),.16+.10*ease(t,128,150)*(1-ease(t,200,214))-.13*ease(t,204,222))
    # --- jets: the pool throws up a thread with a bead on its tip, which falls back
    for (jx,jy,jh,jr,t0,n,lean) in jets:
        u=(t-t0)/n
        if not 0<u<1: continue
        h_t=jh*4*u*(1-u)*(1.15-.3*u); x0,y0=jx*PW,jy; thin=1-.55*u; s=(slice(*np.searchsorted(ax,(x0-.45,x0+.45))),slice(*np.searchsorted(ay,(y0-.35,y0+.35))),slice(0,int(np.searchsorted(az,h_t+.35))))
        zz=Zg[:,:,s[2]]; hh=np.clip(zz/max(h_t,.05),0,1); cx=x0+lean*h_t*hh**1.7; rr_=(.016+.125*(1-hh)**3.2*min(1,h_t*3))*thin*min(1,h_t*6)
        d_=np.sqrt((Xg[s[0]]-cx)**2+(Yg[:,s[1]]-y0)**2+np.maximum(zz-h_t,0)**2)-rr_; join(f,s,d_*.8,.07)
        bx_=x0+lean*h_t*1.03; zb=h_t+.03+(.10*max(0,u-.42)/.58 if u>.42 else 0); st=1+.35*math.cos(math.pi*min(1,u*1.4)); join(f,s,np.sqrt((Xg[s[0]]-bx_)**2+(Yg[:,s[1]]-y0)**2+((zz-zb)/st)**2)-jr*min(1,u*5),.045)
    # --- a few beads break off as the crown collapses, and fall back
    for (a,r,s_,t0,hh) in sprays:
        u=(t-t0)/(17+hh*11)
        if not 0<u<1: continue
        r_=r*(1-.35*u*(r<1.1)); zc=.12+hh*.95*4*u*(1-u); x_,y_=r_*math.cos(a)*1.05*PW,r_*math.sin(a)*.62; s=near(x_,y_,zc,s_*3); join(f,s,np.sqrt((Xg[s[0]]-x_)**2+(Yg[:,s[1]]-y_)**2+((Zg[:,:,s[2]]-zc)/(1+.35*abs(1-2*u)))**2)-s_,.035)
    tips_up(); f[0]=f[-1]=1; f[:,0]=f[:,-1]=1; f[:,:,-1]=1
    gr=openvdb.FloatGrid(1.0); gr.copyFromArray(np.minimum(f,1).astype(np.float32)); p,q=gr.convertToQuads(0.0)
    old=ame[0]; m=bpy.data.meshes.new('skin'); ame[0]=m
    if len(p):
        p=p*VS+np.array([ax[0],ay[0],az[0]],np.float32); q=q[:,::-1]
        # the grid leaves faint steps on thin rims: a few passes that smooth without shrinking (Taubin)
        a_=q.ravel(); b_=np.roll(q,-1,1).ravel(); c_=np.maximum(np.bincount(a_,minlength=len(p)),1)[:,None]; p=p.astype(np.float64)
        for l_ in (.5,-.52)*4: p=p+l_*(np.stack([np.bincount(a_,p[b_,k],len(p)) for k in range(3)],1)/c_-p)
        m.vertices.add(len(p)); m.vertices.foreach_set('co',p.astype(np.float32).ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index',q.astype(np.int32).ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start',np.arange(len(q))*4); m.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); m.update(calc_edges=True)
    m.materials.append(LIQ); skin.data=m; bpy.data.meshes.remove(old)
tips=[]; RING=np.linspace(0,1,33)**.9; TURN=np.linspace(0,2*math.pi,20,endpoint=False)
def bristle(b,n,L,cv,r0):
    """the clean surface of one needle; its foot is lost in the field above, which makes the soft fillet"""
    u=n.orthogonal().normalized(); v=n.cross(u); rad=np.append(r0*(1-RING)**1.35+.0085,0.); h_=np.append(RING,1+.013/max(L,.05)); h_[-1]=min(h_[-1],1.4)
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

# ---------- the thin water it stands in at the end: a sheet with rings round the feet, clear at its edge
NX,NY=640,320; wx=np.linspace(-2.5,2.5,NX,dtype=np.float32); wy=np.linspace(-1.25,1.25,NY,dtype=np.float32); WX,WY=np.meshgrid(wx,wy,indexing='ij')
wm=bpy.data.meshes.new('water'); wi=np.arange(NX*NY).reshape(NX,NY); wq=np.stack([wi[:-1,:-1],wi[1:,:-1],wi[1:,1:],wi[:-1,1:]],-1).reshape(-1,4)
wm.vertices.add(NX*NY); wm.loops.add(wq.size); wm.loops.foreach_set('vertex_index',wq.astype(np.int32).ravel()); wm.polygons.add(len(wq)); wm.polygons.foreach_set('loop_start',np.arange(len(wq))*4); wm.polygons.foreach_set('use_smooth',np.ones(len(wq),bool)); wa=wm.attributes.new('wet','FLOAT','POINT'); wm.update(calc_edges=True)
WATER=mat('water',(.50,.50,.51),1,.035); water=obj('water',wm,WATER)
n=WATER.node_tree.nodes; l=WATER.node_tree.links; at_=n.new('ShaderNodeAttribute'); at_.attribute_name='wet'; tr_=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader'); l.new(at_.outputs['Fac'],mx.inputs[0]); l.new(tr_.outputs[0],mx.inputs[1]); l.new(n['Principled BSDF'].outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0])
# where rings start: x, y, height, waves per unit, turns per loop, reach
RINGS=[(-1.18,-.12,.0034,8,2,.16),(1.22,-.08,.0034,7.5,2,.17)]
BEAD=mat('bead',(.56,.555,.545),1,.05)
def bead(r,at,flat=1):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=40,v_segments=24,radius=r); [setattr(f_,'smooth',True) for f_ in bm.faces]; me=bpy.data.meshes.new('bead'); bm.to_mesh(me); bm.free(); o=obj('bead',me,BEAD); o.location=at; o.scale.z=flat; return o
still_=[bead(r,(x,y,r*.62),.8) for x,y,r in ((-1.42,-.34,.026),(1.50,-.30,.032),(1.30,-.46,.015),(-1.62,-.10,.014),(1.72,.02,.012))]
# x, y, size, when it is thrown up, how long it flies, how high
fly=[(-1.18,-.12,.030,CLOSE+14,17,.40),(1.22,-.08,.034,CLOSE+17,18,.44),(-1.10,-.16,.016,CLOSE+15,21,.62),(1.13,-.12,.018,CLOSE+18,20,.58),(-1.27,-.05,.013,CLOSE+19,14,.30),(1.31,-.02,.014,CLOSE+22,13,.28)]; flying=[bead(q[2],(0,0,-1)) for q in fly]
def water_at(t,n):
    g=ease(t,CLOSE+3,CLOSE+32); hide=g<=0
    for o in (water,*still_): o.hide_render=hide
    for o in still_: s_=max(.01,ease(t,CLOSE+18,CLOSE+34)); o.scale=(s_,s_,s_*.8)
    for o,(x,y,r,t0,d,h) in zip(flying,fly):
        u=(t-t0)/d; o.hide_render=not 0<u<1
        if 0<u<1: st=1+.35*abs(1-2*u); o.location=(x+.10*(u-.5)*(1 if x>0 else -1),y,h*4*u*(1-u)-.02); o.scale=(1/st**.5,1/st**.5,st)
    if hide: return
    kx,ky=.35+.65*g,.45+.55*g; e_=(WX/(2.25*kx))**2+(WY/(.98*ky))**2+.10*np.sin(WX*3.1+1)*np.sin(WY*5.3)+.05*np.sin(WX*7.3-WY*4)
    wet=smooth((1.02-e_)/.85); lift=1+1.3*ease(t,CLOSE+6,CLOSE+16)*(1-ease(t,CLOSE+22,CLOSE+42)); z=np.zeros_like(WX)
    for x,y,h,k,m,reach in RINGS:
        rr=np.sqrt((WX-x)**2+((WY-y)*1.0)**2); z+=h*(lift-1)*np.cos(2*math.pi*(k*rr-m*((n-LAST)%90)/90))*np.exp(-rr/reach)*smooth(rr/.09)
    # the main rings run outward from the line on which the letter stands
    rr=np.sqrt(np.maximum(np.abs(WX-.05)-.70,0)**2+(WY*1.0)**2); z+=.0090*np.cos(2*math.pi*(3.9*rr**.9-((n-LAST)%90)/90)+.5*np.sin(WX*2.3)+.35*np.sin(WX*4.9+1.7))*(.35+.65*np.exp(-rr/.9))*smooth(rr/.07)
    z=.010+z*lift*g*(.35+.65*wet)
    wm.vertices.foreach_set('co',np.stack([WX,WY,z],-1).astype(np.float32).ravel()); wa.data.foreach_set('value',(wet*g).astype(np.float32).ravel()); wm.update()

# ---------- the room
fl=bpy.data.meshes.new('floor'); fl.from_pydata([(-40,-20,0),(40,-20,0),(40,60,0),(-40,60,0)],[],[(0,1,2,3)]); FL=mat('floor',(.010,.0105,.012),0,.20,coat=.35); obj('floor',fl,FL)
# far away the floor turns into the dark of the page, so there is no horizon
n=FL.node_tree.nodes; l=FL.node_tree.links; g=n.new('ShaderNodeNewGeometry'); ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[1].default_value=.9; mr.inputs[2].default_value=3.6; mr.inputs[3].default_value=.56
e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(.0018,.0021,.0024,1); mx=n.new('ShaderNodeMixShader'); l.new(g.outputs['Position'],ln.inputs[0]); l.new(ln.outputs['Value'],mr.inputs[0]); l.new(mr.outputs[0],mx.inputs[0]); l.new(n['Principled BSDF'].outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0015,.0017,.0020,1)
lamps=[]
def area(loc,to,sx,sy,p,col=(1,.985,.965)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=p; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; lamps.append((l,p)); return o
area((0,1.0,5.6),(0,.1,0),6.0,2.0,330).visible_glossy=False; area((-5.2,-1.4,2.6),(0,0,.8),1.0,4.6,250); area((5.2,-.4,2.8),(0,0,.8),.8,4.4,210); area((-2.4,-8.4,4.2),(.2,0,.8),4.2,2.2,210); area((3.6,-8,1.2),(0,0,.8),.5,3.2,40)
rim=area((0,4.6,1.0),(0,0,.3),5.2,.045,20,(.035,.11,1)); RIM=rim.data; RIM.shape='ELLIPSE'
only=bpy.data.collections.new('liquid only'); only.objects.link(skin); only.objects.link(tip); rim.light_linking.receiver_collection=only   # a thin blue line in the liquid, not on the floor
wet_=bpy.data.collections.new('water only'); [wet_.objects.link(o) for o in (water,*still_,*flying)]; MIRROR=[]
for z_,h_,p_ in ((2.15,.20,46),(4.9,.5,60)):   # bands of light that only the water mirrors, so the floor stays black
    o=area((0,7.5,z_),(0,0,.1),13,h_,0); o.light_linking.receiver_collection=wet_; MIRROR.append((o.data,p_)); lamps.pop()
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

cam=bpy.data.cameras.new('c'); C=bpy.data.objects.new('c',cam); sc.collection.objects.link(C); sc.camera=C; cam.sensor_fit='HORIZONTAL'
# the core is the part every screen shows: 16:9 of the wide frame, a strip half as wide as high of the tall one
CORE=.40 if TALL else .80; FRAME=CORE*(W/(H/2) if TALL else W/(H*16/9)); cam.lens=36/FRAME; HIGH=FRAME*H/W
def put(k): cam.shift_y=k*H/W   # moves the picture up by a share of its height, without tilting anything
def camera_at(t):
    a1=ease(t,56,118); a2=ease(t,170,251); a3=ease(t,211,247)*(1-ease(t,CLOSE,CLOSE+34)); slow=min(1,t/315)
    if TALL: r=6.5+.55*a1-.25*ease(t,150,221)+.55*a2; z=1.62-.42*a1+.12*a2; lz=.22+.55*a1; up=.015+.115*a1+.075*a2
    else: r=4.75+2.05*a1-.28*ease(t,150,221)+.42*a2; z=1.52-.40*a1+.18*a2; lz=.24+.56*a1; up=.0+.082*a1+.01*a2
    a=math.radians(-13+13*ease(slow,0,.62)+7*a3); look=Vector((0,0,lz)); C.location=(r*math.sin(a),-r*math.cos(a),z+.30*a3); C.rotation_euler=(look-C.location).to_track_quat('-Z','Y').to_euler(); put(-up)


def emblem_at(t,ph):
    """ph runs from 0 to 1 through the loop; nothing may differ between its ends"""
    cl=ease(t,CLOSE,CLOSE+27); o_=out(t,219,253)*(1-cl); spin=ease(t,217,271); wave=math.sin(2*math.pi*ph)
    emblem.hide_render=t<133
    for ch in emblem.children_recursive: ch.hide_render=t<133
    away=0; o2=o_
    emblem.matrix_world=Matrix.Translation((0,.35*away,.035*ease(t,219,251)*(1-cl)))@Matrix.Rotation(math.radians(-24*math.sin(math.pi*spin)-5*spin*(1-ease(t,CLOSE,CLOSE+34))),4,'Z')
    sl=o_*(1-.62*away)*.165; front.location=(sl,-.50*o2,sl); left.location=(-.24*o2,-.05*o2,0); right.location=(.24*o2,-.05*o2,0); back.location=(0,-.02*o2,.0); heart.location=(0,0,0); front.rotation_euler.y=0
    for a_,b_,k in rods:
        shown=o_>.02 and t>=133
        for q in (a_,b_): q.hide_render=not shown
        if k=='y':
            L=.50*o2+.02; a_.scale.y=L*.52; a_.location.y=.03-L*.26; b_.scale.y=L; b_.location.y=.0-L*.5
        else:
            L=.24*o2+.06; x_=a_['x'] if 'x' in a_ else a_.location.x; a_['x']=x_
            for q,m_ in ((a_,.55),(b_,1.)): q.rotation_euler.z=math.pi/2; q.scale.y=L*m_; q.location.x=x_+k*L*m_*.5
    for i,g_ in enumerate(rotors):
        # the middle one drives, its neighbours answer; in the loop each moves on by exactly one spoke
        d=1 if i%2 else -1; g_.rotation_euler.y=d*(TURN_AT(t)+ph*math.pi/3); g_.location.y=.052*(1-ease(t,223,237)*(1-ease(t,CLOSE,CLOSE+16)))-.12*o_*(1+.25*(i==1))
    on=ease(t,142,166); dim=1-.42*away; k=(1+.07*wave*(ph>0))*(1-.30*cl)
    knob(GLOW,'Emission Strength',7.5*on*dim*k*(1+.5*ease(t,221,241)*(1-ease(t,245,277)))); SPILL.inputs[1].default_value=(.5+1.5*ease(t,221,243)*(1-cl))*on*dim*k; SL.energy=2.2*on*dim*(1-min(1,o_*1.6))
    for i,l_ in enumerate(blues): l_.energy=7*ease(t,64+i*2,82+i*2)*(1-ease(t,86,102))
    RIM.energy=8*(1+.5*ease(t,58,82))*(1-ease(t,98,134))
    for l_,p in lamps[:5]: l_.energy=p*(1-.45*away)*(1-.42*ease(t,132,168))
    for pw,p in CARDS: pw.inputs[1].default_value=p*(1-.45*away)*(1+.35*ease(t,92,112)-.45*ease(t,150,186))
    # a soft light crosses the finished letter once while it is held, and again in each turn of the loop
    s_=ease(t,170,221) if t<LOOP else ph; amt=math.sin(math.pi*s_)**2; SWEEP.location.x=-3.4+6.8*s_; SWEEP.data.energy=(150 if t<LOOP else 80)*amt; SWEEP.rotation_euler=(Vector((SWEEP.location.x*.15,0,.9))-SWEEP.location).to_track_quat('-Z','Y').to_euler()
    for k_ in TEXES: k_.inputs[1].default_value=.80*(1-.40*away)*(.25+.75*ease(t,138,166))
def TURN_AT(t):
    # speeds up, then runs on evenly at the speed the loop keeps: a sixth of a turn in 75 units
    v=math.pi/3/75; a=max(0,t-225); return v*(a+2.2*26*(1-math.exp(-a/26)))

SW=bpy.data.lights.new('sweep','AREA'); SW.shape='RECTANGLE'; SW.size=.5; SW.size_y=3.6; SW.energy=0; SW.color=(1,.985,.965); SWEEP=bpy.data.objects.new('sweep',SW); sc.collection.objects.link(SWEEP); SWEEP.location=(-3.4,-4.6,2.2); SWEEP.visible_camera=False
frames=[int(v) for v in FR.split(',')] if ':' not in FR else list(range(*[int(v) for v in FR.split(':')]))
# The film passes quickly over the smooth chrome letter, and over the wait before it opens: (from, to, frames it takes), easing in and out of the faster pace.
FAST=((122,168,26),(200,246,28))
def scene_frame(m):
    saved=0
    for a,b,k in FAST:
        if m<=a-saved: break
        if m<a-saved+k: u=(m-a+saved)/k; return a+k*u+(b-a-k)*u*u*(3-2*u)
        saved+=b-a-k
    return m+saved
for m_ in frames:
    path=os.path.join(OUT,f'{m_:03d}.png'); n=scene_frame(m_)
    if os.path.exists(path): continue
    t=min(LOOP,n/1.2); ph=0 if n<=LAST else ((n-LAST)%90)/90
    liquid_at(t); camera_at(t); bpy.context.view_layer.update(); emblem_at(t,ph); water_at(t,n); bpy.context.view_layer.update()
    CARDS[2][0].inputs[1].default_value=CARDS[2][1]*(1-.85*ease(t,CLOSE,CLOSE+32))
    for l_,p_ in MIRROR: l_.energy=p_*ease(t,CLOSE+4,CLOSE+32)
    f_=1-.62*ease(t,CLOSE,CLOSE+34); knob(FL,'Specular IOR Level',.5*f_); knob(FL,'Coat Weight',.35*f_)
    # the floor gives up its grey glow at the end, so the picture sinks into the page
    knob(FL,'Base Color',tuple(c*(1-.7*ease(t,CLOSE,CLOSE+34)) for c in (.010,.0105,.012))+(1,))
    if LIP:   # only the front bar on nothing: the page lays it over the websites while they come out from behind it
        sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'
        for o in sc.objects:
            if o.type in ('MESH','CURVE') and o.parent is not front: o.visible_camera=False
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
