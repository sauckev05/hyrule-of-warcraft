import sys,struct,io,json
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools')
from mpq import Archive
from PIL import Image
D='/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
A={n:Archive(D+n) for n in ('patch-Z.MPQ','patch-2.MPQ','dbc.MPQ','interface.MPQ')}
def rd(p):
    for n in A:
        try:
            d=A[n].read(p)
            if d: return d
        except Exception: pass
d=rd('DBFilesClient\\ItemDisplayInfo.dbc'); n,f,r,s=struct.unpack('<4I',d[4:20]); st=20+n*r
def S(o): return d[st+o:d.index(b'\0',st+o)].decode('latin1')
icon={}
for i in range(n):
    v=struct.unpack_from('<%dI'%f,d,20+i*r); icon[v[0]]=S(v[5])
import os; os.makedirs('/tmp/dw/ico',exist_ok=True)
for a in sys.argv[1:]:
    if a.isdigit(): nm=icon[int(a)]; path='Interface\\Icons\\'+nm+'.blp'
    else: nm=a.split('\\')[-1].replace('.blp',''); path=a
    b=rd(path)
    if not b: print('missing',a,path); continue
    Image.open(io.BytesIO(b)).convert('RGBA').save('/tmp/dw/ico/%s.png'%(a if a.isdigit() else nm)); print(a,nm)
