"""Renders moments of a fight from the output of Tests/fights, to judge the camera work without Unreal.
python film_fight.py fight.json out_name"""
import sys, json, struct, os, math; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import kit; from kit import *; import battlefield as T
from mathutils import Quaternion
R0=H+'/../Unreal/'; I=R0+'Import'; data=json.load(open(sys.argv[1])); out=sys.argv[2]; kit.reset(); sc=bpy.context.scene; C=sc.collection
def tex(nt,p,col): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p,check_existing=True); t.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; return t
def ground(n):
    """The same layers as M_Ground in Unreal/Import/import_assets.py."""
    own=n; m=bpy.data.materials.new(n+'_0'); m.use_nodes=True; nt=m.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); L=nt.links.new; X=nt.nodes.new
    tiles={'GroundNear':(17/.7,10.5/.7),'GroundFar':((T.X1-T.X0+2)/.7,(T.Y1-T.Y0+2.5)/.7)}[n]; uv=X('ShaderNodeTexCoord'); mp=X('ShaderNodeMapping'); mp.inputs[3].default_value=(*tiles,1); L(uv.outputs['UV'],mp.inputs[0])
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
    ro=mix(r,mix(g,sep(px('Soil_M',0))[1],sep(px('Turf_M',0))[1]),sep(px('Stones_M',0))[1]); L(mix(k[1],ro,(.07,.07,.07,1)),b.inputs['Roughness']); L(mix(k[1],(.10,.10,.10,1),(.5,.5,.5,1)),b.inputs['Specular IOR Level'])
    nn=mix(k[1],mix(r,mix(g,px('Soil_N',0),px('Turf_N',0)),px('Stones_N',0)),(.5,.5,1,1)); s3=sep(nn); j=X('ShaderNodeCombineColor'); L(s3[0],j.inputs[0]); L(ma('SUBTRACT',1.,s3[1]),j.inputs[1]); L(s3[2],j.inputs[2]); nm=X('ShaderNodeNormalMap'); L(j.outputs[0],nm.inputs[1]); L(nm.outputs[0],b.inputs['Normal']); return m
def mat(n,char=0):
    k=f'{n}_{round(char,1)}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    if n.startswith('Ground'): return ground(n)
    if n=='Canopy':
        from kit import clear
        return clear()
    m=bpy.data.materials.new(k); m.use_nodes=True; nt=m.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); T=f'{I}/Textures/T_{n}_'
    if n.startswith('Wood') or n.endswith('Leaf'):
        t=tex(nt,I+f'/Textures/T_{"Wood" if n[:4]=="Wood" else n}_BC.png',1); b.inputs['Roughness'].default_value=.85; b.inputs['Specular IOR Level'].default_value=.15; nt.links.new(t.outputs[0],b.inputs['Base Color']); gt=nt.nodes.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=.36; nt.links.new(t.outputs[1],gt.inputs[0]); tr=nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(t.outputs[0],tr.inputs[0]); a=nt.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value=.3; nt.links.new(b.outputs[0],a.inputs[1]); nt.links.new(tr.outputs[0],a.inputs[2]); c=nt.nodes.new('ShaderNodeMixShader'); c.name='cut'; v=nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(gt.outputs[0],c.inputs[0]); nt.links.new(v.outputs[0],c.inputs[1]); nt.links.new(a.outputs[0],c.inputs[2]); o=next(q for q in nt.nodes if q.type=='OUTPUT_MATERIAL'); nt.links.new(c.outputs[0],o.inputs[0]); return m
    if not os.path.exists(T+'BC.jpg'): return m
    mx=nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[0].default_value=char; bt=tex(nt,I+'/Textures/T_Burnt_BC.jpg',1); uv=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs[3].default_value=(3,3,1); nt.links.new(uv.outputs['UV'],mp.inputs[0]); nt.links.new(mp.outputs[0],bt.inputs[0]); nt.links.new(bt.outputs[0],mx.inputs[2]); gv=nt.nodes.new('ShaderNodeVectorMath'); gv.operation='SCALE'; gv.inputs[3].default_value=next((float(q.split()[1]) for q in open(f'{I}/gain.txt') if q.strip() and q[0]!='#' and n.startswith(q.split()[0])),1.); nt.links.new(tex(nt,T+'BC.jpg',1).outputs[0],gv.inputs[0]); nt.links.new(gv.outputs[0],mx.inputs[1]); nt.links.new(mx.outputs[0],b.inputs['Base Color']); s=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(nt,T+'M.jpg',0).outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs['Roughness']); nt.links.new(s.outputs[2],b.inputs['Metallic'])
    if char>.5: [nt.links.remove(l) for k in ('Roughness','Metallic') for l in list(b.inputs[k].links)]; b.inputs['Roughness'].default_value=.94; b.inputs['Metallic'].default_value=0
    if os.path.exists(T+'N.jpg'):
        c=nt.nodes.new('ShaderNodeSeparateColor'); j=nt.nodes.new('ShaderNodeCombineColor'); v=nt.nodes.new('ShaderNodeMath'); v.operation='SUBTRACT'; v.inputs[0].default_value=1; nt.links.new(tex(nt,T+'N.jpg',0).outputs[0],c.inputs[0]); nt.links.new(c.outputs[0],j.inputs[0]); nt.links.new(c.outputs[1],v.inputs[1]); nt.links.new(v.outputs[0],j.inputs[1]); nt.links.new(c.outputs[2],j.inputs[2]); q=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(j.outputs[0],q.inputs[1]); nt.links.new(q.outputs[0],b.inputs['Normal'])
    return m
