"""Renders moments of a fight from the output of Tests/fights, to judge the camera work without Unreal.
python film_fight.py fight.json out_name"""
import sys, json, struct, os, math; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import kit; from kit import *; import battlefield as T
from mathutils import Quaternion
R0=H+'/../Unreal/'; I=R0+'Import'; data=json.load(open(sys.argv[1])); out=sys.argv[2]; kit.reset(); sc=bpy.context.scene; C=sc.collection
def tex(nt,p,col): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p,check_existing=True); t.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; return t
def ground(n):
    """The same layers as M_Ground in Unreal/Import/import_assets.py."""
    own='GroundFar' if n=='GroundEdge' else n; m=bpy.data.materials.new(n+'_0'); m.use_nodes=True; nt=m.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); L=nt.links.new; X=nt.nodes.new
    tiles={'GroundNear':(17/.7,10.5/.7),'GroundFar':((T.X1-T.X0+2)/.7,(T.Y1-T.Y0+2.5)/.7)}['GroundFar' if n=='GroundEdge' else n]; uv=X('ShaderNodeTexCoord'); mp=X('ShaderNodeMapping'); mp.inputs[3].default_value=(*tiles,1); L(uv.outputs['UV'],mp.inputs[0])
    def px(name,col,tiled=True):
        t=tex(nt,f'{I}/Textures/T_{name}.jpg',col)
        if tiled: L(mp.outputs[0],t.inputs[0])
        return t.outputs[0]
    def ma(op,*a):
        q=X('ShaderNodeMath'); q.operation=op
        for i,v in enumerate(a): L(v,q.inputs[i]) if hasattr(v,'is_linked') else setattr(q.inputs[i],'default_value',v)
        return q.outputs[0]
    def mix(f,p,q,mode='MIX'):
        e=X('ShaderNodeMixRGB'); e.blend_type=mode
        for i,v in enumerate((f,p,q)): L(v,e.inputs[i]) if hasattr(v,'is_linked') else setattr(e.inputs[i],'default_value',v)
        return e.outputs[0]
    def sep(v): q=X('ShaderNodeSeparateColor'); L(v,q.inputs[0]); return q.outputs
    k=sep(px(own+'_M',0,False)); soil,turf,stone=px('Soil_BC',1),px('Turf_BC',1),px('Stones_BC',1); sg,tg,rg=sep(soil)[1],sep(turf)[1],sep(stone)[1]
    clamp=lambda v: ma('MINIMUM',ma('MAXIMUM',v,0.),1.); g=clamp(ma('ADD',ma('MULTIPLY_ADD',k[0],2.4,-.75),ma('MULTIPLY',ma('SUBTRACT',tg,ma('MULTIPLY',sg,2.)),2.5))); r=clamp(ma('ADD',ma('MULTIPLY_ADD',k[2],2.2,-.6),ma('MULTIPLY',ma('SUBTRACT',rg,.12),3.)))
    c=mix(r,mix(g,soil,turf),stone); c=mix(1.,c,mix(1.,px(own+'_Tint',0,False),(2,2,2,1),'MULTIPLY'),'MULTIPLY'); L(mix(1.,c,mix(k[1],(1,1,1,1),(.38,.36,.34,1)),'MULTIPLY'),b.inputs['Base Color'])
    ro=mix(r,mix(g,sep(px('Soil_M',0))[1],sep(px('Turf_M',0))[1]),sep(px('Stones_M',0))[1]); L(mix(k[1],ro,(.07,.07,.07,1)),b.inputs['Roughness'])
    nn=mix(k[1],mix(r,mix(g,px('Soil_N',0),px('Turf_N',0)),px('Stones_N',0)),(.5,.5,1,1)); s3=sep(nn); j=X('ShaderNodeCombineColor'); L(s3[0],j.inputs[0]); L(ma('SUBTRACT',1.,s3[1]),j.inputs[1]); L(s3[2],j.inputs[2]); nm=X('ShaderNodeNormalMap'); L(j.outputs[0],nm.inputs[1]); L(nm.outputs[0],b.inputs['Normal']); return m
