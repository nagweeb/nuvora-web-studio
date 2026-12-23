"""Haircuts on a plain bust, seen from behind. Every strand is generated here.   blender -b -P hair.py -- <out dir> <style,...> <samples> <percent>"""
import bpy, sys, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils import noise
OUT,STYLES,SPP,PCT=sys.argv[sys.argv.index('--')+1:]
ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(max(0,min(1,(v-a)/(b-a))))
def mat(name,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def hairmat(root,tip,rough=.26):
    m=bpy.data.materials.new('hair'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); h=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization='COLOR'; h.inputs['Roughness'].default_value=rough; h.inputs['Radial Roughness'].default_value=.4
    for n in ('Random Color','Random Roughness'):
        if n in h.inputs: h.inputs[n].default_value=.25
    i=nt.nodes.new('ShaderNodeHairInfo'); r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*root,1); r.color_ramp.elements[1].color=(*tip,1); r.color_ramp.elements[0].position=.28; r.color_ramp.elements[1].position=.78; o=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(i.outputs['Intercept'],r.inputs[0]); nt.links.new(r.outputs[0],h.inputs['Color']); nt.links.new(h.outputs[0],o.inputs[0]); return m
def ball(loc,sc,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,location=loc,rotation=rot); o=bpy.context.object; o.scale=sc; return o
def bust():
    parts=[ball((0,0,0),(.735,.93,.93)),ball((0,.28,-.42),(.60,.62,.66)),ball((0,-.42,.05),(.66,.52,.66)),ball((0,-.02,-1.0),(.47,.50,1.25),(math.radians(-6),0,0)),ball((0,-.02,-1.62),(.66,.50,.62))]
    parts+=[ball((s*.62,-.02,-1.86),(.86,.44,.34),(0,s*math.radians(20),0)) for s in (-1,1)]+[ball((s*1.22,0,-2.16),(.46,.42,.5)) for s in (-1,1)]+[ball((0,-.04,-2.5),(1.40,.56,.86))]
    for s in (-1,1):
        parts.append(ball((s*.765,.10,-.24),(.05,.15,.235),(math.radians(-12),0,s*math.radians(-24)))); parts.append(ball((s*.745,.12,-.41),(.05,.075,.09)))
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join(); o=bpy.context.object; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.022; bpy.ops.object.modifier_apply(modifier='r')
    g=o.vertex_groups.new(name='body'); g.add([v.index for v in o.data.vertices if v.co.z<-.62],1,'REPLACE')
    for n,it,vg in (('a',12,''),('b',160,'body')):
        q=o.modifiers.new(n,'SMOOTH'); q.factor=.5; q.iterations=it; q.vertex_group=vg; bpy.ops.object.modifier_apply(modifier=n)
    bpy.ops.object.shade_smooth(); return o
def roots(n,rng,tree,ok):
    out=[]
    while len(out)<n:
        d=rng.normal(size=3); d/=np.linalg.norm(d); hit=tree.ray_cast(Vector(d)*4,-Vector(d),4)
        if hit[0] is None: continue
        p,nr=np.array(hit[0]),np.array(hit[1])
        if ok(p): out.append((p,nr))
    return out
def nape(p):  # inside the hairline: behind the ears, above a soft W at the neck
    x,y,z=p; low=-.80+.10*abs(x)/.4-.05*math.cos(x*9)
    if y>.30 and z<.32+.4*(y-.3): return False
    if abs(x)>.60 and -.50<z<-.02 and -.10<y<.34: return False
    return z>low and not (y>0 and z<-.2)
