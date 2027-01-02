-- plays whole championships through the real window code (cards.lua) with made-up frames and a small copy of the server's rules:
-- lua5.1 test_championship.lua   -> every way a game can end, giving up, closing in the middle, the prize
math.mod = math.fmod; table.getn = function(t) return #t end; tinsert = table.insert; math.randomseed(5)
local H = arg[0]:gsub("[^/]*$", "") .. "../../package/addons/ZeldaHUD/"
local frames, said = {}, {}
local M = {}
local function New(kind, name, parent)
	local f = setmetatable({ shown = true, scripts = {}, parent = parent }, { __index = function(t, k) if M[k] then return M[k] end if type(k) == "string" and k:match("^%u") then return function() end end end })
	if name then _G[name] = f end
	table.insert(frames, f); return f
end
function M:SetScript(k, f) self.scripts[k] = f end
function M:Show() local was = self.shown; self.shown = true; if not was and self.scripts.OnShow then self.scripts.OnShow() end end
function M:Hide() local was = self.shown; self.shown = false; if was and self.scripts.OnHide then self.scripts.OnHide() end end
function M:IsVisible() return self.shown end
M.IsShown = M.IsVisible
function M:SetText(t) self.text = t end
function M:GetText() return self.text end
function M:CreateTexture() return New() end
function M:CreateFontString() return New() end
function M:GetFrameLevel() return 1 end
function M:GetHeight() return 10 end
function M:RegisterEvent() end
CreateFrame, UIParent, UISpecialFrames = New, New(), {}
function PlaySound() end
function GetMoney() return 500000 end
function UnitName() return "Galahad" end
ChatFrame_OnEvent = function() end
function SendChatMessage(t) table.insert(said, t) end
for _, f in ipairs({ "widgets", "carddata", "cardgame", "cardplayers", "cardchampions", "cards" }) do dofile(H .. f .. ".lua") end

local window = ZeldaCardsFrame
local function Up(f, want, seen)                         -- a local of cards.lua, found through its functions
	seen = seen or {}; if seen[f] then return end; seen[f] = true
	for i = 1, 200 do local n, v = debug.getupvalue(f, i); if not n then break end
		if n == want then return v, f, i end
		if type(v) == "function" and n ~= "before" then local a, b, c = Up(v, want, seen); if b then return a, b, c end end end
end
local function Hear(t) event, arg1 = "CHAT_MSG_SYSTEM", t
	for _, f in ipairs(frames) do if f.scripts.OnEvent and f ~= window then f.scripts.OnEvent() end end end
local root = window.scripts.OnHide
local events; for _, f in ipairs(frames) do if f.scripts.OnEvent and Up(f.scripts.OnEvent, "champ") then events = f.scripts.OnEvent end end
local function L(n) local v = Up(events, n); return v end
local ui = L("ui")
local function Click(b) assert(b.shown, "button hidden"); this = b; b.scripts.OnClick() end
-- the server
local S = { place = 0, day = 1, lost = 0, lostday = 0, times = 0, horse = 0, party = 0 }
local function SendH() Hear(string.format("ZCARD:H:%d^1^%d^%d^%d^%d^%d", S.place, S.day > S.lostday and 1 or 0, S.times, S.horse, S.lost, S.horse > 0 and 200000 or 10000)) end
local function Server()
	while said[1] do local t = table.remove(said, 1); local w, n = t:match("^%.zcard (%a+) ?(%d*)"); n = tonumber(n)
		if w == "champ" then assert(S.place == 0 and S.day > S.lostday); S.place, S.lost = 1, 0; SendH()
		elseif w == "won" then assert(n == 30 + S.place, "won " .. n .. " at " .. S.place); S.place = S.place + 1; if S.place == 9 then S.place, S.times = 0, S.times + 1; if S.horse == 0 then S.horse = 2 end end SendH()
		elseif w == "lost" then assert(n == 30 + S.place, "lost " .. n .. " at " .. S.place); S.lost, S.place, S.lostday = S.place, 0, S.day; SendH()
		elseif w == "party" then S.party = S.party + 1; if S.horse == 2 then S.horse = 1 end SendH() end end
