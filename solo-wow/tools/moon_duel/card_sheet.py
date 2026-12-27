"""All 72 cards as they could look in the game, with the game's own spell icons: card_sheet.py <interface.MPQ> <out.png>.
The picture is only for looking at: it holds the game's icons, so it never goes into the repo."""
import base64, io, json, os, subprocess, sys
from PIL import Image
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..')); import mpq
a = mpq.Archive(sys.argv[1]); r = lambda n: open(os.path.join(H, n), encoding='utf8').read()
cards = json.loads(subprocess.run(['node', '-e', r('engine.js') + r('cards.js') + ';console.log(JSON.stringify(HUNT.slice(1).flatMap(k=>[1,2,3,4,5,6,7,8].map(n=>{const c=card(k,n);return {k,n,s:base(c),name:nameOf(c),icon:iconOf(c),p:powerOf(c),r:KINDS[k].rarity}}))))'], capture_output=True, text=True, check=True).stdout)
for c in cards:
    b = io.BytesIO(); Image.open(io.BytesIO(a.read('Interface\\Icons\\' + c['icon'] + '.blp'))).convert('RGB').crop((3, 3, 61, 61)).resize((232, 232), Image.LANCZOS).save(b, 'PNG'); c['img'] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
page = '''<meta charset=utf8><style>body{margin:0;padding:22px;background:#17130f;font:15px/1.2 Georgia,serif;color:#efe6d2;width:1500px}h2{margin:16px 0 6px;font-size:23px;font-weight:400}h2 small{font-size:17px;color:#b3a37f}.row{display:grid;grid-template-columns:repeat(8,1fr);gap:10px}
.c{border:5px solid;border-radius:10px;overflow:hidden;position:relative}.c img{display:block;width:100%%}.n{position:absolute;left:0;top:0;min-width:42px;height:44px;font-size:33px;line-height:42px;text-align:center;background:#14100ce0;color:#fff;border-bottom-right-radius:12px}.e{position:absolute;right:4px;top:4px;width:42px;height:42px;border-radius:50%%;background:#14100cd8}.t{padding:6px 6px 8px;text-align:center;min-height:%dpx}.t b{display:block;font-size:17px;font-weight:400;color:#fff}.t i{font-style:normal;font-size:14px;color:#e2d6ba}</style><div id=o></div><script>%s
%s
const C=%s;document.getElementById('o').innerHTML=HUNT.slice(1).map(k=>`<h2 style="color:${INFO[k].l}">${INFO[k].name} <small>${RARITY[KINDS[k].rarity]}. ${INFO[k].does}${KINDS[k].beats?' Strong against '+INFO[KINDS[k].beats].name+'.':''}</small></h2><div class=row>${C.filter(c=>c.k===k).map(c=>`<div class=c style="border-color:${RCOL[c.r]};background:${INFO[k].c}"><img src="${c.img}"><span class=n>${c.s}</span><svg class=e viewBox="-14 -12 128 128"><g fill="${INFO[k].l}">${ART[k]}</g></svg><div class=t><b>${c.name}</b><i>${k==='heroes'?c.p:RANK[c.n]+' of '+INFO[k].name}</i></div></div>`).join('')}</div>`).join('')</script>'''
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = br.new_page(viewport={'width': 1544, 'height': 800})
    pg.set_content(page % (40, r('engine.js'), r('cards.js'), json.dumps(cards))); pg.wait_for_timeout(500); pg.screenshot(path=sys.argv[2], full_page=True); br.close()
