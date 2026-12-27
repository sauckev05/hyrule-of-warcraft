-- how often a fair player beats each of the 16 card players: lua5.1 players.lua <games> (user, 2026-12-27)
math.mod = math.mod or math.fmod; table.getn = table.getn or function(t) return #t end
local H = arg[0]:gsub("[^/]*$", ""); dofile(H .. "../../package/addons/ZeldaHUD/cardgame.lua"); local G = ZeldaCardGame
dofile(H .. "../../package/addons/ZeldaHUD/cardplayers.lua")
local N = tonumber(arg[1]) or 60; math.randomseed(5)
local function D(s) local t = {}; for i = 1, 8 do t[i] = tonumber(s:sub(i, i)) end return t end
local function Play(mine, foe, first)
	local g = G.New(D(mine), D(foe.deck), first)
	while G.Rise(g) do while g.left > 0 do
		local r, s
		if g.turn == 1 then r, s = G.Think(g, 2, 1) else r, s = G.Think(g, foe.deep, foe.careless) end
		if r then G.Place(g, r, s) else G.Rest(g) end
	end end
	return G.Winner(g)
end
local decks = { { "common", "12121212" }, { "uncommon", "34343434" }, { "rare", "56565656" }, { "epic", "78787878" } }
io.write(string.format("%-18s", "")); for _, d in ipairs(decks) do io.write(string.format("%9s", d[1])) end print("   +own epics so far")
for id = 11, 26 do
	local f = ZeldaCardPlayers[id]; io.write(string.format("%-18s", f.name)); local r = math.mod(id - 11, 8) + 1
	local list = { decks[1][2], decks[2][2], decks[3][2], decks[4][2] }
	local up = "34343434"; for i = 1, r - 1 do up = up:sub(1, i - 1) .. (math.mod(i, 2) == 1 and "7" or "8") .. up:sub(i + 1) end; list[5] = up
	for k, d in ipairs(list) do local w = 0; for n = 1, N do local x = Play(d, f, math.mod(n, 2) + 1); w = w + (x == 1 and 1 or x == 0 and .5 or 0) end io.write(string.format("%8d%%", 100 * w / N + .5)) end
	print("  " .. up)
end
