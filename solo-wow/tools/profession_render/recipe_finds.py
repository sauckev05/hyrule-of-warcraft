"""Where every recipe that is found (not taught) really comes from: who drops it, in which map, at what chance per kill.
Reads /tmp/dw/prof.json (recipe_sources.py) and the local world database."""
import json,subprocess,collections,sys
def rows(q): return [l.split('\t') for l in subprocess.run(['mariadb','-S','/tmp/mdb/s.sock','w','-N','--batch','-e',q],capture_output=True,text=True,check=True).stdout.splitlines()]
o=json.load(open('/tmp/dw/prof.json')); prod={}
taught=collections.defaultdict(list)
for e,n,a,b in rows('select i.entry,i.name,ifnull(s1.EffectTriggerSpell1,0),ifnull(s2.EffectTriggerSpell1,0) from item_template i left join spell_template s1 on s1.Id=i.spellid_1 left join spell_template s2 on s2.Id=i.spellid_2 left join zelda_removed_item z on z.entry=i.entry where i.class=9'):
    for x in (a,b):
        if x!='0': taught[int(x)].append((int(e),n))
for e,n,b in rows('select entry,name,spellid_2 from item_template where class=9 and spellid_2>0'): taught[int(b)].append((int(e),n))
ref=collections.defaultdict(list); grp=collections.Counter(); 
R=rows('select entry,item,ChanceOrQuestChance,groupid,mincountOrRef from reference_loot_template'); 
gsz=collections.defaultdict(lambda:[0,0.0])
for e,i,c,g,m in R:
    if g!='0':
        k=(e,g)
        if float(c)==0: gsz[k][0]+=1
        else: gsz[k][1]+=float(c)
def chance(e,g,c): 
    c=float(c)
    return c if c or g=='0' else (100-gsz[(e,g)][1])/max(1,gsz[(e,g)][0])
for e,i,c,g,m in R:
    if int(m)>0: ref[int(e)].append((int(i),chance(e,g,c)))
cr={}
for e,n,l,rk,mp in rows('select t.entry,t.name,t.LootId,t.`rank`,min(c.map) from creature_template t join creature c on c.id=t.entry where t.LootId>0 group by t.entry'): cr.setdefault(int(l),[]).append((n,int(rk),int(mp)))
drops=collections.defaultdict(list)
for e,i,c,m in rows('select entry,item,ChanceOrQuestChance,mincountOrRef from creature_loot_template'):
    if int(e) not in cr: continue
    c=abs(float(c)); m=int(m)
    if m>0: L=[(int(i),c)]
    else: L=[(a,b*c/100) for a,b in ref.get(-m,[])]
    for a,b in L:
        for w in cr[int(e)]: drops[a].append((b,)+w)
vend={int(x[0]):x[1] for x in rows('select v.item,min(c.name) from npc_vendor v join creature_template c on c.entry=v.entry group by v.item')}
best=[]; nowhere=[]
for nm,Rr in o.items():
    for r in Rr:
        if r['st']!='ok' or r['how']!='recipe': continue
        d=sorted((x for e,_ in taught[r['spell']] for x in drops[e]),reverse=True)
        v=[vend[e] for e,_ in taught[r['spell']] if e in vend]
        if d and not v: best.append((d[0][0],nm,r['name'],d[0][1:],len(d)))
        elif not d and not v and 'quest' not in r['ways']: nowhere.append((nm,r['name'],r['skill']))
        if nm=='Blacksmithing' and r['name'] in sys.argv[1:]: print(r['name'],r['skill'],'vendor',v,'ways',r['ways'],[(round(a,2),)+tuple(x) for a,*x in d[:3]])
b=[('10% or more',10,999),('2 to 10%',2,10),('0.5 to 2%',.5,2),('under 0.5%',0,.5)]
print('only dropped:',len(best)); 
for t,a,z in b: print(t,sum(a<=x[0]<z for x in best))
print('nowhere',len(nowhere),nowhere)
print('mid', sorted(best)[len(best)//2])
