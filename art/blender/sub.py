"""An original subwoofer, turned on a lathe. blender -b -P sub.py -- <out png> <samples>"""
import bpy,sys,math
from mathutils import Vector
OUT,SPP=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='HIP'; pr.get_devices()
for d in pr.devices: d.use=d.type=='HIP' and 'RX' in d.name
sc.cycles.device='GPU'; sc.cycles.samples=int(SPP); sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def mat(n,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m,b
def lathe(name,pts,m,seg=256,ribs=None):
    v=[];f=[]
    for r,z in pts:
        for i in range(seg):
            a=math.tau*i/seg; v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(len(pts)-1):
        for j in range(seg): f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); me.update(); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(m); me.set_sharp_from_angle(angle=math.radians(38)); return o
S=lambda a,b,n,f:[f(a+(b-a)*i/n) for i in range(n+1)]
rubber,_=mat('rubber',Base_Color=(.012,.012,.013,1),Roughness=.46); alu,b=mat('alu',Base_Color=(.42,.42,.43,1),Metallic=1.,Roughness=.3); frame,_=mat('frame',Base_Color=(.02,.02,.022,1),Metallic=.7,Roughness=.38); gold,_=mat('voice',Base_Color=(.5,.5,.52,1),Metallic=1.,Roughness=.16)
cone,cb=mat('cone',Base_Color=(.022,.022,.025,1),Roughness=.32,Coat_Weight=.7,Coat_Roughness=.12)
# woven cone
nt=cone.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); w=nt.nodes.new('ShaderNodeTexChecker'); w.inputs['Scale'].default_value=62; nt.links.new(tc.outputs['Object'],w.inputs['Vector']); w.inputs[1].default_value=(.030,.030,.034,1); w.inputs[2].default_value=(.011,.011,.013,1); nt.links.new(w.outputs[0],cb.inputs['Base Color'])
lathe('surround',S(1.02,1.34,40,lambda r:(r,.02+.155*math.sin(math.pi*(r-1.02)/.32)**.8 if 1.02<r<1.34 else .02)),rubber)
lathe('cone',S(.40,1.04,40,lambda r:(r,-.50+.52*((r-.40)/.64)**.80)),cone)
lathe('cap',S(.0001,.43,40,lambda r:(r,-.31-.17*(r/.43)**2.2)),cone); lathe('ring',[(.405,-.485),(.42,-.455),(.445,-.45),(.46,-.465)],gold)
lathe('basket',[(1.30,.00),(1.33,.045),(1.36,.06),(1.56,.06),(1.585,.045),(1.60,.0),(1.60,-.1)],frame); lathe('trim',[(1.375,.0605),(1.385,.074),(1.40,.0745),(1.41,.0605)],alu)
for i in range(8):
    a=math.tau*(i+.5)/8; bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.036,depth=.03,location=(1.485*math.cos(a),1.485*math.sin(a),.07)); o=bpy.context.object; o.data.materials.append(alu); q=o.modifiers.new('b','BEVEL'); q.width=.008; q.segments=3
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.017,depth=.032,location=(1.485*math.cos(a),1.485*math.sin(a),.0705)); bpy.context.object.data.materials.append(rubber)
carpet,cbb=mat('box',Base_Color=(.010,.010,.011,1),Roughness=.95); n=carpet.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=90; bp=carpet.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=.02; carpet.node_tree.links.new(n.outputs[0],bp.inputs['Height']); carpet.node_tree.links.new(bp.outputs[0],cbb.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=12,location=(0,0,-.002)); p=bpy.context.object; p.data.materials.append(carpet)
bpy.ops.mesh.primitive_cylinder_add(vertices=256,radius=1.45,depth=2); c=bpy.context.object; c.hide_render=True; k=p.modifiers.new('h','BOOLEAN'); k.object=c
def area(at,size,e,col):
    d=bpy.data.lights.new('l','AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=e; d.color=col; o=bpy.data.objects.new('l',d); sc.collection.objects.link(o); o.location=at; o.rotation_euler=(-Vector(at)).to_track_quat('-Z','Y').to_euler()
area((-3.4,2.8,2.6),(3.4,.5),230,(1,.98,.95)); area((3.6,1.0,1.5),(.5,3),90,(.8,.88,1)); area((.5,-4,1.6),(3,.4),60,(1,.02,.03)); area((0,3.6,4),(2,2),40,(1,1,1))
wd=bpy.data.worlds.new('w'); sc.world=wd
cam=bpy.data.cameras.new('c'); cam.lens=70; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,-3.4,7.0); co.rotation_euler=(Vector((0,-.03,-.05))-co.location).to_track_quat('-Z','Y').to_euler(); sc.camera=co
sc.render.resolution_x=sc.render.resolution_y=1300; sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wc
for n,v in (('centre',(0,0,-.05)),('right',(1.18,0,.05)),('top',(0,1.18,.05)),('bottom',(0,-1.18,.05)),('cap',(0,0,-.31)),('capup',(0,0,-.11))): c=wc(sc,co,Vector(v)); print('PT',n,round(c.x,4),round(1-c.y,4))