def grow(root,n,L,first,down,steps,push,wave=(0,0,0),clump=None,k=0,R=1.0):
    p=root.copy(); d=first/np.linalg.norm(first); pts=[p.copy()]; st=L/steps
    for i in range(steps):
        d=d+np.array([0,0,-1])*down; d/=np.linalg.norm(d); p=p+d*st
        t=(i+1)/steps
        if push:   # stay outside the head, the neck and the shoulders
            for c,r in (((0,0,0),(.80,1.0,1.0)),((0,-.42,.05),(.73,.59,.73)),((0,-.02,-1.05),(.50,.54,1.0)),((0,-.04,-2.45),(1.6,.60,.98))):
                q=(p-c)/np.array(r); m=np.linalg.norm(q)
                if m<R: p=np.array(c)+q/m*R*np.array(r)
        w=wave[0]*t; off=np.array([math.sin(t*wave[1]+wave[2])*w,-math.cos(t*wave[1]+wave[2])*w*.6,0]); pts.append(p+off)
    pts=np.array(pts)
    if clump is not None: tt=np.linspace(0,1,len(pts))[:,None]**1.3; pts=pts*(1-tt*k)+clump*tt*k
    return pts
def curves(name,strands,radius,m,tipr=.25):
    c=bpy.data.hair_curves.new(name); sizes=[len(s) for s in strands]; c.add_curves(sizes); P=np.concatenate(strands).astype(np.float32); c.points.foreach_set('position',P.ravel())
    ra=np.concatenate([radius*(1-(1-tipr)*np.linspace(0,1,k)**2) for k in sizes]).astype(np.float32); at=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',ra)
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); c.materials.append(m); return o
def cut(style,tree):
    g=np.random.default_rng(3); S=[]; N=lambda p,f=2.,o=0: noise.noise(Vector((p[0]*f+o,p[1]*f,p[2]*f)))
    dark=((.014,.009,.006),(.022,.014,.009)); brown=((.045,.022,.011),(.085,.043,.021)); 
    if style in ('high','low','burst'):
        z0,z1={'high':(-.02,.66),'low':(-.52,.02),'burst':(-.30,.25)}[style]; col=dark
        for p,n in roots({'high':95000,'low':95000,'burst':90000}[style],g,tree,nape):
            x,y,z=p; q=(z-z0)/(z1-z0)
            if style=='burst': ear=math.hypot((y-.12)*.95,(z+.16)*1.0)-(0 if abs(x)>.3 else 9*(.3-abs(x))); q=(ear-.42)/.42 if abs(x)>.30 else (z+.78)/.5+.35; q=min(q,1.2)
            f=ss(0,1,q); top=ss(.45,.95,z+.10*y)
            if style=='burst': top=ss(.50,.16,abs(x))*ss(-.75,.1,z)
            L=.005+.075*f*f+({'high':.20,'low':.26,'burst':.24}[style])*top
            if q<.30 and g.random()>.38+.62*ss(-.35,.30,q): continue
            if q<-.35: continue
            u=ss(.05,.80,z+.25*y); tang=np.array([0,.95,.12])*u+np.array([0,-.12,-1.])*(1-u); tang=tang-n*np.dot(tang,n); lift=.42+(.55*top if style=='high' else .30*top if style=='low' else .75*top)
            sw=np.array([N(p,4.6),N(p,4.6,7),N(p,4.6,13)])*(.25+(.75 if style!='burst' else .45)*top)+(np.array([-x*1.3,.25,.35])*top if style=='burst' else 0); S.append(grow(p,n,L*(.82+.36*g.random()),n*lift+tang*.75+sw,.02,5,False))
        return [curves('h',S,.0034,hairmat(*col,.3))]
    if style=='updo':
        B=np.array([0,-1.02,.30]); 
        for p,n in roots(42000,g,tree,nape):
            to=B-p; steps=16; pts=[]; a=p/np.linalg.norm(p); b=B/np.linalg.norm(B); w=math.acos(max(-1,min(1,a@b))); vol=.055+.05*g.random()+.035*N(p,3)
            for i in range(steps+1):
                t=i/steps*.97; d=(math.sin((1-t)*w)*a+math.sin(t*w)*b)/max(1e-4,math.sin(w)); h=tree.ray_cast(Vector(d)*4,-Vector(d),4); q=np.array(h[0]) if h[0] else d; pts.append(q+d*vol*math.sin(min(1,t*1.8)*math.pi/2))
            S.append(np.array(pts))
        bun=[]; C=np.array([0,-1.13,.34])
        for i in range(24000):   # coiled bun: strands wound round a flattened knot
            lane=g.integers(0,7); a0=g.random()*math.tau; ln=2.2+g.random()*1.6; th=(lane+.5)/7*math.pi*.54; jit=g.normal(0,.075); t=np.linspace(0,1,22); ang=a0+t*ln; tt=th+jit+(.20+.10*(lane%3))*np.sin(ang*(1+lane%2)+lane*2.3)+(t-.5)*.5; rad=.40*(1+.03*g.random()+.045*np.cos(jit*22)); bun.append(np.stack([C[0]+rad*np.sin(tt)*np.cos(ang)*1.08,C[1]-rad*np.cos(tt)*.72+.05,C[2]+rad*np.sin(tt)*np.sin(ang)],1))
        wisps=[]
        for p,n in roots(5000,g,tree,lambda p:nape(p) and p[2]<-.45 and abs(p[0])<.45):
            if g.random()<.006: wisps.append(grow(p,n,.55+.35*g.random(),n*.5+np.array([p[0]*.3,-.1,-.8]),.12,14,True,(.05,7,g.random()*6)))
        m=hairmat((.075,.034,.016),(.13,.064,.031)); return [curves('h',S,.0042,m,.8),curves('b',bun,.0040,m,.6)]+([curves('w',wisps,.0026,m)] if wisps else [])
    bal=style=='balayage'; cl=[]; base=roots(900,g,tree,nape)
    for p,n in base:
        L=(2.75 if bal else 1.95)-(.55 if not bal else .35)*max(0,p[2])*1.0+.25*g.random()-(1.0 if bal else .5)*0; L=L-.9*(1-ss(-.8,.6,p[2])); ph=g.random()*6
        t_=np.array([math.copysign(.9,p[0])*ss(0,.10,abs(p[0])),-.55 if p[1]<.45 else .15,-.15]); t_=t_-n*np.dot(t_,n); first=n*.16+t_; cl.append((p,grow(p,n,L,first,.24,34,True,(.085 if bal else .035,11 if bal else 6,ph),R=1.02+.09*g.random())))
    cp=np.array([c[0] for c in cl])
    for p,n in roots(62000,g,tree,nape):
        i=int(np.argmin(((cp-p)**2).sum(1))); c=cl[i][1]; off=p-cl[i][0]; sp=g.normal(0,.030,3); t=np.linspace(0,1,len(c))[:,None]; s=c+off*(1-.08*t)+sp*np.sin(t*2.6)*(1.0)+g.normal(0,.012,3)*t; cutat=len(c)-int(g.integers(0,6)); S.append(s[:cutat])
    return [curves('h',S,.0040,hairmat((.035,.017,.009),(.36,.20,.095),.24) if bal else hairmat((.018,.010,.006),(.040,.021,.012),.22),.5)]