end
local function Tick() arg1 = 0.5; if window.shown then window.scripts.OnUpdate() end Server() end
local function Open() Hear("ZCARD:T:0"); Hear("ZCARD:C:" .. ("1"):rep(72) .. "^78787879^1:1,2:1,3:1"); SendH(); Hear("ZCARD:O:0^1^Professor") end
-- the hero plays; how well: a strong head, or the worst one
local function Play(well, closeAt)
	local moves = 0
	for _ = 1, 4000 do
		local game = L("game"); if not game or game.done then return moves end
		if not game.busy and game.g.turn == 1 then
			if closeAt and moves == closeAt then return moves end
			local r, q = ZeldaCardGame.Think(game.g, well and 12 or 0, well and 0 or 60)
			this = ui.hand[r]; ui.hand[r].scripts.OnClick(); this = ui.sq[q]; ui.sq[q].scripts.OnClick(); moves = moves + 1
		end
		Tick()
	end
	error("the game never ends")
end
local ends = { win = 0, loss = 0, draw = 0 }
window.shown = false; Open(); assert(L("view") == "cards")
for _, t in ipairs(ui.tabs) do if t.view == "champ" then Click(t) end end
-- 1: closed in the middle, and it goes on
Click(ui.champGo); Server(); assert(S.place == 1); Click(ui.champGo); Play(true, 2)
local g = L("game").g; window:Hide(); Server(); assert(not L("game") and L("kept").g == g and S.place == 1); Open(); assert(L("view") == "champ")
Click(ui.champGo); assert(L("game").g == g and not L("kept")); Play(true)
-- 2: giving up asks first
if S.place > 0 then if L("game").done then Click(ui.again) end Click(ui.champGo); Play(true, 1); Click(ui.leave); Server(); assert(S.place > 0 and L("game").sure); Play(true, 1)
	local p = S.place; Click(ui.leave); if L("game") then Click(ui.leave) end Server(); assert(S.place == 0 and S.lost == p and not L("game") and not L("champ").today); end
if L("game") then Click(ui.again) end
ui.champGo.ok = ui.champGo.ok; Click(ui.champGo); Server(); assert(S.place == 0, "entered on the same day")
-- 3: runs until two championships are won
local runs = 0
while S.party < 2 and runs < 400 do
	runs = runs + 1; S.day = S.day + 1; if window.shown then window:Hide() end Server(); Open()
	for _, t in ipairs(ui.tabs) do if t.view == "champ" then Click(t) end end
	Click(ui.champGo); Server(); assert(S.place == 1)
	while true do
		Click(ui.champGo); local game = L("game"); assert(game.id == 30 + S.place)
		Play(true); local w = ZeldaCardGame.Winner(L("game").g); game = L("game"); Server()
		if w == 1 then ends.win = ends.win + 1
			if game.id == 38 then assert(game.prize8 and not ui.back.shown); local before = S.party; Click(ui.again); Server(); assert(not window.shown and S.party == before + 1 and S.horse == 1); break end
			if math.random() < .5 then Click(ui.back); assert(L("view") == "deck" and not L("game")); for _, t in ipairs(ui.tabs) do if t.view == "champ" then Click(t) end end else Click(ui.again) end
			assert(L("view") == "champ" and not L("game"))
		elseif w == 2 then ends.loss = ends.loss + 1; assert(S.place == 0 and not ui.back.shown); Click(ui.again); assert(L("view") == "champ" and not ui.champGo.ok); break
		else ends.draw = ends.draw + 1; Click(ui.again); assert(L("game").id == game.id and not L("game").done); Play(true); if L("game").done then local x = ZeldaCardGame.Winner(L("game").g); Server(); Click(ui.again); if x == 2 then break end if x == 0 then window:Hide(); Server(); Open() end if x == 1 and game.id == 38 then Server(); break end end end
	end
end
print("runs " .. runs .. ", championships won " .. S.times .. ", games won " .. ends.win .. ", lost " .. ends.loss .. ", even " .. ends.draw .. ": all right")
