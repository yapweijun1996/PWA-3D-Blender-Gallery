# Split downloaded models into normalized library parts.
# Run: Blender -b -P ingest.py            (all sources)   |  -- key1 key2  (only these)
# Car space: metres, front -y, left +x, up z, ground z=0, centred on x/y. Part files keep car-space placement.
import bpy,bmesh,json,math,os,sys
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__))
SRC=json.load(open(H+'/sources.json'))['sources']
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
LIB=H+'/parts';os.makedirs(LIB,exist_ok=True)
idx_path=H+'/parts.json'
index=json.load(open(idx_path)) if os.path.exists(idx_path) else {'parts':[]}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def import_join(path,keep=None):
    bpy.ops.import_scene.gltf(filepath=path)
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    if keep:   # normalisation uses the whole model, so remember its extent and keep only the named objects
        bpy.context.view_layer.update()
        allv=[o.matrix_world@v.co for o in ms for v in o.data.vertices]
        global KEEP_EXTENT;KEEP_EXTENT=(Vector([min(v[i] for v in allv) for i in range(3)]),Vector([max(v[i] for v in allv) for i in range(3)]))
        for o in ms:
            if o.name not in keep:bpy.data.objects.remove(o,do_unlink=True)
        ms=[o for o in bpy.data.objects if o.type=='MESH']
    for o in bpy.data.objects:o.select_set(False)
    for o in ms:
        mw=o.matrix_world.copy();o.parent=None;o.matrix_world=mw
    for o in [o for o in bpy.data.objects if o.type!='MESH']:bpy.data.objects.remove(o,do_unlink=True)
    for o in ms:o.select_set(True)
    bpy.context.view_layer.objects.active=ms[0]
    if len(ms)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    return o
def bbox(o):
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    mn=Vector([min(v[i] for v in vs) for i in range(3)]);mx=Vector([max(v[i] for v in vs) for i in range(3)]);return mn,mx
def xform(o,M):
    o.data.transform(M);o.data.update()
def downscale_images(maxpx=1024):
    for im in bpy.data.images:
        if im.size[0]>maxpx or im.size[1]>maxpx:im.scale(maxpx,maxpx)
def export(objs,path):
    for o in bpy.data.objects:o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True)
