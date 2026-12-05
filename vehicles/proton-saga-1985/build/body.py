# Build the master body shell from blueprint + silhouette profiles. Run: Blender -b -P body.py -- out.blend|-
import bpy,bmesh,json,math,os,sys,numpy as np
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__))
bp=json.load(open(H+'/../blueprint.json'));pr=json.load(open(H+'/profiles.json'))
L=bp['dimensions']['length']['value'];W=bp['dimensions']['width']['value'];HT=bp['dimensions']['height']['value']
bpy.ops.wm.read_factory_settings(use_empty=True)
# ---- side profile
sc=pr['side']['cols'];sw,sh=pr['side']['size']
valid=[i for i,c in enumerate(sc) if c]
x0,x1=valid[0],valid[-1]
top_r=np.array([sc[i][0] if sc[i] else np.nan for i in range(sw)],float)
bot_r=np.array([sc[i][1] if sc[i] else np.nan for i in range(sw)],float)
ground=np.nanmax(bot_r);roof=np.nanmin(top_r)
def smooth(a,k):
    v=np.where(np.isnan(a),np.nanmean(a),a);p=np.pad(v,(k//2,k//2),mode='edge');return np.convolve(p,np.ones(k)/k,mode='valid')
top_r=smooth(top_r,31)
zs=lambda r:(ground-r)/(ground-roof)*HT
def zt(y):  # y in metres -> top z
    px=x0+(y+L/2)/L*(x1-x0);px=min(max(px,x0),x1)
    i=int(px);return zs(top_r[i])
# ---- top profile: half width per y (median filter drops mirrors)
tr=pr['top']['rows'];tw,th=pr['top']['size']
rv=[i for i,c in enumerate(tr) if c];y0,y1=rv[0],rv[-1]
wid=np.array([ (tr[i][1]-tr[i][0]) if tr[i] else np.nan for i in range(th)],float)
k=121;pad=np.pad(wid,(k//2,k//2),mode='edge')
med=np.array([np.nanmedian(pad[i:i+k]) for i in range(th)])
wid=np.minimum(wid,med*1.0);wid=smooth(wid,41)
wmax=np.nanmax(wid[y0:y1])
hw_of=lambda y:(wid[int(min(max(y0+(y+L/2)/L*(y1-y0),y0),y1))]/wmax)*W/2
# ---- sections
ZB=0.27;ZBELT=0.90
def f_width(z):  # relative half width vs height (tumblehome)
    if z<ZBELT:
        t=(z-ZB)/(0.45-ZB) if z<0.45 else 1.0
        return 0.90+0.10*min(max(t,0),1)-(0.04*(z-0.45)/(ZBELT-0.45) if z>0.45 else 0)
    return 0.96-0.17*(z-ZBELT)/(HT-ZBELT)
def ring(y):
    w=hw_of(y);zt_=max(zt(y),ZB+0.12)
    crown=0.035 if zt_>ZBELT+0.1 else 0.012
    zedge=zt_-crown
    pts=[]
    nz=12
    zl=[ZB+(zedge-ZB)*i/nz for i in range(nz+1)]
    for z in zl:pts.append((f_width(z)*w,z))      # right side going up
    hwt=f_width(zedge)*w
    nt=14
    for i in range(1,nt):
        u=1-2*i/nt;pts.append((u*hwt,zt_-crown*(u**2)))  # top, right->left
    for z in reversed(zl):pts.append((-f_width(z)*w,z))   # left side going down
    return pts
N=320
ys=[-L/2+L*i/(N-1) for i in range(N)]
# end rounding: shrink first/last stations
verts=[];faces=[]
rings=[]
for i,y in enumerate(ys):
    r=ring(y)
    e=min(i,N-1-i)
    if e<4:
        s=[0.55,0.78,0.9,0.97][e];c=sum(p[1] for p in r)/len(r)
        r=[(p[0]*s,c+(p[1]-c)*(0.88+0.04*e)) for p in r]
    rings.append(r)
M=len(rings[0])
for i,r in enumerate(rings):
    for (x,z) in r:verts.append((x,ys[i],z))
for i in range(N-1):
    for j in range(M):
        a=i*M+j;b=i*M+(j+1)%M;c=(i+1)*M+(j+1)%M;d=(i+1)*M+j
        faces.append((a,b,c,d))
for _end,_rng in ((0,range(M)),(1,range((N-1)*M,N*M))):
    _c=len(verts);_vs=[verts[i] for i in _rng]
    verts.append((sum(v[0] for v in _vs)/M,_vs[0][1],sum(v[2] for v in _vs)/M))
    _l=list(_rng)
    for j in range(M):
        a,b=_l[j],_l[(j+1)%M]
        faces.append((_c,b,a) if _end==0 else (_c,a,b))
me=bpy.data.meshes.new('body');me.from_pydata(verts,[],faces);me.update()
ob=bpy.data.objects.new('body',me);bpy.context.scene.collection.objects.link(ob)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
print("BODY verts",len(verts),"faces",len(faces))
out=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '-'
if out!='-':bpy.ops.wm.save_as_mainfile(filepath=out)
