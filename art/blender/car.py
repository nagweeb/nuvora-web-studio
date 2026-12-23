"""An original coupe, modelled from curves for this portfolio. No manufacturer's shape or badge.
   blender -b <wheel.blend> -P car.py -- <out dir> <shots> <samples> <scale %>
Metres. The nose is at x = 0 and points left; the camera looks along +y. """
import bpy, sys, math, os
import numpy as np
from mathutils import Vector, Matrix
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; SHOTS=A[1].split(','); SPP=int(A[2]); PCT=int(A[3])
sc=bpy.context.scene
wheel_src=[o for o in sc.objects if o.type=='MESH']
sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
for d in pr.devices: d.use = d.type=='HIP' and 'RX' in d.name
sc.cycles.device='GPU'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.max_bounces=8
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'

def curve(pts):
    from numpy import interp
    p=np.array(pts,float); x,y=p[:,0],p[:,1]; h=np.diff(x); s=np.diff(y)/h
    m=np.empty(len(x)); m[0],m[-1]=s[0],s[-1]
    for i in range(1,len(x)-1): m[i]=0 if s[i-1]*s[i]<=0 else 2*s[i-1]*s[i]/(s[i-1]+s[i])
    def f(q):
        q=np.clip(q,x[0],x[-1]); i=np.clip(np.searchsorted(x,q)-1,0,len(h)-1); t=(q-x[i])/h[i]
        return (1+2*t)*(1-t)**2*y[i]+t*(1-t)**2*h[i]*m[i]+t*t*(3-2*t)*y[i+1]+t*t*(t-1)*h[i]*m[i+1]
    return f
LEN=4.56; FW,RW,WR=.90,3.68,.352
top =curve([(0,.52),(.04,.60),(.15,.672),(.42,.735),(.9,.795),(1.35,.857),(1.56,.905),(1.85,1.055),(2.12,1.175),(2.4,1.245),(2.68,1.268),(3.0,1.248),(3.35,1.18),(3.7,1.082),(4.0,.99),(4.22,.94),(4.4,.93),(4.50,.925),(4.56,.88)])
shou=curve([(0,.49),(.04,.565),(.17,.652),(.45,.728),(.88,.778),(1.3,.772),(1.8,.772),(2.5,.800),(3.1,.845),(3.65,.893),(4.05,.885),(4.4,.868),(4.56,.83)])
half=curve([(0,.42),(.04,.56),(.14,.70),(.35,.82),(.7,.905),(1.0,.925),(1.5,.895),(2.2,.885),(2.9,.905),(3.4,.955),(3.75,.97),(4.1,.94),(4.4,.86),(4.52,.77),(4.56,.70)])
cab =curve([(0,0),(1.35,0),(1.62,.35),(1.9,.85),(2.15,1),(3.2,1),(3.7,.8),(4.1,.3),(4.35,0),(4.56,0)])
sill=curve([(0,.27),(.08,.20),(.3,.155),(.9,.15),(3.7,.155),(4.2,.21),(4.45,.30),(4.56,.40)])
NX,NS=560,150
def section(x):
    w,zs,zc,t,z0=half(x),shou(x),top(x),cab(x),sill(x); rise=max(zc-zs,.004)
    mix=lambda a,b:a+(b-a)*t
    p=[(w-.13,z0),(w-.055,z0+.02),(w-.022,z0+.10),(w-.028,z0+(zs-z0)*.42),(w-.040,z0+(zs-z0)*.66),(w-.016,zs-.055),(w-.004,zs-.018),(w-.018,zs+.006),
       (mix(w-.10,w-.115),zs+mix(rise*.16,.022)),(mix(w-.26,w-.185),zs+mix(rise*.42,rise*.40)),(mix(w*.52,w-.295),zs+mix(rise*.74,rise*.80)),(mix(w*.36,w-.385),zs+mix(rise*.90,rise*.945)),(mix(w*.16,.24),zc-mix(.004,.012)*min(1,rise*8)),(0,zc)]
    p=np.array(p); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T)**.6)]; d/=d[-1]
    u=np.linspace(0,1,NS); return np.stack([curve(np.c_[d,p[:,0]])(u),curve(np.c_[d,p[:,1]])(u)],1)
