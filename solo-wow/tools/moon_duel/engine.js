// Moon Duel, the rules (Darkmoon card game, prototype 2026-12-27). No page code here: the same rules can go to the server.
// Each side holds the eight cards of its deck, Ace (1) to Eight. A moon worth 1 to 8 points rises each round; both choose a
// card in secret; the higher card takes the moon. A tie: the moon waits and is added to the next. Every card is played once.
const DECKS = ['practice', 'beasts', 'warlords', 'elementals', 'portals', 'wild', 'undead', 'dragons', 'demons'];
const TUNE = { pack: 1, regrow: 1, hoard: 3, curse: 2, rise: 2, stronger: 2, step: 2 };
const side = deck => ({ deck, hand: [1, 2, 3, 4, 5, 6, 7, 8], score: 0, plus: 0, power: deck === 'portals' || deck === 'demons', risen: 0 });
function shuffle(a, rnd) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function newDuel(deckA, deckB, rnd = Math.random) { return { a: side(deckA), b: side(deckB), moons: shuffle([1, 2, 3, 4, 5, 6, 7, 8], rnd), pot: [] }; }
const copy = d => ({ a: { ...d.a, hand: d.a.hand.slice() }, b: { ...d.b, hand: d.b.hand.slice() }, moons: d.moons.slice(), pot: d.pot.slice() });
const rise = d => { d.pot.push(d.moons.shift()); };
const worth = d => d.pot.reduce((x, y) => x + y, 0);
// who wins with these cards: 1 for a, -1 for b, 0 a tie
function compare(d, ca, cb, curseA, curseB) {
  const va = ca + d.a.plus - (curseB ? TUNE.curse : 0), vb = cb + d.b.plus - (curseA ? TUNE.curse : 0);
  if (d.a.deck === 'elementals' && ca === 1 && cb >= 7) return 1;
  if (d.b.deck === 'elementals' && cb === 1 && ca >= 7) return -1;
  if (va !== vb) return va > vb ? 1 : -1;
  if (d.a.deck === 'warlords' && d.b.deck !== 'warlords') return 1;
  if (d.b.deck === 'warlords' && d.a.deck !== 'warlords') return -1;
  return 0;
}
function settle(d, ca, cb, curseA, curseB) {
  const r = compare(d, ca, cb, curseA, curseB), won = [];
  for (const [me, c, cursed] of [[d.a, ca, curseA], [d.b, cb, curseB]]) { me.hand.splice(me.hand.indexOf(c), 1); if (cursed) me.power = false; me.plus = 0; }
  for (const [me, c, win] of [[d.a, ca, r > 0], [d.b, cb, r < 0]]) {
    if (win) {
      me.score += worth(d) + (me.deck === 'dragons' ? d.pot.filter(m => m >= 7).length * TUNE.hoard : 0);
      if (me.deck === 'beasts') me.plus = TUNE.pack;
    } else if (r) {
      if (me.deck === 'wild') me.plus = TUNE.regrow;
      if (me.deck === 'undead' && me.risen < TUNE.rise) { me.risen++; me.hand.push(Math.min(8, c + TUNE.stronger)); me.hand.sort((x, y) => x - y); }
    }
  }
  if (r) d.pot = [];
  return r;
}
// a natural player: a card about as strong as the moon is worth
function natural(d, me, foe, rnd) {
  const left = d.moons.concat(worth(d)).sort((x, y) => x - y), place = left.indexOf(worth(d)) / Math.max(1, left.length - 1);
  const at = place * (me.hand.length - 1) + (rnd() - 0.5) * 3.2;
  return me.hand[Math.max(0, Math.min(me.hand.length - 1, Math.round(at)))];
}
const flip = d => ({ a: d.b, b: d.a, moons: d.moons, pot: d.pot });
// the portal: a card up to two higher than the one played. What a side that sees both cards would play instead, or 0 to stay
function portal(d, mine, theirs, curseFoe) {
  if (compare(d, mine, theirs, false, curseFoe) > 0 || worth(d) < 5) return 0;
  const wins = d.a.hand.filter(c => c > mine && c <= mine + TUNE.step && compare(d, c, theirs, false, curseFoe) > 0);
  return wins.length ? Math.min(...wins) : 0;
}
function finish(d, rnd) {
  while (true) {
    if (!d.pot.length || d.fresh) { if (!d.moons.length) break; rise(d); }
    d.fresh = true;
    if (!d.a.hand.length || !d.b.hand.length) break;
    let ca = natural(d, d.a, d.b, rnd), cb = natural(d, d.b, d.a, rnd);
    const ka = d.a.deck === 'demons' && d.a.power && worth(d) >= 6, kb = d.b.deck === 'demons' && d.b.power && worth(d) >= 6;
    if (d.a.deck === 'portals' && d.a.power) { const p = portal(d, ca, cb, kb); if (p) { ca = p; d.a.power = false; } }
    if (d.b.deck === 'portals' && d.b.power) { const p = portal(flip(d), cb, ca, ka); if (p) { cb = p; d.b.power = false; } }
    settle(d, ca, cb, ka, kb);
  }
  return d.a.score - d.b.score;
}
// side a's choice: tries every card in its head many times. skill 0 to 1: how often it thinks rather than plays by feel
function think(d, skill, rnd = Math.random, tries = 90) {
  const curse = d.a.deck === 'demons' && d.a.power && worth(d) >= 6;
  if (rnd() > skill) return { card: natural(d, d.a, d.b, rnd), curse };
  let best = null;
  for (const c of d.a.hand) {
    let sum = 0;
    for (let i = 0; i < tries; i++) {
      const s = copy(d); let mine = c; const cb = natural(s, s.b, s.a, rnd), kb = s.b.deck === 'demons' && s.b.power && worth(s) >= 6;
      if (s.a.deck === 'portals' && s.a.power) { const p = portal(s, mine, cb, kb); if (p) { mine = p; s.a.power = false; } }
      settle(s, mine, cb, curse, kb); s.fresh = true;
      const x = finish(s, rnd); sum += Math.sign(x) + x / 60;
    }
    if (!best || sum > best.sum) best = { sum, card: c, curse };
  }
  return best;
}
if (typeof module !== 'undefined') module.exports = { DECKS, TUNE, newDuel, copy, rise, worth, compare, settle, natural, portal, flip, think };
