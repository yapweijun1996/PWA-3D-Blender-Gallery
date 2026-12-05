# Body v2: shell + wheel arches + glass/bumper/seam materials + wheels. Run: Blender -b -P body2.py -- out.glb|- render_prefix
import bpy,bmesh,json,math,os,sys,numpy as np
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__))
exec(open(H+'/body.py').read())
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['-','']
OUT,PRE=args[0],args[1] if len(args)>1 else ''
gs=np.load(H+'/glass_side.npy');gt=np.load(H+'/glass_top.npy')
def mat(n,c,met=0.0,rough=0.5,alpha=1.0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=c;b.inputs['Metallic'].default_value=met;b.inputs['Roughness'].default_value=rough
    return m
MATS=[mat('CarPaintRed',(0.46,0.008,0.014,1),0.28,0.26),mat('Glass',(0.02,0.03,0.04,1),0,0.04),mat('Trim',(0.015,0.015,0.017,1),0,0.6)]
for m in MATS:ob.data.materials.append(m)
ob.name='body'
# UV must exist BEFORE the boolean so it is preserved: set below via placeholder
SEAMS=[bp['anchors']['door_fl']['hinge']['pos'][1],bp['anchors']['door_rl']['hinge']['pos'][1],1.20]
# ---- UVs + baked paint/glass/trim texture (crisp edges independent of mesh density)
TU,TV=4096,1280;TVM=1024
P=np.array([[ (x,ys[i],z) for (x,z) in rings[i]] for i in range(N)])   # (N,M,3) pre-boolean ring positions
seg=np.linalg.norm(np.diff(np.concatenate([P[:,:,[0,2]],P[:,:1,[0,2]]],axis=1),axis=1),axis=2)  # (N,M)
cum=np.concatenate([np.zeros((N,1)),np.cumsum(seg,axis=1)],axis=1);cum=cum/cum[:,-1:]   # (N,M+1) u per vertex
# set loop UVs
me=ob.data
uv=me.uv_layers.new(name='UVMap')
# vertex (station i, j) -> index i*M+j ; fan-cap centre vertices handled separately
for poly in me.polygons:
    vids=[me.loops[l].vertex_index for l in poly.loop_indices]
    capc=[v for v in vids if v>=N*M]
    for li in poly.loop_indices:
        vi=me.loops[li].vertex_index
        if capc:
            _p=me.vertices[vi].co;_off=0.0 if capc[0]==N*M else 0.5
            uv.data[li].uv=(_off+((_p.x+0.9)/1.8)*0.5,0.8+0.2*((_p.z-0.2)/0.8))
        else:
            i,j=divmod(vi,M)
            uu=cum[i,j]
            if j==0 and any(o%M==M-1 for o in vids):uu=1.0
            uv.data[li].uv=(uu,i/(N-1)*0.8)
th_,tw_=gt.shape
Ux=np.linspace(0,1,TU,endpoint=False)+0.5/TU
rowsV=np.linspace(0,1,TVM)
img=np.zeros((TV,TU,4),np.float32);orm=np.zeros((TV,TU,4),np.float32);img[...,3]=1;orm[...,3]=1
PAINT=np.array([0.46,0.008,0.014]);GLASS=np.array([0.02,0.03,0.04]);TRIM=np.array([0.015,0.015,0.017])
def lookup(m,px,py,r=2):
    ok=(px>=r)&(py>=r)&(px<m.shape[1]-r)&(py<m.shape[0]-r)
    pxc=np.clip(px,r,m.shape[1]-r-1);pyc=np.clip(py,r,m.shape[0]-r-1);res=np.zeros(px.shape,bool)
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):res|=m[pyc+dy,pxc+dx]
    return res&ok
for r_ in range(TVM):
    sf=rowsV[r_]*(N-1);s0=int(min(sf,N-2));t=sf-s0
    c0=cum[s0];c1=cum[s0+1];p0=np.concatenate([P[s0],P[s0,:1]]);p1=np.concatenate([P[s0+1],P[s0+1,:1]])
    # positions at texel u on each station, then blend
    def at(c,p):return np.stack([np.interp(Ux,c,p[:,k]) for k in range(3)],axis=1)
    pt=at(c0,p0)*(1-t)+at(c1,p1)*t
    # outward normal from ring tangent
    dx_=np.interp(Ux+1e-4,c0,p0[:,0])-np.interp(Ux-1e-4,c0,p0[:,0]);dz_=np.interp(Ux+1e-4,c0,p0[:,2])-np.interp(Ux-1e-4,c0,p0[:,2])
    nl=np.hypot(dx_,dz_)+1e-9;nx=dz_/nl;nz=-dx_/nl
    X,Y,Z=pt[:,0],pt[:,1],pt[:,2]
    cls=np.zeros(TU,int)
    pxs=(x0+(Y+L/2)/L*(x1-x0)).astype(int);pys=(ground-Z/HT*(ground-roof)).astype(int)
    cols=(tw_/2-X/(W/2)*(wmax/2)).astype(int);rws=(y0+(Y+L/2)/L*(y1-y0)).astype(int)
    side_g=(np.abs(nx)>0.45)&lookup(gs,pxs,pys,2)
    top_g=(nz>0.2)&(Z>0.8)&lookup(gt,cols,rws,1)
    bump=(Z<0.50)&(np.abs(Y)>1.82)
    seam=(np.abs(nx)>0.6)&(Z>0.36)&(Z<0.92)&(np.any([np.abs(Y-s_)<0.004 for s_ in SEAMS],axis=0)|(np.abs(Z-0.358)<0.003)&(Y>SEAMS[0])&(Y<1.20))
    cls[bump|seam]=2;cls[side_g|top_g]=1
    for k,col in enumerate((PAINT,GLASS,TRIM)):
        img[r_,cls==k,:3]=col
    orm[r_,:,1]=np.where(cls==0,0.26,np.where(cls==1,0.04,0.6));orm[r_,:,2]=np.where(cls==0,0.28,0.0)
