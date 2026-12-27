from playwright.sync_api import sync_playwright
import random
P='file:///home/claude/hyrule-of-warcraft/solo-wow/tools/moon_duel/index.html'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); err=[]
    pg=b.new_page(viewport={'width':1100,'height':860}); pg.on('pageerror',lambda e:err.append(str(e)))
    pg.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort())
    pg.goto(P); pg.screenshot(path='/tmp/dw/d1.png')
    def duel(shot=None):
        pg.click('#go'); n=0
        while True:
            pg.wait_for_selector('button.card:not([disabled]), #again, [data-swap]',timeout=9000)
            if pg.query_selector('#again'): break
            s=pg.query_selector('[data-swap]')
            if s:
                if shot: pg.screenshot(path='/tmp/dw/dswap.png')
                s.click(); continue
            if pg.query_selector('#curse:not([disabled])') and n==2: pg.click('#curse')
            moon=int(pg.inner_text('.moonbox b')); cs=[int(c.get_attribute('data-card')) for c in pg.query_selector_all('button.card')]
            c=min(cs,key=lambda x:abs(x-moon)); pg.click(f'button.card[data-card="{c}"]'); n+=1
            if shot and n==4: pg.wait_for_timeout(1000); pg.screenshot(path=shot)
        r=pg.inner_text('.end h2'); 
        return r,pg.inner_text('.end p')
    for k in range(6):
        r=duel('/tmp/dw/d2.png' if k==0 else None); print(r)
        if r[0].startswith('You win'): pg.wait_for_timeout(1100); pg.screenshot(path='/tmp/dw/d3.png'); pg.click('#leave'); break
        pg.click('#leave')
    pg.click('#tAll'); 
    for deck,foe in (('portals',6),('demons',5),('undead',7),('warlords',4)):
        pg.click(f'[data-foe="{foe}"]'); pg.click(f'[data-mine="{deck}"]'); print(deck,foe,duel('/tmp/dw/d5.png')); pg.click('#leave')
    pg.click('#tCards'); pg.click('[data-tk="wild"]'); pg.screenshot(path='/tmp/dw/d4.png',full_page=True)
    m=b.new_page(viewport={'width':390,'height':800}); m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort()); m.goto(P); m.click('#go'); m.click('button.card[data-card="5"]'); m.wait_for_timeout(1000); m.screenshot(path='/tmp/dw/d6.png'); print('wide',m.evaluate('document.documentElement.scrollWidth'))
    for i in range(8):
        pg.click('#tPlay'); pg.click(f'[data-foe="{i}"]'); print(pg.inner_text('.side p'))
    print('errors',err); b.close()
