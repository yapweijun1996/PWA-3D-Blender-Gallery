# Build a car from the parts library: Blender -b -P assemble.py -- <vehicle dir> <out.glb|-> [render_prefix]
import bpy,json,math,os,sys
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__))
args=sys.argv[sys.argv.index('--')+1:]
VD=os.path.abspath(args[0]);OUT=args[1];PRE=args[2] if len(args)>2 else ''
asm=json.load(open(VD+'/assembly.json'));bp=json.load(open(os.path.join(VD,asm['blueprint'])))
lib={p['id']:p for p in json.load(open(H+'/parts.json'))['parts']}
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,c,met=0.0,rough=0.5):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=met;b.inputs['Roughness'].default_value=rough;return m
MAT={'paint':mat('CarPaint',asm['paint'],0.28,0.26),'trim':mat('Trim',(0.015,0.015,0.017),0,0.6),'interior':mat('Interior',(0.07,0.07,0.075),0,0.7)}
def load(pid,name,material=None):
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=os.path.join(H,lib[pid]['file']))
    new=[o for o in bpy.data.objects if o not in before];ms=[o for o in new if o.type=='MESH']
    for o in new:
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
    o=ms[0];o.name=name
    if material:
        o.data.materials.clear();o.data.materials.append(MAT[material])
        for p in o.data.polygons:p.use_smooth=True
    return o
dims=bp['dimensions'];P=asm['parts']
# body fitted to blueprint length/width/height; the same transform goes to parts from the same source
body=load(P['body'],'body','paint')
sz=lib[P['body']]['size_m']
fit=Matrix.Diagonal((dims['width']['value']/sz[0],dims['length']['value']/sz[1],dims['height']['value']/sz[2],1)) if asm.get('fit_body_to_blueprint') else Matrix.Identity(4)
body.data.transform(fit)
for e in P.get('with_body',[]):
    o=load(e['part'],e['part'].split('/')[1],e.get('material'));o.data.transform(fit)
# closures (doors, bonnet, boot lid): car-space parts with origin at the hinge; OPEN=1 renders them open
OPEN=os.environ.get('OPEN')=='1'
if asm.get('closures'):
    for p in [q for q in lib.values() if q['id'].startswith(asm['closures']['library_key']+'/')]:
        o=load(p['id'],p['category'],'paint');o.rotation_mode='XYZ';o.rotation_euler=(0,0,0);o.location=p['hinge_m']
        if OPEN:
            ax=p['hinge_axis'];ang=math.radians(p['open_deg'])
            o.rotation_euler=(ang*ax[0],ang*ax[1],ang*ax[2])
# wheels on anchors
D=bp['tyre']['diameter']['value']
for n in ('wheel_fl','wheel_fr','wheel_rl','wheel_rr'):
    a=bp['anchors'][n];o=load(P['wheels'],n)
    o.scale=(D,D,D);o.rotation_euler=(0,0,0 if a['pos'][0]>0 else math.pi);o.location=a['pos']
# mirrors: inner mount snapped to the body surface at the anchor height (ray from outside)
bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
bvh=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
for n in ('mirror_l','mirror_r'):
    a=bp['anchors'][n];p=Vector(a['pos']);sx=1 if p.x>0 else -1
    hit=bvh.ray_cast(Vector((sx*3,p.y,p.z)),Vector((-sx,0,0)),3)
    x=hit[0].x if hit[0] is not None and abs(hit[0].x)>0.55 else p.x
    o=load(P[n],n);o.location=(x,p.y,p.z)
    print('MIRROR',n,'mount x',round(x,3),'snapped' if hit[0] is not None and abs(hit[0].x)>0.55 else 'anchor')
ms=[o for o in bpy.data.objects if o.type=='MESH']
print('TRIS',sum(len(p.vertices)-2 for o in ms for p in o.data.polygons))
if OUT!='-':
    for o in bpy.data.objects:o.select_set(o.type=='MESH')
    bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True)
if PRE:
    sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1000;sc.render.resolution_y=600
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.6,0.62,1)
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(30)));bpy.context.object.data.energy=4
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam
    shots=[((4.6,-4.2,2.0),(0,0,0.65)),((-4.4,4.4,1.8),(0,0,0.65)),((6.5,0,0.9),(0,0,0.7)),((2.2,-1.6,1.3),(0.75,-0.55,0.9))]
    for i,(loc,tg) in enumerate(shots):
        cam.location=loc;cam.rotation_euler=(Vector(tg)-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=PRE+str(i);bpy.ops.render.render(write_still=True)