M={}
def mesh(n):   # n without SM_
    if n in M: return M[n]
    old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{I}/Meshes/SM_{n}.fbx'); o=(set(bpy.data.objects)-old).pop(); bpy.context.view_layer.update(); me=o.data; me.transform(o.matrix_world); bpy.data.objects.remove(o); own='Canopy' if n.endswith('_Glass') else n if os.path.exists(f'{I}/Textures/T_{n}_BC.jpg') else n.rsplit('_',1)[0]; me.materials.clear(); me.materials.append(mat(own)); M[n]=(me,own); return M[n]
def put(n,m=None): o=bpy.data.objects.new(n,mesh(n)[0]); C.objects.link(o); o.matrix_world=m or Matrix(); return o
for n in ('GroundNear','GroundFar','Country','RuinBrick','RuinPlaster','RuinTimber','Wire'): put(n)
FS=[open(R0+f'Content/Data/{q}.bin','rb') for q in ('scatter','country')]
for g,f in [(g,f) for f in FS for g in range(struct.unpack('<i',f.read(4))[0])]:
    nm,cnt=struct.unpack('<16si',f.read(20)); nm=nm.split(b'\0')[0].decode()
    if nm.startswith('Wood'):   # tens of thousands of far trees: one model, or Blender takes minutes over them
        me=mesh(nm)[0]; import numpy as np; V=np.array([v.co for v in me.vertices]); U=np.array([q.uv[:] for q in me.uv_layers[0].data]); Q=np.array([[me.loops[l].vertex_index for l in p.loop_indices] for p in me.polygons]); A=np.frombuffer(f.read(32*cnt),'<f4').reshape(-1,8); w=2*np.arctan2(-A[:,5],A[:,6]); P=A[:,:3]*(.01,-.01,.01); R=np.stack([np.stack([np.cos(w),-np.sin(w)],-1),np.stack([np.sin(w),np.cos(w)],-1)],1)
        W=np.concatenate([np.einsum('nij,vj->nvi',R,V[:,:2]),np.broadcast_to(V[None,:,2:],(cnt,len(V),1))],-1)*A[:,7,None,None]+P[:,None]; F=(Q[None]+np.arange(cnt)[:,None,None]*len(V)).reshape(-1,4); j=bpy.data.meshes.new(nm+'all'); j.from_pydata(W.reshape(-1,3).tolist(),[],F.tolist()); j.uv_layers.new().data.foreach_set('uv',np.tile(U,(cnt,1)).astype('f').ravel()); N=np.tile(np.array([v.normal for v in me.vertices]),(cnt,1)); j.materials.append(me.materials[0]); o=bpy.data.objects.new(nm+'all',j); C.objects.link(o); continue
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
    end=nt.nodes['cut'].inputs[2] if 'cut' in nt.nodes else o.inputs[0]; src=end.links[0].from_socket; c=nt.nodes.new('ShaderNodeCameraData'); f=nt.nodes.new('ShaderNodeMath'); f.operation='SUBTRACT'; f.inputs[1].default_value=6.; g=nt.nodes.new('ShaderNodeMath'); g.operation='MULTIPLY'; g.inputs[1].default_value=-.0025; e=nt.nodes.new('ShaderNodeMath'); e.operation='EXPONENT'; r=nt.nodes.new('ShaderNodeMath'); r.operation='SUBTRACT'; r.inputs[0].default_value=1.; r.use_clamp=True
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(.335,.345,.350,1); em.inputs[1].default_value=1.; x=nt.nodes.new('ShaderNodeMixShader'); L=nt.links.new; L(c.outputs['View Distance'],f.inputs[0]); L(f.outputs[0],g.inputs[0]); L(g.outputs[0],e.inputs[0]); L(e.outputs[0],r.inputs[1]); L(r.outputs[0],x.inputs[0]); L(src,x.inputs[1]); L(em.outputs[0],x.inputs[2]); L(x.outputs[0],end)
w=bpy.data.worlds.new('w'); sc.world=w; nt=w.node_tree; bg=nt.nodes['Background']
import numpy as np
q=bpy.data.images.load(f'{I}/Textures/T_Sky.jpg'); q.scale(4096,1024); a=np.empty(4096*1024*4,np.float32); q.pixels.foreach_get(a); a=np.roll(a.reshape(1024,4096,4),-round(.177*4096),1); low=np.repeat(a[:1],1024,0); e=bpy.data.images.new('sky',4096,2048); e.pixels.foreach_set(np.concatenate([low,a]).ravel()); et=nt.nodes.new('ShaderNodeTexEnvironment'); et.image=e; nt.links.new(et.outputs[0],bg.inputs[0]); lp=nt.nodes.new('ShaderNodeLightPath'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value=1.25; mr.inputs[4].default_value=1.; nt.links.new(lp.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],bg.inputs[1])
l=bpy.data.lights.new('s','SUN'); l.energy=9.; l.angle=.012; l.color=(1,.88,.74); s=bpy.data.objects.new('s',l); C.objects.link(s); s.rotation_euler=Vector((8.2,3.4,-4.4)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cd.clip_end=2000; cam=bpy.data.objects.new('c',cd); C.objects.link(cam); sc.camera=cam
def film(q):
    """One picture of simulated fire or smoke, lit exactly as M_Pyro in Unreal/Import/import_assets.py does it."""
    name,m,cells,sun,sky,smoke,(mix,fire,fade)=q[0],q[1:13],q[13:17],q[17:21],q[21:25],q[25:29],q[29:32]; C=lambda s,u,v: sheet(name[:-1]+s)[int(v*8+.5)*SH:int(v*8+.5)*SH+SH,int(u*8+.5)*SH:int(u*8+.5)*SH+SH]
    A,H=[C(s,*cells[:2])*(1-mix)+C(s,*cells[2:])*mix for s in 'AB']; L=lambda f: (A@np.array(f[:3],'f')+H[...,0]*f[3])[...,None]; x=H[...,1:2]; o=H[...,2:3]*fade; return np.concatenate([(L(sun)*np.array((3.3,2.85,2.35),'f')+L(sky)*np.array((.55,.62,.72),'f'))*np.array(smoke[:3],'f')*o+np.concatenate([x**2*9,x**3*7.4,x**5*2.2],-1)*fire*fade,o],-1)
SHEETS,SH={},256
def sheet(n):
    if n not in SHEETS: from PIL import Image; SHEETS[n]=np.asarray(Image.open(f'{os.environ.get("PYRO",I+"/Textures")}/{n}.jpg').convert('RGB').resize((SH*8,SH*8),2),np.float32)/255
    return SHEETS[n]
def spot(q):
    """A flash, spark or tracer: M_Sprite."""
    n=q[0]; c=q[13:17]; from PIL import Image
    if n not in SHEETS: SHEETS[n]=np.asarray(Image.open(f'{I}/Textures/{n}.png').convert('RGBA').resize((128,128)),np.float32)/255
    t=SHEETS[n]; a=t[...,3:]*c[3]; return np.concatenate([t[...,:3]**2.2*np.array(c[:3],'f')*a,a],-1)
def quad(a,m,k):
    """A picture that covers what is behind it and adds its own light."""
    h,w=a.shape[:2]; im=bpy.data.images.new(f'sp{k}',w,h,alpha=True,float_buffer=True); im.alpha_mode='CHANNEL_PACKED'; im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(a[::-1].astype('f').ravel()); mt=bpy.data.materials.new(f'sp{k}'); mt.use_nodes=True; nt=mt.node_tree; nt.nodes.clear(); X=nt.nodes.new; L=nt.links.new
    t=X('ShaderNodeTexImage'); t.image=im; t.extension='EXTEND'; e=X('ShaderNodeEmission'); g=X('ShaderNodeBsdfTransparent'); v=X('ShaderNodeMath'); v.operation='SUBTRACT'; v.inputs[0].default_value=1; ad=X('ShaderNodeAddShader'); o=X('ShaderNodeOutputMaterial'); L(t.outputs[0],e.inputs[0]); L(t.outputs[1],v.inputs[1]); L(v.outputs[0],g.inputs[0]); L(e.outputs[0],ad.inputs[0]); L(g.outputs[0],ad.inputs[1]); L(ad.outputs[0],o.inputs[0])
    me=bpy.data.meshes.new('q'); me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]); u=me.uv_layers.new(); [setattr(u.data[j],'uv',c) for j,c in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(mt); ob=bpy.data.objects.new('q',me); C.objects.link(ob); ob.matrix_world=place(m); ob.location+=(cam.location-ob.location).normalized()*.004*(k%50); ob.visible_shadow=False; ob.visible_diffuse=False; ob.visible_glossy=False; return ob
def place(v): X,Y,Z=(Vector(v[j:j+3]) for j in (3,6,9)); return Matrix(((X[0],-Y[0],Z[0],v[0]/100),(-X[1],Y[1],-Z[1],-v[1]/100),(X[2],-Y[2],Z[2],v[2]/100),(0,0,0,1)))
B=lambda v: Vector((v[0]/100,-v[1]/100,v[2]/100))
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP',10)); sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=300; r.resolution_x,r.resolution_y=[int(q) for q in os.environ.get('RES','800x450').split('x')]; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS',2)); sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=float(os.environ.get('EXP','-.25')); sc.view_settings.look='AgX - Medium High Contrast'
for i,fr in enumerate(data):
    tmp=[]
    for p in fr['parts']:
        n,char=p[0][3:],p[1]; v=p[2:]; m=place(v); me,own=mesh(n); o=put(n,m); tmp.append(o)
        if char>.05: o.material_slots[0].link='OBJECT'; o.material_slots[0].material=mat(own,char)
    cam.location=B(fr['cam']); q=(B(fr['look'])-cam.location).to_track_quat('-Z','Y'); cam.rotation_euler=q.to_euler(); cd.angle=math.radians(fr['fov'])
    for k,q in enumerate(fr['films']): tmp.append(quad(film(q),q[1:13],k))
    for k,q in enumerate(fr['sprites']):
        if q[0]!='T_Scorch': tmp.append(quad(spot(q),q[1:13],1000+k))
    for m in bpy.data.materials:
        if not m.name.startswith('sp') and m.use_nodes and not m.get('haze'): m['haze']=1; haze(m)
    r.filepath=f'{out}_{i}.png'; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(o) for o in tmp]; [bpy.data.materials.remove(m) for m in list(bpy.data.materials) if m.name.startswith('sp')]; [bpy.data.images.remove(m) for m in list(bpy.data.images) if m.name.startswith('sp')]
