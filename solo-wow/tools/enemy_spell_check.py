# what the creatures' own spells land at under the curve: which are left as a trickle, which sit on the floor or the ceiling
import subprocess,collections
def q(s): return [l.split('\t') for l in subprocess.run(['mariadb','-S','/tmp/mdb/s.sock','w','-N','-B','-e',s],capture_output=True,text=True,check=True).stdout.splitlines()]
C=[(1,60,.2),(5,140,.2),(10,340,.2),(20,870,.25),(30,1430,.3),(40,2150,.35),(50,2880,.4),(60,4360,.45),(63,4360,.45)]
def at(L):
    for a,b in zip(C,C[1:]):
        if a[0]<=L<=b[0]:
            t=(L-a[0])/(b[0]-a[0]); return a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t
    return C[-1][1:]
sp={int(r[0]):r for r in q("select Id,SpellName,School,DmgClass,Effect1,Effect2,Effect3,EffectBasePoints1,EffectBasePoints2,EffectBasePoints3,EffectDieSides1,EffectDieSides2,EffectDieSides3,speed from spell_template")}
use=q("select distinct c.entry,c.name,c.MinLevel,c.`Rank`,a.action1_param1 from creature_ai_scripts a join creature_template c on c.entry=a.creature_id where a.action1_type=11") 
n=collections.Counter(); low=[]
for e,name,L,rk,s in use:
    s=int(s); r=sp.get(s)
    if not r or int(r[3]) in (2,3): continue
    d=sum(int(r[7+i])+(int(r[10+i])+1)/2 for i in range(3) if int(r[4+i])==2)
    if d<=0: continue
    h,b=at(int(L)); hv=b*(.75 if rk!='0' else .5); own=d/h
    k='trickle' if own<.01 and float(r[13])<=0 else 'floor' if own<.4*hv else 'ceiling' if own>.75*hv else 'between'
    n[k]+=1
    if k=='trickle': low.append((name,L,r[1],round(d)))
print(n); print(low[::max(1,len(low)//25)])