def mat(n,char=0):
    k=f'{n}_{round(char,1)}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    if n.startswith('Ground'): return ground(n)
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
for n in ('GroundNear','GroundFar','GroundEdge','RuinBrick','RuinPlaster','RuinTimber','Wire'): put(n)
f=open(R0+'Content/Data/scatter.bin','rb'); G,=struct.unpack('<i',f.read(4))
for g in range(G):
    nm,cnt=struct.unpack('<16si',f.read(20)); nm=nm.split(b'\0')[0].decode()
    for i in range(cnt):
        x,y,z,a,b,c,w,s=struct.unpack('<8f',f.read(32))
        if nm.startswith(('Grass','Tuft')) and not(abs(x)<1200 and -200<y<560): continue
        lane=abs(x)<1250 and abs(y-262)<(170 if nm.startswith(('Grass','Tuft')) else 85)
        if lane and not nm.startswith(('Grass','Tuft')): continue
        put(nm,Matrix.Translation((x/100,-y/100,z/100))@Quaternion((w,-a,b,-c)).to_matrix().to_4x4()@Matrix.Diagonal((s,s,s*(.32 if lane and nm.startswith('Grass') else 1),1)))
def haze(m):
    """The fog of the real game: things fade with distance."""
    nt=m.node_tree; o=next((q for q in nt.nodes if q.type=='OUTPUT_MATERIAL'),None)
    if not o or not o.inputs[0].links: return
    src=o.inputs[0].links[0].from_socket; c=nt.nodes.new('ShaderNodeCameraData'); f=nt.nodes.new('ShaderNodeMath'); f.operation='SUBTRACT'; f.inputs[1].default_value=6.; g=nt.nodes.new('ShaderNodeMath'); g.operation='MULTIPLY'; g.inputs[1].default_value=-.010; e=nt.nodes.new('ShaderNodeMath'); e.operation='EXPONENT'; r=nt.nodes.new('ShaderNodeMath'); r.operation='SUBTRACT'; r.inputs[0].default_value=1.; r.use_clamp=True
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(.335,.345,.350,1); em.inputs[1].default_value=1.; x=nt.nodes.new('ShaderNodeMixShader'); L=nt.links.new; L(c.outputs['View Distance'],f.inputs[0]); L(f.outputs[0],g.inputs[0]); L(g.outputs[0],e.inputs[0]); L(e.outputs[0],r.inputs[1]); L(r.outputs[0],x.inputs[0]); L(src,x.inputs[1]); L(em.outputs[0],x.inputs[2]); L(x.outputs[0],o.inputs[0])
w=bpy.data.worlds.new('w'); sc.world=w; nt=w.node_tree; bg=nt.nodes['Background']
import numpy as np
q=bpy.data.images.load(f'{I}/Textures/T_Sky.jpg'); q.scale(4096,1024); a=np.empty(4096*1024*4,np.float32); q.pixels.foreach_get(a); a=np.roll(a.reshape(1024,4096,4),-round(.177*4096),1); low=np.repeat(a[:1],1024,0); e=bpy.data.images.new('sky',4096,2048); e.pixels.foreach_set(np.concatenate([low,a]).ravel()); et=nt.nodes.new('ShaderNodeTexEnvironment'); et.image=e; nt.links.new(et.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.
l=bpy.data.lights.new('s','SUN'); l.energy=3.6; l.angle=.012; l.color=(1,.88,.74); s=bpy.data.objects.new('s',l); C.objects.link(s); s.rotation_euler=Vector((8,4.2,-5.6)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); C.objects.link(cam); sc.camera=cam
K=[('Fire',(6,3.9,2.3),.9),('Puff0',(.30,.24,.17),.36),('Puff2',(.05,.045,.04),.65),('Glow',(20,10,4),1),('Puff1',(.5,.47,.43),.45)]
def blast(a):
    n=f'sp_blast_{a:.1f}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); X=nt.nodes.new; L=nt.links.new; t=tex(nt,f'{I}/Textures/T_Blast.png',1); g=X('ShaderNodeGamma'); g.inputs[1].default_value=1.6; e=X('ShaderNodeEmission'); e.inputs[1].default_value=3.2; q=X('ShaderNodeMixRGB'); q.blend_type='MULTIPLY'; q.inputs[0].default_value=1; q.inputs[2].default_value=(1,.78,.578,1); x=X('ShaderNodeMixShader'); u=X('ShaderNodeMath'); u.operation='MULTIPLY'; u.inputs[1].default_value=a; o=X('ShaderNodeOutputMaterial')
    L(t.outputs[0],g.inputs[0]); L(g.outputs[0],q.inputs[1]); L(q.outputs[0],e.inputs[0]); L(t.outputs[1],u.inputs[0]); L(u.outputs[0],x.inputs[0]); L(X('ShaderNodeBsdfTransparent').outputs[0],x.inputs[1]); L(e.outputs[0],x.inputs[2]); L(x.outputs[0],o.inputs[0]); return m
def sprite(k,a):
    n=f'sp{k}_{a:.1f}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); t=tex(nt,f'{I}/Textures/T_{K[k][0]}.png',1); e=nt.nodes.new('ShaderNodeEmission'); mm=nt.nodes.new('ShaderNodeMixRGB'); mm.blend_type='MULTIPLY'; mm.inputs[0].default_value=1; mm.inputs[2].default_value=(*K[k][1],1); nt.links.new(t.outputs[0],mm.inputs[1]); nt.links.new(mm.outputs[0],e.inputs[0]); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=a*K[k][2]; nt.links.new(t.outputs[1],mu.inputs[0]); nt.links.new(mu.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0],o.inputs[0]); return m
B=lambda v: Vector((v[0]/100,-v[1]/100,v[2]/100))
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP',10)); sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=160; r.resolution_x,r.resolution_y=[int(q) for q in os.environ.get('RES','800x450').split('x')]; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS',2)); sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.55; sc.view_settings.look='AgX - Medium High Contrast'
for i,fr in enumerate(data):
    tmp=[]
    for p in fr['parts']:
        n,char=p[0][3:],p[1]; v=p[2:]; X,Y,Z=(Vector(v[j:j+3]) for j in (3,6,9)); m=Matrix(((X[0],-Y[0],Z[0],v[0]/100),(-X[1],Y[1],-Z[1],-v[1]/100),(X[2],-Y[2],Z[2],v[2]/100),(0,0,0,1))); me,own=mesh(n); o=put(n,m); tmp.append(o)
        if char>.05: o.material_slots[0].link='OBJECT'; o.material_slots[0].material=mat(own,char)
    cam.location=B(fr['cam']); q=(B(fr['look'])-cam.location).to_track_quat('-Z','Y'); cam.rotation_euler=q.to_euler(); cd.angle=math.radians(fr['fov'])
    for k,x,y,z,sz,age,*up in fr['puffs']:
        if k==5 and age<0: continue
        a=(1-age)**1.1
        if a<.05: continue
        me=bpy.data.meshes.new('q'); h=sz/200; me.from_pydata([(-h,-h,0),(h,-h,0),(h,h,0),(-h,h,0)],[],[(0,1,2,3)]); u=me.uv_layers.new(); [setattr(u.data[j],'uv',c) for j,c in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(blast(min(1,(1-age)*3)) if k==5 else sprite(k,a)); [setattr(d,'uv',((int(53*age**.85)%8+d.uv[0])/8,(7-int(53*age**.85)//8+d.uv[1])/8)) for d in u.data if k==5]; o=bpy.data.objects.new('q',me); C.objects.link(o); o.location=B((x,y,z)); o.rotation_euler=q.to_euler()
        if k==5: N=(cam.location-o.location).normalized(); T=Vector((up[0],-up[1],up[2])); T=(T-N*T.dot(N)).normalized(); R=T.cross(N); o.matrix_world=Matrix(((R.x,T.x,N.x,0),(R.y,T.y,N.y,0),(R.z,T.z,N.z,0),(0,0,0,1))); o.location=B((x,y,z))+T*.429*sz/100
        o.visible_shadow=False; tmp.append(o)
    for m in bpy.data.materials:
        if not m.name.startswith('sp') and m.use_nodes and not m.get('haze'): m['haze']=1; haze(m)
    r.filepath=f'{out}_{i}.png'; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(o) for o in tmp]
