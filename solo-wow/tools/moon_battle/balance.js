// How strong are the decks against each other? node balance.js [games]
const E = require('./engine.js'), N = +process.argv[2] || 300;
function game(A, B, first, skill = [0, 0], noise = [1, 1]) {
  const g = E.newGame(A, B, Math.random, first); let rests = 0, takes = 0;
  while (E.rise(g)) while (g.left) { const s = g.turn, m = E.think(g, skill[s], noise[s]), log = []; if (m) E.place(g, m[0], m[1], log); else { E.rest(g); rests++; } takes += log.filter(x => x.r === 'taken').length; }
  return { d: E.result(g), rests, takes, full: g.cell.every(Boolean) };
}
function match(A, B, skill, noise, n = N) { let w = 0, t = 0, r = 0, k = 0, m = 0; for (let i = 0; i < n; i++) { const x = game(A, B, i % 2, skill, noise); w += x.d > 0; t += !x.d; r += x.rests; k += x.takes; m += Math.abs(x.d); } return { win: Math.round(100 * (w + t / 2) / n), tie: Math.round(100 * t / n), rests: (r / n).toFixed(1), takes: (k / n).toFixed(1), margin: (m / n).toFixed(1) }; }
module.exports = { game, match };
if (require.main === module) {
  const P = E.pure, D = { common: E.mixed('beasts wild beasts wild beasts wild beasts wild'), uncommon: E.mixed('warlords elementals warlords elementals warlords elementals warlords elementals'), rare: E.mixed('portals undead portals undead portals undead portals undead'), epic: E.mixed('dragons demons dragons demons dragons demons dragons demons'), champion: E.mixed('dragons demons undead dragons demons dragons dragons heroes'), practice: P('practice') };
  const show = (t, x) => console.log(t.padEnd(26), JSON.stringify(x));
  for (const [a, b] of [['common', 'practice'], ['uncommon', 'common'], ['rare', 'uncommon'], ['epic', 'rare'], ['rare', 'common'], ['epic', 'common'], ['champion', 'epic'], ['common', 'common'], ['epic', 'epic']]) show(a + ' > ' + b, match(D[a], D[b]));
  let f = 0; for (let i = 0; i < N; i++) { const d = game(D.rare, D.rare, 0).d; f += d > 0 ? 1 : d ? 0 : .5; } console.log('starts first wins', Math.round(100 * f / N));
  show('thinks > careless, common', match(D.common, D.common, [6, 0], [.3, 5], Math.min(N, 80))); show('thinks: common > uncommon', match(D.common, D.uncommon, [6, 0], [.3, 5], Math.min(N, 80)));
  for (const k of Object.keys(E.KINDS)) if (E.KINDS[k].beats) show(k + ' > ' + E.KINDS[k].beats, match(P(k), P(E.KINDS[k].beats)));
}
