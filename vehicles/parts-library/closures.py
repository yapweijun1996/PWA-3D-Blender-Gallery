# Derive closures (doors, bonnet, boot lid) for a vehicle: openings come from the chosen white body, panel
# skins come from a complete-car skin registered onto that body. Output: library parts <vehicle>-closures/*.glb
# Run: Blender -b -P closures.py -- <vehicle dir> [debug_render_prefix]
import bpy,bmesh,json,math,os,sys,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
H=os.path.dirname(os.path.abspath(__file__))
args=sys.argv[sys.argv.index('--')+1:];VD=os.path.abspath(args[0]);PRE=args[1] if len(args)>1 else ''
asm=json.load(open(VD+'/assembly.json'));bp=json.load(open(os.path.join(VD,asm['blueprint'])))
lib={p['id']:p for p in json.load(open(H+'/parts.json'))['parts']}
CL=asm['closures'];STEP=0.005
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(pid,name):
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=os.path.join(H,lib[pid]['file']))
    new=[o for o in bpy.data.objects if o not in before];o=[x for x in new if x.type=='MESH'][0]
    for x in new:
        if x is not o:bpy.data.objects.remove(x,do_unlink=True)
    o.name=name;return o
dims=bp['dimensions'];sz=lib[asm['parts']['body']]['size_m']
FIT=Matrix.Diagonal((dims['width']['value']/sz[0],dims['length']['value']/sz[1],dims['height']['value']/sz[2],1))
body=load(asm['parts']['body'],'body');body.data.transform(FIT)
skin=load(CL['skin'],'skin')
dg=bpy.context.evaluated_depsgraph_get();bvh=BVHTree.FromObject(body,dg)
# ---- register the skin onto the body: per-axis scale+offset, iterative closest point
V=np.array([v.co[:] for v in skin.data.vertices])
sel=(np.abs(V[:,0])<0.80)|(V[:,2]<0.6)          # ignore the fused mirrors
# init by bounding boxes, then trimmed ICP (best 50% of pairs) so the body's missing doors do not pull the fit
bv=np.array([v.co[:] for v in body.data.vertices]);vs=V[sel]
A=(bv.max(0)-bv.min(0))/(vs.max(0)-vs.min(0));B=bv.min(0)-vs.min(0)*A
for it in range(15):
    S=vs[::3];P=S*A+B
    near=[bvh.find_nearest(Vector(p),0.2) for p in P]
    okm=np.array([n[0] is not None for n in near]);d=np.array([n[3] if n[0] is not None else 9 for n in near])
    ok=okm&(d<=np.percentile(d[okm],50))
    Q=np.array([n[0][:] if n[0] is not None else (0,0,0) for n in near])
    src=S[ok];dst=Q[ok]
    for k in range(3):
        a,b=np.polyfit(src[:,k],dst[:,k],1);A[k]=a;B[k]=b
    err=np.sqrt(((src*A+B-dst)**2).sum(1)).mean()
print('REGISTER scale',A.round(4),'offset',B.round(4),'mean dist',round(float(err),4),'pairs',int(ok.sum()))
skin.data.transform(Matrix.Translation(B)@Matrix.Diagonal((*A,1)))
_bm=bmesh.new();_bm.from_mesh(skin.data)
bmesh.ops.delete(_bm,geom=[f for f in _bm.faces if abs(f.calc_center_median().x)>0.86 and f.calc_center_median().z>0.8],context='FACES')
for _ in range(3):
    _bm.edges.ensure_lookup_table()
    bmesh.ops.subdivide_edges(_bm,edges=[e for e in _bm.edges if e.calc_length()>0.025],cuts=1,use_grid_fill=False)
    bmesh.ops.triangulate(_bm,faces=_bm.faces[:])
