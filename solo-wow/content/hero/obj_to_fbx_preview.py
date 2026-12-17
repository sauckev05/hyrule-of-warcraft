# OBJ -> FBX (Blender's bpy module) plus a quick clay front/side/back look; paths in /tmp/hero (export_model.py --mesh-only first).
import bpy, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath='/tmp/hero/mesh/galahad.obj', forward_axis='NEGATIVE_Z', up_axis='Y')
bpy.ops.export_scene.fbx(filepath='/tmp/hero/mesh/galahad.fbx', axis_forward='-Z', axis_up='Y')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))); hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
print('BOUNDS', [round(x,3) for x in lo], [round(x,3) for x in hi], 'objects', len(objs))
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=16; scn.cycles.use_denoising=False
scn.render.resolution_x, scn.render.resolution_y = 300, 600
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.38,0.39,0.41,1)
mat=bpy.data.materials.new('clay'); mat.use_nodes=True; mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.8,0.75,0.68,1)
for o in objs:
    o.data.materials.clear(); o.data.materials.append(mat)
c=(lo+hi)/2; h=hi.z-lo.z
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=h*1.1; cam=bpy.data.objects.new('c',cd); scn.collection.objects.link(cam); scn.camera=cam
ld=bpy.data.lights.new('s','SUN'); ld.energy=3; lo_=bpy.data.objects.new('s',ld); scn.collection.objects.link(lo_); 
for name,(dx,dy) in {'front':(0,-1),'side':(1,0),'back':(0,1)}.items():
    cam.location=Vector((c.x+dx*6,c.y+dy*6,c.z)); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    lo_.rotation_euler=(Vector((-dx-0.4*dy,-dy+0.4*dx,-0.8))).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath='/tmp/hero/look_%s.png'%name; bpy.ops.render.render(write_still=True)
