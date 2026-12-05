# Compare orthographic renders of the built body against the reference silhouettes. Run after body.py in same session via exec.
import bpy,numpy as np,json,os,math
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__))
def ortho_mask(view,res):
    sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH'
    cam=bpy.data.objects.new('oc',bpy.data.cameras.new('oc'));sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type='ORTHO'
    if view=='side':cam.location=(10,0,0.68);cam.rotation_euler=(math.radians(90),0,math.radians(90));cam.data.ortho_scale=4.9
    else:cam.location=(0,0,10);cam.rotation_euler=(0,0,0);cam.data.ortho_scale=4.9
    sc.render.resolution_x,sc.render.resolution_y=res;sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA';sc.render.filepath=H+'/ortho_%s.png'%view
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(H+'/ortho_%s.png'%view);a=np.array(im.pixels[:]).reshape(res[1],res[0],4)[::-1,:,3]>0.5
    return a
