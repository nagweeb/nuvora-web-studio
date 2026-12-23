"""A milkshake poured, topped and given its straw. The glass, room and pour are modelled for this portfolio.
   blender -b -P shake.py -- <out dir> <first:last:step | still | flavor> <samples>       92 frames at 24 a second. A flavor is one picture of the glass, laid over the still"""
import sys,os,math; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import bpy, numpy as np
from mathutils import Vector
import cream_lib as C
OUT,PICK,SPP=sys.argv[sys.argv.index('--')+1:]; SPP=int(SPP)
MILK={'chocolate':((.36,.17,.085,1),(.55,.31,.18,1)),'vanilla':((.98,.83,.58,1),(1,.94,.78,1)),'strawberry':((.95,.40,.42,1),(1,.70,.67,1)),'cherry':((.58,.07,.12,1),(.78,.21,.25,1))}; DARK,PALE=MILK.get(PICK,((.86,.62,.43,1),(.97,.84,.69,1)))
LAST=91; CREAM=33; STRAW=79; UNITS=9.3; X=.176*2*UNITS   # the glass stands right of the middle
W,H=2400,1200; PITCH=C.PITCH; BOX=(-1.72,2.02)           # window that moves, in units round the glass
sm=lambda v:max(0,min(1,v))**2*(3-2*max(0,min(1,v)))
IN=[(-4.33,.30),(-4.1,.36),(-3.73,.47),(-3.33,.59),(-2.93,.70),(-2.53,.78),(-2.13,.85),(-1.73,.91),(-1.33,.96),(-.93,1.0),(-.53,1.03),(.0,1.05),(.13,1.055)]
inner=lambda z:float(np.interp(z,[p[0] for p in IN],[p[1] for p in IN]))
def lathe(name,pts,m,seg=192,flute=0,smooth=True):
    v,f=[],[]
    for q in pts:
        r,z=q[:2]; k=q[2] if len(q)>2 else 0
        for i in range(seg):
            a=math.tau*i/seg; rr=r*(1+k*abs(math.cos(a*flute/2))**1.5) if flute else r; v.append((X+rr*math.cos(a),rr*math.sin(a),z))
    n=len(pts); f=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(n-1) for j in range(seg)]
    f+=[tuple(range(seg))[::-1],tuple((n-1)*seg+j for j in range(seg))]; me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[smooth]*len(f)); me.update(); me.set_sharp_from_angle(angle=math.radians(50)); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
