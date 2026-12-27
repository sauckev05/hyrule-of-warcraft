import sys,struct,subprocess,collections
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools'); import mpq
D='/mnt/user-data/uploads/New folder/'
def dbc(p):
    d=open(p,'rb').read(); n,f,r,s=struct.unpack_from('<4I',d,4); st=d[20+n*r:]
    return [struct.unpack_from('<%dI'%f,d,20+i*r) for i in range(n)],lambda o:st[o:st.index(b'\0',o)].decode('latin1')
import os
B=D+'AzerothSolo/server/data/dbc/'
print(os.path.exists(B+'CreatureDisplayInfo.dbc'),os.path.exists(B+'CreatureModelData.dbc'))
di,_=dbc(B+'CreatureDisplayInfo.dbc'); md,ms=dbc(B+'CreatureModelData.dbc')
m={r[0]:ms(r[2]) for r in md}; disp={r[0]:m.get(r[1],'') for r in di}
o=subprocess.run(['mariadb','-S','/tmp/mdb/s.sock','w','-N','-B','-e','select CreatureType,DisplayId1,count(*) from creature_template where CreatureType in (1,2,3,4,5,6,7,9) and MinLevel>0 and DisplayId1>0 group by 1,2'],capture_output=True,text=True).stdout
U=collections.defaultdict(collections.Counter)
for l in o.splitlines():
    t,d,n=map(int,l.split('\t')); U[t][disp.get(d,'').lower().replace('.mdx','.m2').replace('.mdl','.m2')]+=n
a=mpq.Archive(D+'SoloCraft 1.12.1/Data/model.MPQ')
K={}
def key(p):
    if p in K: return K[p]
    try: d=a.read(p)
    except Exception: d=None
    if not d: K[p]=None; return None
    nb,ob=struct.unpack_from('<2I',d,0x34); ids={struct.unpack_from('<i',d,ob+108*i)[0] for i in range(nb)}
    na,oa=struct.unpack_from('<2I',d,0x1c); an={struct.unpack_from('<H',d,oa+68*i)[0] for i in range(na)}
    K[p]=(4 in ids,6 in ids,13 in an,5 in an,nb); return K[p]
for t,c in sorted(U.items()):
    print('TYPE',t)
    for p,n in c.most_common(30 if t in(1,) else 12): print('  %4d %-55s %s'%(n,p,key(p)))
print('=====')
import re
big=re.compile(r'\\(ogre|golem|elementalearth|ent\\|ent\.|bogbeast|ancientprotector|mountaingiant|seagiant|stonekeeper|titan|infernal|fleshgolem|abomination|dragonspawn|drake|dragon\\|kodobeast|thunderlizard|threshadon|fleshgiant|moltengiant|flamegiant|corehound|goblinshredder|pitlord|fleshbeast|silithidtank|obsidian|anubisath|siege|ancientof|forceofnature|dinosaur|devilsaur|trex|treant)')
none=[];bigs=[];inv=collections.defaultdict(list)
used=set(); 
for t,c in U.items(): used|=set(c)
for i,p in m.items():
    q=p.lower().replace('.mdx','.m2').replace('.mdl','.m2')
    if q not in used: continue
    try: d=a.read(q)
    except Exception: d=None
    if d:
        na,oa=struct.unpack_from('<2I',d,0x1c); an={struct.unpack_from('<H',d,oa+68*k)[0] for k in range(na)}
        if not an&{4,5}: none.append((i,q)); continue
    if big.search(q): bigs.append((i,q))
print('NONE',none); print('BIG',bigs); print(sorted(q for q in used if not big.search(q) and q.startswith('creature'))) 
print('QUAD',[(i,p) for i,p in m.items() if re.search(r'(felhound|darkhound|nightmare|felbeast|undeadbeast|corehound|cryptfiend|cryptscarab|silithid|dryder|worm\\|ragnaros|steamtonk|wisp\\|cannon)',p.lower())])
print('MURKY',[(d,disp.get(d)) for d in (12168,12189,5048,415,10714,11554)])
back=[]
for i,p in sorted(m.items()):
    q=p.lower().replace('.mdx','.m2').replace('.mdl','.m2')
    try: d=a.read(q)
    except Exception: d=None
    if d:
        na,oa=struct.unpack_from('<2I',d,0x1c)
        if 13 in {struct.unpack_from('<H',d,oa+68*k)[0] for k in range(na)}: back.append((i,q))
print('BACK',[i for i,_ in back]); print('BACKNAMES',sorted({q.split('\\')[-1] for _,q in back}))
