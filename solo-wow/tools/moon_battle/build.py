"""index.html = page.html with the rules (engine.js) and the cards (../moon_duel/cards.js) put in."""
import os
H = os.path.dirname(os.path.abspath(__file__)); r = lambda n: open(os.path.join(H, n), encoding='utf8').read()
open(os.path.join(H, 'index.html'), 'w', encoding='utf8').write(r('page.html').replace('/*ENGINE*/', r('engine.js')).replace('/*CARDS*/', r('../moon_duel/cards.js')))
