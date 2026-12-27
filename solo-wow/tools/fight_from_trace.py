import re,collections
T0=None
rows=[]
for l in open('/tmp/dw/t6.txt',errors='ignore'):
    m=re.match(r't=\s*([\d.]+) fct  recv (\w+) (.*)',l)
    if not m: continue
    t=float(m[1]); k=dict(re.findall(r'(\w+)=(\S+)',m[3])); rows.append((t,m[2],k,l.strip()))
print(collections.Counter(r[1] for r in rows))
E=collections.OrderedDict()
for t,kind,k,l in rows:
    a=k.get('atk') or k.get('caster') or k.get('attacker'); v=k.get('victim') or k.get('target')
    d=int(re.sub(r'\D','',k.get('dmg','0')) or 0)
    if not a or not v: continue
    e=a if v=='0x1' else v if a=='0x1' else None
    if not e or e=='0x1': continue
    x=E.setdefault(e,dict(a=t,b=t,in_=0,out=0,sw=0,hit=0,vs=collections.Counter(),times=[]))
    x['b']=t
    if v=='0x1':
        x['in_']+=d
        if kind=='swing': x['sw']+=1; x['hit']+=d>0; x['vs'][k.get('vstate')]+=1; x['times'].append(t)
    else: x['out']+=d
for e,x in E.items():
    n=int(e[6:12],16); dur=max(.1,x['b']-x['a']); g=[b-a for a,b in zip(x['times'],x['times'][1:])]
    print(e,'entry',n,'t %.0f-%.0f (%.0fs)'%(x['a'],x['b'],dur),'took %.0f%% of 3221'%(x['in_']/32.21),'dealt',x['out'],'swings',x['sw'],'landed',x['hit'],dict(x['vs']),'gaps<1.0:',sum(q<1 for q in g))