def light(at,size,e,col,to=(0,0,-.3)):
    d=bpy.data.lights.new('l','AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=e; d.color=col; o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler()
for style in STYLES.split(','):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
    sc.cycles.device='GPU'; sc.cycles.samples=int(SPP); sc.cycles.use_denoising=True; sc.cycles.max_bounces=10; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0052,.0050,.0048,1)
    o=bust(); o.data.materials.clear(); o.data.materials.append(mat('bust',Base_Color=(.105,.082,.062,1),Roughness=.42,Specular_IOR_Level=.4)); me=o.data; tree=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices for p in me.polygons]); cut(style,tree)
    a=math.radians(24); D=12.5; tz=-.50; cam=bpy.data.cameras.new('c'); cam.lens=112; cam.sensor_width=36; c=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(c); sc.camera=c; c.location=(math.sin(a)*D,-math.cos(a)*D,.55); c.rotation_euler=(Vector((0,0,tz))-c.location).to_track_quat('-Z','Y').to_euler()
    light((3.4,-3.2,3.6),(1.6,1.6),430,(1,.93,.84)); light((-4.6,.4,1.5),(.9,4.5),300,(1,.80,.55)); light((3.8,3.4,1.8),(1,4.5),260,(1,.86,.68)); light((0,-7,1),(5,3),46,(1,.95,.9))
    sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1200,1500,int(PCT); sc.render.filepath=f'{OUT}/hair-{style}.png'; bpy.ops.render.render(write_still=True)
