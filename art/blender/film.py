"""The opening film. Liquid titanium gathers, answers a magnet, rises in peaks that grow into the strokes of the Nuvora N, hardens from one corner to the other, opens its diagonal on a hinge, lets the seven websites out (they are links on the page, not part of this film) and closes. The pool it came from stays under it the whole time.
   blender -b -P film.py -- <out dir> <wide|mid> <first:last:step or 1,2,3> <samples> <width> [lip]       30 a second
   Frames 0 to 239 are the film, 240 to 479 a loop of the finished scene, in which only the pool and the light move. wide is 7:3, for screens on their side. mid is 7:5, for upright ones, and has a camera of its own: it stands further back while the liquid is wide, and comes closer for the inside of the letter.
   The liquid is shaped in code (moving height fields and distance fields), it is not a fluid simulation."""
import bpy, bmesh, sys, json, math, os, random
import numpy as np, openvdb
from mathutils import Matrix, Vector, Euler, Quaternion
OUT,KIND,FR,SPP,W,*MORE=sys.argv[sys.argv.index('--')+1:]; LIP='lip' in MORE;  OUT=os.path.abspath(OUT); W=int(W); MID=KIND=='mid'; H=round(W*(5/7 if MID else 3/7)/2)*2; HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'../../src/')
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

