// How strong is each kind? node balance.js [games per pair]: whole decks of one kind, and some mixed ones, two equal players.
const E = require('./engine.js'), N = +process.argv[2] || 60;
const D = Object.fromEntries(Object.keys(E.KINDS).filter(k => k !== 'heroes').map(k => [k, E.pure(k)]));
D.mixCom = E.mixed('beasts wild beasts wild beasts wild beasts wild');
D.mixUnc = E.mixed('warlords elementals warlords elementals warlords elementals warlords elementals');
D.mixRare = E.mixed('portals undead portals undead portals undead portals undead');
D.mixEpic = E.mixed('demons dragons demons dragons demons dragons demons dragons');
D.champion = E.mixed('demons dragons demons dragons demons dragons dragons heroes');
function play(x, y, sa = 1, sb = 1) {
  const d = E.newDuel(x, y);
  while (d.moons.length && d.a.hand.length && d.b.hand.length) {
    E.rise(d); let ca = E.think(d, sa, Math.random, 14), cb = E.think(E.flip(d), sb, Math.random, 14);
    if (d.a.sees) ca = E.seen(d, cb); else if (d.b.sees) cb = E.seen(E.flip(d), ca);
    E.settle(d, ca, cb);
  }
  return (1 + Math.sign(d.a.score - d.b.score)) / 2;
}
const names = process.argv[3] ? Object.keys(D).filter(n => /mix|champ|prac/.test(n)) : Object.keys(D); console.log(' '.repeat(12) + names.map(n => n.slice(0, 6).padStart(7)).join(''));
for (const x of names) console.log(x.padEnd(12) + names.map(y => { let k = 0; for (let i = 0; i < N; i++) k += play(D[x], D[y]); return String(Math.round(100 * k / N)).padStart(7); }).join(''));
console.log('each legendary in an epic deck, against the epic deck:');
for (let r = 1; r <= 8; r++) { const m = D.mixEpic.slice(); m[r - 1] = E.card('heroes', r); let k = 0; for (let i = 0; i < N * 4; i++) k += play(m, D.mixEpic); console.log(' ', E.HERO[r].padEnd(10), Math.round(25 * k / N) + '%'); }
