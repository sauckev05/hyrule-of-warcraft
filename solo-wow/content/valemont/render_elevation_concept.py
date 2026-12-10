import sys, numpy as np, json, math, bpy
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/content/valemont'); sys.path.insert(0,'/tmp/vb')
import render_entrance as R, elevation as EL
from mathutils import Vector
def scene(d, ramp=False):
    R._mat.clear(); R.reset(); s=bpy.context.scene
    for tx,ty in EL.TILES:
        R.terrain(d+'/World/Maps/Azeroth/Azeroth_%d_%d.adt'%(tx,ty),-8950,-9300,-900,-1200,tx,ty)
    R.manor(d)
    if ramp:
        S=EL.Shapes('/tmp/el/in/World/wmo/Azeroth/Buildings/Valemont/')
        for gi in (1,2):
            h_,d_=S.door[gi]; dz=EL.CORR[gi]['dz']
            # floor strip along the passage: points sampled from the passage's lifted pieces' centre line
            ts=np.linspace(0,1,40); pts=[]
            for t in ts:
                p=h_+(d_-h_)*t; pts.append(p)
            V=[];F=[]
            for i,t in enumerate(ts):
                s_=np.clip((t-0.08)/(0.82),0,1); s_=s_*s_*(3-2*s_); p=pts[i]; e=(d_-h_)/np.linalg.norm(d_-h_); n=np.array([-e[1],e[0]])
                for w in (-3.5,3.5): q=p+n*w; V.append((q[0]+EL.CX,q[1]+EL.CY,70.35+dz*s_))
                if i: F.append((2*i-2,2*i-1,2*i+1,2*i))
            R.mesh('ramp%d'%gi,V,F,None,[R.mat_color((0.45,0.1,0.45))])
    return s
def shot(loc,tgt,lens,out):
    R.cam(loc,tgt,lens); bpy.context.scene.render.filepath=out; bpy.ops.render.render(write_still=True)