FILM=240; LOOP=240      # pictures in the film and in the loop
OPEN=4.50; SHUT=6.38    # seconds: when the diagonal starts to open, and when it starts to close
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
def hardening(m):
    """The liquid skin turns from mirror to satin and then to the titanium under it, along a front that runs from the upper left corner to the lower right one. The pool stays liquid."""
    n=m.node_tree.nodes; l=m.node_tree.links; p=n['Principled BSDF']; g=n.new('ShaderNodeNewGeometry'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],sp.inputs[0])
    def math_(op,a,b=None,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q.outputs[0]
    def ramp(v,a,b,lo=0,hi=1):
        q=n.new('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'; l.new(v,q.inputs[0])
        for i,k in enumerate((a,b,lo,hi)): q.inputs[i+1].default_value=k
        return q.outputs[0]
    tx=n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=3.1; tx.inputs['Detail'].default_value=3; l.new(g.outputs['Position'],tx.inputs[0])
    along=math_('MULTIPLY',math_('ADD',math_('SUBTRACT',sp.outputs[0],sp.outputs[2]),2.72),1/3.67); rough_=math_('MULTIPLY_ADD',tx.outputs[0],.22,-.11)
    pos=math_('ADD',along,rough_); front_=n.new('ShaderNodeValue'); front_.outputs[0].default_value=-1; gone_=math_('SUBTRACT',front_.outputs[0],pos)
    ax_=math_('ABSOLUTE',sp.outputs[0]); ay_=math_('ABSOLUTE',sp.outputs[1]); wavy=math_('MULTIPLY_ADD',tx.outputs[0],.16,-.08)
    letter=math_('MULTIPLY',math_('MULTIPLY',ramp(ax_,1.03,1.10,1,0),ramp(ay_,.27,.34,1,0)),ramp(math_('ADD',sp.outputs[2],wavy),.085,.20))
    satin=math_('MULTIPLY',ramp(gone_,-.16,.0),letter); l.new(math_('MULTIPLY_ADD',satin,.20,.055),p.inputs['Roughness'])
    t=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader'); l.new(math_('MULTIPLY',ramp(gone_,-.02,.07),letter),mx.inputs[0]); l.new(p.outputs[0],mx.inputs[1]); l.new(t.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0]); return front_
HARD=hardening(LIQ); DROP=mat('drop',(.56,.555,.545),1,.05)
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
SLIT=mat('slit',(0,0,0),0,.5,BLUE,0)
def seam_light(m):
    """The slit lights up as the hardening front passes it, and one brighter point can travel along it."""
    n=m.node_tree.nodes; l=m.node_tree.links; g=n.new('ShaderNodeNewGeometry'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],sp.inputs[0])
    def math_(op,a,b,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q
    al=math_('MULTIPLY',math_('ADD',math_('SUBTRACT',sp.outputs[0],sp.outputs[2]).outputs[0],2.72).outputs[0],1/3.67).outputs[0]
    lit=n.new('ShaderNodeMapRange'); lit.interpolation_type='SMOOTHSTEP'; l.new(al,lit.inputs[0]); lit.inputs[3].default_value=1; lit.inputs[4].default_value=0
    off=math_('SUBTRACT',al,-1); sq=math_('MULTIPLY',off.outputs[0],off.outputs[0]); ex=math_('EXPONENT',math_('MULTIPLY',sq.outputs[0],-1/(.06*.06)).outputs[0],None); point=math_('MULTIPLY',ex.outputs[0],0)
    power=math_('MULTIPLY',math_('ADD',lit.outputs[0],point.outputs[0]).outputs[0],7.5); l.new(power.outputs[0],n['Principled BSDF'].inputs['Emission Strength'])
    def set_(front,strength,at,extra): lit.inputs[1].default_value=front-.10; lit.inputs[2].default_value=front+.02; power.inputs[1].default_value=strength; off.inputs[1].default_value=at; point.inputs[1].default_value=extra
    return set_
SEAM=seam_light(SLIT)
slit=obj('slit',c,SLIT); slit.parent=back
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

SHOW=[]
for m_ in (FRONT,FOLD,BACK,SIDE,RSIDE,SLIT):   # the titanium is only there behind the hardening front, or it would show where the liquid has not filled its shape yet
    n=m_.node_tree.nodes; l=m_.node_tree.links; o_=n['Material Output']; was=o_.inputs[0].links[0].from_socket; g=n.new('ShaderNodeNewGeometry'); tx=n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=3.1; tx.inputs['Detail'].default_value=3; l.new(g.outputs['Position'],tx.inputs[0])
    dt=n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; dt.inputs[1].default_value=(1/3.67,0,-1/3.67); l.new(g.outputs['Position'],dt.inputs[0]); a1_=n.new('ShaderNodeMath'); a1_.operation='MULTIPLY_ADD'; a1_.inputs[1].default_value=.22; a1_.inputs[2].default_value=2.72/3.67-.11-.05; l.new(tx.outputs[0],a1_.inputs[0])
    a2_=n.new('ShaderNodeMath'); l.new(dt.outputs['Value'],a2_.inputs[0]); l.new(a1_.outputs[0],a2_.inputs[1]); v_=n.new('ShaderNodeValue'); v_.outputs[0].default_value=3; a3_=n.new('ShaderNodeMath'); a3_.operation='LESS_THAN'; l.new(a2_.outputs[0],a3_.inputs[0]); l.new(v_.outputs[0],a3_.inputs[1])
    t_=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader'); l.new(a3_.outputs[0],mx.inputs[0]); l.new(t_.outputs[0],mx.inputs[1]); l.new(was,mx.inputs[2]); l.new(mx.outputs[0],o_.inputs[0]); SHOW.append(v_)

# ---------- what is inside: a dark tray under the diagonal, three wheels of a movement, the barrels of the hinge
core=[]; GUN=mat('gun',(.10,.102,.11),1,.38); RACE=mat('race',(.20,.20,.205),1,.30); TRAY=brushed('tray',(.115,.117,.125),.36,-math.pi/4); BRASS=mat('brass',(.50,.36,.20),1,.24)
for poly,k,(cx,cz) in ((OUTLINES[0],.86,P(268,640)),(OUTLINES[4],.86,P(817,430))): core.append(plate('chassis',[(cx+(x-cx)*k,cz+(z-cz)*k) for x,z in poly],.0,.10,INK,.008,3))
al_=np.array(P(912,742))-np.array(P(385,192)); al_/=np.linalg.norm(al_); ac_=np.array((al_[1],-al_[0]))      # along the band, and across it from the hinge to the free edge
if ac_[0]>0: ac_=-ac_
hinge=np.array(P(385,192)); at_band=lambda u,v:tuple(hinge+al_*u+ac_*v)
core.append(plate('tray',[at_band(*q) for q in ((.16,.035),(1.84,.035),(1.80,.30),(1.70,.43),(.24,.43),(.10,.30))],-.052,.01,TRAY,.010,3))
for v in (.05,.408): core.append(tube('rail',[(at_band(.27,v)[0],-.060,at_band(.27,v)[1]),(at_band(1.67,v)[0],-.060,at_band(1.67,v)[1])],.0065,STEEL))
rotors=[]
for u,r in ((.52,.130),(.95,.165),(1.38,.130)):
    cx,cz=at_band(u,.225); parts=[disc('gear',r,.028,GUN,(0,-.074,0),r*.74,36),disc('race',r*.70,.020,RACE,(0,-.080,0),r*.58),disc('hub',r*.26,.050,BRASS if u==.95 else STEEL,(0,-.085,0),r*.10,0,48)]
    for k in range(5): a=2*math.pi*k/5; parts.append(tube('spoke',[(r*.20*math.cos(a),-.080,r*.20*math.sin(a)),(r*.62*math.cos(a),-.080,r*.62*math.sin(a))],.0075,STEEL))
    g=group('rotor',parts); g.location=(cx,0,cz); rotors.append(g)
for u in (.30,.735,1.165,1.62):
    for v in (.085,.365): cx,cz=at_band(u,v); core.append(disc('screw',.016,.016,STEEL,(cx,-.060,cz),0,0,28))
for u in (.22,.95,1.68):   # hinge barrels, lying along the band's upper edge
    p0,p1=at_band(u-.07,.012),at_band(u+.07,.012); core.append(tube('barrel',[(p0[0],-.050,p0[1]),(p1[0],-.050,p1[1])],.019,STEEL))
rods=[]
for x,y,k in ((330,600,-1),(330,800,-1),(742,300,1),(742,480,1)):   # guides of the two legs, sideways
    cx,cz=P(x,y); a_=disc('sleeve',.030,1,STEEL,(cx,.06,cz),.020,0,40); b_=disc('piston',.017,1,CHROME,(cx,.06,cz),0,0,40); rods.append((a_,b_,k))
heart=group('core',core+rotors+[o for a,b,_ in rods for o in (a,b)])
emblem=group('emblem',[left,front,back,right,heart])

# ---------- the liquid: one distance field for the pool, the droplets, the peaks and the rising letter, so everything that touches flows together
VX=.0095; ax=np.arange(-1.95,1.95,VX,dtype=np.float32); ay=np.arange(-1.12,1.12,VX,dtype=np.float32); az=np.arange(-.03,2.04,VX,dtype=np.float32); VS=np.array([ax[1]-ax[0],ay[1]-ay[0],az[1]-az[0]],np.float32)
Xg=ax[:,None,None]; Yg=ay[None,:,None]; Zg=az[None,None,:]; gx,gy=np.meshgrid(ax,ay,indexing='ij')
xx,zz=np.meshgrid(ax,az,indexing='ij')
def soften(a,n):
    for _ in range(3):
        for axis in (0,1):
            pad=[(n+(i==axis)*0,n) if i==axis else (0,0) for i in range(2)]; c_=np.cumsum(np.pad(a,pad,mode='edge'),axis,dtype=np.float64); c_=np.insert(c_,0,0,axis); a=((np.take(c_,range(2*n+1,c_.shape[axis]),axis)-np.take(c_,range(0,c_.shape[axis]-2*n-1),axis))/(2*n+1)).astype(np.float32)
    return a
def smin(a,b,k): k=k*1.5; h_=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h_*h_*h_*k/6   # smooth to the second order, or reflections crease
def box(x0,x1,y0,y1,z0,z1):
    s=[]
    for a_,lo,hi in ((ax,x0,x1),(ay,y0,y1),(az,z0,z1)): i0,i1=np.searchsorted(a_,(lo,hi)); s.append(slice(int(i0),max(int(i1),int(i0)+1)))
    return tuple(s)
def near(cx,cyy,cz,r): return box(cx-r,cx+r,cyy-r,cyy+r,cz-r,cz+r)
def join(f,s,d,k): f[s]=smin(f[s],d.astype(np.float32),k)
def turn(s,k,phase=0): return math.sin(2*math.pi*k*s/8+phase)   # everything that never stops comes back to where it was after 8 seconds, so the loop has no seam

# The outline of the pool, as soft blobs (x, y, half width, half depth, weight) in four states: at the start, drawn together by the magnet, under the finished letter, at rest. One side is heavier than the other in all of them.
POOL=[np.array(q,float) for q in (
 [(.46,.00,.52,.36,1.0),(-.18,.10,.42,.27,.90),(-.66,-.03,.32,.20,.80),(.94,-.20,.24,.18,.62),(.16,-.36,.30,.16,.55),(-1.02,.16,.20,.13,.62),(.74,.36,.26,.17,.50),(-.42,.36,.22,.13,.42),(-.42,-.33,.18,.11,.40)],
 [(.40,.00,.50,.34,1.0),(-.14,.07,.44,.28,.95),(-.58,-.01,.34,.23,.85),(.80,-.14,.26,.19,.60),(.13,-.29,.30,.17,.50),(-.84,.10,.20,.14,.55),(.62,.28,.27,.18,.45),(-.36,.28,.24,.15,.38),(-.36,-.27,.20,.12,.36)],
 [(.56,.02,.50,.31,1.0),(-.12,.05,.48,.27,.90),(-.72,.02,.40,.28,.95),(1.10,-.13,.27,.16,.74),(.22,-.33,.40,.14,.55),(-1.22,.13,.24,.12,.66),(.80,.31,.36,.14,.46),(-.46,.31,.32,.13,.42),(-.66,-.32,.30,.12,.52)],
 [(.56,.02,.48,.28,1.0),(-.12,.04,.48,.24,.88),(-.72,.01,.38,.25,.95),(1.06,-.11,.24,.14,.70),(.26,-.27,.38,.13,.52),(-1.16,.08,.22,.11,.62),(.74,.25,.36,.13,.42),(-.44,.25,.32,.12,.40),(-.62,-.25,.28,.11,.48)])]
# x, y, size, when it sets off, when it lands: a few heavy ones, some small ones, none alike
drops=[(1.56,-.44,.170,-.95,.42),(-1.52,-.20,.120,-.60,.66),(1.42,.46,.075,-.40,.80),(-.86,-.72,.085,-.35,.92),(.62,-.86,.055,-.10,1.02),(-1.30,.56,.045,.0,1.12)]
loose=[(-1.06,-.44,.026,.10),(.98,-.55,.030,.16),(-.30,-.62,.020,.07),(.34,.60,.024,.12),(1.26,-.02,.021,.08)]   # tiny ones that tremble, lift off the floor and are drawn in
def landing(x,y): m=math.hypot(x/1.0,y/.44); return x/m*.94,y/m*.94
EV=[(*landing(x,y),min(.050,.30*r),t1) for x,y,r,t0,t1 in drops]           # rings: x, y, height, second
EV+=[(-.70,0,.030,3.05),(.70,0,.032,3.20),(.05,0,.020,3.32),(-.90,-.05,.020,3.98),(.92,-.05,.024,4.12),(-.45,-.06,.016,4.25)]   # the letter lands on its feet, the last runs come down
EV+=[(-.72,0,.018,OPEN+.10),(.72,0,.018,OPEN+.10),(.62,-.12,.026,OPEN+.32)]+[(-.15+.1*(i%3),-.26,.012,5.28+.12*i) for i in range(7)]   # the letter opens, a website leaves
EV+=[(.62,-.12,.018,SHUT+.35),(0,-.02,.026,SHUT+.72)]                    # and shuts
CALM=[(-1.0,-.05,.0065,1.2),(.98,-.08,.0075,4.1),(.1,-.12,.0045,6.0)]     # small rings in the loop: x, y, height, second of the loop
def rings(s,ph):
    z=np.zeros_like(gx)
    def ring(x,y,h,a,life):
        rr=np.sqrt((gx-x)**2+((gy-y)*1.2)**2); front_=.85*a; return h*math.exp(-a/life)*(min(1,a/.10))*np.cos((rr-front_)*19)*np.exp(-((rr-front_*.86)/(.13+.16*a))**2)
    for x,y,h,t0 in EV:
        a=s-t0
        if 0<a<2.2: z+=ring(x,y,h,a,.50)*(1-float(ease(s,7.5,8.0)))
    if ph is not None:
        for x,y,h,t0 in CALM:
            a=ph*8-t0
            if 0<a<2: z+=ring(x,y,h*1.4,a,.65)*(1-float(ease(a,1.5,2)))
    return z
def footprint(s):
    e1,e2,e3=ease(s,.70,1.45),ease(s,2.15,3.35),ease(s,3.9,5.0); q=POOL[0]+(POOL[1]-POOL[0])*e1; q=q+(POOL[2]-q)*e2; q=q+(POOL[3]-q)*e3; live=1-.62*e3
    F=np.full_like(gx,-.44); sx=gx+.030*np.sin(gy*7+1.3+.5*turn(s,2)); sy=gy+.022*np.sin(gx*5.3+.7+.6*turn(s,1,1))
    for i,(x,y,rx,ry,a) in enumerate(q):
        x+=.030*live*turn(s,2+i%2,i*1.9); y+=.018*live*turn(s,1+i%3,i*2.3); a*=1+.07*live*turn(s,2+i%3,i)
        F+=a*np.exp(-((sx-x)/rx)**2-((sy-y)/ry)**2)
    for x,y,r,t0,t1 in drops:   # the edge reaches out for what is coming
        k=ease(s,t1-.42,t1-.05)*(1-ease(s,t1+.06,t1+.50))
        if k>0: hx,hy=landing(x,y); F+=.75*k*np.exp(-((gx-hx*1.03)**2+(gy-hy*1.03)**2)/(.09+.5*r)**2)
        w=s-t1                  # and swells where it took it in
        if 0<w<1.0: hx,hy=landing(x,y); F+=2.2*r*math.exp(-w/.30)*math.sin(min(w*9,math.pi*3))*np.exp(-((gx-hx*.95)**2+(gy-hy*.95)**2)/.05)
    Fx,Fy=np.gradient(F,VS[0],VS[1]); d=np.clip(-F/np.sqrt(Fx*Fx+Fy*Fy+.10*F*F+.02),-1,1)
    # that is exact at the edge but wrinkles further in, so away from it the true distance takes over
    q=F[::3,::3]>0; hx_,hy_=gx[::3,0],gy[0,::3]; far=lambda m:np.sqrt(np.min((hx_[:,None]-hx_[None,:])[:,:,None]**2+np.min(np.where(m,0,99)[:,None,:]+((hy_[:,None]-hy_[None,:])**2)[None],2)[None],1))
    e=soften((far(~q)*-1+far(q)).astype(np.float32),3); ux=np.clip((ax-hx_[0])/(3*VS[0]),0,len(hx_)-1.001); uy=np.clip((ay-hy_[0])/(3*VS[1]),0,len(hy_)-1.001); i,j=ux.astype(int),uy.astype(int); fx,fy=(ux-i)[:,None],(uy-j)[None]
    e=(e[i][:,j]*(1-fy)+e[i][:,j+1]*fy)*(1-fx)+(e[i+1][:,j]*(1-fy)+e[i+1][:,j+1]*fy)*fx; w=smooth((np.abs(e)-.02)/.07); return soften((d*(1-w)+e*w).astype(np.float32),2)
MAG=lambda s:ease(s,.80,1.55)*(1-ease(s,2.35,3.0))

# The peaks. Every one of them is already part of a stroke of the letter: x, y, lean, height as a peak, girth | x, y, girth as a strand of the stroke | how late it is
UP=[(-.74,.00,-.12,.72,.225, -.80,.05,.115,.00),(-.46,.07,.03,.46,.170, -.55,.07,.105,.05),(-.91,.04,-.20,.15,.105, -.69,.09,.095,.03),(-.60,-.13,-.04,.26,.110, -.70,.00,.080,.08),
    (.73,.01,.12,.78,.230, .80,.06,.118,.10),(.50,.08,-.05,.42,.160, .55,.07,.108,.16),(.91,.03,.20,.16,.105, .68,.10,.095,.12),(.64,-.14,.05,.24,.110, .69,.01,.080,.18)]
DI=[(.10,-.04,-.46,.88,.230, -.085,-.06,.110,.00),(.31,.03,-.36,.54,.175, .095,-.05,.110,.05),(-.16,.03,-.22,.40,.150, .005,-.01,.100,.10),(.24,-.14,-.40,.25,.105, .0,-.10,.075,.14)]
small=[(-.30,-.07,.20,.100),(.0,.12,.20,.095),(-.34,.15,.15,.085),(.44,-.08,.20,.095),(.82,.14,.15,.080),(-.80,.14,.15,.080),(-.08,-.14,.13,.075)]
B0=np.array((.80,.06)); D0=np.array((-.70,1.60))-B0; LD=float(np.linalg.norm(D0)); D0/=LD; N0=np.array((D0[1],-D0[0]))   # the diagonal, from its foot to the upper left corner, and the direction across it
SLABS={'l':[(0,-.05,.17),(1,-.135,.12)],'d':[(2,-.19,-.055),(3,-.045,.10)],'r':[(4,-.045,.17)]}
FLAT={i:poly_dist(OUTLINES[i],xx,zz).astype(np.float32) for i in range(5)}
AREA={k:(min(min(p[0] for p in OUTLINES[i]) for i,_,_ in v),max(max(p[0] for p in OUTLINES[i]) for i,_,_ in v)) for k,v in SLABS.items()}
def moved(i,dx):
    if abs(dx)<1e-5: return FLAT[i]
    u=dx/VS[0]; k=math.floor(u); u-=k; return np.roll(FLAT[i],k,0)*(1-u)+np.roll(FLAT[i],k+1,0)*u
def strand(M,o,b,d,L,rb,rt,pw,s,ph_,flow,k,bend=0,scale=.88):
    """A tapering cord from b along d. M is the field of its stroke, o where that field starts."""
    b=np.array(b,float); d=np.array(d,float); d/=np.linalg.norm(d); e=b+d*L; m=rb+.16+abs(bend)*L; s_=box(min(b[0],e[0])-m,max(b[0],e[0])+m,min(b[1],e[1])-m,max(b[1],e[1])+m,min(b[2],e[2])-m,max(b[2],e[2])+m)
    s_=(slice(max(s_[0].start,o),min(s_[0].stop,o+M.shape[0])),s_[1],s_[2]); px,py,pz=Xg[s_[0]]-b[0],Yg[:,s_[1]]-b[1],Zg[:,:,s_[2]]-b[2]
    h=np.clip((px*d[0]+py*d[1]+pz*d[2])/max(L,.02),0,1); r=rt+(rb-rt)*(1-h)**pw
    if flow: r=r*(1+.13*flow*np.sin(h*L*8.5-s*13+ph_)*(1-.4*h))
    sway=.030*flow*np.sin(h*L*4.2-s*5+ph_*1.7); cv=bend*L*h*h
    dd=(np.sqrt((px-h*L*d[0]-sway*d[2]-cv)**2+(py-h*L*d[1]-.6*sway)**2+(pz-h*L*d[2]+sway*d[0])**2)-r)*scale
    t_=(slice(s_[0].start-o,s_[0].stop-o),s_[1],s_[2]); M[t_]=smin(M[t_],dd.astype(np.float32),k)
def legs(s): return .050*(ease(s,OPEN+.06,OPEN+.55)-ease(s,SHUT+.22,SHUT+.72))
def swing(s): return ease(s,OPEN+.14,OPEN+.74)-ease(s,SHUT,SHUT+.66)
def liquid_at(s,ph):
    mag=MAG(s); e2=ease(s,2.15,3.35); rest_=ease(s,3.9,5.0); stand=ease(s,2.3,3.2); d2=footprint(s)
    inside=smooth(-d2/.34); full=smooth(-d2/.60)
    # --- the pool: a rounded lip wider than its foot, like mercury, slow swells under the skin, rings from everything that happened
    swell=.020*np.sin(gx*2.1+gy*1.7-2*math.pi*2*s/8)+.011*np.sin(gx*3.7-gy*3.1+2*math.pi*3*s/8+1)+.003*np.sin(gx*6.3+gy*4.4-2*math.pi*5*s/8+2)
    z=swell*(1-.62*rest_)+rings(s,ph)
    if mag>0: z=z+mag*.008*np.maximum(0,np.sin(gx*21+3*np.sin(gy*5)+s*3)*np.sin(gy*24+2*np.sin(gx*6)-s*2))**2*full   # the skin starts to stipple
    fold=1-np.abs(np.sin(gx*2.6+1.1*np.sin(gy*4+.8*turn(s,2))+.7*turn(s,1))); busy=stand*(1-.55*rest_); z=z+busy*(.060*fold**2.2-.012)*(.35+.65*smooth((np.abs(gx)-.2)/.8))
    T=.185+.012*ease(s,.2,1.0)-.062*e2-.006*rest_; heavy=.040*(1-e2)*np.exp(-((gx-.45)**2/.30+gy**2/.10))
    dome=mag*(.17*np.exp(-(gx/.70)**2-(gy/.24)**2)+.09*np.exp(-((np.abs(gx)-.70)/.22)**2-(gy/.20)**2))
    top=T+inside*z+full*.045*(1-e2)+heavy*full+dome*full; top=top*(1-e2*(.50+.12*np.sin(gx*3.3+gy*5+1.0*turn(s,1)))*(1-smooth(-d2/.24))); R=.080-.034*e2-.010*rest_; half=np.maximum(top,.02)*.5; Rm=np.minimum(half,R); foot=.014
    lip=.20-.07*e2; qe=((d2+lip)/lip*Rm)[:,:,None]; qz=np.abs(Zg-half[:,:,None]+foot)-(half-Rm)[:,:,None]
    f=(np.sqrt(np.maximum(qe,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qe,qz),0)-Rm[:,:,None]).astype(np.float32); f=np.maximum(f,-.4)
    # --- droplets: drawn in slowly, then faster. The two reach for each other, a neck forms, thickens and is swallowed
    for i,(x,y,r,t0,t1) in enumerate(drops):
        if s>=t1+.10: continue
        k=min(1,max(0,(s-t0)/(t1-t0)))**2.6; hx,hy=landing(x,y); x_,y_=x+(hx*.93-x)*k,y+(hy*.93-y)*k; near_=ease(s,t1-.35,t1); st=1+.55*near_*(1-.4*ease(s,t1,t1+.1)); n_=math.hypot(x-hx,y-hy); ca,sa=(x-hx)/n_,(y-hy)/n_
        r_=r*(1-.5*ease(s,t1-.02,t1+.10)); tr=.05*math.sin(s*21+i*2)*(.06/r)**.5; q=near(x_,y_,r_*.7,r_*3.4); u=(Xg[q[0]]-x_)*ca+(Yg[:,q[1]]-y_)*sa; v=-(Xg[q[0]]-x_)*sa+(Yg[:,q[1]]-y_)*ca
        lob=1-.30*near_*np.clip(-u/(r_*1.6),-1,1); flat=.70-.9*max(0,r-.06)+tr
        join(f,q,(np.sqrt((u/st/(1+tr))**2+(v*lob/(1-.5*tr))**2+((Zg[:,:,q[2]]-r_*flat*.90)/flat)**2)-r_)*.80,.05+.55*r)
    for i,(x,y,r,h) in enumerate(loose):
        if s>1.75: break
        up=ease(s,.95+.03*i,1.40+.03*i); go=ease(s,1.30+.03*i,1.74)**1.6; x_=x*(1-.55*go)+.006*math.sin(s*31+i); y_=y*(1-.75*go)+.006*math.sin(s*27+2*i); zc=r*.8+h*up+.22*go; st=1+.35*up; r=r*(1-.6*go); q=near(x_,y_,zc,r*3.2)
        join(f,q,np.sqrt((Xg[q[0]]-x_)**2+(Yg[:,q[1]]-y_)**2+((Zg[:,:,q[2]]-zc)/st)**2)-r,.03)
    base=T-.05
    # --- what the splashes leave behind: a few beads that stay beside the pool
    if s>3.7:
        for i,(x,y,r) in enumerate(LEFTOVER):
            g=ease(s,3.72+.09*i,3.98+.09*i); r_=r*g
            if g>.05: q=near(x,y,r_*.7,r_*3); join(f,q,np.sqrt((Xg[q[0]]-x)**2+(Yg[:,q[1]]-y)**2+((Zg[:,:,q[2]]-r_*.70)/.80)**2)-r_,.03)
    # --- peaks that stay peaks and are drawn into the feet of the letter
    if 1.0<s<3.0:
        for i,(x,y,L,r) in enumerate(small):
            g=ease(s,1.20+.04*(i%5),1.75+.04*(i%5)); out_=ease(s,2.25+.04*(i%4),2.95); a=g*(1-out_)
            if a>.02: tx=(-.69 if x<-.15 else .72) if y>-.18 else x; strand(f,0,(x+(tx-x)*out_,y*(1-.6*out_),base+.04),(.25*x+.05*turn(s,6,i),.5*y,1),L*a*(1+.22*math.sin(s*7.4-x*2.4)),r*(.6+.4*a),.014,1.35,s,i,0,.13)
    # --- the strokes. Each peak grows on into a strand, the strands of a stroke swell into one, and the stroke tightens into its exact form from the foot upward. The middle stays open all the way.
    if 1.1<s<4.15 or s>=4.15:
        dx=legs(s); late=s>=4.15
        for key in 'ldr':
            x0,x1=AREA[key]; o0,o1=np.searchsorted(ax,(x0-.42,x1+.42) if not late else (x0-.24,x1+.24)); zt=len(az) if not late else int(np.searchsorted(az,.30)); shape=(o1-o0,len(ay),zt); M=np.full(shape,.35,np.float32); xs=Xg[o0:o1]; zs=Zg[:,:,:zt]
            if not late:
                full_=len(az)
                if key!='d':
                    for i,(x,y,ln,L,r,X,Y,r1,dl) in enumerate(UP):
                        if (x<0)!=(key=='l'): continue
                        g=ease(s,1.18+.5*dl,1.80+.5*dl)*(1+(.13*math.sin(s*7.4-x*2.4)+.03*math.sin(s*17+i*2))*(1-ease(s,2.2,2.6))); go=ease(s,2.02+dl,3.10+dl); mv=ease(s,2.0+dl,2.80+dl)
                        if g<=.02: continue
                        thick=ease(s,2.35+dl,3.15+dl); strand(M,o0,(x+(X-x)*mv,y+(Y-y)*mv,base*(1-mv)+.02),((ln+.09*math.sin(s*5.2-x*2))*(1-mv),.35*y*(1-mv),1),L*g*(1-go)+1.66*go*(1-.05*(i%3)),(r*(.55+.45*min(1,g)))*(1-thick)+r1*1.12*thick,.020*(1-thick)+r1*.94*thick,1.35-.95*thick,s,i*1.9,ease(s,2.1,2.5)*(1-ease(s,3.0,3.5)),.085+.02*thick,.10*ln*(1-mv))
                else:
                    for i,(x,y,ln,L,r,V,Y,r1,dl) in enumerate(DI):
                        g=ease(s,1.24+.5*dl,1.86+.5*dl)*(1+(.13*math.sin(s*7.4-x*2.4)+.03*math.sin(s*17+i*2))*(1-ease(s,2.2,2.6))); go=ease(s,2.10+dl,3.22+dl); mv=ease(s,2.05+dl,2.90+dl)
                        if g<=.02: continue
                        thick=ease(s,2.45+dl,3.25+dl); foot_=B0+N0*V; strand(M,o0,(x+(foot_[0]-x)*mv,y+(Y-y)*mv,base*(1-mv)+foot_[1]*mv),(ln*(1-mv)+D0[0]*mv,.3*y*(1-mv),(1-mv)+D0[1]*mv),L*g*(1-go)+LD*(.98-.03*i)*go,(r*(.55+.45*min(1,g)))*(1-thick)+r1*1.12*thick,.020*(1-thick)+r1*.94*thick,1.35-.95*thick,s,i*1.7+1,ease(s,2.1,2.5)*(1-ease(s,3.05,3.55)),.085+.02*thick,.10*ln*(1-mv))
                    for i,(V,Y,r1) in enumerate(((-.05,-.05,.115),(.06,-.03,.10))):   # the upper corner reaches down to meet it
                        go=ease(s,2.80+.05*i,3.24+.05*i)
                        if go>.02: st_=B0+D0*LD+N0*V; strand(M,o0,(st_[0],Y,st_[1]),(-D0[0],0,-D0[1]),.95*go,r1*(.5+.5*go),r1*.75*go+.012,1.2,s,i*2,.6*(1-ease(s,3.05,3.5)),.08)
            # the exact stroke, with edges that tighten
            r_=.105*(1-ease(s,3.02,3.72))+.016; E=np.full(shape,.35,np.float32); sh=dx if key=='r' else (-dx if key=='l' else 0); flare=(.085*ease(s,2.6,3.1)*(1-.55*rest_))*np.exp(-np.maximum(zs-.05,0)/(.10-.035*rest_))*(1+.35*np.sin(xs*9+Yg*5+1.2*turn(s,3)))
            if key=='d': flare=flare*(1-swing(s))
            for i,y0,y1 in SLABS[key]:
                h_=(y1-y0)/2+.012; q=min(r_,h_-.004); a_=moved(i,sh)[o0:o1,None,:zt]-.012+q; b_=np.abs(Yg-(y0+y1)/2)-h_+q; E=smin(E,(np.sqrt(np.maximum(a_,0)**2+np.maximum(b_,0)**2)+np.minimum(np.maximum(a_,b_),0)-q).astype(np.float32),.05*(1-ease(s,3.1,3.7))+.006)
            if late: M=np.minimum(E,.35)-flare; cut=(zs-.24)*.9; M=np.maximum(M,cut)
            else:
                at=(xs-zs+2.72)/3.67; w_=smooth((s-2.90-.50*at)/.42); M=M*(1-w_)+np.minimum(E,.35)*w_
                alive=ease(s,2.4,2.9)*(1-ease(s,3.25,3.70)); M=M-flare+alive*.013*np.sin(zs*11-s*12+2*np.sin(xs*5)+Yg*4)*(1-.5*w_)
                if s<1.3: M=M+.10*(1-ease(s,1.1,1.3))
            q=(slice(o0,o1),slice(None),slice(0,zt)); kj=.10-.055*ease(s,3.0,3.7); f[q]=smin(f[q],M.astype(np.float32),kj)
    # --- when the strokes meet, the pool answers with a few short, heavy splashes
    for (jx,jy,jh,jr,t0,n,lean) in JETS:
        u=(s-t0)/n
        if not 0<u<1: continue
        h_t=jh*4*u*(1-u)*(1.12-.24*u); q=box(jx-.4,jx+.4,jy-.35,jy+.35,-.1,h_t+.32); zz_=Zg[:,:,q[2]]; hh=np.clip(zz_/max(h_t,.05),0,1); cx=jx+lean*h_t*hh**1.7; rr_=(.026+.115*(1-hh)**2.4*min(1,h_t*4))*(1-.35*u)*min(1,h_t*6)
        join(f,q,(np.sqrt((Xg[q[0]]-cx)**2+(Yg[:,q[1]]-jy)**2+np.maximum(zz_-h_t,0)**2)-rr_)*.8,.09); zb=h_t+.02+(.09*max(0,u-.42)/.58); bx_=jx+lean*h_t*1.03; st=1+.3*math.cos(math.pi*min(1,u*1.4)); join(f,q,np.sqrt((Xg[q[0]]-bx_)**2+(Yg[:,q[1]]-jy)**2+((zz_-zb)/st)**2)-jr*min(1,u*5),.055)
    f[0]=f[-1]=1; f[:,0]=f[:,-1]=1; f[:,:,-1]=1
    gr=openvdb.FloatGrid(1.0); gr.copyFromArray(np.minimum(f,1).astype(np.float32)); p,q=gr.convertToQuads(0.0)
    old=ame[0]; m=bpy.data.meshes.new('skin'); ame[0]=m
    if len(p):
        p=p*VS+np.array([ax[0],ay[0],az[0]],np.float32); q=q[:,::-1]
        # the grid leaves faint steps on thin rims: a few passes that smooth without shrinking (Taubin)
        a_=q.ravel(); b_=np.roll(q,-1,1).ravel(); c_=np.maximum(np.bincount(a_,minlength=len(p)),1)[:,None]; p=p.astype(np.float64)
        for l_ in (.5,-.52)*4: p=p+l_*(np.stack([np.bincount(a_,p[b_,k],len(p)) for k in range(3)],1)/c_-p)
        m.vertices.add(len(p)); m.vertices.foreach_set('co',p.astype(np.float32).ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index',q.astype(np.int32).ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start',np.arange(len(q))*4); m.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); m.update(calc_edges=True)
    m.materials.append(LIQ); skin.data=m; bpy.data.meshes.remove(old)
    # --- light that comes out from under it, and lies on the floor round its edge
    under=(.30+.16*ease(s,.0,.9)+.62*mag-.10*stand)*(1+.06*turn(s,3)+.04*turn(s,5,1)); under*=1-.30*rest_; dd=np.maximum(d2[::2,::2],0); g_=(np.exp(-dd/.040)*.34+np.exp(-dd/.20)*.085)*(.55+.45*np.sin(gx[::2,::2]*1.9+1.1*turn(s,1)))*under; glow_at.data.foreach_set('value',g_.astype(np.float32).ravel()); gme.update()
LEFTOVER=[(-1.47,-.20,.038),(1.50,-.24,.046),(1.36,-.44,.022),(-1.30,-.40,.020),(1.68,.06,.018)]
JETS=[(-1.10,-.08,.30,.044,3.18,.80,-.25),(1.16,-.02,.36,.050,3.30,.86,.32),(1.00,-.26,.17,.034,3.52,.66,.15),(-1.02,.16,.20,.036,3.58,.70,-.2)]
ame=[bpy.data.meshes.new('skin')]; skin=obj('skin',ame[0],LIQ)
sm=skin.modifiers.new('s','SMOOTH'); sm.factor=.5; sm.iterations=6
gX,gY=gx[::2,::2],gy[::2,::2]; NX,NY=gX.shape; gme=bpy.data.meshes.new('glow'); wi=np.arange(NX*NY).reshape(NX,NY); wq=np.stack([wi[:-1,:-1],wi[1:,:-1],wi[1:,1:],wi[:-1,1:]],-1).reshape(-1,4)
gme.vertices.add(NX*NY); gme.vertices.foreach_set('co',np.stack([gX,gY,np.full_like(gX,.0015)],-1).astype(np.float32).ravel()); gme.loops.add(wq.size); gme.loops.foreach_set('vertex_index',wq.astype(np.int32).ravel()); gme.polygons.add(len(wq)); gme.polygons.foreach_set('loop_start',np.arange(len(wq))*4); glow_at=gme.attributes.new('glow','FLOAT','POINT'); gme.update(calc_edges=True); glow_at=gme.attributes['glow']
UNDER=bpy.data.materials.new('under'); UNDER.use_nodes=True; n=UNDER.node_tree.nodes; l=UNDER.node_tree.links; n.clear(); at_=n.new('ShaderNodeAttribute'); at_.attribute_name='glow'; e_=n.new('ShaderNodeEmission'); e_.inputs[0].default_value=(.02,.085,1,1); l.new(at_.outputs['Fac'],e_.inputs[1]); tr_=n.new('ShaderNodeBsdfTransparent'); ad=n.new('ShaderNodeAddShader'); l.new(e_.outputs[0],ad.inputs[0]); l.new(tr_.outputs[0],ad.inputs[1]); o_=n.new('ShaderNodeOutputMaterial'); l.new(ad.outputs[0],o_.inputs[0]); under_=obj('under',gme,UNDER)

# the last of the liquid runs down the finished faces: x, z where it starts, depth of that face, size, when it lets go, when it reaches the pool
RUNS=[(-.84,.98,-.052,.040,3.46,3.98),(.60,1.16,-.048,.034,3.68,4.25),(.13,.60,-.192,.036,3.62,4.12)]
def bead(r,m):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=40,v_segments=24,radius=r)
    for v in bm.verts:   # a tear: round below, drawn out above
        if v.co.z>0: k=v.co.z/r; v.co.z*=2.6; v.co.x*=1-.45*k; v.co.y*=1-.45*k
    for f_ in bm.faces: f_.smooth=True
    me=bpy.data.meshes.new('bead'); bm.to_mesh(me); bm.free(); return obj('bead',me,m)
