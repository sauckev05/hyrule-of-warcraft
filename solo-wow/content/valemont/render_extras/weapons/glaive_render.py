import bpy, numpy as np, math, sys, mathutils
D='/tmp/glaive/'
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=64; s.cycles.use_denoising=True
    s.render.resolution_x=1600; s.render.resolution_y=900; s.render.film_transparent=False
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.16,0.17,0.19,1); bg.inputs[1].default_value=1.0
    return s
def mat(name,col,metal,rough):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*col,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    return m
def load(stem, loc, rot, m):
    z=np.load(D+stem+'.npz'); V=z['V']; F=z['F']
    used=np.unique(F); V=V-(V[used].max(0)+V[used].min(0))/2
    me=bpy.data.meshes.new(stem); me.from_pydata(V.tolist(),[],F.tolist()); me.update()
    o=bpy.data.objects.new(stem,me); bpy.context.collection.objects.link(o)
    o.data.materials.append(m); o.location=loc; o.rotation_euler=rot
    for p in me.polygons: p.use_smooth=False
    return o
def lights_cam(s, cam_loc, target, lens=50):
    for loc,e,size in [((4,-6,6),900,4),((-6,-3,2),300,6),((0,6,4),500,3)]:
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=size
        o=bpy.data.objects.new('l',l); bpy.context.collection.objects.link(o); o.location=loc
        o.rotation_euler=(mathutils.Vector(target)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
    c=bpy.data.cameras.new('c'); c.lens=lens; co=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(co)
    co.location=cam_loc; co.rotation_euler=(mathutils.Vector(target)-mathutils.Vector(cam_loc)).to_track_quat('-Z','Y').to_euler(); s.camera=co
def go(path):
    bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)

steel=lambda: mat('steel',(0.035,0.035,0.04),0.85,0.32)
# 1 the pair side by side, blade face to camera (blade lies in X-Z)
s=reset(); m=steel()
load('Glave_1H_DualBlade_D_01',(0,0,0.55),(0,0,0),m); load('Glave_1H_DualBlade_D_01Left',(0,0,-0.55),(0,0,0),m)
lights_cam(s,(0,-6.2,0.2),(0,0,0),50); go(D+'g1_pair.png')
# 2 three-quarter
s=reset(); m=steel()
load('Glave_1H_DualBlade_D_01',(0,0,0.5),(0,0,0),m); load('Glave_1H_DualBlade_D_01Left',(0,0.4,-0.5),(0,0,0),m)
lights_cam(s,(3.2,-4.6,1.8),(0,0,0),45); go(D+'g2_3q.png')
# 3 crossed, held like an X
s=reset(); m=steel()
load('Glave_1H_DualBlade_D_01',(0,0,0),(0,math.radians(35),0),m); load('Glave_1H_DualBlade_D_01Left',(0,0.15,0),(0,math.radians(-35),0),m)
lights_cam(s,(0,-5.6,0.3),(0,0,0),50); go(D+'g3_cross.png')
# 4 lineup of the glaive designs in the game files
s=reset(); m=steel()
for i,st in enumerate(['Glave_1H_DualBlade_A_01','Glave_1H_DualBlade_B_01','Glave_1H_DualBlade_C_01','Glave_1H_DualBlade_D_01']):
    load(st,(0,0,1.35-i*0.9),(0,0,0),m)
lights_cam(s,(0,-7.5,0),(0,0,0),45); go(D+'g4_lineup.png')
