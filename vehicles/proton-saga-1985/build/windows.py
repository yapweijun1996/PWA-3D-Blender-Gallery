# Detect glass/seam regions from the reference images (runs in Blender). Writes build/regions.json
import bpy,numpy as np,json,os
H=os.path.dirname(os.path.abspath(__file__))
def load(n):
    im=bpy.data.images.load(H+'/../reference/'+n);w,h=im.size
    return np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[:,:,:3][::-1]
def comps(m,minpx):
    h,w=m.shape;seen=np.zeros_like(m);out=[]
    for y in range(h):
        for x in range(w):
            if m[y,x] and not seen[y,x]:
                st=[(y,x)];seen[y,x]=True;c=[]
                while st:
                    a,b=st.pop();c.append((a,b))
                    for da,db in ((1,0),(-1,0),(0,1),(0,-1)):
                        yy,xx=a+da,b+db
                        if 0<=yy<h and 0<=xx<w and m[yy,xx] and not seen[yy,xx]:seen[yy,xx]=True;st.append((yy,xx))
                if len(c)>=minpx:out.append(c)
    return out
res={}
for view in ('side','top'):
    a=load('saga-%s.jpg'%view);h,w,_=a.shape
    r,g,b=a[...,0],a[...,1],a[...,2]
    red=(r>0.35)&(r>1.6*g)&(r>1.6*b)
    sil=np.load(H+'/sil_%s.npy'%view) if os.path.exists(H+'/sil_%s.npy'%view) else None
    # background-like grey and glass are both low-saturation; restrict to inside silhouette using non-bg flood from profiles
    bg=np.median(np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3)]),axis=0)
    nonbg=np.abs(a-bg).max(axis=2)>0.075
    # fill holes (windows may be bg-like): inside silhouette = filled mask
    prof=json.load(open(H+'/profiles.json'))[view]
    inside=np.zeros((h,w),bool)
    if view=='side':
        for x,c in enumerate(prof['cols']):
            if c:inside[c[0]:c[1]+1,x]=True
    else:
        for y,c in enumerate(prof['rows']):
            if c:inside[y,c[0]:c[1]+1]=True
    glass=inside&~red&(a.max(axis=2)>0.28)&(np.abs(r-g)<0.10)&(np.abs(g-b)<0.10)
    if view=='side':
        glass[int(h*0.5):]=False   # glass only above the beltline
    cs=comps(glass,400)
    keep=[]
    for c in cs:
        ys_=[p[0] for p in c];xs_=[p[1] for p in c]
        bb=(max(ys_)-min(ys_)+1)*(max(xs_)-min(xs_)+1);fill=len(c)/bb
        cy=sum(ys_)/len(ys_);cx=sum(xs_)/len(xs_)
        if view=='side' and len(c)>=800 and fill>0.5:keep.append(c)
        if view=='top' and len(c)>=400 and abs(cx-w/2)<w*0.31 and (380<cy<545 or 995<cy<1140) and not (min(ys_)<30):keep.append(c)
    gm=np.zeros((h,w),bool)
    for c in keep:
        for p in c:gm[p[0],p[1]]=True
    if view=='top':   # clean row spans for windshield and rear window
        for y_ in range(h):
            xs_=np.nonzero(gm[y_])[0]
            if len(xs_)>20:gm[y_,xs_.min():xs_.max()+1]=True
    if view=='side':gs=gm
    else:gt=gm
    res[view]={'size':[w,h],'glass':[ [ [int(p[1]),int(p[0])] for p in c[::7] ] for c in cs]}
    print(view,len(cs),[len(c) for c in cs])
    m=np.zeros((h,w,4),np.float32);m[...,3]=1
    for i,c in enumerate(cs):
        col=[(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),(0,1,1)][i%6]
        for p in c:m[p[0],p[1],:3]=col
    im=bpy.data.images.new('d'+view,w,h);im.pixels=m[::-1].ravel();im.filepath_raw=H+'/dbg_%s.png'%view;im.file_format='PNG';im.save()
json.dump(res,open(H+'/regions.json','w'))
np.save(H+'/glass_side.npy',gs);np.save(H+'/glass_top.npy',gt)
