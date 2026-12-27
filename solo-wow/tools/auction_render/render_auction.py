"""Concept picture of the new auction house window (2026-12-26). Icons come from the PC's own MPQs (icons.py, never committed).
Prices = today's auction price (vendor buy price x1 white, x4 blue, x8 purple) x10; a pack is 20 pieces."""
import base64, sys
from playwright.sync_api import sync_playwright
from PIL import Image
I='/tmp/dw/ico/'; OUT=sys.argv[1]
b=lambda p:'data:image/png;base64,'+base64.b64encode(open(p,'rb').read()).decode()
m=Image.open(I+'UI-MoneyIcons.png')
for i,k in enumerate('gsc'): m.crop((i*16,0,i*16+16,16)).save(I+'m%s.png'%k)
M={k:b(I+'m%s.png'%k) for k in 'gsc'}
def money(c):
    g,s,c=c//10000,c//100%100,c%100; o=''
    for v,k in ((g,'g'),(s,'s'),(c,'c')):
        if v: o+=f'<span class=m>{v:,}<img src="{M[k]}"></span>'
    return o
Q={1:'#f2f2f2',3:'#4a9bff',4:'#b665ff'}
ic=lambda d,s,q=1:f'<span class=ic style="width:{s}px;height:{s}px;border-color:{Q[q] if q>1 else "#77705f"}"><img src="{b(I+str(d)+".png")}"></span>'
def side(groups,sel):
    return ''.join(f'<h4>{h}</h4>'+''.join(f'<div class="cat{" on" if c==sel else ""}">{c}</div>' for c in cs) for h,cs in groups)
