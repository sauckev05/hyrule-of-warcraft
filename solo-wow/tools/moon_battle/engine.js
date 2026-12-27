// Moon Battle, the rules (2026-12-27, the user's mix: creature hit and life + take the board + the moon number). No page code.
// Both decks hold eight cards, one of each number. Eight moons, numbered 1 to 8, rise once each in a random order. Under each moon both
// players put one card on an empty square; its number must not be above the moon. It hits every enemy next to it, and those still
// alive hit back. A beaten creature changes sides with half its life. Most creatures at the end wins; if even, most life left.
// The sizes are measured (balance.js): on 3 by 3 whoever starts wins 75%, on 4 by 4 it is even. One rarity up wins 84 to 90%, two
// win 99%; a kind strong against the other hits double, which makes a deck about even with one a rarity better.
const KINDS = {                         // rarity 0 practice to 5 legendary; beats: the kind it hits harder
  practice: { rarity: 0 },
  beasts: { rarity: 1, beats: 'wild' }, wild: { rarity: 1, beats: 'elementals' },
  warlords: { rarity: 2, beats: 'beasts' }, elementals: { rarity: 2, beats: 'undead' },
  portals: { rarity: 3, beats: 'warlords' }, undead: { rarity: 3, beats: 'dragons' },
  dragons: { rarity: 4, beats: 'demons' }, demons: { rarity: 4, beats: 'portals' },
  heroes: { rarity: 5 },
};
const TUNE = { W: 4, H: 4, flip: true, mul: [.8, 1, 1.3, 1.6, 2, 2.9], weak: 2, heal: 2, portal: 2 };
const card = (kind, rank) => ({ kind, rank });
// a kind's lean: beasts hit, wild lives, the rest in between
const LEAN = { beasts: [1.15, .9], wild: [.85, 1.2], warlords: [1, 1.05], elementals: [1.1, .85], portals: [1, .95], undead: [.95, 1], dragons: [1, 1.1], demons: [1.15, .9] };
function stats(c) {
  const m = TUNE.mul[KINDS[c.kind].rarity], [h, l] = LEAN[c.kind] || [1, 1];
  return { hit: Math.max(1, Math.round((1.6 + c.rank * .42) * m * h)), life: Math.max(1, Math.round((2.6 + c.rank * .8) * m * l)) };
}
const pure = kind => [1, 2, 3, 4, 5, 6, 7, 8].map(r => card(kind, r));
const mixed = text => text.split(' ').map((k, i) => card(k, i + 1));
function shuffle(a, rnd) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
// sides are 0 (you) and 1; `first` is who starts the next moon
const newGame = (A, B, rnd = Math.random, first = 0) => ({ hand: [A.map(c => ({ ...c })), B.map(c => ({ ...c }))], cell: Array(TUNE.W * TUNE.H).fill(null), moons: shuffle([1, 2, 3, 4, 5, 6, 7, 8], rnd), moon: 0, first, turn: first, left: 0, round: 0 });
const copy = g => ({ ...g, hand: [g.hand[0].slice(), g.hand[1].slice()], cell: g.cell.map(c => c && { ...c }), moons: g.moons.slice() });
function rise(g) { if (!g.moons.length) return false; g.moon = g.moons.shift(); g.turn = g.first; g.left = 2; g.first = 1 - g.first; g.round++; return true; }
const fits = (g, c) => c.kind === 'heroes' || c.rank <= g.moon + (c.kind === 'portals' ? TUNE.portal : 0);
const row = i => Math.floor(i / TUNE.W), colm = i => i % TUNE.W;
const NEAR = {}, WIDE = {};
function near(i, wide) {
  const k = TUNE.W + '.' + TUNE.H + '.' + i, m = wide ? WIDE : NEAR; if (m[k]) return m[k];
  const out = []; for (let j = 0; j < TUNE.W * TUNE.H; j++) { const a = Math.abs(row(i) - row(j)), b = Math.abs(colm(i) - colm(j)); if (j !== i && (wide ? a < 2 && b < 2 : a + b === 1)) out.push(j); } return m[k] = out;
}
const wide = c => c.kind === 'dragons' || c.kind === 'heroes';
const power = (g, s) => g.cell.reduce((n, c) => n + (c && c.side === s ? c.life : 0), 0);
// above 0 when you win: most creatures, then most life
const result = g => count(g, 0) - count(g, 1) || Math.sign(power(g, 0) - power(g, 1)) / 2;
const blow = (from, to) => Math.round(from.hit * (KINDS[from.kind].beats === to.kind ? TUNE.weak : 1));
// one creature loses life; returns what happened to it
function hurt(g, i, dmg) {
  const c = g.cell[i]; c.life -= dmg; if (c.life > 0) return 'hurt';
  if (c.kind === 'undead' && !c.risen) { c.risen = true; c.life = Math.ceil(c.max / 2); return 'risen'; }
  c.side = 1 - c.side; c.risen = false; c.life = Math.max(1, Math.ceil(c.max / 2)); return 'taken';
}
// puts a card down and fights; `log` gets the steps for the page
function place(g, c, i, log) {
  const s = g.turn, me = { ...c, ...stats(c), side: s }; me.max = me.life; g.hand[s].splice(g.hand[s].indexOf(c), 1);
  if (c.kind === 'warlords') me.hit += near(i).filter(j => g.cell[j] && g.cell[j].side === s).length;
  g.cell[i] = me; if (log) log.push({ t: 'place', i });
  const foes = near(i, wide(c)).filter(j => g.cell[j] && g.cell[j].side !== s), again = c.kind === 'demons' ? 2 : 1;
  for (let k = 0; k < again; k++) for (const j of foes) if (g.cell[j].side !== s) { const d = blow(me, g.cell[j]), r = hurt(g, j, d); if (log) log.push({ t: 'hit', from: i, to: j, d, r }); }
  if (c.kind !== 'elementals') for (const j of foes) if (g.cell[j].side !== s && g.cell[i].side === s && near(i).includes(j)) { const d = blow(g.cell[j], me), r = hurt(g, i, d); if (log) log.push({ t: 'back', from: j, to: i, d, r }); }
  if (c.kind === 'wild') for (const j of near(i)) if (g.cell[j] && g.cell[j].side === s) { g.cell[j].life = Math.min(g.cell[j].max, g.cell[j].life + 2); if (log) log.push({ t: 'heal', to: j }); }
  next(g);
}
function rest(g, log) { for (let i = 0; i < g.cell.length; i++) { const c = g.cell[i]; if (c && c.side === g.turn && c.life < c.max) { c.life = Math.min(c.max, c.life + TUNE.heal); if (log) log.push({ t: 'heal', to: i }); } } next(g); }
function next(g) { g.turn = 1 - g.turn; g.left--; }
const count = (g, s) => g.cell.reduce((n, c) => n + (c && c.side === s ? 1 : 0), 0);
const moves = g => { const out = []; g.hand[g.turn].forEach(c => { if (fits(g, c)) g.cell.forEach((x, i) => { if (!x) out.push([c, i]); }); }); return out; };
// how good the board is for side s
const value = (g, s) => g.cell.reduce((v, c, i) => { if (!c) return v; const k = 3 + Math.min(1.6, c.life * .09) + c.hit * .05; return v + (c.side === s ? k : -k); }, 0);
// side g.turn chooses. deep: also thinks of the best answer; noise: how careless
function think(g, deep, noise, rnd = Math.random) {
  const ms = moves(g), s = g.turn; if (!ms.length) return null; let list = [];
  for (const [c, i] of ms) { const h = copy(g); place(h, h.hand[s][g.hand[s].indexOf(c)], i); list.push({ c, i, h, v: value(h, s) + c.rank * .13 - (c.kind === 'heroes' ? 1.2 * g.moons.length / 8 : 0) + (rnd() - .5) * noise }); }
  list.sort((a, b) => b.v - a.v);
  if (deep) { list = list.slice(0, deep); for (const m of list) { const h = m.h; if (!h.left) h.left = 1; h.turn = 1 - s; if (g.left < 2 && g.moons.length) h.moon = 8; const cap = g.left < 2 ? .5 : 1; let worst = 0, base = value(h, s); for (const [c, i] of moves(h)) { const q = copy(h); place(q, q.hand[1 - s][h.hand[1 - s].indexOf(c)], i); worst = Math.min(worst, value(q, s) - base); } m.v += worst * cap; } list.sort((a, b) => b.v - a.v); }
  return [list[0].c, list[0].i];
}
if (typeof module !== 'undefined') module.exports = { KINDS, TUNE, card, stats, pure, mixed, newGame, copy, rise, fits, near, wide, power, result, blow, place, rest, count, moves, value, think };
