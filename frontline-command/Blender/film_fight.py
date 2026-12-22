"""Renders moments of a fight from the output of Tests/fights, to judge the camera work without Unreal.
python film_fight.py fight.json out_name"""
import sys, json, struct, os, math; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import kit; from kit import *
from mathutils import Quaternion
R0=H+'/../Unreal/'; I=R0+'Import'; data=json.load(open(sys.argv[1])); out=sys.argv[2]; kit.reset(); sc=bpy.context.scene; C=sc.collection
def tex(nt,p,col): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p,check_existing=True); t.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; return t
def mat(n,char=0):
    k=f'{n}_{round(char,1)}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    m=bpy.data.materials.new(k); m.use_nodes=True; nt=m.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); T=f'{I}/Textures/T_{n}_'
    if not os.path.exists(T+'BC.jpg'): return m
    mx=nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=char; mx.inputs[2].default_value=(.055,.055,.055,1); nt.links.new(tex(nt,T+'BC.jpg',1).outputs[0],mx.inputs[1]); nt.links.new(mx.outputs[0],b.inputs['Base Color']); s=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(nt,T+'M.jpg',0).outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs['Roughness']); nt.links.new(s.outputs[2],b.inputs['Metallic'])
    if os.path.exists(T+'N.jpg'):
        c=nt.nodes.new('ShaderNodeSeparateColor'); j=nt.nodes.new('ShaderNodeCombineColor'); v=nt.nodes.new('ShaderNodeMath'); v.operation='SUBTRACT'; v.inputs[0].default_value=1; nt.links.new(tex(nt,T+'N.jpg',0).outputs[0],c.inputs[0]); nt.links.new(c.outputs[0],j.inputs[0]); nt.links.new(c.outputs[1],v.inputs[1]); nt.links.new(v.outputs[0],j.inputs[1]); nt.links.new(c.outputs[2],j.inputs[2]); q=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(j.outputs[0],q.inputs[1]); nt.links.new(q.outputs[0],b.inputs['Normal'])
    return m
M={}
def mesh(n):   # n without SM_
    if n in M: return M[n]
    old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{I}/Meshes/SM_{n}.fbx'); o=(set(bpy.data.objects)-old).pop(); bpy.context.view_layer.update(); me=o.data; me.transform(o.matrix_world); bpy.data.objects.remove(o); own=n if os.path.exists(f'{I}/Textures/T_{n}_BC.jpg') else n.rsplit('_',1)[0]; me.materials.clear(); me.materials.append(mat(own)); M[n]=(me,own); return M[n]
def put(n,m=None): o=bpy.data.objects.new(n,mesh(n)[0]); C.objects.link(o); o.matrix_world=m or Matrix(); return o
for n in ('GroundNear','GroundFar','Ruins','Wire'): put(n)
f=open(R0+'Content/Data/scatter.bin','rb'); G,=struct.unpack('<i',f.read(4))
for g in range(G):
    nm,cnt=struct.unpack('<16si',f.read(20)); nm=nm.split(b'\0')[0].decode()
    for i in range(cnt):
        x,y,z,a,b,c,w,s=struct.unpack('<8f',f.read(32))
        if nm.startswith('Grass') and not(abs(x)<1200 and -200<y<560): continue
        lane=abs(x)<1250 and abs(y-262)<(170 if nm.startswith('Grass') else 85)
        if lane and not nm.startswith('Grass'): continue
        put(nm,Matrix.Translation((x/100,-y/100,z/100))@Quaternion((w,-a,b,-c)).to_matrix().to_4x4()@Matrix.Diagonal((s,s,s*(.32 if lane else 1),1)))
w=bpy.data.worlds.new('w'); sc.world=w; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0]); cr.color_ramp.elements[0].color=(.50,.40,.31,1); cr.color_ramp.elements[1].color=(.16,.22,.32,1); cr.color_ramp.elements[1].position=.6; bg.inputs[1].default_value=.8
l=bpy.data.lights.new('s','SUN'); l.energy=4.2; l.angle=.02; l.color=(1,.80,.58); s=bpy.data.objects.new('s',l); C.objects.link(s); s.rotation_euler=Vector((8,4.2,-5.6)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); C.objects.link(cam); sc.camera=cam
K=[('Fire',(6,3.9,2.3),.9),('Puff0',(.30,.24,.17),.36),('Puff2',(.05,.045,.04),.65),('Glow',(20,10,4),1),('Puff1',(.5,.47,.43),.45)]
def sprite(k,a):
    n=f'sp{k}_{a:.1f}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); t=tex(nt,f'{I}/Textures/T_{K[k][0]}.png',1); e=nt.nodes.new('ShaderNodeEmission'); mm=nt.nodes.new('ShaderNodeMixRGB'); mm.blend_type='MULTIPLY'; mm.inputs[0].default_value=1; mm.inputs[2].default_value=(*K[k][1],1); nt.links.new(t.outputs[0],mm.inputs[1]); nt.links.new(mm.outputs[0],e.inputs[0]); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=a*K[k][2]; nt.links.new(t.outputs[1],mu.inputs[0]); nt.links.new(mu.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0],o.inputs[0]); return m
B=lambda v: Vector((v[0]/100,-v[1]/100,v[2]/100))
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP',10)); sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=24; r.resolution_x,r.resolution_y=[int(q) for q in os.environ.get('RES','800x450').split('x')]; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS',2)); sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
for i,fr in enumerate(data):
    tmp=[]
    for p in fr['parts']:
        n,char=p[0][3:],p[1]; v=p[2:]; X,Y,Z=(Vector(v[j:j+3]) for j in (3,6,9)); m=Matrix(((X[0],-Y[0],Z[0],v[0]/100),(-X[1],Y[1],-Z[1],-v[1]/100),(X[2],-Y[2],Z[2],v[2]/100),(0,0,0,1))); me,own=mesh(n); o=put(n,m); tmp.append(o)
        if char>.05: o.material_slots[0].link='OBJECT'; o.material_slots[0].material=mat(own,char)
    cam.location=B(fr['cam']); q=(B(fr['look'])-cam.location).to_track_quat('-Z','Y'); cam.rotation_euler=q.to_euler(); cd.angle=math.radians(fr['fov'])
    for k,x,y,z,sz,age in fr['puffs']:
        a=(1-age)**1.1
        if a<.05: continue
        me=bpy.data.meshes.new('q'); h=sz/200; me.from_pydata([(-h,-h,0),(h,-h,0),(h,h,0),(-h,h,0)],[],[(0,1,2,3)]); u=me.uv_layers.new(); [setattr(u.data[j],'uv',c) for j,c in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(sprite(k,a)); o=bpy.data.objects.new('q',me); C.objects.link(o); o.location=B((x,y,z)); o.rotation_euler=q.to_euler(); o.visible_shadow=False; tmp.append(o)
    r.filepath=f'{out}_{i}.png'; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(o) for o in tmp]
