-- how often a fair player beats each of the 8 championship players (user, 2026-12-31: "8 in total ... it gets harder ... each of the players will have one legendary card")
-- lua5.1 champions.lua <games>. Each has one hero card: its number is its place in the deck.
math.mod = math.mod or math.fmod; table.getn = table.getn or function(t) return #t end
local H = arg[0]:gsub("[^/]*$", ""); dofile(H .. "../../package/addons/ZeldaHUD/cardgame.lua"); local G = ZeldaCardGame
local N = tonumber(arg[1]) or 60; math.randomseed(7)
local C = {
	{ "Flik", "Durotan", "95656565", 2, 2.0 }, { "Kerri Hicks", "Grom", "69565675", 4, 1.3 }, { "Burth", "Orgrim", "65956785", 5, 1.1 }, { "Selina Dourman", "Uther", "65796758", 5, 1.0 },
	{ "Rinling", "Mograine", "67589678", 6, .8 }, { "Sayge", "Lothar", "78677978", 7, .6 }, { "Chronos", "Illidan", "87878798", 8, .4 }, { "Silas Darkmoon", "Medivh", "78787879", 12, .2 } }
local function D(s) local t = {}; for i = 1, 8 do t[i] = tonumber(s:sub(i, i)) end return t end
local function Play(mine, c, first)
	local g = G.New(D(mine), D(c[3]), first)
	while G.Rise(g) do while g.left > 0 do
		local r, s
		if g.turn == 1 then r, s = G.Think(g, 4, .8) else r, s = G.Think(g, c[4], c[5]) end
		if r then G.Place(g, r, s) else G.Rest(g) end
	end end
	return G.Winner(g)
end
local decks = { { "uncommon", "34343434" }, { "rare", "56565656" }, { "epic", "78787878" }, { "epic+hero", "78787879" }, { "rare+hero", "56565956" } }
io.write(string.format("%-16s", "")); for _, d in ipairs(decks) do io.write(string.format("%10s", d[1])) end print()
for _, c in ipairs(C) do
	io.write(string.format("%-16s", c[1]))
	for _, d in ipairs(decks) do local w = 0; for n = 1, N do local x = Play(d[2], c, math.mod(n, 2) + 1); w = w + (x == 1 and 1 or x == 0 and .5 or 0) end io.write(string.format("%9d%%", 100 * w / N + .5)) end
	print()
end