runs=[bead(q[3],DROP) for q in RUNS]
def runs_at(s):
    for o,(x,z,y,r,t0,t1) in zip(runs,RUNS):
        u=(s-t0)/(t1-t0); o.hide_render=not 0<u<1.05
        if o.hide_render: continue
        z_=z*(1-u**1.9); fx=x if y>-.1 else x+(z-z_)*.0; k=min(1,u*6); o.location=(fx,y+.004,max(.02,z_)); o.scale=(k,.55*k,k*(.8+.9*min(1,u*1.4)))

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
only=bpy.data.collections.new('liquid only'); only.objects.link(skin); rim.light_linking.receiver_collection=only   # a thin blue line in the liquid, not on the floor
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
SL=bpy.data.lights.new('slit','AREA'); SL.shape='RECTANGLE'; SL.size=1.5; SL.size_y=.03; SL.color=(.05,.13,1); SL.energy=0; so=bpy.data.objects.new('slit',SL); sc.collection.objects.link(so); so.parent=back; so.location=(-.02,-.075,.75); so.rotation_euler=Euler((math.radians(-78),math.radians(45),0)); so.visible_camera=False
# the light inside: a strip along the free edge that grazes the tray, so the wheels stand out dark against blue
IN=bpy.data.lights.new('inner','AREA'); IN.shape='RECTANGLE'; IN.size=1.5; IN.size_y=.02; IN.color=(.05,.14,1); IN.energy=0; io=bpy.data.objects.new('inner',IN); sc.collection.objects.link(io); io.parent=back; m0=at_band(.99,.45); io.location=(m0[0],-.085,m0[1]); io.visible_camera=False
zdir=Vector((ac_[0],.10,ac_[1])).normalized(); xdir=Vector((al_[0],0,al_[1])); xdir=(xdir-zdir*xdir.dot(zdir)).normalized(); io.rotation_mode='QUATERNION'; io.rotation_quaternion=Matrix((xdir,zdir.cross(xdir),zdir)).transposed().to_quaternion()