xs=LEN*(.5-.5*np.cos(np.linspace(0,np.pi,NX)))*.35+np.linspace(0,LEN,NX)*.65
S=np.stack([section(x) for x in xs])
V=np.concatenate([np.stack([np.repeat(xs[:,None],NS,1),-S[...,0],S[...,1]],-1),np.stack([np.repeat(xs[:,None],NS,1),S[...,0],S[...,1]],-1)[:,::-1][:,1:]],1)
def mesh(name,V,caps=True):
    r,c=V.shape[:2]; f=[(i*c+j,i*c+j+1,(i+1)*c+j+1,(i+1)*c+j) for i in range(r-1) for j in range(c-1)]
    if caps: f+= [tuple(range(c))[::-1],tuple((r-1)*c+j for j in range(c))]
    f+=[(i*c+c-1,i*c,(i+1)*c,(i+1)*c+c-1) for i in range(r-1)]
    m=bpy.data.meshes.new(name); m.from_pydata(V.reshape(-1,3).tolist(),[],f); m.update(); m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    o=bpy.data.objects.new(name,m); sc.collection.objects.link(o); return o
body=mesh('body',V)
for x in (FW,RW):
    bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=.392,depth=.62,location=(x,-.92,.352),rotation=(math.pi/2,0,0)); cut=bpy.context.object; cut.hide_render=True; cut.display_type='WIRE'
    m=bpy.data.materials.new('well') if 'well' not in bpy.data.materials else bpy.data.materials['well']; m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.004,.004,.005,1); b.inputs['Roughness'].default_value=.95; cut.data.materials.append(m)
    k=body.modifiers.new('cut','BOOLEAN'); k.object=cut; k.solver='EXACT'; k.material_mode='TRANSFER'
# ---- drawn side view (car-side.py): R glass, G seams, B lamps
def image(name):
    i=bpy.data.images.load(f'{OUT}/{name}'); i.colorspace_settings.name='Non-Color'; return i
SIDE,TRIM=image('car-side.png'),image('car-trim.png')
def side(nt,img):
    L=nt.links.new; g=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); L(g.outputs['Object'],sp.inputs[0])
    for a,k,b in (('X',1/4.7,0),('Z',1/1.4,1)):
        m=nt.nodes.new('ShaderNodeMath'); m.operation='MULTIPLY'; m.inputs[1].default_value=k; L(sp.outputs[a],m.inputs[0]); L(m.outputs[0],cb.inputs[b])
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; t.interpolation='Cubic'; t.extension='EXTEND'; L(cb.outputs[0],t.inputs[0]); c=nt.nodes.new('ShaderNodeSeparateColor'); L(t.outputs[0],c.inputs[0]); return c,t
def principled(nt,**k):
    b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    for n,v in k.items(): b.inputs[n.replace('_',' ')].default_value=v
    return b
