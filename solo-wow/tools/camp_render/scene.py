import struct,sys,math,numpy as np
sys.path.insert(0,'/tmp/wmo'); sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools')
import wmoread, plan_goblin_camps as P
VD="/mnt/user-data/uploads/New folder/AzerothSolo/server/data/vmaps/"
MID=17066.666
def spawns(files):
    out={}
    for fn in files:
        b=open(VD+fn,'rb').read(); n=struct.unpack_from('<I',b,8)[0]; o=12
        for i in range(n):
            flags,adt,idd=struct.unpack_from('<IHI',b,o); o+=10
            pos=np.array(struct.unpack_from('<3f',b,o)); rot=struct.unpack_from('<3f',b,o+12); sc=struct.unpack_from('<f',b,o+24)[0]; o+=28
            if flags&4: o+=24
            ln=struct.unpack_from('<I',b,o)[0]; nm=b[o+4:o+4+ln].rstrip(b'\0').decode(); o+=4+ln+4
            out[idd]=(nm,pos,rot,sc)
    return out
def rotm(rot):
    y,p,r=(math.radians(rot[1]),math.radians(rot[0]),math.radians(rot[2]))
    cz,sz,cy,sy,cx,sx=math.cos(y),math.sin(y),math.cos(p),math.sin(p),math.cos(r),math.sin(r)
    Z=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]);Y=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]);X=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
    return Z@Y@X
def world(V,pos,rot,sc):
    q=(V*sc)@rotm(rot).T+pos; return np.c_[MID-q[:,0],MID-q[:,1],q[:,2]]
if __name__=='__main__':
    s=spawns(['036_32_32.vmtile','036_33_32.vmtile'])
    for k,v in s.items():
        if 'wmo' in v[0]: 
            root,gs=wmoread.read('World\\wmo\\Dungeon\\AZ_Deadmines\\'+v[0].replace('Az_','AZ_')); f=wmoread.flat(root,gs); W=world(f['V'],*v[1:])
            print(v, W.min(0),W.max(0),len(f['F']))
            t=W[f['F']]; e=np.array([-14.57,-382.48,62.46]); d=np.linalg.norm(t.mean(1)-e,axis=1); print('tris near',(d<15).sum())
            T=P.tile_triangles("/mnt/user-data/uploads/New folder/AzerothSolo/server/data/mmaps/0363232.mmtile"); 
            near=T[np.linalg.norm(T.mean(1)-e,axis=1)<12]
            # vertical gap from navmesh tri centres to wmo floor
            gaps=[]
            for c in near.mean(1)[:60]:
                a,b_,cc=t[:,0],t[:,1],t[:,2]; det=(b_[:,1]-cc[:,1])*(a[:,0]-cc[:,0])+(cc[:,0]-b_[:,0])*(a[:,1]-cc[:,1]); det=np.where(abs(det)<1e-9,1e9,det)
                u=((b_[:,1]-cc[:,1])*(c[0]-cc[:,0])+(cc[:,0]-b_[:,0])*(c[1]-cc[:,1]))/det; w=((cc[:,1]-a[:,1])*(c[0]-cc[:,0])+(a[:,0]-cc[:,0])*(c[1]-cc[:,1]))/det
                ok=(u>=0)&(w>=0)&(u+w<=1); z=(u*a[:,2]+w*b_[:,2]+(1-u-w)*cc[:,2])[ok]
                if len(z): gaps.append(min(z-c[2],key=abs))
            print('gaps',np.round(np.percentile(gaps,[0,25,50,75,100]),2) if gaps else None,len(near))