cam=bpy.data.cameras.new('c'); C=bpy.data.objects.new('c',cam); sc.collection.objects.link(C); sc.camera=C; cam.sensor_fit='HORIZONTAL'
FRAME=.80*21/16*(.6 if MID else 1); cam.lens=36/FRAME   # 16:9 of the wide frame is what every wide screen shows
def camera_at(s):
    a1=ease(s,1.0,3.1); a2=ease(s,3.7,5.1); a3=ease(s,OPEN-.1,5.1)*(1-ease(s,SHUT+.05,7.7)); push=ease(s,-1.2,1.4)
    r=3.78-.26*push+3.34*a1+.36*a2; z=1.86-.16*push-.56*a1+.18*a2-.16*a3; lz=.12+.05*push+.63*a1; up=-.015+.093*a1+.014*a2-.018*a3
    if MID: r+=2.8*(1-ease(s,1.2,3.1))-.55*a3-.25*ease(s,3.6,4.2)*(1-ease(s,4.3,5.0)); lz+=.10*(1-a1)
    a=math.radians(-11+4*ease(s,0,2)+7*ease(s,1.6,3.9)-8*a3); look=Vector((.05*(1-a1),0,lz)); C.location=(look.x+r*math.sin(a),-r*math.cos(a),z); C.rotation_euler=(look-C.location).to_track_quat('-Z','Y').to_euler(); cam.shift_y=-up*H/W

