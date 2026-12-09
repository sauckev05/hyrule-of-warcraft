exec(open('/tmp/wmo/build_manor.py').read())
import json
Mtx=GHA['Mtx']; V=GHA['V']; F=GHA['F'][GHA['M']!=255]; P=V[F]; n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); nz=n[:,2]/(np.linalg.norm(n,axis=1)+1e-9); UPT=P[nz>0.7]
def floor_at(x,y,zmax):
    a,b_,c_=UPT[:,0],UPT[:,1],UPT[:,2]; v0=b_[:,:2]-a[:,:2]; v1=c_[:,:2]-a[:,:2]; v2=np.array([x,y])-a[:,:2]
    den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]; den=np.where(np.abs(den)<1e-9,1e-9,den)
    u=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/den; v=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/den; ok=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1+1e-4)
    z=a[:,2]+u*(b_[:,2]-a[:,2])+v*(c_[:,2]-a[:,2]); z=z[ok&(z<zmax)]; return float(z.max())
out={}
for k,(x,y) in {'neli':(-24.5,15.5),'bed':(-24.0,27.5),'bedside':(-24.0,23.3)}.items():
    z=floor_at(x,y,9.0); w=Mtx@Vector((x,y,z)); out[k]=[CX+w.x,CY+w.y,w.z]
out['gha_angle']=GHA['ang']; out['hall_door']=[CX-CQ+5,CY,F0]; out['hall']=[CX,CY,F0]
json.dump(out,open('/tmp/wmo/out/coords.json','w')); print('COORDS',out)
