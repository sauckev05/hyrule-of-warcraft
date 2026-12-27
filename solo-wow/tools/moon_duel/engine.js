// Moon Duel, the rules, second version (2026-12-27: rarity, weaknesses, mixed decks). No page code: the same can go to the server.
// A deck is eight cards, one of each number, Ace (1) to Eight, of any kind, with one legendary at most. A moon worth 1 to 8
// points rises each round; both choose a card in secret; the stronger card takes it. A tie: the moon waits for the next one.
const KINDS = {                         // rarity 1 common to 5 legendary; beats: the kind it is strong against
  practice: { rarity: 0 },
  beasts: { rarity: 1, beats: 'wild' }, wild: { rarity: 1, beats: 'elementals' },
  warlords: { rarity: 2, beats: 'beasts' }, elementals: { rarity: 2, beats: 'undead' },
  portals: { rarity: 3, beats: 'warlords' }, undead: { rarity: 3, beats: 'dragons' },
  dragons: { rarity: 4, beats: 'demons' }, demons: { rarity: 4, beats: 'portals' },
  heroes: { rarity: 5 },
};
// what rarity adds to a card, by its number (Ace first). Even one point on every card would win nearly every duel, so only some get it
const TUNE = { beats: 2, rarity: ['00000000', '00000000', '00000011', '00010111', '00010112', '02323315'] };
const HERO = ['', 'durotan', 'grom', 'orgrim', 'uther', 'mograine', 'lothar', 'illidan', 'medivh'];
const card = (kind, rank) => ({ kind, rank, risen: false });
const hero = c => c.kind === 'heroes' ? HERO[c.rank] : '';
const base = c => c.rank + +TUNE.rarity[KINDS[c.kind].rarity][c.rank - 1];
const pure = kind => [1, 2, 3, 4, 5, 6, 7, 8].map(r => card(kind, r));
const mixed = text => text.split(' ').map((k, i) => card(k, i + 1));
const side = deck => ({ hand: deck.map(c => ({ ...c })), score: 0, plus: 0, last: '', lost: 0, sees: false });
function shuffle(a, rnd) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
const newDuel = (deckA, deckB, rnd = Math.random) => ({ a: side(deckA), b: side(deckB), moons: shuffle([1, 2, 3, 4, 5, 6, 7, 8], rnd), pot: [] });
const copy = d => ({ a: { ...d.a, hand: d.a.hand.map(c => ({ ...c })) }, b: { ...d.b, hand: d.b.hand.map(c => ({ ...c })) }, moons: d.moons.slice(), pot: d.pot.slice() });
const rise = d => { d.pot.push(d.moons.shift()); };
const worth = d => d.pot.reduce((x, y) => x + y, 0);
const flip = d => ({ a: d.b, b: d.a, moons: d.moons, pot: d.pot });
// how strong my card is against his
function strength(c, me, his) {
  let v = base(c) + me.plus;
  if (his && KINDS[c.kind].beats === his.kind) v += TUNE.beats;
  if (c.kind === 'beasts' && me.last === 'won') v += 1;
  if (c.kind === 'wild' && me.last === 'lost') v += 1;
  const h = hero(c);
  if (h === 'grom') v += me.lost;
  if (h === 'mograine' && his && (his.kind === 'undead' || his.kind === 'demons')) v += 4;
  return v;
}
const ties = c => c.kind === 'warlords' || hero(c) === 'lothar';
function compare(d, ca, cb) {
  const da = hero(ca) === 'durotan' && KINDS[cb.kind].rarity === 4, db = hero(cb) === 'durotan' && KINDS[ca.kind].rarity === 4;
  if (da !== db) return da ? 1 : -1;
  const va = strength(ca, d.a, cb), vb = strength(cb, d.b, ca);
  if (va !== vb) return va > vb ? 1 : -1;
  return ties(ca) === ties(cb) ? 0 : ties(ca) ? 1 : -1;
}
function settle(d, ca, cb) {
  const r = compare(d, ca, cb), pts = worth(d); let waits = !r;
  for (const [me, c] of [[d.a, ca], [d.b, cb]]) { me.hand.splice(me.hand.indexOf(c), 1); me.plus = 0; me.sees = false; }
  for (const [me, foe, c, res] of [[d.a, d.b, ca, r], [d.b, d.a, cb, -r]]) {
    const h = hero(c); me.last = res > 0 ? 'won' : res < 0 ? 'lost' : '';
    if (res < 0) {
      me.lost++;
      if (h === 'uther') waits = true;
      if (c.kind === 'portals') me.score += 2;
      if (c.kind === 'undead' && !c.risen) { me.hand.push({ ...c, risen: true }); me.hand.sort((x, y) => x.rank - y.rank); }
    }
    if (h === 'lothar') me.plus += 2;
    if (h === 'medivh') me.sees = true;
    if (c.kind === 'demons') foe.plus -= 1;
  }
  if (r && !waits) {
    const [me, foe, c] = r > 0 ? [d.a, d.b, ca] : [d.b, d.a, cb], h = hero(c);
    me.score += pts + (c.kind === 'dragons' ? 2 : 0) + (h === 'illidan' ? 4 : 0);
    const take = Math.min(foe.score, c.kind === 'elementals' ? 1 : h === 'orgrim' ? 3 : 0); foe.score -= take; me.score += take;
  }
  if (!waits) d.pot = [];
  return waits && r ? 0 : r;
}
const byStrength = me => me.hand.slice().sort((x, y) => base(x) - base(y));
// a natural player: a card about as strong as the moon is worth
function natural(d, me, rnd) {
  const left = d.moons.concat(worth(d)).sort((x, y) => x - y), place = left.indexOf(worth(d)) / Math.max(1, left.length - 1), h = byStrength(me);
  return h[Math.max(0, Math.min(h.length - 1, Math.round(place * (h.length - 1) + (rnd() - 0.5) * 3.2)))];
}
// a player who sees the other card: the weakest that wins, or the weakest of all for a small moon
function seen(d, his) {
  const h = byStrength(d.a), wins = h.filter(c => compare(d, c, his) > 0);
  return worth(d) >= 3 && wins.length ? wins[0] : h[0];
}
function finish(d, rnd) {
  while (d.moons.length && d.a.hand.length && d.b.hand.length) {
    rise(d);
    let ca = natural(d, d.a, rnd), cb = natural(d, d.b, rnd);
    if (d.a.sees) ca = seen(d, cb); else if (d.b.sees) cb = seen(flip(d), ca);
    settle(d, ca, cb);
  }
  return d.a.score - d.b.score;
}
// side a's choice: it tries every card in its head many times. skill 0 to 1: how often it thinks rather than plays by feel
function think(d, skill, rnd = Math.random, tries = 90) {
  if (rnd() > skill) return natural(d, d.a, rnd);
  let best = null;
  for (let k = 0; k < d.a.hand.length; k++) {
    let sum = 0;
    for (let i = 0; i < tries; i++) { const s = copy(d); settle(s, s.a.hand[k], natural(s, s.b, rnd)); const x = finish(s, rnd); sum += Math.sign(x) + x / 60; }
    if (!best || sum > best.sum) best = { sum, card: d.a.hand[k] };
  }
  return best.card;
}
if (typeof module !== 'undefined') module.exports = { KINDS, TUNE, HERO, card, base, pure, mixed, newDuel, copy, rise, worth, compare, settle, natural, seen, flip, think };
