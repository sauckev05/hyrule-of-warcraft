-- Moon Battle, the card game of the Darkmoon Faire: the rules and the players' heads (no windows here). The same rules as
-- solo-wow/tools/moon_battle/engine.js, which the user played and called perfect (2026-12-27); balance is measured there.
-- Sides are 1 (the hero) and 2. The board is 4 by 4, squares 1 to 16, row by row. Kinds are numbered as in carddata.lua.

local PRACTICE, BEASTS, WILD, WARLORDS, ELEMENTALS, PORTALS, UNDEAD, DRAGONS, DEMONS, HEROES = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
local RARITY = { [0] = 0, 1, 1, 2, 2, 3, 3, 4, 4, 5 }
local BEATS = { [BEASTS] = WILD, [WILD] = ELEMENTALS, [WARLORDS] = BEASTS, [ELEMENTALS] = UNDEAD, [PORTALS] = WARLORDS,
	[UNDEAD] = DRAGONS, [DRAGONS] = DEMONS, [DEMONS] = PORTALS }
local STRONG = { [0] = 0.8, 1, 1.3, 1.6, 2, 2.9 }                       -- by rarity
local LEAN = { [BEASTS] = { 1.15, 0.9 }, [WILD] = { 0.85, 1.2 }, [WARLORDS] = { 1, 1.05 }, [ELEMENTALS] = { 1.1, 0.85 },
	[PORTALS] = { 1, 0.95 }, [UNDEAD] = { 0.95, 1 }, [DRAGONS] = { 1, 1.1 }, [DEMONS] = { 1.15, 0.9 } }
local REST, EARLY = 2, 2                                                -- what a rest heals; how early a portal comes

local G = { RARITY = RARITY, BEATS = BEATS, REST = REST }
ZeldaCardGame = G

local function Round(x)
	return math.floor(x + 0.5)
end

function G.Stats(kind, rank)
	local m, lean = STRONG[RARITY[kind]], LEAN[kind]
	return math.max(1, Round((1.6 + rank * 0.42) * m * (lean and lean[1] or 1))),
		math.max(1, Round((2.6 + rank * 0.8) * m * (lean and lean[2] or 1)))
end

-- the squares beside each one, and all eight around it
local NEAR, WIDE = {}, {}
for i = 1, 16 do
	NEAR[i], WIDE[i] = {}, {}
	local r, c = math.floor((i - 1) / 4), math.mod(i - 1, 4)
	for j = 1, 16 do
		local a, b = math.abs(math.floor((j - 1) / 4) - r), math.abs(math.mod(j - 1, 4) - c)
		if j ~= i and a < 2 and b < 2 then
			table.insert(WIDE[i], j)
			if a + b == 1 then
				table.insert(NEAR[i], j)
			end
		end
	end
end

-- deck: eight kinds, for the numbers 1 to 8. A hand is { [number] = kind }
function G.New(mine, his, first)
	local g = { hand = { {}, {} }, cell = {}, moons = {}, moon = 0, first = first, turn = first, left = 0 }
	for i = 1, 8 do
		g.hand[1][i], g.hand[2][i] = mine[i], his[i]
		g.moons[i] = i
	end
	for i = 8, 2, -1 do
		local j = math.random(1, i)
		g.moons[i], g.moons[j] = g.moons[j], g.moons[i]
	end
	return g
end

local function CopyCell(c)
	return { kind = c.kind, rank = c.rank, hit = c.hit, life = c.life, max = c.max, side = c.side, risen = c.risen }
end

function G.CopyBoard(cell)
	local out = {}
	for i = 1, 16 do
		if cell[i] then
			out[i] = CopyCell(cell[i])
		end
	end
	return out
end

function G.Copy(g)
	local h = { hand = { {}, {} }, cell = G.CopyBoard(g.cell), moons = g.moons, moon = g.moon, first = g.first, turn = g.turn, left = g.left }
	for i = 1, 8 do
		h.hand[1][i], h.hand[2][i] = g.hand[1][i], g.hand[2][i]
	end
	return h
end

-- the next moon; false after the eighth
function G.Rise(g)
	if table.getn(g.moons) == 0 then
		return false
	end
	g.moon = table.remove(g.moons, 1)
	g.turn, g.left, g.first = g.first, 2, 3 - g.first
	return true
end

function G.Fits(g, kind, rank)
	return kind == HEROES or rank <= g.moon + (kind == PORTALS and EARLY or 0)
end

function G.Blow(from, to)
	return BEATS[from.kind] == to.kind and from.hit * 2 or from.hit
end

local function Next(g)
	g.turn, g.left = 3 - g.turn, g.left - 1
end

local function Hurt(c, amount)
	c.life = c.life - amount
	if c.life > 0 then
		return "hurt"
	end
	c.life = math.max(1, math.ceil(c.max / 2))
	if c.kind == UNDEAD and not c.risen then
		c.risen = true
		return "risen"
	end
	c.side, c.risen = 3 - c.side, nil
	return "taken"
end

