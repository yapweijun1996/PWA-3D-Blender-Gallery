import bpy,numpy as np,json,os,math,sys
H=os.path.dirname(os.path.abspath(__file__))
exec(open(H+'/body.py').read())
exec(open(H+'/iou.py').read())
def bbox_crop(m):
    ys,xs=np.nonzero(m);return m[ys.min():ys.max()+1,xs.min():xs.max()+1]
def resize_nn(m,h,w):
    yi=(np.arange(h)*m.shape[0]/h).astype(int);xi=(np.arange(w)*m.shape[1]/w).astype(int);return m[yi][:,xi]
for view,res,mf in (('side',(1400,700),'mask_side.png'),('top',(788,1400),'mask_top.png')):
    a=bbox_crop(ortho_mask(view,res))
    im=bpy.data.images.load(H+'/'+mf);rm=np.array(im.pixels[:]).reshape(im.size[1],im.size[0],4)[::-1,:,0]>0.5
    r=bbox_crop(rm);r=resize_nn(r,*a.shape)
    inter=(a&r).sum();uni=(a|r).sum();print("IOU",view,round(inter/uni,4),"bbox px",a.shape)