def paint(lamps=1.0,interior=False,col=(.016,.0165,.019)):
    m=bpy.data.materials.new('paint'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; out=nt.nodes.new('ShaderNodeOutputMaterial'); c,_=side(nt,SIDE); tr,_=side(nt,TRIM)
    b=principled(nt,Base_Color=(*col,1),Metallic=.55,Roughness=.34,Coat_Weight=1.0,Coat_Roughness=.03,Coat_IOR=1.6)
    bp=nt.nodes.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.006; L(c.outputs[1],bp.inputs['Height']); L(bp.outputs['Normal'],b.inputs['Normal'])
    dark=principled(nt,Base_Color=(.001,.001,.001,1),Roughness=.9); chrome=principled(nt,Base_Color=(.62,.62,.62,1),Metallic=1.0,Roughness=.18)
    mx=lambda f,a,b:(lambda n:(L(f,n.inputs[0]),L(a,n.inputs[1]),L(b,n.inputs[2]),n.outputs[0])[-1])(nt.nodes.new('ShaderNodeMixShader'))
    half_=nt.nodes.new('ShaderNodeMath'); half_.operation='MULTIPLY'; half_.inputs[1].default_value=.92; L(c.outputs[1],half_.inputs[0])
    s=mx(half_.outputs[0],b.outputs[0],dark.outputs[0]); s=mx(tr.outputs[0],s,chrome.outputs[0])
    if interior:
        gl=nt.nodes.new('ShaderNodeBsdfTransparent'); gl.inputs[0].default_value=(.86,.9,.89,1); gloss=nt.nodes.new('ShaderNodeBsdfGlossy'); gloss.inputs['Roughness'].default_value=.01; fr=nt.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.5; g=mx(fr.outputs[0],gl.outputs[0],gloss.outputs[0])
    else: g=principled(nt,Base_Color=(.002,.002,.003,1),Roughness=.02,Specular_IOR_Level=.75).outputs[0]
    s=mx(c.outputs[0],s,g)
    e=nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value=26*lamps; sp=nt.nodes.new('ShaderNodeSeparateXYZ'); tc=nt.nodes.new('ShaderNodeTexCoord'); L(tc.outputs['Object'],sp.inputs[0]); r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='CONSTANT'; r.color_ramp.elements[0].color=(.86,.93,1,1); r.color_ramp.elements[1].position=.5; r.color_ramp.elements[1].color=(1,.012,.015,1)
    dv=nt.nodes.new('ShaderNodeMath'); dv.operation='DIVIDE'; dv.inputs[1].default_value=LEN; L(sp.outputs['X'],dv.inputs[0]); L(dv.outputs[0],r.inputs[0]); L(r.outputs[0],e.inputs[0]); L(mx(c.outputs[2],s,e.outputs[0]),out.inputs[0]); return m
def plain(name,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(principled(nt,**k).outputs[0],o.inputs[0]); return m
body.data.materials.append(paint())
# door mirror
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=(1.93,-.93,.905)); mirror=bpy.context.object; mirror.scale=(.085,.10,.052); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cube_add(size=1,location=(1.955,-.82,.862)); stalk=bpy.context.object; stalk.scale=(.05,.16,.018)
for o in (mirror,stalk):
    m=bpy.data.materials.get('trimpaint') or bpy.data.materials.new('trimpaint'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.016,.0165,.019,1); b.inputs['Metallic'].default_value=.55; b.inputs['Roughness'].default_value=.34; b.inputs['Coat Weight'].default_value=1; o.data.materials.append(m)
# a simple cabin, only seen when the glass is clear
cabin=[]
def soft(at,size,rot=0,col=(.20,.135,.09)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at); o=bpy.context.object; o.scale=size; o.rotation_euler=(0,rot,0); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); v=o.modifiers.new('b','BEVEL'); v.width=min(size)*.42; v.segments=8; bpy.ops.object.shade_smooth()
    m=bpy.data.materials.new('seat'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=.55; o.data.materials.append(m); cabin.append(o)
for y in (-.36,.36):
    soft((2.52,y,.74),(.16,.46,.62),.30); soft((2.625,y,1.045),(.09,.25,.15),.22); soft((2.30,y,.50),(.52,.46,.16)); soft((3.22,y,.80),(.12,.42,.36),.45,(.18,.12,.08))
soft((2.7,.70,.60),(2.4,.03,.56),0,(.012,.012,.013)); soft((1.74,0,.80),(.30,1.3,.12),.12,(.05,.05,.055)); soft((2.9,0,.42),(2.2,1.3,.05),0,(.03,.03,.03))
bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.014,location=(2.02,-.36,.865),rotation=(0,math.radians(-66),0)); w_=bpy.context.object; w_.data.materials.append(cabin[-1].data.materials[0]); cabin.append(w_)
# ---- wheels: my own wheel from the Rob's Tires project, dark finish, no lettering
parts=[o for o in wheel_src if o.name!='lettering']; wedge=bpy.data.objects['tire_wedge']; K=.352/3.17; wheels=[]
for n,c,r in (('face',(.10,.102,.108,1),.27),('lip',(.30,.302,.31,1),.2),('window',(.03,.031,.034,1),.4),('caliper',(.45,.008,.012,1),.35),('mark',(.012,.012,.013,1),.24)):
    if n in bpy.data.materials: b=bpy.data.materials[n].node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=r
    if n in bpy.data.materials:
        for l in list(bpy.data.materials[n].node_tree.links):
            if l.to_socket.name=='Base Color': bpy.data.materials[n].node_tree.links.remove(l)