def win(tab,groups,sel,ph,check,head,rows,detail,foot):
    tabs=''.join(f'<div class="tab{" on" if t==tab else ""}">{t}</div>' for t in('Gear','Goods','Sell'))
    return f'''<div class=win><div class=bar>Auction House<span class=x>×</span></div>
<div class=top><div class=tabs>{tabs}</div><div class=search>{ph}</div>{check}</div>
<div class=body><div class=side>{side(groups,sel)}</div><div class=list><div class=lh>{head}</div>{rows}</div><div class=det>{detail}</div></div>
<div class=foot>{foot}</div></div>'''
gear=[('Weapons',['One-handed','Two-handed','Bows and guns','Shields']),('Armor',['Head','Shoulders','Chest','Wrists','Hands','Waist','Legs','Feet','Cloaks']),('Jewelry',['Necklaces','Rings','Trinkets'])]
goods=[('Crafting',['Cloth and silk','Ore and stone','Herbs','Hides and scales','Meat and fish','Elements','Enchanting']),('Quests',['Quest items']),('Other',['Scrolls and food','Recipes','Bags','Pets'])]
G=[('Eaglehorn Long Bow',3,58,213515,78,148,25606),('Dwarven Hand Cannon',4,53,225203,80,150,28636),('Shell Launcher Shotgun',3,53,173521,73,135,28743),('Heartseeking Crossbow',3,51,147220,80,122,22929),('Hurricane',4,48,160160,74,138,20554),('Guttbuster',3,45,105149,64,119,28769),('Precisely Calibrated Boomstick',4,43,122699,89,105,8258),('Skull Splitting Crossbow',3,43,89461,70,106,25608),('Stinging Bow',3,42,86246,60,112,25604)]
p=lambda q,v:v*{1:1,3:4,4:8}[q]*10
r1=''.join(f'<div class="row{" on" if i==0 else ""}">{ic(d,34,q)}<span class=n style="color:{Q[q]}">{n}</span><span class=c>{l}</span><span class=c>{(a+z)/7:.1f}</span><span class=p>{money(p(q,v))}</span></div>' for i,(n,q,l,v,a,z,d) in enumerate(G))
d1=f'''<div class=dt>{ic(25606,56,3)}<div><b style="color:{Q[3]}">Eaglehorn Long Bow</b><i>Bow, level 58</i></div></div>
<div class=st>78–148 damage, speed 3.5<br>32.3 damage per second<br>+10 Agility<br>+4 Stamina</div>
<div class=cmp><h5>Against your Gryphonwing Long Bow</h5><div><em>+3.9</em> damage per second</div><div><em>+2</em> Agility</div><div class=same>Same Stamina</div></div>
<div class=note>Only one. Once bought, it never comes back for this hero.</div>
<div class=pr>{money(p(3,213515))}</div><div class=btn>Buy</div>'''
S=[('Runecloth',24897,1600,0),('Felcloth',25028,8000,0),('Mageweave Cloth',7384,1000,0),('Silk Cloth',7717,600,14),('Wool Cloth',7418,135,0),('Linen Cloth',7383,55,0),('Ironweb Spider Silk',18597,10000,0),('Shadow Silk',18597,4000,5),("Thick Spider's Silk",18597,3000,0)]
r2=''.join(f'<div class="row g{" on" if i==0 else ""}{" out" if h else ""}">{ic(d,34)}<span class=n>{n}</span><span class=c>{"Sold out" if h else "Pack of 20"}</span><span class=p>{f"Back in {h} hours" if h else money(v*200)}</span></div>' for i,(n,d,v,h) in enumerate(S))
d2=f'''<div class=dt>{ic(24897,56)}<div><b>Runecloth</b><i>Crafting and quests</i></div></div>
<div class=st>A pack of 20.<br>One pack for sale at a time.</div>
<div class=cmp><h5>You have</h5><div>37 in your bags</div></div>
<div class=note>After you buy it, a new pack comes in 24 game hours (1 real hour).</div>
<div class=pr>{money(1600*200)}</div><div class=btn>Buy pack</div>'''
chk='<div class=chk><span class=bx>✓</span>Only what I can use</div>'; chk2='<div class=chk><span class=bx></span>Hide sold out</div>'
foot=f'<span>Your money</span>{money(12483560)}'
css='''*{box-sizing:border-box;margin:0}body{background:#23262b;padding:36px;width:1132px;font-family:"Crimson Text",serif;color:#e9dfc6;font-size:19px}
.cap{font-size:25px;font-weight:600;margin:0 0 14px;color:#fff}.win{width:1060px;margin-bottom:40px;background:#1b1713;border:3px solid #8d713a;outline:2px solid #0b0907;box-shadow:inset 0 0 0 2px #3a2e19,0 12px 34px #000a}
.bar{height:46px;line-height:44px;text-align:center;font-size:25px;font-weight:600;color:#ffd56b;background:linear-gradient(#4b3a1f,#2b2114);border-bottom:2px solid #8d713a;position:relative}.x{position:absolute;right:12px;top:7px;width:30px;height:30px;line-height:26px;background:#7a1d14;border:1px solid #d2a24a}
.top{display:flex;align-items:center;gap:22px;padding:12px 16px 0}.tabs{display:flex;gap:6px}.tab{padding:7px 26px;background:#2b241a;border:1px solid #57482b;font-size:20px;color:#bfae88}.tab.on{background:#6b1f17;color:#ffe39a;border-color:#d2a24a}
.search{flex:1;height:36px;line-height:33px;padding:0 14px;background:#0d0b09;border:1px solid #57482b;color:#94886d}.chk{display:flex;align-items:center;gap:9px;white-space:nowrap}.bx{width:21px;height:21px;line-height:18px;text-align:center;border:1px solid #a98b4c;background:#0d0b09;color:#ffd56b;font-family:"DejaVu Sans"}
.body{display:flex;gap:12px;padding:12px 16px}.side{width:178px;flex:none;background:#120f0c;border:1px solid #453a24;padding:8px 0}.side h4{color:#d2a24a;font-size:17px;padding:5px 12px 1px;font-weight:600}.cat{padding:0 12px 0 24px;height:24px;line-height:24px;font-size:18px}.cat.on{background:#6b1f17;color:#ffe39a}
.list{flex:1;min-width:0;background:#120f0c;border:1px solid #453a24}.lh{display:flex;height:31px;align-items:center;padding:0 12px 0 56px;color:#b5a27a;font-size:17px;border-bottom:1px solid #453a24}.lh span:first-child,.n{flex:1}.lh .c,.c{flex:none;width:50px;text-align:center}.lh .p,.p{flex:none;width:156px;text-align:right}
.row{display:flex;align-items:center;height:46px;padding:0 12px 0 10px;border-bottom:1px solid #29221a}.row.on{background:#3b2d18;box-shadow:inset 0 0 0 1px #d2a24a}.n{padding-left:12px;min-width:0;font-size:18.5px;font-weight:600;white-space:nowrap}.row.g .c,.lh .w{width:104px!important}.out{color:#8d8571}.out .ic{filter:grayscale(1) brightness(.6)}
.ic{display:inline-block;border:2px solid;flex:none}.ic img{width:100%;height:100%;display:block}.m{margin-left:7px;white-space:nowrap}.m img{width:15px;height:15px;margin-left:2px;vertical-align:-2px}
.det{width:262px;flex:none;background:#120f0c;border:1px solid #453a24;padding:14px;display:flex;flex-direction:column}.dt{display:flex;gap:12px;align-items:center}.dt b{display:block;font-size:21px;line-height:1.1}.dt i{font-style:normal;color:#b5a27a;font-size:17px}.st{margin:10px 0;line-height:1.22}.cmp{border-top:1px solid #453a24;padding-top:8px;line-height:1.22}.cmp h5{font-size:17px;color:#d2a24a;font-weight:600;line-height:1.15;margin-bottom:4px}.cmp em{font-style:normal;color:#5fd35f}.same{color:#94886d}
.note{margin-top:auto;padding-top:12px;color:#d9c79c;font-size:17px;line-height:1.2}.pr{text-align:center;font-size:23px;margin:11px 0 9px}.btn{text-align:center;padding:8px;font-size:21px;font-weight:600;color:#ffe39a;background:linear-gradient(#8f2a1e,#5d1810);border:1px solid #d2a24a}
.foot{border-top:1px solid #453a24;padding:9px 18px;text-align:right}.foot span:first-child{color:#b5a27a;margin-right:6px}'''
h1='<span>Item</span><span class=c>Level</span><span class=c>DPS</span><span class=p>Price</span>'; h2='<span>Item</span><span class="c w">Stock</span><span class=p>Price</span>'
html=f'<meta charset=utf8><style>{css}</style><p class=cap>Gear: one of each, gone for good once bought</p>{win("Gear",gear,"Bows and guns","Search gear",chk,h1,r1,d1,foot)}<p class=cap>Goods: one pack of 20 of each, back a game day after you buy it</p>{win("Goods",goods,"Cloth and silk","Search goods",chk2,h2,r2,d2,foot)}'
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=br.new_page(viewport={'width':1132,'height':800},device_scale_factor=1.6)
    pg.set_content(html); pg.wait_for_timeout(300); pg.screenshot(path=OUT,full_page=True); br.close()
