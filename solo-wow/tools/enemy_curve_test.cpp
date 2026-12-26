#include <bits/stdc++.h>
typedef uint32_t uint32; typedef uint16_t uint16;
enum {SPELL_SCHOOL_NORMAL,SPELL_SCHOOL_HOLY,SPELL_SCHOOL_FIRE,SPELL_SCHOOL_NATURE,SPELL_SCHOOL_FROST,SPELL_SCHOOL_SHADOW,SPELL_SCHOOL_ARCANE,MAX_SPELL_SCHOOL};
typedef int SpellSchools; enum{SPELL_SCHOOL_MASK_NORMAL=1,SPELL_SCHOOL_MASK_HOLY=2,SPELL_SCHOOL_MASK_FIRE=4,SPELL_SCHOOL_MASK_NATURE=8,SPELL_SCHOOL_MASK_FROST=16,SPELL_SCHOOL_MASK_SHADOW=32};
enum{CREATURE_ELITE_WORLDBOSS=3};
struct Map{bool r; bool IsRaid()const{return r;}}; struct Info{uint32 Rank;};
enum class Threat{Normal,Elite,Boss};
struct Creature{uint32 lvl;Threat t;Map m;Info i;uint32 GetLevel()const{return lvl;}bool IsInWorld()const{return true;}Map const*GetMap()const{return &m;}bool IsWorldBoss()const{return i.Rank==3;}Info const*GetCreatureInfo()const{return &i;}int GetResistancePenetration(int)const{return 0;}uint32 GetMapId()const{return m.r?409:0;}};
Threat ThreatOf(Creature const*c){return c->t;}
struct Unit{uint32 hp,arm;int sh=0,fi=0;uint32 GetArmor()const{return arm;}uint32 GetMaxHealth()const{return hp;}int GetResistance(int s)const{return s==5?sh:s==2?fi:0;}};
struct{float GetFloatDefault(char const*,float d){return d;}}sConfig;
#include "curve.inc"
int main(){
 struct{uint32 l;uint32 h,a;bool r;}T[]={{1,60,60},{5,140,310},{10,340,670},{20,870,1210},{30,1430,1810},{40,2150,2530},{50,2880,3300},{60,4360,4150},{63,5200,5500,true}};
 puts("lvl | heavy n/e/b | swing 2.0 n/e/b | weak(-25%) / strong(+25%) / shield +2000 boss");
 for(auto&t:T){ Unit u{t.h,t.a}; printf("%u%s ",t.l,t.r?" raid":"");
  float v[3];
  for(int k=0;k<3;k++){Creature c{t.l,Threat(k),{t.r},{k==2?3u:1u}}; printf(" %.1f%%",100.*CurveDamage(&c,&u,CurveHeavy(&c),1)/t.h);} printf(" |");
  for(int k=0;k<3;k++){Creature c{t.l,Threat(k),{t.r},{k==2?3u:1u}}; printf(" %.2f%%(%u)",100.*CurveFraction(&c,&u,CurveHeavy(&c)/6,1,false,false),CurveDamage(&c,&u,CurveHeavy(&c)/6,1));}
  Creature b{t.l,Threat::Boss,{t.r},{3}}; Unit w{uint32(t.h*.75),uint32(t.a*.75)},s{uint32(t.h*1.25),uint32(t.a*1.25)},sh{t.h,t.a+2000};
  printf(" | %.0f %.0f %.0f\n",100*CurveFraction(&b,&w,CurveHeavy(&b),1,false,false),100*CurveFraction(&b,&s,CurveHeavy(&b),1,false,false),100*CurveFraction(&b,&sh,CurveHeavy(&b),1,false,false));}
 puts("shadow ball by resistance: dungeon / raid boss");
 for(int r:{0,50,100,150,200,300}){Unit d{4360,4150,r},q{5200,5500,r};Creature a{60,Threat::Boss,{false},{1}},b{60,Threat::Boss,{true},{3}};printf("%d %.0f %.0f\n",r,100*CurveFraction(&a,&d,CurveHeavy(&a),32,false,true),100*CurveFraction(&b,&q,CurveHeavy(&b),32,false,true));}
 Unit g{4500,3950}; for(uint32 l:{10u,20u,40u,60u}){Creature c{l,Threat::Boss,{false},{1}};printf("lvl60 hero vs boss %u: %.0f%%\n",l,100*CurveFraction(&c,&g,CurveHeavy(&c),1,false,false));}
 Unit lo{340,670}; Creature hi{40,Threat::Boss,{false},{1}}; printf("lvl10 hero vs boss 40: %.0f%%\n",100*CurveFraction(&hi,&lo,CurveHeavy(&hi),1,false,false));
}