def pm(n,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def dense(p,n=8):
    p=np.array(p,float); d=np.arange(len(p)); from numpy import interp
    q=np.linspace(0,len(p)-1,(len(p)-1)*n+1); return [tuple(interp(q,d,p[:,i]) for i in range(p.shape[1])) for q in q]
def light(at,size,e,col,to=(X,0,-1.6)):
    d=bpy.data.lights.new('l','AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=e; d.color=col; o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
def scene(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
    sc.cycles.device='GPU'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.seed=1; sc.cycles.max_bounces=12; sc.cycles.transmission_bounces=10; sc.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.27,.17,1); w.node_tree.nodes['Background'].inputs[1].default_value=.42
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=2*UNITS; c=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(c); sc.camera=c; c.rotation_euler=(math.pi/2-PITCH,0,0); MID=-1.72; c.location=(0,-14*math.cos(PITCH),14*math.sin(PITCH)+MID)
    sc.render.resolution_x,sc.render.resolution_y=W,H
    # room
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,9,MID-9*math.tan(PITCH)),rotation=(math.pi/2-PITCH,0,0)); b=bpy.context.object; b.scale=(2*UNITS,UNITS,1); m=bpy.data.materials.new('room'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{OUT}/../diner.png'); e=nt.nodes.new('ShaderNodeEmission'); u=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],u.inputs[0]); b.data.materials.append(m)
    table=pm('table',Base_Color=(.46,.36,.28,1),Roughness=.24,Coat_Weight=.35,Coat_Roughness=.1); n=table.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=8; r=table.node_tree.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.34,.25,.19,1); r.color_ramp.elements[1].color=(.46,.36,.28,1); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65; table.node_tree.links.new(n.outputs[0],r.inputs[0]); table.node_tree.links.new(r.outputs[0],table.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,-3.2,-5.62)); p=bpy.context.object; p.scale=(60,12.5,1); p.data.materials.append(table)
    # glass
    glass=pm('glass',Base_Color=(1,1,1,1),Roughness=.0,IOR=1.46,Transmission_Weight=1.0)
    out=[(1.02,-5.62,.0),(1.06,-5.56,.02),(1.03,-5.46,.05),(.86,-5.22,.07),(.60,-4.98,.08),(.40,-4.84,.05),(.31,-4.76,0),(.42,-4.67,0),(.44,-4.61,0),(.34,-4.53,0),(.35,-4.42,.03)]+[(inner(z)+.075,z,.022*sm((-z-.35)/.6)) for z in (-4.2,-4.0,-3.73,-3.33,-2.93,-2.53,-2.13,-1.73,-1.33,-.93,-.53,-.2,.0)]+[(1.125,.12,0),(1.12,.165,0),(1.095,.18,0),(1.065,.165,0)]
    inn=[(inner(z)+.004,z,0) for z in (.13,0,-.53,-.93,-1.33,-1.73,-2.13,-2.53,-2.93,-3.33,-3.73,-4.1,-4.33)]+[(.18,-4.42,0),(.02,-4.44,0)]
    lathe('glass',dense(out,6)+dense(inn,5),glass,240,12)
    # shake: level rises, the stream feeds it
    level=-4.38+4.36*min(1,(.10*(f+1)/30+.90*sm((f-1)/30)))if f<31 else -.02
    shake=pm('shake',Base_Color=(.93,.74,.56,1),Roughness=.42,Subsurface_Weight=.55,Subsurface_Radius=(.5,.32,.2),Subsurface_Scale=.10); nt=shake.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.8,1.8,.7); mp.inputs['Location'].default_value=(0,0,.02*min(f,40)); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.7; n.inputs['Detail'].default_value=3; n.inputs['Distortion'].default_value=1.2; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=DARK; r.color_ramp.elements[1].color=PALE; r.color_ramp.elements[0].position=.36; r.color_ramp.elements[1].position=.66
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],n.inputs[0]); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    bump=.16*sm((31-f)/6) if f<31 else 0
    if f>=1:
        zs=np.linspace(-4.40,level,max(3,int((level+4.4)*9)+3)); top=inner(level)-.004
        pts=[(.02,-4.42)]+[(max(.12,inner(z)-.004) if z>-4.36 else .14,z) for z in zs]+[(top*q,level+bump*math.exp(-(q*top/.34)**2)+.018*(1-q)) for q in (.97,.9,.8,.68,.55,.42,.3,.2,.1,.02)]
        lathe('shake',pts,shake)
    if f<33:
        t0=5.6-1.15*(f+1.2) if f<8 else level; hi=5.6 if f<27 else 5.6-(f-26)*1.25
        lo=max(level-.05,t0 if f<8 else level-.05)
        if hi>lo+.05:
            z=np.linspace(lo,hi,90); rr=.115+.045*np.exp(-(z-lo)/.16)*(1 if lo<level+.1 else 0)+.010*np.sin(z*5.1-f*1.9)+.007*np.sin(z*11-f*2.7); cap=np.clip((z-lo)/.12,0,1)**.5 if lo>level+.05 else 1; rr=rr*cap*np.clip((hi-z)/.25,.05,1)**.5
            o=lathe('stream',[(max(.003,a),b) for a,b in zip(rr,z)],shake,48); 
            for v in o.data.vertices: v.co.x+=.030*math.sin(v.co.z*1.7-f*.55)*min(1,max(0,(v.co.z-level)/1.5))
    # cream
    k=f-CREAM
    if k>=0:
        got=C.piped(min(k,C.FRAMES-1))
        if got:
            ob=C.cream(*got); ob.location=(X,0,0); ob.scale=(1.0,1.0,1.0)
        if k<C.FRAMES-1:
            nz=C.nozzle()
            for q in (-1,0,1):
                p=C.opening(max(0,k+q))/100; nz.location=(p[0]+X,p[1],p[2]); nz.keyframe_insert('location',frame=10+q)
            nz.rotation_euler=(math.radians(-3),math.radians(5),0); sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.4
    # straw
    if f>=STRAW:
        q=1-(1-min(1,(f-STRAW)/(LAST-2-STRAW)))**3; tilt=math.radians(16); ax=Vector((math.sin(tilt),.12,math.cos(tilt))).normalized(); base=Vector((X+.60,.44,.35))+ax*(5.2*(1-q)); L=4.6
        st=pm('straw',Base_Color=(.62,.022,.035,1),Roughness=.22,Coat_Weight=.6); nt=st.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sp.inputs[0]); a=nt.nodes.new('ShaderNodeMath'); a.operation='ARCTAN2'; nt.links.new(sp.outputs['Y'],a.inputs[0]); nt.links.new(sp.outputs['X'],a.inputs[1]); z=nt.nodes.new('ShaderNodeMath'); z.operation='MULTIPLY_ADD'; z.inputs[1].default_value=9; nt.links.new(sp.outputs['Z'],z.inputs[0]); nt.links.new(a.outputs[0],z.inputs[2]); s=nt.nodes.new('ShaderNodeMath'); s.operation='SINE'; nt.links.new(z.outputs[0],s.inputs[0]); g=nt.nodes.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=0; nt.links.new(s.outputs[0],g.inputs[0]); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(.86,.82,.76,1); mx.inputs[7].default_value=(.60,.018,.03,1); nt.links.new(g.outputs[0],mx.inputs[0]); nt.links.new(mx.outputs[2],nt.nodes['Principled BSDF'].inputs['Base Color'])
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.085,depth=L,end_fill_type='NOTHING',location=base+ax*(L/2-2.1)); o=bpy.context.object; o.rotation_euler=ax.to_track_quat('Z','Y').to_euler(); bpy.ops.object.shade_smooth(); o.data.materials.append(st); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.012
    light((X-4.2,-3.4,4.2),(1.3,1.3),330,(1,.955,.88)); light((X+4.6,-3.2,1.2),(1.2,5),120,(1,.80,.60)); light((X+2.2,4.5,3.4),(2.4,2.4),300,(1,.74,.46)); light((X-3.0,4.2,-1),(.7,5),110,(1,.72,.46))
    return sc
def shot(sc,name,border):
    r=sc.render; r.use_border=border; r.use_crop_to_border=border
    if border: r.border_min_x=(X+BOX[0])/(2*UNITS)+.5; r.border_max_x=(X+BOX[1])/(2*UNITS)+.5; r.border_min_y=0; r.border_max_y=1
    sc.frame_set(10); r.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
if PICK=='still': shot(scene(LAST),'still',False)
elif PICK=='empty': shot(scene(0),'empty',False)
elif PICK in MILK: shot(scene(LAST),PICK,True)
else:
    for f in range(*map(int,PICK.split(':'))): shot(scene(f),f'{f:03d}',True)