def tris(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
def separate_loose(o):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.to_mesh(o.data);bm.free()
    for x in bpy.data.objects:x.select_set(x is o)
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
    return [x for x in bpy.data.objects if x.type=='MESH']
def classify(parts):
    big=max(parts,key=lambda p:len(p.data.polygons))
    out={}
    for p in parts:
        mn,mx=bbox(p);c=(mn+mx)/2;s=mx-mn
        if p is big:k='body_shell'
        elif mx.z<0.40 and s.z<0.40:k='underbody'
        elif c.y<-1.05:k='engine_bay'
        elif -1.0<c.y<-0.2 and 0.55<c.z<1.15 and s.x<0.5 and s.z<0.55 and s.y<0.35 and s.x>0.2:k='steering_wheel'
        elif -0.9<c.y<1.1 and s.z>0.35 and 0.25<s.x<0.8 and s.y>0.25:k='seat'
        else:k='cabin_misc'
        out.setdefault(k,[]).append(p)
    return out
def join(objs,name):
    for x in bpy.data.objects:x.select_set(x in objs)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;o.name=name;return o
def record(pid,src,cat,o,path,status,notes=''):
    mn,mx=bbox(o)
    index['parts']=[p for p in index['parts'] if p['id']!=pid]
    index['parts'].append({'id':pid,'source':src['key'],'category':cat,'file':os.path.relpath(path,H),'tris':tris(o),
        'size_m':[round(v,3) for v in (mx-mn)],'min_m':[round(v,3) for v in mn],'max_m':[round(v,3) for v in mx],'status':status,'notes':notes})
    print('PART',pid,cat,tris(o),[round(v,3) for v in (mx-mn)],status)
for src in SRC:
    if only and src['key'] not in only:continue
    path=os.path.normpath(os.path.join(H,os.path.expanduser(src['file'])))
    reset();o=import_join(path,src.get('keep_objects'));d=os.path.join(LIB,src['key']);os.makedirs(d,exist_ok=True)
    if src['kind']=='car':
        mn,mx=bbox(o)
        # orientation: the roof (top 15% of height) sits behind the middle on a sedan -> front is -y
        h=mx.z-mn.z;top=[(o.matrix_world@v.co).y for v in o.data.vertices if (o.matrix_world@v.co).z>mx.z-0.15*h]
        if sum(top)/len(top)<(mn.y+mx.y)/2:xform(o,Matrix.Rotation(math.pi,4,'Z'))
        if src.get('keep_objects'):mn,mx=KEEP_EXTENT
        else:mn,mx=bbox(o)
        s=src['length_m']/(mx.y-mn.y)
        c0=Vector(((mn.x+mx.x)/2,(mn.y+mx.y)/2,mn.z))
        xform(o,Matrix.Scale(s,4)@Matrix.Translation(-c0))
        downscale_images()
        if src.get('no_split'):
            fp=os.path.join(d,src['part_name']+'.glb');export([o],fp)
            record(src['key']+'/'+src['part_name'],src,src['part_name'],o,fp,'candidate',src.get('note',''));continue
        groups=classify(separate_loose(o))
        for cat,objs in groups.items():
            ob=join(objs,cat);fp=os.path.join(d,cat+'.glb');export([ob],fp)
            record(src['key']+'/'+cat,src,cat,ob,fp,'candidate','%d islands'%len(objs))
    elif src['kind']=='mirror_pair':
        xform(o,Matrix.Rotation(math.pi,4,'Z'))   # mirror glass faces +y (towards the driver)
        mn,mx=bbox(o);xform(o,Matrix.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-(mn.z+mx.z)/2)))
        downscale_images()
        parts=separate_loose(o);L=[p for p in parts if sum((p.matrix_world@v.co).x for v in p.data.vertices)>0];R=[p for p in parts if p not in L]
        for side,objs in (('mirror_l',L),('mirror_r',R)):
            ob=join(objs,side);mn,mx=bbox(ob)
            mount=Vector((mn.x if side=='mirror_l' else mx.x,(mn.y+mx.y)/2,(mn.z+mx.z)/2))
            xform(ob,Matrix.Translation(-mount));mn,mx=bbox(ob);xform(ob,Matrix.Scale(src['mirror_width_m']/(mx.x-mn.x),4))
            fp=os.path.join(d,side+'.glb');export([ob],fp)
            record(src['key']+'/'+side,src,side,ob,fp,'candidate','origin = inner mount point; head extends to %s'%('+x' if side=='mirror_l' else '-x'))
    elif src['kind']=='wheel':
        if src.get('decimate'):
            bpy.context.view_layer.objects.active=o;m=o.modifiers.new('d','DECIMATE');m.ratio=src['decimate'];bpy.ops.object.modifier_apply(modifier='d')
        mn,mx=bbox(o);s=mx-mn
        if s.y<s.x and s.y<s.z:xform(o,Matrix.Rotation(math.pi/2,4,'Z'))  # axle along x
        mn,mx=bbox(o);xform(o,Matrix.Translation(-(mn+mx)/2));mn,mx=bbox(o);xform(o,Matrix.Scale(1.0/(mx.z-mn.z),4))
        downscale_images()
        fp=os.path.join(d,'wheel.glb');export([o],fp)
        record(src['key']+'/wheel',src,'wheel',o,fp,'candidate','unit diameter, axle along x, centred; outer face +x')
index['parts'].sort(key=lambda p:p['id'])
json.dump(index,open(idx_path,'w'),indent=2);open(idx_path,'a').write('\n')
print('INDEX',len(index['parts']))
