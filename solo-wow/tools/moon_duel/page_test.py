"""Plays the page in a browser: page_test.py <picture folder>"""
import os, sys
from playwright.sync_api import sync_playwright
O = sys.argv[1]; P = 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); err = []
    def page(w, h):
        pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: err.append(str(e)))
        pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file') else r.abort()); pg.goto(P); return pg
    pg = page(1100, 900); pg.screenshot(path=O + '/e1.png', full_page=True)
    def duel(shot=None, start='#go'):
        pg.click(start); n = 0
        while True:
            pg.wait_for_selector('button.card[data-card]:not([disabled]), #again', timeout=9000)
            if pg.query_selector('#again'): return pg.inner_text('.end h2'), pg.inner_text('.end p')
            moon = int(pg.inner_text('.moonbox b')); cs = [int(c.get_attribute('data-card')) for c in pg.query_selector_all('button.card')]
            c = min(cs, key=lambda x: abs(x - moon)); pg.click(f'button.card[data-card="{c}"]'); n += 1
            if shot and n == 3: pg.wait_for_timeout(1100); pg.screenshot(path=O + shot)
    print(duel('/e2.png')); pg.click('#leave')
    pg.click('#tAll'); pg.click('#tDeck'); pg.click('#best'); pg.screenshot(path=O + '/e3.png', full_page=True); pg.click('#tPlay')
    for k in (3, 4):
        pg.click(f'[data-foe="{k}"]'); print(duel()); pg.click('#leave')
    pg.click('[data-foe="5"]'); r = duel('/e4.png'); print(r)
    for i in range(3):
        if pg.inner_text('#again').startswith('Play again'): break
        pg.screenshot(path=O + '/e5.png'); r = duel(None, '#again'); print(r)
    pg.click('#leave'); pg.click('#tNew'); pg.click('#tCards'); pg.click('[data-look="portals 6"]'); pg.screenshot(path=O + '/e6.png', full_page=True); pg.click('#found')
    m = page(390, 800); m.click('#go'); m.click('button.card[data-card="5"]'); m.wait_for_timeout(1000); m.screenshot(path=O + '/e7.png'); w = [m.evaluate('document.documentElement.scrollWidth')]
    m.click('#tDeck'); w.append(m.evaluate('document.documentElement.scrollWidth')); m.click('#tCards'); w.append(m.evaluate('document.documentElement.scrollWidth')); print('phone width', w, 'errors', err); b.close()