_bm.to_mesh(skin.data);_bm.free();print('SKIN faces',len(skin.data.polygons))
sbvh=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())
# ---- openings by ray casting the body
def grid_open(ax,sign,urng,vrng,depth=0.04):
    """Closure cell: the complete-car skin has an outer surface here but the white body does not (body is absent or lies deeper)."""
    nu=int((urng[1]-urng[0])/STEP);nv=int((vrng[1]-vrng[0])/STEP);m=np.zeros((nv,nu),bool)
    for j in range(nv):
        for i in range(nu):
            u=urng[0]+(i+.5)*STEP;v=vrng[0]+(j+.5)*STEP
            if ax=='x':o=Vector((sign*3,u,v));d=Vector((-sign,0,0))
            else:o=Vector((u,v,3));d=Vector((0,0,-1))
            hs=sbvh.ray_cast(o,d,6)
            if hs[0] is None:continue
            hb=bvh.ray_cast(o,d,6)
            m[j,i]=hb[0] is None or (hb[0]-o).length>(hs[0]-o).length+depth
    return m
def components(m):
    nv,nu=m.shape;lab=np.zeros(m.shape,int);out=[];k=0
    for j in range(nv):
        for i in range(nu):
            if m[j,i] and not lab[j,i]:
                k+=1;st=[(j,i)];lab[j,i]=k;cells=[];border=False
                while st:
                    a,b=st.pop();cells.append((a,b))
                    if a in(0,nv-1) or b in(0,nu-1):border=True
                    for da,db in((1,0),(-1,0),(0,1),(0,-1)):
                        x,y=a+da,b+db
                        if 0<=x<nv and 0<=y<nu and m[x,y] and not lab[x,y]:lab[x,y]=k;st.append((x,y))
                out.append((k,cells,border))
    return lab,out
res={}
YR=(-1.5,1.7);ZR=(0.15,1.45)
def cell_uv(mask,urng,vrng):
    js,is_=np.nonzero(mask);return urng[0]+(is_+.5)*STEP,vrng[0]+(js+.5)*STEP
for sx,side in((1,'l'),(-1,'r')):
    m=grid_open('x',sx,YR,ZR);lab,cs=components(m)
    big=max(cs,key=lambda c:len(c[1]));mask=(lab==big[0])
    # B-pillar: column (y) between the doors where the white body reaches the outer surface over most of the window height
    best=None
    for i in range(int((-0.6-YR[0])/STEP),int((0.8-YR[0])/STEP)):
        y=YR[0]+(i+.5)*STEP;hits=0;n=0
        for zz in np.arange(0.95,1.25,0.02):
            h=bvh.ray_cast(Vector((sx*3,y,zz)),Vector((-sx,0,0)),6);n+=1
            if h[0] is not None and sx*h[0].x>0.55:hits+=1
        if best is None or hits>best[0]:best=(hits/n,i,y) if False else (hits,i,y)
    split=best[1];print('BPILLAR',side,'y',round(best[2],3),'coverage',best[0])
    for n,part in(('door_f'+side,np.where(np.arange(mask.shape[1])[None,:]<split,mask,False)),('door_r'+side,np.where(np.arange(mask.shape[1])[None,:]>split+2,mask,False))):
        ys,zs=cell_uv(part,YR,ZR)
        yy=YR[0]+(np.arange(part.shape[1])+.5)*STEP;zz=ZR[0]+(np.arange(part.shape[0])+.5)*STEP
        lim=CL['clip'][n[:-1]]
        part=part&((yy>=lim['y'][0])&(yy<=lim['y'][1]))[None,:]&((zz<=lim['z_max']))[:,None]
        ys,zs=cell_uv(part,YR,ZR)
        res[n]={'axis':'x','sign':sx,'urng':YR,'vrng':ZR,'mask':part,'bbox':[ys.min(),ys.max(),zs.min(),zs.max()]}
        print('OPENING',n,int(part.sum()),'y',round(ys.min(),3),round(ys.max(),3),'z',round(zs.min(),3),round(zs.max(),3))