AXIS=Vector((al_[0],0,al_[1])); PIN=Vector((hinge[0]+ac_[0]*.012,-.052,hinge[1]+ac_[1]*.012)); FACE=Vector((0,-1,0)); SIGN=1 if (Matrix.Rotation(.3,3,AXIS)@Vector((ac_[0],0,ac_[1]))).y<0 else -1
def emblem_at(s,ph):
    """ph runs from 0 to 1 through the loop; nothing may differ between its ends"""
    p_=ph or 0; wave=math.sin(2*math.pi*p_); front_=-.30+1.62*ease(s,3.32,4.10)*.5+1.62*.5*min(1,max(0,(s-3.32)/.78))
    for v_ in SHOW: v_.outputs[0].default_value=front_ if s<4.2 else 3
    HARD.outputs[0].default_value=front_ if s>3.3 else -1; hide=s<3.33
    emblem.hide_render=hide
    for ch in emblem.children_recursive: ch.hide_render=hide
    sw=swing(s); dx=legs(s); lock=ease(s,OPEN,OPEN+.16)-ease(s,SHUT+.60,SHUT+.76)
    front.matrix_basis=Matrix.Translation(FACE*.030*lock)@Matrix.Translation(PIN)@Matrix.Rotation(SIGN*math.radians(57)*sw,4,AXIS)@Matrix.Translation(-PIN)
    left.location=(-dx,0,0); right.location=(dx,0,0)
    heart.hide_render=hide or lock<=0
    for ch in heart.children_recursive: ch.hide_render=hide or lock<=0
    for a_,b_,k in rods:
        L_=dx+.06; x_=a_['x'] if 'x' in a_ else a_.location.x; a_['x']=x_
        for q,m_ in ((a_,.55),(b_,1.)): q.rotation_euler.z=math.pi/2; q.scale.y=L_*m_; q.location.x=x_+k*L_*m_*.5
    for i,g_ in enumerate(rotors): g_.rotation_euler.y=(1 if i%2 else -1)*(2.4*ease(s,OPEN,7.3))*(1 if i==1 else 1.25)
    on=ease(s,3.35,4.0); k=1+.05*wave+.03*math.sin(6*math.pi*p_)-.03*math.sin(4*math.pi*p_); dim=1-.16*ease(s,SHUT,7.9)
    pulse=(s-(SHUT+.70))/.55; SEAM(front_ if s<4.2 else 2,7.0*k*dim*(1+.35*sw),-.05+1.15*pulse if 0<pulse<1 else -9,2.2*math.sin(math.pi*pulse)**2 if 0<pulse<1 else 0)
    SPILL.inputs[1].default_value=(.55+.9*sw)*on*k*dim; SL.energy=2.2*on*k*dim*(1-sw); IN.energy=7*sw; knob(GLOW,'Emission Strength',0)
    mag=MAG(s)
    RIM.energy=1.6+4*mag
    fin=ease(s,SHUT,7.8)
    for l_,p in lamps[:5]: l_.energy=p*(1-.42*ease(s,3.25,3.95))
    for i,(pw,p) in enumerate(CARDS): pw.inputs[1].default_value=p*(1-.40*ease(s,3.3,4.0))*(1-.5*fin if i==2 else 1-.30*sw if i==1 else 1)
    # a soft light crosses the finished letter once while it is held, and again in each turn of the loop
    s_=ease(s,3.75,4.75) if ph is None else ph; amt=math.sin(math.pi*s_)**2; SWEEP.location.x=-3.4+6.8*s_; SWEEP.data.energy=(170 if ph is None else 70)*amt; SWEEP.rotation_euler=(Vector((SWEEP.location.x*.15,0,.9))-SWEEP.location).to_track_quat('-Z','Y').to_euler()
    for k_ in TEXES: k_.inputs[1].default_value=.80*(.25+.75*ease(s,3.3,4.0))