-- puts the card down and fights. tell(what, square, from, amount, result) hears every step
function G.Place(g, rank, i, tell)
	local s, kind = g.turn, g.hand[g.turn][rank]
	local hit, life = G.Stats(kind, rank)
	local me, cell = { kind = kind, rank = rank, hit = hit, life = life, max = life, side = s }, g.cell
	g.hand[s][rank] = nil
	local near = NEAR[i]
	if kind == WARLORDS then
		for n = 1, table.getn(near) do
			local c = cell[near[n]]
			if c and c.side == s then
				me.hit = me.hit + 1
			end
		end
	end
	cell[i] = me
	if tell then
		tell("place", i)
	end
	local reach, foes = (kind == DRAGONS or kind == HEROES) and WIDE[i] or near, {}
	for n = 1, table.getn(reach) do
		local c = cell[reach[n]]
		if c and c.side ~= s then
			table.insert(foes, reach[n])
		end
	end
	for again = 1, kind == DEMONS and 2 or 1 do
		for n = 1, table.getn(foes) do
			local c = cell[foes[n]]
			if c.side ~= s then
				local d = G.Blow(me, c)
				local r = Hurt(c, d)
				if tell then
					tell("hit", foes[n], i, d, r)
				end
			end
		end
	end
	if kind ~= ELEMENTALS then
		for n = 1, table.getn(near) do
			local c = cell[near[n]]
			if c and c.side ~= s and me.side == s then
				local was = false                       -- only those it hit
				for k = 1, table.getn(foes) do
					was = was or foes[k] == near[n]
				end
				if was then
					local d = G.Blow(c, me)
					local r = Hurt(me, d)
					if tell then
						tell("back", i, near[n], d, r)
					end
				end
			end
		end
	end
	if kind == WILD then
		for n = 1, table.getn(near) do
			local c = cell[near[n]]
			if c and c.side == s and c.life < c.max then
				c.life = math.min(c.max, c.life + 2)
				if tell then
					tell("heal", near[n])
				end
			end
		end
	end
	Next(g)
end

function G.Rest(g, tell)
	for i = 1, 16 do
		local c = g.cell[i]
		if c and c.side == g.turn and c.life < c.max then
			c.life = math.min(c.max, c.life + REST)
			if tell then
				tell("heal", i)
			end
		end
	end
	Next(g)
end

function G.Count(cell, s)
	local n, life = 0, 0
	for i = 1, 16 do
		if cell[i] and cell[i].side == s then
			n, life = n + 1, life + cell[i].life
		end
	end
	return n, life
end

-- 1 the hero won, 2 the other did, 0 even: most creatures, then most life
function G.Winner(g)
	local a, la = G.Count(g.cell, 1)
	local b, lb = G.Count(g.cell, 2)
	if a == b then
		a, b = la, lb
	end
	return a > b and 1 or a < b and 2 or 0
end

function G.CanPlay(g)
	for rank = 1, 8 do
		local kind = g.hand[g.turn][rank]
		if kind and G.Fits(g, kind, rank) then
			return true
		end
	end
	return false
end

local function Moves(g)
	local out = {}
	for rank = 1, 8 do
		local kind = g.hand[g.turn][rank]
		if kind and G.Fits(g, kind, rank) then
			for i = 1, 16 do
				if not g.cell[i] then
					table.insert(out, { rank, i, kind })
				end
			end
		end
	end
	return out
end

-- how good the board is for side s
local function Value(cell, s)
	local v = 0
	for i = 1, 16 do
		local c = cell[i]
		if c then
			local k = 3 + math.min(1.6, c.life * 0.09) + c.hit * 0.05
			v = v + (c.side == s and k or -k)
		end
	end
	return v
end

-- the player whose turn it is chooses: number and square, or nil when nothing fits. deep: for how many of his best ideas he
-- also thinks of the best answer; careless: how much he errs
function G.Think(g, deep, careless)
	local s, list, moonsLeft = g.turn, Moves(g), table.getn(g.moons)
	if table.getn(list) == 0 then
		return nil
	end
	for n = 1, table.getn(list) do
		local m = list[n]
		local h = G.Copy(g)
		G.Place(h, m[1], m[2])
		m.after = h
		m.v = Value(h.cell, s) + m[1] * 0.13 - (m[3] == HEROES and 0.15 * moonsLeft or 0) + (math.random() - 0.5) * careless
	end
	table.sort(list, function(a, b) return a.v > b.v end)
	if deep > 0 then
		local best = nil
		for n = 1, math.min(deep, table.getn(list)) do
			local m = list[n]
			local h = m.after
			local over = h.left == 0                    -- the next move is under another moon, not known yet
			h.turn = 3 - s
			if over then
				h.moon = moonsLeft > 0 and 8 or 0
			end
			local base, worst, answers = Value(h.cell, s), 0, Moves(h)
			for k = 1, table.getn(answers) do
				local q = G.Copy(h)
				G.Place(q, answers[k][1], answers[k][2])
				worst = math.min(worst, Value(q.cell, s) - base)
			end
			m.v = m.v + worst * (over and 0.5 or 1)
			if not best or m.v > best.v then
				best = m
			end
		end
		return best[1], best[2]
	end
	return list[1][1], list[1][2]
end

-- what a card would do on a square: { [square] = { loss, result, double } }
function G.Preview(g, rank, i)
	local h, out = G.Copy(g), {}
	G.Place(h, rank, i, function(what, square, from, amount, result)
		if what == "hit" or what == "back" then
			local o = out[square] or { 0 }
			o[1] = o[1] + amount
			if result ~= "hurt" then
				o[2] = result
			end
			local a, b = h.cell[from], h.cell[square]
			o[3] = o[3] or BEATS[a.kind] == b.kind
			out[square] = o
		end
	end)
	return out
end
