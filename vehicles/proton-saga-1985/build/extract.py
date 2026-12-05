# Extract silhouette profiles from the orthographic reference images (runs inside Blender for numpy + image IO).
import bpy,numpy as np,json,os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/../reference/'
def load(n):
    im=bpy.data.images.load(D+n);w,h=im.size
    a=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[:,:,:3][::-1]  # top row first
    return a
def mask(a):
    bg=np.median(np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)]),axis=0)
    d=np.abs(a-bg).max(axis=2)
    m=d>0.075
    # fill holes: flood the background from the border
    h,w=m.shape;bgm=~m;seen=np.zeros_like(m);st=[(0,0)]
    stack=[(y,x) for y in (0,h-1) for x in range(w) if bgm[y,x]]+[(y,x) for x in (0,w-1) for y in range(h) if bgm[y,x]]
    while stack:
        y,x=stack.pop()
        if seen[y,x] or not bgm[y,x]:continue
        seen[y,x]=True
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<h and 0<=xx<w and not seen[yy,xx] and bgm[yy,xx]:stack.append((yy,xx))
    return ~seen
out={}
s=mask(load('saga-side.jpg'));t=mask(load('saga-top.jpg'));f=mask(load('saga-front.jpg'));r=mask(load('saga-rear.jpg'))
def cols(m):  # per column: top row, bottom row
    res=[]
    for x in range(m.shape[1]):
        ys=np.nonzero(m[:,x])[0];res.append((int(ys[0]),int(ys[-1])) if len(ys) else None)
    return res
def rows(m):
    res=[]
    for y in range(m.shape[0]):
        xs=np.nonzero(m[y])[0];res.append((int(xs[0]),int(xs[-1])) if len(xs) else None)
    return res
out['side']={'size':list(s.shape[::-1]),'cols':cols(s)}
out['top']={'size':list(t.shape[::-1]),'rows':rows(t)}
out['front']={'size':list(f.shape[::-1]),'rows':rows(f)}
out['rear']={'size':list(r.shape[::-1]),'rows':rows(r)}
json.dump(out,open(D+'../build/profiles.json','w'))
# debug: save masks as images
for n,m in (('side',s),('top',t),('front',f),('rear',r)):
    h,w=m.shape;im=bpy.data.images.new('m'+n,w,h);px=np.zeros((h,w,4),dtype=np.float32);px[...,:3]=m[::-1,:,None];px[...,3]=1
    im.pixels=px.ravel();im.filepath_raw=D+'../build/mask_%s.png'%n;im.file_format='PNG';im.save()
print("OK",{k:v['size'] for k,v in out.items()})
