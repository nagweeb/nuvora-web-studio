"""Honey jars on a shop shelf, for the Village Store preview. Everything is modelled here.
   blender -b -P honey.py -- <out dir> <samples> <width>"""
import sys,math,bpy,numpy as np
from mathutils import Vector
OUT,SPP,W=sys.argv[sys.argv.index('--')+1:]; W=int(W)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
sc.cycles.device='GPU'; sc.cycles.samples=int(SPP); sc.cycles.use_denoising=True; sc.cycles.max_bounces=16; sc.cycles.transmission_bounces=14; sc.view_settings.view_transform='Standard'
sc.render.resolution_x,sc.render.resolution_y=W,W*2//3
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.12,.10,1); w.node_tree.nodes['Background'].inputs[1].default_value=.25
def pm(n,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def lathe(name,pts,m,at,seg=192,flute=0,depth=0):
    v=[]; pts=np.array(pts,float)
    for r,z in pts:
        for i in range(seg):
            a=math.tau*i/seg; rr=r*(1+depth*math.cos(a*flute)) if flute and r>.5 else r; v.append((at[0]+rr*math.cos(a),at[1]+rr*math.sin(a),at[2]+z))
    n=len(pts); f=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(n-1) for j in range(seg)]+[tuple(range(seg))[::-1],tuple((n-1)*seg+j for j in range(seg))]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); me.update(); me.set_sharp_from_angle(angle=math.radians(40)); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
def curve(p,n=10):   # rounded profile through the given corners
    p=[np.array(q,float) for q in p]; out=[p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        r=min(np.linalg.norm(b-a),np.linalg.norm(c-b))*.42; s=b+(a-b)/np.linalg.norm(a-b)*r; e=b+(c-b)/np.linalg.norm(c-b)*r
        out+=[(1-t)**2*s+2*t*(1-t)*b+t*t*e for t in np.linspace(0,1,n)]
    return out+[p[-1]]
glass=pm('glass',Base_Color=(1,1,1,1),Roughness=0,IOR=1.47,Transmission_Weight=1.)
honey=pm('honey',Base_Color=(1,.86,.55,1),Roughness=0,IOR=1.49,Transmission_Weight=1.); nt=honey.node_tree; ab=nt.nodes.new('ShaderNodeVolumeAbsorption'); ab.inputs[0].default_value=(1,.58,.03,1); ab.inputs[1].default_value=1.0; nt.links.new(ab.outputs[0],nt.nodes['Material Output'].inputs['Volume'])
lid=pm('lid',Base_Color=(.60,.42,.20,1),Metallic=1.,Roughness=.30)
label=pm('label',Roughness=.72); nt=label.node_tree; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{OUT}/label.png'); nt.links.new(t.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
def jar(x,y,turn=0,fill=2.30):
    at=(x,y,0)
    outer=curve([(.02,.0),(.93,.0),(1.0,.12),(1.0,2.02),(.98,2.26),(.80,2.46),(.80,2.86)]); inner=[(.74,2.86)]+curve([(.74,2.86),(.74,2.45),(.925,2.22),(.935,2.0),(.935,.20),(.86,.10),(.02,.12)])
    lathe('glass',outer+inner,glass,at)
    prof=[(r,z) for r,z in inner[::-1] if z<fill]; top=prof[-1][0]
    lathe('honey',[(r+.004,z-.003) for r,z in prof]+[(top+.004,fill),(top-.05,fill-.025),(top*.6,fill-.035),(.02,fill-.035)],honey,at)
    lathe('lid',curve([(.02,3.0),(.84,3.0),(.875,2.96),(.875,2.55),(.86,2.52)],6)[::-1],lid,at,720,90,.006)
    # label wraps the front
    half=math.radians(52); h0,h1=.42,1.66; n=60; R=1.006; v=[];uv=[]
    for j in (0,1):
        for i in range(n+1):
            a=-math.pi/2+turn-half+2*half*i/n; v.append((x+R*math.cos(a),y+R*math.sin(a),h0 if j==0 else h1)); uv.append((i/n,j))
    f=[(i,i+1,n+2+i,n+1+i) for i in range(n)]; me=bpy.data.meshes.new('label'); me.from_pydata(v,[],f); l=me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth=True
        for k in p.loop_indices: l.data[k].uv=uv[me.loops[k].vertex_index]
    o=bpy.data.objects.new('label',me); bpy.context.collection.objects.link(o); me.materials.append(label)
jar(0,0,.10); jar(-2.75,1.5,.28); jar(2.8,1.9,-.18); jar(-5.6,3.4,.2); jar(5.7,3.9,-.3)
# shelf
wood=pm('wood',Roughness=.38,Coat_Weight=.25,Coat_Roughness=.2); nt=wood.node_tree; L=nt.links.new; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35,5.5,5.5); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=10; n.inputs['Distortion'].default_value=.6; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.045,.020,.009,1); r.color_ramp.elements[1].color=(.20,.095,.040,1); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.72
L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],n.inputs[0]); L(n.outputs[0],r.inputs[0]); L(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; L(n.outputs[0],bp.inputs['Height']); L(bp.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,3.4,-.2)); s=bpy.context.object; s.dimensions=(40,11,.4); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); s.data.materials.append(wood); bv=s.modifiers.new('b','BEVEL'); bv.width=.05; bv.segments=4
wall=pm('wall',Base_Color=(.018,.050,.036,1),Roughness=.75)
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,8.9,0),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(wall)
def light(at,size,e,col,to=(0,0,1.3)):
    d=bpy.data.lights.new('l','AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=e; d.color=col; o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
light((.6,7.4,2.0),(9,4.6),125,(1,.78,.40)).data.spread=1.5           # evening window behind the honey
light((-5.2,-3.6,4.6),(2.2,3.4),330,(1,.95,.88))
light((4.6,-3.4,2.0),(.7,4.5),70,(1,.86,.70))
cam=bpy.data.cameras.new('c'); cam.lens=74; c=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(c); sc.camera=c; c.location=(-.5,-12.2,2.7); c.rotation_euler=(Vector((0,0,1.42))-c.location).to_track_quat('-Z','Y').to_euler(); cam.dof.use_dof=True; cam.dof.focus_distance=11.4; cam.dof.aperture_fstop=.16
sc.render.filepath=f'{OUT}/honey.png'; bpy.ops.render.render(write_still=True)
