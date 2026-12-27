import json,collections,re
src=open('/home/claude/hyrule-of-warcraft/solo-wow/tools/profession_render/recipe_finds.py').read().split("vend={")[0]
import sys; sys.argv=['x']; exec(src)
okspells={r['spell'] for R_ in o.values() for r in R_ if r['st']=='ok'}
q={int(a):int(b) for a,b in rows('select entry,Quality from item_template where class=9')}
rec={e for s,l in taught.items() if s in okspells for e,_ in l}
c=collections.Counter(q[e] for e in rec if drops[e]); print('droppable recipe items by quality',c)
per=collections.defaultdict(set); info={}
for e in rec:
    for ch,n,rk,mp in drops[e]: per[(n,mp)].add(e); info[(n,mp)]=rk
v=sorted(len(x) for x in per.values()); print('enemies that carry recipes',len(v),'median',v[len(v)//2],'max',v[-1])
exp=lambda s:sum({1:1,2:.5,3:.25,4:.1}[q[e]] for e in s)
x=sorted(((exp(s),len(s),k,info[k]) for k,s in per.items()),reverse=True); print(x[:5]); m=sorted(a[0] for a in x); print('median recipes a first kill would give',m[len(m)//2])
for n in ('Oggleflint','Scarlet Myrmidon','Deeprot Stomper','Edwin VanCleef'):
    for k,s in per.items():
        if k[0]==n: print(k,len(s),round(exp(s),1))
one=collections.Counter(min(5,len({(a[1],a[3]) for a in drops[e]})) for e in rec if drops[e]); print('recipes by number of enemies that drop them',one)
