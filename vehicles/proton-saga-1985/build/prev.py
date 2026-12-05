import bpy,math,os,sys
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__))
exec(open(H+'/body.py').read())
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=1000;sc.render.resolution_y=560
mat=bpy.data.materials.new('p');mat.diffuse_color=(0.7,0.05,0.05,1);ob.data.materials.append(mat)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.6,0.62,1)
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(30)));bpy.context.object.data.energy=4
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam
for i,loc in enumerate([(5.2,-4.5,2.4),(-5.0,4.8,2.4),(7,0,0.8)]):
    cam.location=loc;cam.rotation_euler=(Vector((0,0,0.65))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=H+'/prev_%d.png'%i;bpy.ops.render.render(write_still=True)