for o in wheel_src: o.hide_render=True
for x,roll in ((FW,.21),(RW,.66)):
    e=bpy.data.objects.new('hub',None); sc.collection.objects.link(e); e.location=(x,-half(x)+.135,.352); e.scale=(K,)*3; e.rotation_euler=(0,roll,0); wheels.append(e)
    for o in parts:
        for i in range(68 if o is wedge else 1):
            c=bpy.data.objects.new(o.name,o.data); sc.collection.objects.link(c); c.parent=e; c.matrix_local=Matrix.Rotation(-math.tau*i/68,4,'Y')@o.matrix_world if o is wedge else o.matrix_world.copy()
# far-side wheels and floor pan, so no light leaks through underneath
for x in (FW,RW):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.352,depth=.24,location=(x,.78,.352),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(plain('far',Base_Color=(.004,.004,.004,1),Roughness=.9))
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,0)); floor=bpy.context.object; floor.scale=(60,40,1)
floor.data.materials.append(plain('floor',Base_Color=(.018,.018,.020,1),Roughness=.2,Specular_IOR_Level=.26))
# ---- camera
cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=105; cam.sensor_width=36
def look(at,to,lens,w,h): co.location=at; co.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); cam.lens=lens; sc.render.resolution_x=w; sc.render.resolution_y=h
sc.render.resolution_percentage=PCT
VIEWS=dict(wide=lambda:look((2.05,-15.5,1.02),(2.05,0,.70),98,2400,1200), tall=lambda:look((1.62,-15.5,1.02),(1.62,0,.62),128,1240,1240), glass=lambda:look((2.62,-15.5,1.15),(2.62,0,.90),196,2000,1125))
# ---- light
rig=[]
def area(at,size,power,to,col=(1,1,1),cam_vis=False):
    d=bpy.data.lights.new('l','AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=power; d.color=col; o=bpy.data.objects.new('l',d); sc.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; rig.append(o); return o
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wbg=wd.node_tree.nodes['Background']
def box(at,size,power,to,col=(1,1,1),edge=.5):
    # a softbox whose light dies away towards its edges, so reflections never end in a hard line
    bpy.ops.mesh.primitive_plane_add(size=1,location=at); o=bpy.context.object; o.scale=(size[0],size[1],1); o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
    m=bpy.data.materials.new('box'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); last=None
    for ax in 'XY':
        a=nt.nodes.new('ShaderNodeMath'); a.operation='ABSOLUTE'; L(sp.outputs[ax],a.inputs[0]); r=nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHERSTEP'; r.inputs['From Min'].default_value=.5; r.inputs['From Max'].default_value=.5-edge*.5; L(a.outputs[0],r.inputs['Value'])
        if last: k=nt.nodes.new('ShaderNodeMath'); k.operation='MULTIPLY'; L(last,k.inputs[0]); L(r.outputs[0],k.inputs[1]); last=k.outputs[0]
        else: last=r.outputs[0]
    k=nt.nodes.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[1].default_value=power; L(last,k.inputs[0]); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); L(k.outputs[0],e.inputs[1]); u=nt.nodes.new('ShaderNodeOutputMaterial'); L(e.outputs[0],u.inputs[0]); o.data.materials.append(m); rig.append(o); return o
def clear():
    while rig: bpy.data.objects.remove(rig.pop())
