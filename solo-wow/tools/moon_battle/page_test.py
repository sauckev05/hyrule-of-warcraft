"""Plays the page in a browser: page_test.py <picture folder>"""
import os, sys
from playwright.sync_api import sync_playwright
O = sys.argv[1]; P = 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); err = []
    def page(w, h):
        pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: err.append(str(e))); pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file') else r.abort())
        pg.add_init_script("const T=setTimeout;window.setTimeout=(f,m)=>T(f,m/(window.SPEED||12))"); pg.goto(P); return pg
    def play(pg, shot=None):
        n = 0
        while True:
            pg.wait_for_selector('#help, #again', timeout=9000)
            if pg.query_selector('#again'): return pg.inner_text('.end h2') + ' / ' + pg.inner_text('.end p')
            pg.click('#help'); n += 1; sq = pg.evaluate("[...document.querySelectorAll('.sq')].findIndex(e=>e.style.background)")
            if shot and n == 5: pg.screenshot(path=O + shot)
            pg.click(f'[data-sq="{sq}"]')
    pg = page(1100, 900); pg.screenshot(path=O + '/f1.png', full_page=True); pg.click('#go'); print(play(pg, '/f2.png')); pg.screenshot(path=O + '/f3.png'); pg.click('#leave')
    for d, f in ((3, 0), (0, 3), (4, 5)):
        pg.click(f'[data-deck="{d}"]'); pg.click(f'[data-foe="{f}"]'); pg.click('#go'); print(d, f, play(pg, f'/g{d}.png'))
        while pg.inner_text('#again') not in ('Play again',): pg.click('#again'); print('  next', play(pg))
        pg.click('#leave')
    pg.click('#tDeck'); pg.click('[data-put="heroes 3"]'); pg.screenshot(path=O + '/f4.png')
    m = page(390, 844); w = [m.evaluate('document.documentElement.scrollWidth')]; m.click('#go'); m.wait_for_selector('#help'); m.click('#help'); m.wait_for_timeout(300); m.screenshot(path=O + '/f5.png', full_page=True); w.append(m.evaluate('document.documentElement.scrollWidth')); m.click('#tDeck'); w.append(m.evaluate('document.documentElement.scrollWidth')); print('phone', w, 'errors', err); b.close()
