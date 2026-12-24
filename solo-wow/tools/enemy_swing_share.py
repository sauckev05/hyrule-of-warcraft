# what an enemy's plain swing takes of a typical warrior's health today (before SoloCraft's 0.45 world / 0.52 dungeon)
exec(open('/tmp/typ.py').read().split("print('LEVEL")[0].replace("print(","(lambda *a,**k:None)("))
rows=q("select MinLevel,MaxLevel,`Rank`,MinMeleeDmg,MaxMeleeDmg,MeleeBaseAttackTime,DamageMultiplier,entry from creature_template where entry<100000 and MinLevel between 3 and 63 and MaxMeleeDmg>0 and CreatureType in (1,2,3,5,6,7,9,4)")
import statistics as s
def med(L,rk,mult):
    v=[]
    for a,b,r,mn,mx,t,m,e in rows:
        if int(r)==rk and abs((int(a)+int(b))/2-L)<=2: v.append((float(mn)+float(mx))/2*2000/float(t))
    if len(v)<4: return None
    h,ar=typical(L); k=400+85*L
    return s.median(v)*mult*(k/(ar+k))/h*100,len(v),s.median(v)
for L in (5,10,20,30,40,50,60):
    print(L,'normal x4',med(L,0,4),'elite x1.5',med(L,1,1.5))
r=[i for i in I if i['class']==4 and i['Quality'] in(2,3) and not i['rem'] and i['subclass'] in(3,4)]
print(len(r))
