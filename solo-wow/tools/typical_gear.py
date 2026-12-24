# Zelda of Warcraft: a typical warrior's health and armor by level (the enemy damage plan, 2026-12-23), and the
# combined rules' results. Needs the world DB (classic-db + Updates + zelda-sql) in a MariaDB at /tmp/mdb/s.sock, db w.
import subprocess,statistics as st,collections
def q(s): 
    o=subprocess.run(['mariadb','-S','/tmp/mdb/s.sock','w','-N','-B','-e',s],capture_output=True,text=True,check=True).stdout
    return [l.split('\t') for l in o.splitlines()]
cols=['entry','name','class','subclass','Quality','InventoryType','AllowableClass','ItemLevel','RequiredLevel','armor','RandomProperty','RequiredHonorRank']+[f'stat_{k}{i}' for i in range(1,11) for k in('type','value')]
rem={r[0] for r in q('select entry from zelda_removed_item')}
I=[]
for r in q('select '+','.join('`%s`'%c for c in cols)+' from item_template where class in (2,4) and Quality in (1,2,3,4) and InventoryType>0'):
    d=dict(zip(cols,r)); n={k:(v if k=='name' else int(v)) for k,v in d.items()}
    n['rem']=d['entry'] in rem
    s=collections.Counter()
    for i in range(1,11):
        if n[f'stat_value{i}']: s[n[f'stat_type{i}']]+=n[f'stat_value{i}']
    n['s']=s; n['req']=n['RequiredLevel'] or max(1,n['ItemLevel']-5)
    if n['AllowableClass'] in(-1,) or n['AllowableClass']&1: I.append(n)
base={int(l):int(h) for l,h in q('select level,basehp from player_classlevelstats where class=1')}
lv={int(a):(int(b),int(c)) for a,b,c in q('select level,agi,sta from player_levelstats where class=1 and race=1')}
slots={'head':(1,),'neck':(2,),'shoulder':(3,),'chest':(5,20),'waist':(6,),'legs':(7,),'feet':(8,),'wrist':(9,),'hands':(10,),'ring':(11,),'back':(16,),'weapon':(17,)}
def typ(L,pool,win=7,sub=None):
    A=S=AG=0
    for s,inv in slots.items():
        c=[i for i in pool if i['InventoryType'] in inv and L-win<=i['req']<=L]
        if s not in('neck','ring','back','weapon'): c=[i for i in c if i['class']==4 and i['subclass']==(sub or (4 if L>=40 else 3))]
        if not c: 
            if s not in ('neck','ring','weapon') : pass
            continue
        m=2 if s=='ring' else 1
        a=[i['armor'] for i in c if i['armor']] 
        A+= (st.median(a) if a and s!='weapon' else 0)*m
        w=[i for i in c if (i['s'][7]>0 or i['s'][4]>0) and not i['s'][5] and not i['s'][6]]
        if w: S+=st.mean(i['s'][7] for i in w)*m; AG+=st.mean(i['s'][3] for i in w)*m
    return A,S,AG
def hp(L,sta): return base[L]+min(20,sta)+max(0,sta-20)*10
out=[]
for L in list(range(1,61)):
    qs=(1,2,3) if L<12 else (2,3)
    pool=[i for i in I if i['Quality'] in qs and not i['rem'] and not i['RequiredHonorRank']]
    A,S,AG=typ(L,pool)
    if L<8: S=0
    out.append((L,hp(L,lv[L][1]+S),A+2*(lv[L][0]+AG),S))
for o in out:
    if o[0] in(1,5) or o[0]%5==0: L=o[0]; print(L,'hp %d armor %d gearSta %d DR %.1f%%'%(o[1],o[2],o[3],100*o[2]/(o[2]+400+85*L)))
for nm,f in [('60 blue',lambda i:i['Quality']==3 and i['req']>=54 and i['ItemLevel']>=58 and not i['rem']),('60 epic kept',lambda i:i['Quality']==4 and i['req']>=58 and not i['rem'] and not i['RequiredHonorRank']),('60 epic removed (raid)',lambda i:i['Quality']==4 and i['req']>=58 and i['rem'] and i['ItemLevel']<=78)]:
    p=[i for i in I if f(i)]; A,S,AG=typ(60,p,20); print(nm,len(p),'hp %d armor %d sta %d DR %.1f%%'%(hp(60,lv[60][1]+S),A+2*(lv[60][0]+AG),S,100*(A+2*(lv[60][0]+AG))/((A+2*(lv[60][0]+AG))+5500)))
print([ (i['name'],i['ItemLevel'],i['armor'],i['s'][7]) for i in I if i['Quality']==4 and i['req']>=58 and not i['rem'] and i['class']==4 and i['subclass']==4][:40])

# ---- the combined rules (user, 2026-12-23): the curve by level x the hero's own health and armor against the typical
T={o[0]:(o[1],o[2]) for o in out}
def lerp(a,b,x,y,t): return x+(y-x)*(t-a)/(b-a)
def typical(L):
    h,a=T[L]
    if L<10: a=lerp(1,10,60,T[10][1],L)          # a new hero wears next to nothing
    if 35<L<45: a=lerp(35,45,T[35][1],T[45][1],L) # plate comes in piece by piece
    return h,a
KN=[(1,20),(10,20),(20,25),(30,30),(40,35),(50,40),(60,45)]
def boss(L):
    for (a,x),(b,y) in zip(KN,KN[1:]):
        if a<=L<=b: return lerp(a,b,x,y,L)
def pct(share,L,th,ta,h,a):
    k=400+85*L; r=min(a/(a+k),.75); t=min(ta/(ta+k),.75)
    raw=share*th/h*(1-r)/(1-t)
    return min(max(raw,share*.5),share*1.5,60)
print('LEVEL typ hp armor | boss share: weak(-25%) typical strong(+25%) | normal elite | light')
for L in (5,10,20,30,40,50,60):
    h,a=typical(L); s=boss(L)
    if L==60: h,a=4365,4229
    print(L,round(h,-1),round(a,-1),'| boss',*['%.0f'%pct(s,L,h,a,h*f,a*f) for f in(.75,1,1.25)],'| normal %.0f elite %.0f'%(s/2,s*.75),'| armor only +25%% %.0f, health only +25%% %.0f'%(pct(s,L,h,a,h,a*1.25),pct(s,L,h,a,h*1.25,a)))
rh,ra=5200,5500
for nm,h,a in [('raid gear',rh,ra),('blues in raid',4365,4229),('raid +15%',rh*1.15,ra*1.15),('level 50 gear in raid',2882,3402)]: print('raid boss 50:',nm,'%.0f'%pct(50,63,rh,ra,h,a))
print('raid gear in 60 dungeon %.0f'%pct(45,60,4365,4229,rh,ra)); print('lv60 blues vs lv40 boss %.0f'%pct(boss(40),40,*typical(40),4365,4229))
