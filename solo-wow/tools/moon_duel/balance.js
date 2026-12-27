// How strong is each deck? node balance.js [games per pair] : every deck against every other, two equal players.
const E = require('./engine.js'), N = +process.argv[2] || 60;
function play(x, y, sa, sb) {
  const d = E.newDuel(x, y);
  while (d.moons.length && d.a.hand.length && d.b.hand.length) {
    E.rise(d);
    const p = E.think(d, sa, Math.random, 25), q = E.think(E.flip(d), sb, Math.random, 25); let ca = p.card, cb = q.card;
    if (x === 'portals' && d.a.power) { const s = E.portal(d, ca, cb, q.curse); if (s) { ca = s; d.a.power = false; } }
    if (y === 'portals' && d.b.power) { const s = E.portal(E.flip(d), cb, ca, p.curse); if (s) { cb = s; d.b.power = false; } }
    E.settle(d, ca, cb, p.curse, q.curse);
  }
  return Math.sign(d.a.score - d.b.score);
}
if (process.argv[3]) for (const s of [0, .25, .5, .75, 1]) { let w = 0; for (let i = 0; i < N; i++) w += (1 + play('practice', 'beasts', +process.argv[3], s)) / 2; console.log('player', process.argv[3], 'no power, against beasts of skill', s, (100 * w / N).toFixed(0) + '%'); }
else for (const x of E.DECKS) { let w = 0, n = 0; const row = []; for (const y of E.DECKS) if (x !== y) { let k = 0; for (let i = 0; i < N; i++) k += (1 + play(x, y, 1, 1)) / 2; row.push(Math.round(100 * k / N)); w += k; n += N; } console.log(x.padEnd(11), (100 * w / n).toFixed(1) + '%', row.join(' ')); }
