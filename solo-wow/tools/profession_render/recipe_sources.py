import sys,struct,subprocess,collections,json
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools')
from mpq import Archive
D='/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
A=[Archive(D+n) for n in ('patch-Z.MPQ','patch-2.MPQ','dbc.MPQ')]
def chain(p):
    for a in A:
        try:
            d=a.read(p)
            if d: return d
        except Exception: pass
def rows(q): return [l.split('\t') for l in subprocess.run(['mariadb','-S','/tmp/mdb/s.sock','w','-N','--batch','-e',q],capture_output=True,text=True,check=True).stdout.splitlines()]
d=chain('DBFilesClient\\SkillLineAbility.dbc'); n,f,r,s=struct.unpack('<4I',d[4:20])
SL=collections.defaultdict(list)
for i in range(n):
    v=struct.unpack_from('<%dI'%f,d,20+i*r); SL[v[1]].append(v)   # id, skill, spell, race, class, ..., reqskill
P={164:'Blacksmithing',165:'Leatherworking',171:'Alchemy',197:'Tailoring',202:'Engineering',333:'Enchanting',185:'Cooking',129:'First Aid',186:'Mining',182:'Herbalism',393:'Skinning',356:'Fishing'}
sp={int(x[0]):x for x in rows('select Id,SpellName,Effect1,EffectItemType1,Reagent1,EffectTriggerSpell1,Totem1,RequiresSpellFocus from spell_template')}
removed={int(x[0]) for x in rows('select entry from zelda_removed_item')}
it={int(x[0]):x for x in rows('select entry,name,Quality,class,spellid_1,spellid_2,RequiredSkill,RequiredSkillRank,ItemLevel,spelltrigger_2 from item_template')}
def T(sid):  # trainer entries teach a spell whose effect is learn(36)
    x=sp.get(sid); return int(x[5]) if x and x[2]=='36' else sid
train=set()
for q in ('select spell from npc_trainer','select spell from npc_trainer_template'):
    train|={T(int(x[0])) for x in rows(q)}
recipe=collections.defaultdict(list)
for e,x in it.items():
    if x[3]=='9':
        for s_ in (x[4],x[5]):
            s_=int(s_)
            if s_ and s_ not in (483,): recipe[T(s_)].append(e)
DUN={r_[0]:r_[1] for r_ in rows("select map, name from (select 389 map,'Ragefire Chasm' name) a")}
names={389:'Ragefire Chasm',36:'The Deadmines',43:'Wailing Caverns',33:'Shadowfang Keep',48:'Blackfathom Deeps',34:'The Stockade',90:'Gnomeregan',47:'Razorfen Kraul',189:'Scarlet Monastery',129:'Razorfen Downs',70:'Uldaman',209:"Zul'Farrak",349:'Maraudon',109:'Sunken Temple',230:'Blackrock Depths',229:'Blackrock Spire',289:'Scholomance',329:'Stratholme',429:'Dire Maul',249:"Onyxia's Lair",409:'Molten Core',469:'Blackwing Lair',309:"Zul'Gurub",509:"Ruins of Ahn'Qiraj",531:"Temple of Ahn'Qiraj",533:'Naxxramas'}
src=collections.defaultdict(set)
q='''select distinct l.item,c.map from (%s) l join creature_template t on t.LootId=l.entry join creature c on c.id=t.entry where c.map not in(0,1)'''
for x in rows(q%'select entry,item from creature_loot_template where mincountOrRef>0')+rows(q%'select a.entry,b.item from creature_loot_template a join reference_loot_template b on b.entry=-a.mincountOrRef where a.mincountOrRef<0'):
    src[int(x[0])].add(int(x[1]))
for x in rows('''select distinct l.item,g.map from gameobject_loot_template l join gameobject_template t on t.data1=l.entry and t.type=3 join gameobject g on g.id=t.entry where g.map not in (0,1) and l.mincountOrRef>0'''): src[int(x[0])].add(int(x[1]))
world={int(x[0]) for x in rows('select item from creature_loot_template union select item from reference_loot_template union select item from gameobject_loot_template union select item from fishing_loot_template')}
vend={int(x[0]) for x in rows('select item from npc_vendor union select item from npc_vendor_template')}
qrew=set()
for i in (1,2,3,4): qrew|={int(x[0]) for x in rows(f'select RewItemId{i} from quest_template union select RewChoiceItemId{i} from quest_template')}
out={}
for sk,nm in P.items():
    R=[]
    for v in SL[sk]:
        sid=v[2]; x=sp.get(sid)
        if not x: continue
        eff=int(x[2]); prod=int(x[3])
        if x[4]=='0' and eff not in (53,54,92): continue
        if eff==24 and (prod in removed or prod not in it): st='gone'
        else: st='ok'
        how='trainer' if sid in train else 'recipe' if recipe.get(sid) else 'none'
        maps=set().union(*[src[e] for e in recipe.get(sid,[])]) if recipe.get(sid) else set()
        ways=[]
        if how=='recipe':
            if maps&set(names): ways.append('dungeon')
            if any(e in vend for e in recipe[sid]): ways.append('vendor')
            if any(e in qrew for e in recipe[sid]): ways.append('quest')
            if any(e in world for e in recipe[sid]): ways.append('drop')
        R.append(dict(spell=sid,name=x[1],eff=eff,prod=prod,st=st,how=how,maps=sorted(names[m] for m in maps if m in names),ways=ways,skill=max([int(it[e][7]) for e in recipe.get(sid,[])] or [0]),raid=0))
    out[nm]=R
    ok=[q for q in R if q['st']=='ok']
    c=collections.Counter(q['how'] for q in ok); w=collections.Counter((q['ways'] or ['nowhere'])[0] for q in ok if q['how']=='recipe')
    print(f"{nm:15} kept {len(ok):3} gone {len(R)-len(ok):3}  {dict(c)}  recipes first way {dict(w)}")
json.dump(out,open('/tmp/dw/prof.json','w'))
few=collections.defaultdict(list)
for nm,R in out.items():
    for q in R:
        if q['st']=='ok' and q['how']=='recipe' and q['maps']: 
            for m in q['maps']: few[m].append((nm,q['name'],len(q['maps'])))
for m,l in sorted(few.items(),key=lambda x:-len(x[1])): print(m,len(l),'only here:',[f'{a[:4]}:{b}' for a,b,c in l if c<=2][:14])