# cap regions (planar projection) in rows TVM..TV
for r_ in range(TVM,TV):
    Zc=0.2+((r_-TVM+0.5)/(TV-TVM))*0.8
    cls_=2 if Zc<0.50 else 0
    img[r_,:,:3]=np.where(cls_==2,TRIM,PAINT);orm[r_,:,1]=0.6 if cls_==2 else 0.26;orm[r_,:,2]=0.0 if cls_==2 else 0.28
def mkimg(name,arr):
    im=bpy.data.images.new(name,TU,TV,alpha=False);im.pixels=arr[::-1].ravel() if False else arr.ravel();im.pack();return im
imc=bpy.data.images.new('body_color',TU,TV);imc.pixels=img.ravel();imc.pack()
imo=bpy.data.images.new('body_orm',TU,TV);imo.pixels=orm.ravel();imo.pack();imo.colorspace_settings.name='Non-Color'
mb=bpy.data.materials.new('CarBody');mb.use_nodes=True;nt=mb.node_tree;bsdf=nt.nodes['Principled BSDF']
tc=nt.nodes.new('ShaderNodeTexImage');tc.image=imc
to=nt.nodes.new('ShaderNodeTexImage');to.image=imo
sp=nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(tc.outputs['Color'],bsdf.inputs['Base Color'])
nt.links.new(to.outputs['Color'],sp.inputs['Color'])
nt.links.new(sp.outputs['Green'],bsdf.inputs['Roughness']);nt.links.new(sp.outputs['Blue'],bsdf.inputs['Metallic'])
me.materials.clear();me.materials.append(mb);me.materials.append(MATS[2])
for p in me.polygons:p.material_index=0
SEAMS_=SEAMS
# ---- wheel arches (boolean)
WY=[bp['anchors']['wheel_fl']['pos'][1],bp['anchors']['wheel_rl']['pos'][1]];WZ=bp['anchors']['wheel_fl']['pos'][2]
R_ARCH=0.37
for wy in WY:
    for sx in (1,-1):
        bpy.ops.mesh.primitive_cylinder_add(radius=R_ARCH,depth=0.32,vertices=48,location=(sx*0.80,wy,WZ),rotation=(0,math.radians(90),0))
        cyl=bpy.context.object
        mod=ob.modifiers.new('arch','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cyl;mod.solver='EXACT'
        bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier='arch')
        bpy.data.objects.remove(cyl,do_unlink=True)
# arch lining faces (boolean cut surfaces) -> trim material
for p in me.polygons:
    c=p.center
    if min(math.hypot(c.y-wy,c.z-WZ) for wy in WY)<R_ARCH+0.004 and abs(c.x)<0.84 and abs(p.normal.x)<0.97:p.material_index=1
print("BAKED",TU,TV)
# ---- wheels from the Tripo part
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=H+'/../parts/wheel-tripo.glb')
new=[o for o in bpy.data.objects if o not in before]
wm=[o for o in new if o.type=='MESH'][0]
for o in new:
    if o is not wm:bpy.data.objects.remove(o,do_unlink=True)
wm.parent=None;wm.matrix_world=Matrix.Identity(4)
bpy.context.view_layer.objects.active=wm
dm=wm.modifiers.new('dec','DECIMATE');dm.ratio=0.43;bpy.ops.object.modifier_apply(modifier='dec')
D=bp['tyre']['diameter']['value'];TW=bp['tyre']['width']
for name in ('wheel_fl','wheel_fr','wheel_rl','wheel_rr'):
    a=bp['anchors'][name];sxn=1 if a['pos'][0]>0 else -1
    o=bpy.data.objects.new(name,wm.data);bpy.context.scene.collection.objects.link(o)
    o.scale=(D,D*0.86,D);o.rotation_euler=(0,0,math.radians(90*sxn));o.location=(a['pos'][0]*1.0,a['pos'][1],a['pos'][2]-0.5*D)
bpy.data.objects.remove(wm,do_unlink=True)
# ---- output
if OUT!='-':bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB')
if PRE:
    sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1000;sc.render.resolution_y=600
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.6,0.62,1)
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(30)));bpy.context.object.data.energy=4
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam
    for i,(loc,tg) in enumerate([((4.6,-4.2,2.0),(0,0,0.65)),((-4.4,4.4,1.8),(0,0,0.65)),((6.5,0,0.9),(0,0,0.7)),((0,-6,1.4),(0,0,0.7))]):
        cam.location=loc;cam.rotation_euler=(Vector(tg)-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=PRE+str(i);bpy.ops.render.render(write_still=True)