SW=bpy.data.lights.new('sweep','AREA'); SW.shape='RECTANGLE'; SW.size=.5; SW.size_y=3.6; SW.energy=0; SW.color=(1,.985,.965); SWEEP=bpy.data.objects.new('sweep',SW); sc.collection.objects.link(SWEEP); SWEEP.location=(-3.4,-4.6,2.2); SWEEP.visible_camera=False
frames=[int(v) for v in FR.split(',')] if ':' not in FR else list(range(*[int(v) for v in FR.split(':')]))
import time
for m_ in frames:
    path=os.path.join(OUT,f'{m_:03d}.png')
    if os.path.exists(path): continue
    s=m_/30; ph=None if m_<FILM else ((m_-FILM)%LOOP)/LOOP; still=8. if m_>=FILM else s; t_=time.time()
    liquid_at(s if m_<FILM else 8+ph*8,ph); camera_at(still); runs_at(still); emblem_at(still,ph); bpy.context.view_layer.update()
    f_=1-.55*ease(still,SHUT,7.8); knob(FL,'Specular IOR Level',.5*f_); knob(FL,'Coat Weight',.35*f_)
    # the floor gives up its grey glow at the end, so the picture sinks into the page
    knob(FL,'Base Color',tuple(c*(1-.7*ease(still,SHUT,7.8)) for c in (.010,.0105,.012))+(1,))
    if LIP:   # only the front bar on nothing: the page lays it over the websites while they come out from behind it
        sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'
        for o in sc.objects:
            if o.type in ('MESH','CURVE') and o.parent is not front: o.visible_camera=False
    sc.render.filepath=path; t1_=time.time(); bpy.ops.render.render(write_still=True); print('TIMES',m_,round(t1_-t_,1),round(time.time()-t1_,1),flush=True)