for name,yr in(('bonnet',(-2.2,-0.5)),('boot',(1.0,2.2))):
    XR=(-0.85,0.85);m=grid_open('z',1,XR,yr);lab,cs=components(m)
    aps=[c for c in cs if len(c[1])>4000 and not c[2]]
    mask=np.zeros(m.shape,bool)
    for c in aps:mask|=(lab==c[0])
    yy=yr[0]+(np.arange(mask.shape[0])+.5)*STEP;lim=CL['clip'][name]
    mask=mask&((yy>=lim['y'][0])&(yy<=lim['y'][1]))[:,None]
    xs,ys=cell_uv(mask,XR,yr)
    res[name]={'axis':'z','urng':XR,'vrng':yr,'mask':mask,'bbox':[xs.min(),xs.max(),ys.min(),ys.max()]}
    print('OPENING',name,int(mask.sum()),'x',round(xs.min(),3),round(xs.max(),3),'y',round(ys.min(),3),round(ys.max(),3))
# ---- cut the panels out of the registered skin
gap=CL['gap_m'];th=CL['thickness_m']
from mathutils.bvhtree import BVHTree as _B
def in_mask(r,u,v,shrink):
    i=int((u-r['urng'][0])/STEP);j=int((v-r['vrng'][0])/STEP);k=int(math.ceil(shrink/STEP))
    m=r['mask']
    if j-k<0 or i-k<0 or j+k>=m.shape[0] or i+k>=m.shape[1]:return False
    return bool(m[j-k:j+k+1,i-k:i+k+1].all())
out_dir=os.path.join(H,'parts',CL['library_key']);os.makedirs(out_dir,exist_ok=True)
index=json.load(open(H+'/parts.json'))
made=[]
for name,r in res.items():
    bm=bmesh.new();bm.from_mesh(skin.data);bm.faces.ensure_lookup_table()
    keep=set()
    for f in bm.faces:
        c=f.calc_center_median();nrm=f.normal
        if r['axis']=='x':
            if r['sign']*c.x<0.3 or r['sign']*nrm.x<0.2:continue
            if in_mask(r,c.y,c.z,gap):keep.add(f.index)
        else:
            if nrm.z<0.2 or c.z<0.5:continue
            if in_mask(r,c.x,c.y,gap):keep.add(f.index)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in keep],context='FACES')
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
    if len(me.polygons)==0:print('EMPTY',name);continue
    # thickness towards the inside
    sol=ob.modifiers.new('t','SOLIDIFY');sol.thickness=th;sol.offset=-1.0
    bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier='t')
    vs=[v.co for v in me.vertices];mn=Vector([min(v[i] for v in vs) for i in range(3)]);mx=Vector([max(v[i] for v in vs) for i in range(3)])
    # hinge: doors at the front edge (outer side), bonnet at the rear edge (top), boot lid at the front edge (top)
    if r['axis']=='x':piv=Vector((mx.x if r['sign']>0 else mn.x,mn.y,(mn.z+mx.z)/2));axis=[0,0,1];open_deg=-65*r['sign']
    elif name=='bonnet':piv=Vector((0,mx.y,mx.z));axis=[1,0,0];open_deg=-45
    else:piv=Vector((0,mn.y,mx.z));axis=[1,0,0];open_deg=60
    me.transform(Matrix.Translation(-piv));ob.location=piv
    for p in me.polygons:p.use_smooth=True
    fp=os.path.join(out_dir,name+'.glb')
    for o in bpy.data.objects:o.select_set(o is ob)
    bpy.ops.export_scene.gltf(filepath=fp,export_format='GLB',use_selection=True)
    pid=CL['library_key']+'/'+name
    index['parts']=[p for p in index['parts'] if p['id']!=pid]
    index['parts'].append({'id':pid,'source':CL['skin'],'category':name,'file':os.path.relpath(fp,H),'tris':sum(len(p.vertices)-2 for p in me.polygons),
        'size_m':[round(v,3) for v in (mx-mn)],'hinge_m':[round(v,4) for v in piv],'hinge_axis':axis,'open_deg':open_deg,'status':'candidate',
        'notes':'cut from %s registered onto %s; car-space, origin at hinge'%(CL['skin'],asm['parts']['body'])})
    made.append(name);print('CLOSURE',name,len(me.polygons),'hinge',[round(v,3) for v in piv])
index['parts'].sort(key=lambda p:p['id']);json.dump(index,open(H+'/parts.json','w'),indent=2);open(H+'/parts.json','a').write('\n')
print('MADE',made)