def lit(kind):
    clear(); wbg.inputs[0].default_value=(1,1,1,1); wbg.inputs[1].default_value=0
    if kind=='photo':
        box((2.6,.5,3.4),(7.5,1.5),9.5,(2.6,0,0),(1,.985,.955)); box((2.2,-7.5,3.1),(9,1.9),19,(2.3,0,.7),(1,.985,.96)); box((2.3,-9,.9),(11,1.2),.9,(2.3,0,.6),(.8,.88,1),1)
        box((6.6,-2.6,1.9),(3.4,2.4),5,(4.3,0,.7),(.86,.92,1),.9); box((-2.4,-2.4,1.5),(3.0,2.2),4,(.3,0,.5),(.86,.92,1),.9)
        for y,pw in ((-.45,900),(.3,420)):
            r=area((2.3,y,.14),(2.7,.5),pw,(2.3,y,0),(1,.003,.006)); r.visible_glossy=False
        s=area((-.05,-.55,.52),(.2,.1),30,(-3.2,-1.1,0),(.86,.93,1)); s.data.spread=math.radians(80); s.visible_glossy=False
    elif kind=='shop':
        box((2.3,-.4,4.2),(10,4.5),7,(2.3,0,0),edge=.7); box((2.3,-9,3.6),(14,3.0),5,(2.3,0,.6),edge=.8); wbg.inputs[1].default_value=.0
    elif kind=='day':
        box((2.3,-.2,4.2),(10,3.4),7,(2.3,0,0),edge=.7); box((2.3,-10,4.6),(14,3.4),7,(2.3,0,.6),edge=.8); box((-4,-5,2.5),(3,4),4,(1,0,.6),edge=.9); wbg.inputs[1].default_value=0
def shot(name): sc.render.filepath=f'{OUT}/car-{name}.png'; bpy.ops.render.render(write_still=True)
def flat(kind):
    m=bpy.data.materials.new('flat'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial'); L(e.outputs[0],o.inputs[0])
    if kind=='normal': g=nt.nodes.new('ShaderNodeNewGeometry'); v=nt.nodes.new('ShaderNodeVectorMath'); v.operation='MULTIPLY_ADD'; v.inputs[1].default_value=(.5,)*3; v.inputs[2].default_value=(.5,)*3; L(g.outputs['Normal'],v.inputs[0]); L(v.outputs[0],e.inputs[0])
    elif kind=='lamp': c,_=side(nt,SIDE); L(c.outputs[2],e.inputs[0])
    else: e.inputs[0].default_value=(0,0,0,1)
    return m

for s in SHOTS:
    view,kind=s.split('-'); VIEWS[view]()
    if kind in('photo','shop','day'): lit(kind); body.data.materials[0]=paint(1.0 if kind=='photo' else 0.0); shot(s)
    elif kind in('clear','dark'):
        lit('day'); body.data.materials[0]=paint(0,kind=='clear',(.045,.047,.055))
        if kind=='clear': i=area((2.75,-.05,1.13),(.7,.6),30,(2.75,0,0),(1,.95,.88)); area((2.6,-2.6,1.7),(1.6,.5),60,(2.6,0,.95),(1,.96,.9)).visible_glossy=False
        shot(s)
    elif kind in('body','wheels','ground'):
        lit('day'); sc.render.film_transparent=kind!='ground'; mine=[body,mirror,stalk]; rims=[o for o in sc.objects if o.parent in wheels]
        if kind=='body':
            h=bpy.data.materials['well']; h.node_tree.nodes.clear(); a_=h.node_tree.nodes.new('ShaderNodeHoldout'); b_=h.node_tree.nodes.new('ShaderNodeOutputMaterial'); h.node_tree.links.new(a_.outputs[0],b_.inputs[0])
            for o in rims: o.hide_render=True
        for o in (mine if kind=='wheels' else mine+rims if kind=='ground' else []): o.visible_camera=False
        for o in cabin: o.visible_camera=False
        for o in sc.objects:
            if o.name.startswith('Cylinder') and not o.hide_render: o.visible_camera=False
        floor.visible_camera=kind=='ground'; body.data.materials[0]=paint(0.0,False,(.05,.052,.06)); shot(s)
        for o in mine+rims: o.visible_camera=True; o.hide_render=False
        floor.visible_camera=True; sc.render.film_transparent=False
    elif kind=='maps':
        clear(); vt=sc.view_settings.view_transform; sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.cycles.samples=24; sc.cycles.use_denoising=False; keep={o:list(o.data.materials) for o in sc.objects if o.type=='MESH'}
        vl=sc.view_layers[0]; vl.material_override=flat('normal'); shot(f'{view}-normal'); vl.material_override=None
        blk,lm=flat('black'),flat('lamp')
        for o in keep:
            if o.hide_render: continue
            for i in range(len(o.data.materials)): o.data.materials[i]=blk
        body.data.materials[0]=lm; shot(f'{view}-lamp')
