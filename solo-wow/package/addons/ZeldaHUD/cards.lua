-- Zelda HUD: the Darkmoon cards (2026-12-27, the approved picture darkmoon_windows_concept.png): Professor Thaddeus Paleo's
-- window with the hero's cards, his deck and who to play, and the Moon Battle table. The rules and the players' heads are in
-- cardgame.lua, the cards in carddata.lua (written by build_cards.py). The server (ZeldaCards.cpp) keeps what the hero has
-- and speaks in hidden "ZCARD:" lines.

local Text, Panel, Paint, Edge, EdgeColour, PushButton = ZeldaUI.Text, ZeldaUI.Panel, ZeldaUI.Paint, ZeldaUI.Edge, ZeldaUI.EdgeColour, ZeldaUI.PushButton
local G, DATA = ZeldaCardGame, ZeldaCardData
local MEDIA, ICONS = "Interface\\AddOns\\ZeldaHUD\\media\\", "Interface\\Icons\\"

local W, H = 900, 622
local SIDE_W, DETAIL_W, TOP = 164, 226, -88
local BODY_H = H + TOP - 14
local MID_W = W - 28 - SIDE_W - DETAIL_W - 20
local RARITY = { [0] = { "Practice", 0.6, 0.57, 0.5 }, { "Common", 0.91, 0.89, 0.85 }, { "Uncommon", 0.25, 0.82, 0.25 }, { "Rare", 0.29, 0.61, 1 },
	{ "Epic", 0.72, 0.4, 1 }, { "Legendary", 1, 0.6, 0.18 } }

-- the players: their decks (a kind for each number, 1 to 8), how far they think and how careless they are
local FOES = {
	[1] = { name = "Flik", deck = "12122121", deep = 0, careless = 4, cards = "Common cards" },
	[2] = { name = "Kerri Hicks", deck = "43433434", deep = 0, careless = 2.5, cards = "Uncommon cards" },
	[3] = { name = "Rinling", deck = "65655656", deep = 4, careless = 1.5, cards = "Rare cards" },
	[9] = { name = "The professor", deck = "01002010", deep = 0, careless = 4, cards = "Mostly practice cards" },
}
for id, one in pairs(ZeldaCardPlayers) do                -- the ones at the tables out in the world (cardplayers.lua)
	FOES[id] = one
end
local CHAMPIONS, CHAMPION = ZeldaCardChampions, 30       -- the championship's eight (cardchampions.lua) are foes 31 to 38
for i = 1, 8 do
	FOES[CHAMPION + i] = CHAMPIONS[i]
end

local ui = {}                          -- the window's parts
local have, deck, wins = {}, { 0, 0, 0, 0, 0, 0, 0, 0 }, {}
local open = { faire = false }         -- what the server said when the window opened
local view, kindShown, look = "cards", 1, nil      -- look: { kind, rank } in the panel on the right
local slot = 1                         -- the number being chosen in the deck
local champ = { place = 0, times = 0, horse = 0, lost = 0, cost = 10000, today = true }        -- the championship, as the server tells it
local kept = nil                       -- a championship game waiting behind the closed window
local game = nil                       -- the game on the table
local queue, clock = {}, 0             -- what happens next, and when
local Draw, Turn

local function Show(frame, on)
	if on then
		frame:Show()
	else
		frame:Hide()
	end
end

local function Later(seconds, what)
	table.insert(queue, { clock + seconds, what })
end

local function Has(kind, rank)
	return kind == 0 or have[(kind - 1) * 8 + rank]
end

local HERO_SHORT = { "Durotan", "Grom", "Orgrim", "Uther", "Mograine", "Lothar", "Illidan", "Medivh" }      -- on the small cards

local function NameOf(kind, rank)
	return kind == 0 and "Practice " .. rank or DATA[kind].cards[rank][1]
end

local function IconOf(kind, rank)
	return ICONS .. (kind == 0 and "INV_Misc_Ticket_Tarot_Stack_01" or DATA[kind].cards[rank][2])
end

local function Picture(parent, file, size, layer)
	local t = parent:CreateTexture(nil, layer or "OVERLAY")
	t:SetTexture(file)
	t:SetWidth(size)
	t:SetHeight(size)
	return t
end

-- the hit or the life of a creature, in a coloured box
local function StatBox(parent, w, h, file, r, g, b)
	local f = CreateFrame("Frame", nil, parent)
	f:SetWidth(w)
	f:SetHeight(h)
	Paint(f, r, g, b, 1)
	Edge(f, 0, 0, 0)
	f.sign = Picture(f, MEDIA .. file, h - 5)
	f.sign:SetPoint("LEFT", f, "LEFT", 2, 0)
	f.value = Text(f, h - 6, 1, 1, 1, "CENTER")
	f.value:SetPoint("CENTER", f, "CENTER", h / 2 - 3, 0)
	return f
end

-- a card; w is its width, its height comes from it
local function Card(parent, w)
	local f = CreateFrame("Button", nil, parent)
	local art = w - 6
	f:SetWidth(w)
	f:SetHeight(art + 44)
	Paint(f, 0.09, 0.075, 0.06, 1)
	f.edge = Edge(f, 1, 1, 1, 3)
	f.art = f:CreateTexture(nil, "ARTWORK")
	f.art:SetPoint("TOPLEFT", f, "TOPLEFT", 3, -3)
	f.art:SetWidth(art)
	f.art:SetHeight(art)
	f.art:SetTexCoord(0.06, 0.94, 0.06, 0.94)
	local small = math.max(20, math.floor(w * 0.25))
	f.dot = Picture(f, MEDIA .. "card_dot", small)
	f.dot:SetPoint("TOPLEFT", f, "TOPLEFT", 5, -5)
	f.numFrame = CreateFrame("Frame", nil, f)
	f.numFrame:SetAllPoints(f)
	f.num = Text(f.numFrame, small - 7, 0.2, 0.13, 0.28, "CENTER")
	f.num:SetShadowColor(0, 0, 0, 0)
	f.num:SetPoint("CENTER", f.dot, "CENTER", 0, 0)
	f.sign = Picture(f, nil, small)
	f.sign:SetPoint("TOPRIGHT", f, "TOPRIGHT", -5, -5)
	f.name = Text(f, w > 90 and 12 or 10, 1, 1, 1, "CENTER")
	f.name:SetPoint("TOP", f, "TOP", 0, -art - 6)
	f.name:SetWidth(w - 4)
	f.name:SetHeight(13)
	local box = math.floor((w - 13) / 2)
	f.hit = StatBox(f, box, 19, "card_sword", 0.61, 0.16, 0.11)
	f.hit:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 5, 5)
	f.life = StatBox(f, box, 19, "card_heart", 0.17, 0.45, 0.2)
	f.life:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -5, 5)
	-- how: nil, "miss" (not found) or "off" (cannot be played now)
	function f.Put(kind, rank, how, chosen)
		f.kind, f.rank = kind, rank
		local r, hit, life = RARITY[G.RARITY[kind]], G.Stats(kind, rank)
		f.art:SetTexture(IconOf(kind, rank))
		f.sign:SetTexture(MEDIA .. DATA[kind].art)
		f.num:SetText(rank)
		f.name:SetText(kind == 9 and w < 120 and HERO_SHORT[rank] or NameOf(kind, rank))
		f.hit.value:SetText(hit)
		f.life.value:SetText(life)
		local dim = how == "miss" and 0.28 or 1
		f.art:SetVertexColor(dim, dim, dim)
		if f.art.SetDesaturated then
			f.art:SetDesaturated(how == "miss")
		end
		f:SetAlpha(how == "off" and 0.35 or 1)
		if chosen then
			EdgeColour(f.edge, 1, 1, 1)
		elseif how == "miss" then
			EdgeColour(f.edge, 0.29, 0.27, 0.21)
		else
			EdgeColour(f.edge, r[2], r[3], r[4])
		end
		local t = how == "miss" and 0.55 or 1
		f.name:SetTextColor(t, t, t)
		f:Show()
	end
	return f
end

-- ------------------------------------------------------------------ the window
local window = CreateFrame("Frame", "ZeldaCardsFrame", UIParent)
window:SetWidth(W)
window:SetHeight(H)
window:SetPoint("CENTER", UIParent, "CENTER", 0, 24)
window:SetFrameStrata("HIGH")
window:SetToplevel(1)
window:EnableMouse(1)
Paint(window, 0.105, 0.09, 0.075, 1)
Edge(window, 0.55, 0.44, 0.23, 3)
window:Hide()
tinsert(UISpecialFrames, "ZeldaCardsFrame")

ui.bar = CreateFrame("Frame", nil, window)
ui.bar:SetPoint("TOPLEFT", window, "TOPLEFT", 3, -3)
ui.bar:SetPoint("TOPRIGHT", window, "TOPRIGHT", -3, -3)
ui.bar:SetHeight(36)
Paint(ui.bar, 0.23, 0.18, 0.1, 1)
ui.title = Text(ui.bar, 18, 1, 0.84, 0.42, "CENTER")
ui.title:SetPoint("CENTER", ui.bar, "CENTER", 0, 0)
ui.close = CreateFrame("Button", nil, ui.bar, "UIPanelCloseButton")
ui.close:SetPoint("RIGHT", ui.bar, "RIGHT", 0, 0)
ui.close:SetScript("OnClick", function()
	window:Hide()
end)

-- everything of the professor's window but the table
ui.book = CreateFrame("Frame", nil, window)
ui.book:SetAllPoints(window)
ui.tabs = {}
for i, t in ipairs({ { "cards", "Collection", 124 }, { "deck", "My deck", 104 }, { "play", "Play", 84 }, { "champ", "Championship", 128 }, { "shop", "Shop", 84 } }) do
	local b = PushButton(ui.book, t[3], 30, 14)
	b.view = t[1]
	b.label:SetText(t[2])
	if i == 1 then
		b:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -48)
	else
		b:SetPoint("LEFT", ui.tabs[i - 1], "RIGHT", 7, 0)
	end
	b:SetScript("OnClick", function()
		PlaySound("igCharacterInfoTab")
		if this.view == "shop" then
			window:Hide()
			SendChatMessage(".zcard shop", "SAY")
			return
		end
		view, look = this.view, nil
		Draw()
	end)
	ui.tabs[i] = b
end
ui.progress = CreateFrame("Frame", nil, ui.book)
ui.progress:SetWidth(260)
ui.progress:SetHeight(24)
ui.progress:SetPoint("TOPRIGHT", window, "TOPRIGHT", -14, -51)
Paint(ui.progress, 0.05, 0.043, 0.035, 1)
ui.progressFill = ui.progress:CreateTexture(nil, "BORDER")
ui.progressFill:SetTexture(0.43, 0.31, 0.09, 1)
ui.progressFill:SetPoint("TOPLEFT", ui.progress, "TOPLEFT", 1, -1)
ui.progressFill:SetHeight(22)
Edge(ui.progress, 0.55, 0.44, 0.23)
ui.progressText = Text(ui.progress, 13, 0.95, 0.9, 0.8, "CENTER")
ui.progressText:SetPoint("CENTER", ui.progress, "CENTER", 0, 0)

-- ------------------------------------------------------------------ the collection
ui.cards = CreateFrame("Frame", nil, ui.book)
ui.cards:SetAllPoints(window)
ui.side = Panel(ui.cards, SIDE_W, BODY_H)
ui.side:SetPoint("TOPLEFT", window, "TOPLEFT", 14, TOP)
ui.kinds = {}
do
	local y, last = -8, nil
	for k = 1, 9 do
		local r = G.RARITY[k]
		if r ~= last then
			last = r
			local h = Text(ui.side, 13, RARITY[r][2], RARITY[r][3], RARITY[r][4])
			h:SetPoint("TOPLEFT", ui.side, "TOPLEFT", 11, y - 4)
			h:SetText(RARITY[r][1])
			y = y - 23
		end
		local b = CreateFrame("Button", nil, ui.side)
		b.kind = k
		b:SetWidth(SIDE_W - 2)
		b:SetHeight(26)
		b:SetPoint("TOPLEFT", ui.side, "TOPLEFT", 1, y)
		b.paint = Paint(b, 0.42, 0.12, 0.09, 1)
		b.sign = Picture(b, MEDIA .. DATA[k].art, 20)
		b.sign:SetPoint("LEFT", b, "LEFT", 12, 0)
		b.label = Text(b, 13, 0.91, 0.87, 0.78)
		b.label:SetPoint("LEFT", b, "LEFT", 38, 0)
		b.label:SetText(DATA[k].name)
		b.value = Text(b, 12, 0.58, 0.53, 0.43, "RIGHT")
		b.value:SetPoint("RIGHT", b, "RIGHT", -8, 0)
		b:SetScript("OnClick", function()
			PlaySound("igMainMenuOptionCheckBoxOn")
			kindShown, look = this.kind, nil
			Draw()
		end)
		ui.kinds[k] = b
		y = y - 27
	end
end
ui.mid = Panel(ui.cards, MID_W, BODY_H)
ui.mid:SetPoint("TOPLEFT", ui.side, "TOPRIGHT", 10, 0)
ui.eight = {}
for i = 1, 8 do
	local c = Card(ui.mid, 104)
	c:SetPoint("TOPLEFT", ui.mid, "TOPLEFT", 12 + math.mod(i - 1, 4) * 112, -12 - math.floor((i - 1) / 4) * 152)
	c:SetScript("OnClick", function()
		PlaySound("igMainMenuOptionCheckBoxOn")
		look = { this.kind, this.rank }
		Draw()
	end)
	ui.eight[i] = c
end
ui.midText = {}
for i = 1, 3 do
	local sign = Picture(ui.mid, nil, 26)
	sign:SetPoint("TOPLEFT", ui.mid, "TOPLEFT", 16, -326 - (i - 1) * 36)
	local t = Text(ui.mid, 13, 0.91, 0.87, 0.78)
	t:SetPoint("LEFT", sign, "RIGHT", 10, 0)
	t:SetWidth(MID_W - 66)
	ui.midText[i] = { sign, t }
end
ui.promise = Text(ui.mid, 13, 0.82, 0.64, 0.29, "CENTER")
ui.promise:SetPoint("BOTTOM", ui.mid, "BOTTOM", 0, 12)
ui.promise:SetWidth(MID_W - 30)
ui.promise:SetText("Collect all 72 cards for the Darkmoon trinket.")

ui.right = Panel(ui.cards, DETAIL_W, BODY_H)
ui.right:SetPoint("TOPLEFT", ui.mid, "TOPRIGHT", 10, 0)
ui.bigCard = Card(ui.right, 124)
ui.bigCard:SetPoint("TOP", ui.right, "TOP", 0, -12)
ui.lines = {}

-- lines of text one under another; list: { size, r, g, b, text, space above }
local function Lines(parent, store, x, y, width, list)
	for i = 1, math.max(table.getn(list), table.getn(store)) do
		local l, f = list[i], store[i]
		if l and not f then
			f = Text(parent, l[1], 1, 1, 1)
			store[i] = f
		end
		if l then
			f:SetFont(ZeldaUI.FONT, l[1])
			f:SetTextColor(l[2], l[3], l[4])
			f:SetWidth(width)
			f:SetText(l[5])
			y = y - (l[6] or 4)
			f:ClearAllPoints()
			f:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
			f:Show()
			y = y - f:GetHeight()
		else
			f:Hide()
		end
	end
	return y
end

-- what there is to say about a card
local function About(kind, rank, hint)
	local r = RARITY[G.RARITY[kind]]
	local list = { { 16, r[2], r[3], r[4], NameOf(kind, rank) },
		{ 12, 0.71, 0.64, 0.48, kind == 0 and "Practice, number " .. rank or r[1] .. ", number " .. rank .. " of " .. DATA[kind].name },
		{ 13, 0.91, 0.87, 0.78, DATA[kind].does, 9 } }
	if G.BEATS[kind] then
		table.insert(list, { 13, 0.91, 0.87, 0.78, "Hits " .. DATA[G.BEATS[kind]].name .. " twice as hard.", 7 })
	end
	if hint and kind > 0 then
		if Has(kind, rank) then
			table.insert(list, { 13, 0.37, 0.83, 0.37, "You have it.", 12 })
		else
			table.insert(list, { 13, 0.82, 0.64, 0.29, "The professor's hint", 12 })
			table.insert(list, { 13, 0.9, 0.84, 1, DATA[kind].hints and "\"" .. DATA[kind].hints[rank] .. "\"" or DATA[kind].where })
			table.insert(list, { 12, 0.58, 0.53, 0.43, DATA[kind].hints and DATA[kind].where or "He knows no more about it yet.", 7 })
		end
	end
	return list
end

-- ------------------------------------------------------------------ the deck
ui.deck = CreateFrame("Frame", nil, ui.book)
ui.deck:SetAllPoints(window)
ui.deckTop = Panel(ui.deck, W - 28, 190)
ui.deckTop:SetPoint("TOPLEFT", window, "TOPLEFT", 14, TOP)
ui.deckTitle = Text(ui.deckTop, 13, 0.82, 0.64, 0.29)
ui.deckTitle:SetPoint("TOPLEFT", ui.deckTop, "TOPLEFT", 14, -9)
ui.deckTitle:SetText("Your deck: one card for each number. Click a number, then choose its card below.")
ui.mine = {}
for i = 1, 8 do
	local c = Card(ui.deckTop, 98)
	c:SetPoint("TOPLEFT", ui.deckTop, "TOPLEFT", 14 + (i - 1) * 106.5, -32)
	c.at = i
	c:SetScript("OnClick", function()
		PlaySound("igMainMenuOptionCheckBoxOn")
		slot, look = this.at, nil
		Draw()
	end)
	ui.mine[i] = c
end
ui.deckLow = Panel(ui.deck, W - 28, BODY_H - 200)
ui.deckLow:SetPoint("TOPLEFT", ui.deckTop, "BOTTOMLEFT", 0, -10)
ui.choiceTitle = Text(ui.deckLow, 13, 0.82, 0.64, 0.29)
ui.choiceTitle:SetPoint("TOPLEFT", ui.deckLow, "TOPLEFT", 14, -9)
ui.choice = {}

local function SendDeck()
	local s = ""
	for i = 1, 8 do
		s = s .. deck[i]
	end
	SendChatMessage(".zcard deck " .. s, "SAY")
end

for k = 0, 9 do
	local c = Card(ui.deckLow, 80)
	c:SetPoint("TOPLEFT", ui.deckLow, "TOPLEFT", 14 + k * 85, -32)
	c:SetScript("OnClick", function()
		look = { this.kind, this.rank }
		if Has(this.kind, this.rank) then
			PlaySound("igMainMenuOptionCheckBoxOn")
			if this.kind == 9 then                      -- one hero in a deck
				for i = 1, 8 do
					if deck[i] == 9 then
						deck[i] = 0
					end
				end
			end
			deck[slot] = this.kind
			SendDeck()
		end
		Draw()
	end)
	ui.choice[k] = c
end
ui.deckLines = {}
ui.best = PushButton(ui.deckLow, 180, 34, 14)
ui.best:SetPoint("BOTTOMRIGHT", ui.deckLow, "BOTTOMRIGHT", -14, 14)
ui.best.label:SetText("Choose my strongest")
ui.best.Look(true)
ui.best:SetScript("OnClick", function()
	PlaySound("igMainMenuOptionCheckBoxOn")
	local hero = nil
	for i = 1, 8 do
		deck[i] = 0
		for k = 1, 8 do
			if Has(k, i) then
				deck[i] = k
			end
		end
		if Has(9, i) then
			hero = i
		end
	end
	if hero then
		deck[hero] = 9
	end
	look = nil
	SendDeck()
	Draw()
end)

ui.borrow = PushButton(ui.deckLow, 180, 28, 12)          -- to try the cards that are not in the world yet
ui.borrow:SetPoint("BOTTOM", ui.best, "TOP", 0, 8)
ui.borrow:SetScript("OnClick", function()
	PlaySound("igMainMenuOptionCheckBoxOn")
	look = nil
	SendChatMessage(open.test and ".zcard test off" or ".zcard test", "SAY")
end)

-- ------------------------------------------------------------------ who to play
ui.play = Panel(ui.book, W - 28, BODY_H)
ui.play:SetPoint("TOPLEFT", window, "TOPLEFT", 14, TOP)
ui.foes = {}
for n, id in ipairs({ 9, 1, 2, 3 }) do
	local r = CreateFrame("Frame", nil, ui.play)
	r.id = id
	r:SetWidth(W - 30)
	r:SetHeight(54)
	r:SetPoint("TOPLEFT", ui.play, "TOPLEFT", 1, -10 - (n - 1) * 55)
	r.sign = Picture(r, MEDIA .. DATA[tonumber(string.sub(FOES[id].deck, 2, 2))].art, 34)
	r.sign:SetPoint("LEFT", r, "LEFT", 16, 0)
	r.name = Text(r, 16, 0.95, 0.9, 0.8)
	r.name:SetPoint("TOPLEFT", r, "TOPLEFT", 64, -9)
	r.name:SetText(FOES[id].name)
	r.what = Text(r, 12, 0.71, 0.64, 0.48)
	r.what:SetPoint("TOPLEFT", r, "TOPLEFT", 64, -30)
	r.what:SetText(FOES[id].cards)
	r.wins = Text(r, 13, 0.37, 0.83, 0.37)
	r.wins:SetPoint("LEFT", r, "LEFT", 300, 0)
	r.last = Text(r, 13, 0.91, 0.87, 0.78, "RIGHT")
	r.last:SetPoint("RIGHT", r, "RIGHT", -16, 0)
	local line = r:CreateTexture(nil, "BACKGROUND")
	line:SetTexture(0.16, 0.13, 0.1, 1)
	line:SetHeight(1)
	line:SetPoint("BOTTOMLEFT", r, "BOTTOMLEFT", 10, 0)
	line:SetPoint("BOTTOMRIGHT", r, "BOTTOMRIGHT", -10, 0)
	ui.foes[n] = r
end
ui.practice = PushButton(ui.foes[1], 130, 34, 15)
ui.practice:SetPoint("RIGHT", ui.foes[1], "RIGHT", -14, 0)
ui.practice.label:SetText("Play")
ui.practice.Look(true)
ui.rules = {}

-- ------------------------------------------------------------------ the championship
ui.champ = CreateFrame("Frame", nil, ui.book)
ui.champ:SetAllPoints(window)
ui.champTop = Panel(ui.champ, W - 28, 214)
ui.champTop:SetPoint("TOPLEFT", window, "TOPLEFT", 14, TOP)
ui.champTitle = Text(ui.champTop, 13, 0.82, 0.64, 0.29)
ui.champTitle:SetPoint("TOPLEFT", ui.champTop, "TOPLEFT", 14, -9)
ui.champTitle:SetText("Eight games in a row. Every player is harder than the one before, and each one has a legendary card.")
ui.eightOf = {}
for i = 1, 8 do
	local c = Card(ui.champTop, 98)
	c:SetPoint("TOPLEFT", ui.champTop, "TOPLEFT", 14 + (i - 1) * 106.5, -52)
	c.who = Text(ui.champTop, 12, 0.95, 0.9, 0.8, "CENTER")
	c.who:SetPoint("BOTTOM", c, "TOP", 0, 4)
	c.who:SetText(i .. ". " .. CHAMPIONS[i].name)
	c.state = Text(ui.champTop, 12, 0.37, 0.83, 0.37, "CENTER")
	c.state:SetPoint("TOP", c, "BOTTOM", 0, -4)
	ui.eightOf[i] = c
end
ui.champLow = Panel(ui.champ, W - 28 - 270, BODY_H - 224)
ui.champLow:SetPoint("TOPLEFT", ui.champTop, "BOTTOMLEFT", 0, -10)
ui.champLines = {}
ui.champGo = PushButton(ui.champLow, 220, 38, 16)
ui.champGo:SetPoint("BOTTOMLEFT", ui.champLow, "BOTTOMLEFT", 16, 14)
ui.champGo.Look(true)
ui.champDeck = PushButton(ui.champLow, 150, 38, 14)
ui.champDeck:SetPoint("LEFT", ui.champGo, "RIGHT", 10, 0)
ui.champDeck.label:SetText("My deck")
ui.champDeck:SetScript("OnClick", function()
	PlaySound("igCharacterInfoTab")
	view = "deck"
	Draw()
end)
ui.champPrize = Panel(ui.champ, 260, BODY_H - 224)
ui.champPrize:SetPoint("TOPLEFT", ui.champLow, "TOPRIGHT", 10, 0)
ui.prizePicture = Picture(ui.champPrize, MEDIA .. "card_steed", 236, "ARTWORK")      -- made by tools/mount_render, kept on the PC only
ui.prizePicture:SetHeight(154)
ui.prizePicture:SetPoint("TOP", ui.champPrize, "TOP", 0, -12)
ui.prizePicture:SetTexCoord(0, 1, 0, 0.65234375)
ui.prizeLines = {}

-- ------------------------------------------------------------------ the table
ui.table = CreateFrame("Frame", nil, window)
ui.table:SetAllPoints(window)
ui.sky = CreateFrame("Frame", nil, ui.table)
ui.sky:SetWidth(SIDE_W)
ui.sky:SetHeight(404)
ui.sky:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -47)
Paint(ui.sky, 0.11, 0.1, 0.25, 1)
Edge(ui.sky, 0.27, 0.23, 0.14)
ui.foeName = Text(ui.sky, 16, 1, 1, 1, "CENTER")
ui.foeName:SetPoint("TOP", ui.sky, "TOP", 0, -20)
ui.foeCount = Text(ui.sky, 38, 1, 0.61, 0.55, "CENTER")
ui.foeCount:SetPoint("TOP", ui.sky, "TOP", 0, -42)
ui.moon = Picture(ui.sky, MEDIA .. "card_moon", 118, "ARTWORK")
ui.moon:SetPoint("TOP", ui.sky, "TOP", 0, -98)
ui.moonNum = Text(ui.sky, 60, 0.23, 0.17, 0.3, "CENTER")
ui.moonNum:SetShadowColor(0, 0, 0, 0)
ui.moonNum:SetPoint("CENTER", ui.moon, "CENTER", 0, 0)
ui.moons = {}
for i = 1, 8 do
	local d = Picture(ui.sky, MEDIA .. "card_dot", 24, "ARTWORK")
	d:SetPoint("TOP", ui.sky, "TOP", (math.mod(i - 1, 4) - 1.5) * 30, -232 - math.floor((i - 1) / 4) * 30)
	local t = Text(ui.sky, 13, 0.23, 0.17, 0.3, "CENTER")
	t:SetShadowColor(0, 0, 0, 0)
	t:SetPoint("CENTER", d, "CENTER", 0, 0)
	t:SetText(i)
	ui.moons[i] = { d, t }
end
ui.myCount = Text(ui.sky, 38, 0.55, 0.78, 1, "CENTER")
ui.myCount:SetPoint("BOTTOM", ui.sky, "BOTTOM", 0, 38)
ui.myName = Text(ui.sky, 16, 1, 1, 1, "CENTER")
ui.myName:SetPoint("BOTTOM", ui.sky, "BOTTOM", 0, 16)

ui.board = CreateFrame("Frame", nil, ui.table)
ui.board:SetWidth(404)
ui.board:SetHeight(404)
ui.board:SetPoint("TOP", window, "TOP", -31, -47)
Paint(ui.board, 0.05, 0.14, 0.095, 1)
Edge(ui.board, 0.43, 0.31, 0.13, 3)
ui.sq = {}
for i = 1, 16 do
	local f = CreateFrame("Button", nil, ui.board)
	f.at = i
	f:SetWidth(94)
	f:SetHeight(94)
	f:SetPoint("TOPLEFT", ui.board, "TOPLEFT", 8 + math.mod(i - 1, 4) * 98, -8 - math.floor((i - 1) / 4) * 98)
	f.paint = Paint(f, 0.1, 0.29, 0.18, 1)
	f.inside = CreateFrame("Frame", nil, f)
	f.inside:SetPoint("TOPLEFT", f, "TOPLEFT", 6, -6)
	f.inside:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -6, 6)
	f.edge = Edge(f.inside, 1, 1, 1, 3)
	f.art = f.inside:CreateTexture(nil, "ARTWORK")
	f.art:SetPoint("TOPLEFT", f.inside, "TOPLEFT", 3, -3)
	f.art:SetPoint("BOTTOMRIGHT", f.inside, "BOTTOMRIGHT", -3, 3)
	f.art:SetTexCoord(0.06, 0.94, 0.06, 0.94)
	f.sign = Picture(f.inside, nil, 26)
	f.sign:SetPoint("TOPRIGHT", f.inside, "TOPRIGHT", -4, -4)
	f.hit = StatBox(f.inside, 37, 20, "card_sword", 0.61, 0.16, 0.11)
	f.hit:SetPoint("BOTTOMLEFT", f.inside, "BOTTOMLEFT", 3, 3)
	f.life = StatBox(f.inside, 37, 20, "card_heart", 0.17, 0.45, 0.2)
	f.life:SetPoint("BOTTOMRIGHT", f.inside, "BOTTOMRIGHT", -3, 3)
	f.top = CreateFrame("Frame", nil, f)               -- words and numbers over the creature
	f.top:SetAllPoints(f)
	f.top:SetFrameLevel(f:GetFrameLevel() + 6)
	f.tag = CreateFrame("Frame", nil, f.top)
	f.tag:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
	f.tag:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, 0)
	f.tag:SetHeight(18)
	Paint(f.tag, 0, 0, 0, 0.85)
	f.tagText = Text(f.tag, 11, 1, 0.84, 0.42, "CENTER")
	f.tagText:SetPoint("CENTER", f.tag, "CENTER", 0, 0)
	f.number = Text(f.top, 44, 1, 0.3, 0.25, "CENTER")
	f.number:SetFont(ZeldaUI.FONT, 44, "OUTLINE")
	f.number:SetPoint("CENTER", f, "CENTER", 0, 4)
	ui.sq[i] = f
end
ui.tip = Panel(ui.table, DETAIL_W, 404)
ui.tip:SetPoint("TOPRIGHT", window, "TOPRIGHT", -14, -47)
ui.tipCard = Card(ui.tip, 104)
ui.tipCard:SetPoint("TOP", ui.tip, "TOP", 0, -12)
ui.tipLines = {}
ui.help = PushButton(ui.tip, DETAIL_W - 24, 34, 14)
ui.help:SetPoint("BOTTOM", ui.tip, "BOTTOM", 0, 54)
ui.help.label:SetText("Show me a good move")
ui.help.Look(true)
ui.leave = PushButton(ui.tip, DETAIL_W - 24, 34, 14)
ui.leave:SetPoint("BOTTOM", ui.tip, "BOTTOM", 0, 12)
ui.say = CreateFrame("Frame", nil, ui.table)
ui.say:SetWidth(W - 28)
ui.say:SetHeight(28)
ui.say:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -458)
Paint(ui.say, 0.23, 0.14, 0.31, 1)
Edge(ui.say, 0.34, 0.28, 0.17)
ui.sayText = Text(ui.say, 15, 1, 1, 1, "CENTER")
ui.sayText:SetPoint("CENTER", ui.say, "CENTER", 0, 0)
ui.hand = {}
for i = 1, 8 do
	ui.hand[i] = Card(ui.table, 78)
end
ui.over = CreateFrame("Frame", nil, ui.table)            -- how it ended, where the hand was
ui.over:SetWidth(W - 28)
ui.over:SetHeight(114)
ui.over:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -494)
ui.overTitle = Text(ui.over, 26, 1, 0.84, 0.42, "CENTER")
ui.overTitle:SetPoint("TOP", ui.over, "TOP", 0, -4)
ui.overText = Text(ui.over, 14, 0.91, 0.87, 0.78, "CENTER")
ui.overText:SetPoint("TOP", ui.over, "TOP", 0, -36)
ui.again = PushButton(ui.over, 180, 36, 15)
ui.again:SetPoint("BOTTOMRIGHT", ui.over, "BOTTOM", -6, 10)
ui.again.label:SetText("Play again")
ui.again.Look(true)
ui.back = PushButton(ui.over, 180, 36, 15)
ui.back:SetPoint("BOTTOMLEFT", ui.over, "BOTTOM", 6, 10)

-- ------------------------------------------------------------------ drawing the book
local function DrawCards()
	for k = 1, 9 do
		local b, n = ui.kinds[k], 0
		for r = 1, 8 do
			n = n + (Has(k, r) and 1 or 0)
		end
		b.value:SetText(n .. " of 8")
		Show(b.paint, k == kindShown)
		if k == kindShown then
			b.label:SetTextColor(1, 0.89, 0.6)
			b.value:SetTextColor(1, 0.89, 0.6)
		else
			b.label:SetTextColor(0.91, 0.87, 0.78)
			b.value:SetTextColor(0.58, 0.53, 0.43)
		end
	end
	if not look then
		look = { kindShown, 1 }
		for r = 8, 1, -1 do                               -- the first one he misses
			if not Has(kindShown, r) then
				look = { kindShown, r }
			end
		end
	end
	for i = 1, 8 do
		ui.eight[i].Put(kindShown, i, not Has(kindShown, i) and "miss" or nil, look[2] == i)
	end
	local weak = nil
	for k = 1, 8 do
		if G.BEATS[k] == kindShown then
			weak = k
		end
	end
	local say = { { kindShown, DATA[kindShown].does } }
	if G.BEATS[kindShown] then
		table.insert(say, { G.BEATS[kindShown], "Strong against " .. DATA[G.BEATS[kindShown]].name .. ": hits them twice as hard." })
		table.insert(say, { weak, "Weak against " .. DATA[weak].name .. ": they hit twice as hard." })
	end
	for i = 1, 3 do
		local m = ui.midText[i]
		Show(m[1], say[i])
		Show(m[2], say[i])
		if say[i] then
			m[1]:SetTexture(MEDIA .. DATA[say[i][1]].art)
			m[2]:SetText(say[i][2])
		end
	end
	ui.bigCard.Put(look[1], look[2], not Has(look[1], look[2]) and "miss" or nil)
	Lines(ui.right, ui.lines, 14, -182, DETAIL_W - 28, About(look[1], look[2], true))
end

local function DrawDeck()
	for i = 1, 8 do
		ui.mine[i].Put(deck[i], i, nil, i == slot)
	end
	ui.choiceTitle:SetText("Your cards with number " .. slot)
	for k = 0, 9 do
		ui.choice[k].Put(k, slot, not Has(k, slot) and "miss" or nil, deck[slot] == k)
	end
	ui.borrow.label:SetText(open.test and "Give the cards back" or "Test: borrow every card")
	local kind, rank = deck[slot], slot
	if look and look[2] == slot then
		kind = look[1]
	end
	Lines(ui.deckLow, ui.deckLines, 16, -162, 560, About(kind, rank, true))
end

local function DrawPlay()
	local beaten = 0
	for id in pairs(ZeldaCardPlayers) do
		beaten = beaten + (wins[id] and 1 or 0)
	end
	for n = 1, 4 do
		local r = ui.foes[n]
		local w = wins[r.id] or 0
		r.wins:SetText(w > 0 and "Won " .. w .. (w == 1 and " time" or " times") or "")
		if n > 1 then
			r.last:SetText(open.faire and "Here at the Faire now. Go and talk to " .. r.name:GetText() .. "." or "At the Faire on Saturday and Sunday")
		end
	end
	Lines(ui.play, ui.rules, 18, -240, W - 70, {
		{ 15, 1, 0.84, 0.42, "How to play Moon Battle" },
		{ 13, 0.91, 0.87, 0.78, "1.  A moon rises with a number from 1 to 8.", 8 },
		{ 13, 0.91, 0.87, 0.78, "2.  You each put one card on the board. Its number must be the same as the moon or lower.", 6 },
		{ 13, 0.91, 0.87, 0.78, "3.  Your creature hits every enemy next to it. The ones still standing hit back.", 6 },
		{ 13, 0.91, 0.87, 0.78, "4.  A creature with no life left changes sides, with half its life.", 6 },
		{ 13, 0.91, 0.87, 0.78, "5.  After eight moons, whoever has more creatures wins. If it is even, the most life left wins.", 6 },
		{ 13, 0.71, 0.64, 0.48, "The number says when you can play a card. The color of the frame says how strong it is.", 12 },
		{ 15, 1, 0.84, 0.42, "Card players out in the world: you beat " .. beaten .. " of 16", 16 },
		{ 13, 0.91, 0.87, 0.78, "They sit at small tables far from the towns. The first time you win, you get an epic card. Look at Dragons and Demons for the hints. Portals and Undead are in 16 hidden chests.", 6 },
		{ 13, 0.71, 0.64, 0.48, "Ready for more? Eight strong players wait on the Championship page.", 10 },
	})
end

-- what is still missing before the championship: { text, done }
local function Needs()
	local cost = math.floor(champ.cost / 10000)
	local list = {}
	for id = 1, 3 do
		table.insert(list, { "Win once against " .. FOES[id].name, (wins[id] or 0) > 0 })
	end
	table.insert(list, { "The Darkmoon Faire is here (Saturday and Sunday in the game)", open.faire })
	if not champ.today then
		table.insert(list, { "Wait for the next day in the game", false })
	end
	table.insert(list, { "Have " .. cost .. " gold with you", GetMoney() >= champ.cost })
	return list
end

local function DrawChamp()
	local at = champ.place
	for i = 1, 8 do
		local c = ui.eightOf[i]
		c.Put(9, i, at > 0 and i > at and "off" or nil, i == at)
		if i < at then
			c.state:SetText("Beaten")
			c.state:SetTextColor(0.37, 0.83, 0.37)
		elseif i == at then
			c.state:SetText("Now")
			c.state:SetTextColor(1, 0.84, 0.42)
		else
			c.state:SetText("")
		end
	end
	local list, ready = {}, true
	if at > 0 then
		local one = CHAMPIONS[at]
		list = { { 18, 1, 0.84, 0.42, "Game " .. at .. " of 8: " .. one.name }, { 15, 0.9, 0.84, 1, "\"" .. one.says .. "\"", 10 } }
		if kept then
			table.insert(list, { 14, 0.91, 0.87, 0.78, "Your game is still on the table, just as you left it.", 16 })
		elseif not open.faire and not open.test then
			ready = false
			table.insert(list, { 14, 0.82, 0.64, 0.29, "The Faire is away now. Your place is kept: come back on Saturday or Sunday in the game.", 16 })
		else
			table.insert(list, { 14, 0.91, 0.87, 0.78, "You can change your deck before every game.", 16 })
		end
		table.insert(list, { 13, 0.71, 0.64, 0.48, "If you lose, you start again from player 1 on the next day in the game. If nobody wins, you play the same game once more.", 8 })
		ui.champGo.label:SetText(kept and "Go on with the game" or "Play " .. one.name)
	else
		list = { { 18, 1, 0.84, 0.42, open.test and "A try with borrowed cards" or "The Moon Battle championship" } }
		if champ.lost > 0 then
			table.insert(list, { 14, 1, 0.61, 0.55, CHAMPIONS[champ.lost].name .. " stopped you in game " .. champ.lost .. " last time.", 8 })
		end
		table.insert(list, { 13, 0.91, 0.87, 0.78, "Win all eight games to be the champion. Lose one, and you start again from player 1 on the next day in the game. You can change your deck between the games.", 8 })
		if open.test then
			table.insert(list, { 13, 0.82, 0.64, 0.29, "With borrowed cards it is only for trying: it is free, it is open every day, and you can not win the horse.", 10 })
		else
			for i, n in ipairs(Needs()) do
				ready = ready and n[2]
				if n[2] then
					table.insert(list, { 13, 0.37, 0.83, 0.37, "Done:  " .. n[1], i == 1 and 12 or 5 })
				else
					table.insert(list, { 13, 1, 0.61, 0.55, "Not yet:  " .. n[1], i == 1 and 12 or 5 })
				end
			end
		end
		ui.champGo.label:SetText(open.test and "Start the try" or "Enter for " .. math.floor(champ.cost / 10000) .. " gold")
	end
	ui.champGo.ok = ready
	ui.champGo:SetAlpha(ready and 1 or 0.4)
	Lines(ui.champLow, ui.champLines, 16, -10, W - 28 - 270 - 32, list)
	local prize = { { 16, 0.72, 0.4, 1, "Darkmoon Dreadsteed" }, { 13, 0.91, 0.87, 0.78, "The prize for the champion: an epic horse with the colors of the Faire.", 8 } }
	if champ.horse == 1 then
		table.insert(prize, { 13, 0.37, 0.83, 0.37, "You won it.", 12 })
	end
	if champ.times > 0 then
		table.insert(prize, { 13, 1, 0.84, 0.42, "Champion " .. champ.times .. (champ.times == 1 and " time" or " times"), 12 })
	end
	Lines(ui.champPrize, ui.prizeLines, 16, -174, 228, prize)
end

-- ------------------------------------------------------------------ drawing the table
local function Mine()
	return game and not game.busy and game.g.turn == 1
end

local function Tip(kind, rank)
	local list
	if kind then
		ui.tipCard.Put(kind, rank)
		list = About(kind, rank)
	else
		ui.tipCard:Hide()
		local left = ""
		for r = 1, 8 do
			if game.g.hand[2][r] then
				left = left .. (left == "" and "" or ", ") .. r
			end
		end
		list = { { 15, 1, 0.84, 0.42, "Cards " .. game.foe.name .. " still has" }, { 14, 0.91, 0.87, 0.78, left == "" and "None" or left, 6 },
			{ 15, 1, 0.84, 0.42, "Colors", 16 }, { 13, 0.71, 0.64, 0.48, "Blue squares are yours, red ones are not. The frame shows the rarity.", 6 } }
		if game.prize then
			local prizeKind = math.floor((game.prize - 1) / 8) + 1
			local r = RARITY[G.RARITY[prizeKind]]
			table.insert(list, { 15, 1, 0.84, 0.42, "If you win", 16 })
			table.insert(list, { 14, r[2], r[3], r[4], NameOf(prizeKind, game.prize - (prizeKind - 1) * 8), 6 })
			table.insert(list, { 12, 0.71, 0.64, 0.48, open.test and "Not with borrowed cards." or "An epic card for your collection.", 3 })
		end
	end
	Lines(ui.tip, ui.tipLines, 14, kind and -164 or -12, DETAIL_W - 28, list)
end

local function TipNow()
	if game and game.pick then
		Tip(game.g.hand[1][game.pick], game.pick)
	elseif game then
		Tip(nil)
	end
end

local function Marks(square)
	for i = 1, 16 do
		ui.sq[i].tag:Hide()
	end
	if not square or not Mine() or not game.pick then
		return
	end
	for at, o in pairs(G.Preview(game.g, game.pick, square)) do
		local own, text = at == square, nil
		if o[2] == "taken" then
			text = own and "You lose it" or "You take it"
		elseif o[2] == "risen" then
			text = own and "It gets up" or "Gets up again"
		else
			text = "Loses " .. o[1]
		end
		ui.sq[at].tagText:SetText(text .. (o[3] and "  x2" or ""))
		ui.sq[at].tag:Show()
	end
end

local function DrawTable()
	local g, cell = game.g, game.cell or game.g.cell
	ui.foeName:SetText(game.foe.name)
	ui.myName:SetText(UnitName("player") or "You")
	local mine, his = G.Count(cell, 1), G.Count(cell, 2)
	ui.myCount:SetText(mine)
	ui.foeCount:SetText(his)
	ui.moonNum:SetText(g.moon)
	for i = 1, 8 do
		local to = false
		for n = 1, table.getn(g.moons) do
			to = to or g.moons[n] == i
		end
		ui.moons[i][1]:SetAlpha(to and 1 or 0.15)
		ui.moons[i][2]:SetAlpha(to and 1 or 0.35)
	end
	local my = Mine()
	for i = 1, 16 do
		local f, c = ui.sq[i], cell[i]
		f.tag:Hide()
		Show(f.inside, c)
		if c then
			local r = RARITY[G.RARITY[c.kind]]
			if c.side == 1 then
				f.paint:SetTexture(0.18, 0.5, 0.82, 1)
			else
				f.paint:SetTexture(0.74, 0.22, 0.16, 1)
			end
			EdgeColour(f.edge, r[2], r[3], r[4])
			f.art:SetTexture(IconOf(c.kind, c.rank))
			f.sign:SetTexture(MEDIA .. DATA[c.kind].art)
			f.hit.value:SetText(c.hit)
			f.life.value:SetText(c.life)
		elseif game.try == i then
			f.paint:SetTexture(0.82, 0.64, 0.29, 1)
		elseif my and game.pick then
			f.paint:SetTexture(0.17, 0.48, 0.29, 1)
		else
			f.paint:SetTexture(0.1, 0.29, 0.18, 1)
		end
		local fx = game.fx and game.fx[1] == i and game.fx
		f.number:SetText(fx and fx[2] or "")
		if fx then
			f.number:SetTextColor(fx[3], fx[4], fx[5])
		end
	end
	ui.sayText:SetText(game.say or "")
	Show(ui.over, game.done)
	local n, x = 0, 0
	for r = 1, 8 do
		if g.hand[1][r] and not game.done then
			n = n + 1
		end
	end
	x = (W - n * 78 - (n - 1) * 8) / 2
	for r = 1, 8 do
		local c, kind = ui.hand[r], g.hand[1][r]
		if kind and not game.done then
			c:ClearAllPoints()
			c:SetPoint("TOPLEFT", window, "TOPLEFT", x, game.pick == r and -491 or -496)
			x = x + 86
			c.ok = my and G.Fits(g, kind, r)
			c.Put(kind, r, not c.ok and "off" or nil, game.pick == r)
		else
			c:Hide()
		end
	end
	Show(ui.help, my)
	ui.leave.label:SetText(game.done and "Close" or game.sure and "Yes, I give up" or "Give up")
	TipNow()
	if game.try and game.pick then
		Marks(game.try)
	end
end

Draw = function()
	local playing = game ~= nil
	Show(ui.book, not playing)
	Show(ui.table, playing)
	if playing then
		ui.title:SetText(game.id > CHAMPION and "The championship: game " .. (game.id - CHAMPION) .. " of 8" or "Moon Battle")
		DrawTable()
		return
	end
	ui.title:SetText("Professor Thaddeus Paleo")
	for i = 1, 5 do
		ui.tabs[i].Look(ui.tabs[i].view == view)
	end
	Show(ui.cards, view == "cards")
	Show(ui.deck, view == "deck")
	Show(ui.play, view == "play")
	Show(ui.champ, view == "champ")
	local n = 0
	for i = 1, 72 do
		n = n + (have[i] and 1 or 0)
	end
	ui.progressText:SetText(open.test and "Every card, borrowed for a test" or n .. " of 72 cards")
	ui.progressFill:SetWidth(math.max(1, 258 * n / 72))
	Show(ui.progressFill, n > 0)
	if view == "cards" then
		DrawCards()
	elseif view == "deck" then
		DrawDeck()
	elseif view == "champ" then
		DrawChamp()
	else
		DrawPlay()
	end
end

-- ------------------------------------------------------------------ playing
local function Begin(id)
	local foe, his = FOES[id], {}
	if kept and kept.id == id then                       -- the game he left on the table
		game, kept, queue = kept, nil, {}
		Turn()
		return
	end
	kept = nil
	for i = 1, 8 do
		his[i] = tonumber(string.sub(foe.deck, i, i))
	end
	queue = {}
	game = { id = id, prize = foe.card and not (not open.test and have[foe.card]) and foe.card or nil, foe = foe, g = G.New(deck, his, math.random(1, 2)), busy = true, say = "" }
	G.Rise(game.g)
	Turn()
end

local function Over()
	local w = G.Winner(game.g)
	local a, la = G.Count(game.g.cell, 1)
	local b, lb = G.Count(game.g.cell, 2)
	game.done, game.busy, game.fx, game.cell = true, true, nil, nil
	game.say = "All eight moons have passed."
	ui.overTitle:SetText(w == 1 and "You win!" or w == 2 and game.foe.name .. " wins" or "Nobody wins")
	ui.overText:SetText("You have " .. a .. " creatures, " .. game.foe.name .. " has " .. b .. "." .. (a == b and " Life left: " .. la .. " against " .. lb .. "." or ""))
	ui.back.label:SetText(open.foe == 0 and "Back to the professor" or "Leave the table")
	ui.again.label:SetText("Play again")
	Show(ui.again, true)
	Show(ui.back, true)
	local n = game.id - CHAMPION
	if n > 0 then
		ui.back.label:SetText("My deck")
		if w == 1 and n < 8 then
			ui.overText:SetText(game.foe.name .. " is beaten. Next comes " .. CHAMPIONS[n + 1].name .. ".")
			ui.again.label:SetText("Go on")
		elseif w == 1 then
			game.prize8 = true
			ui.overTitle:SetText("You are the champion of Moon Battle!")
			ui.overText:SetText("All eight players are beaten. Silas Darkmoon is coming to see you!")
			ui.again.label:SetText("Meet Silas Darkmoon")
			Show(ui.back, false)
		elseif w == 2 then
			ui.overText:SetText("Your championship ends in game " .. n .. ". " .. (open.test and "You can try again right now." or "You can start again on the next day in the game."))
			ui.again.label:SetText("Back to the professor")
			Show(ui.back, false)
		else
			ui.overText:SetText("It is even, so this game is played once more.")
		end
	end
	if w == 1 then
		PlaySound("QUESTCOMPLETED")
		SendChatMessage(".zcard won " .. game.id, "SAY")
	elseif w == 2 then
		PlaySound("igQuestFailed")
		SendChatMessage(".zcard lost " .. game.id, "SAY")
	end
	Draw()
end

-- plays what happened, one step after another
local function Tell(steps, k, side)
	local s = steps[k]
	if not s then
		local won, lost = 0, false
		for i = 1, table.getn(steps) do
			if steps[i][5] == "taken" then
				if steps[i][1] == "hit" then
					won = won + 1
				else
					lost = true
				end
			end
		end
		game.cell, game.fx = nil, nil
		if lost then
			game.say = side == 1 and "Your creature was beaten and changed sides." or "The new creature was beaten and is yours now!"
		elseif won > 0 then
			game.say = side == 1 and "You take " .. (won == 1 and "a creature" or won .. " creatures") .. "!"
				or game.foe.name .. " takes " .. (won == 1 and "one" or won) .. " of your creatures."
		end
		Draw()
		Later((lost or won > 0) and 1.1 or 0.35, Turn)
		return
	end
	local what, at, from, amount, result = s[1], s[2], s[3], s[4], s[5]
	game.cell = s.cell
	if what == "place" then
		game.fx = nil
		PlaySound("igCharacterInfoTab")
	elseif what == "heal" then
		game.fx = { at, "+", 0.55, 1, 0.55 }
	else
		game.fx = { at, "-" .. amount, 1, 0.35, 0.3 }
		PlaySound(result == "taken" and "PutDownWoodLarge" or "igBackPackCoinSelect")
		if G.BEATS[s.cell[from].kind] == s.cell[at].kind then
			game.say = DATA[s.cell[from].kind].name .. " against " .. DATA[s.cell[at].kind].name .. ": double damage!"
		end
		if result == "risen" then
			game.say = "The undead gets up again!"
		end
	end
	Draw()
	Later(what == "heal" and 0.25 or what == "place" and 0.4 or 0.7, function()
		Tell(steps, k + 1, side)
	end)
end

local function Act(rank, square)
	local g, steps = game.g, {}
	local side = g.turn
	local function Hear(what, at, from, amount, result)
		table.insert(steps, { what, at, from, amount, result, cell = G.CopyBoard(g.cell) })
	end
	game.pick, game.try, game.busy, game.sure = nil, nil, true, nil
	if rank then
		game.say = (side == 1 and "You play " or game.foe.name .. " plays ") .. NameOf(g.hand[side][rank], rank) .. "."
		G.Place(g, rank, square, Hear)
	else
		G.Rest(g, Hear)
	end
	Tell(steps, 1, side)
end

Turn = function()
	local g = game.g
	game.pick, game.try, game.fx, game.cell = nil, nil, nil, nil
	if g.left == 0 then
		if not G.Rise(g) then
			return Over()
		end
		PlaySound("igSpellBookOpen")
	end
	game.busy = true
	if g.turn == 2 then
		game.say = "The moon is " .. g.moon .. ". " .. game.foe.name .. " is choosing."
		Later(1.1, function()
			local rank, square = G.Think(g, game.foe.deep, game.foe.careless)
			if not rank then
				game.say = "No card of " .. game.foe.name .. " fits. The red creatures rest and heal " .. G.REST .. "."
			end
			Act(rank, square)
		end)
	elseif not G.CanPlay(g) then
		game.say = "No card of yours fits a moon of " .. g.moon .. ". Your creatures rest and heal " .. G.REST .. "."
		Later(2.2, function()
			Act(nil)
		end)
	else
		game.busy = false
		game.say = "The moon is " .. g.moon .. ". Choose a card with number " .. g.moon .. " or lower."
	end
	Draw()
end

for i = 1, 8 do
	ui.hand[i]:SetScript("OnClick", function()
		if this.ok and Mine() then
			PlaySound("igMainMenuOptionCheckBoxOn")
			game.pick = game.pick ~= this.rank and this.rank or nil
			game.try = nil
			game.say = game.pick and "Now choose a green square." or "The moon is " .. game.g.moon .. ". Choose a card with number " .. game.g.moon .. " or lower."
			Draw()
		end
	end)
	ui.hand[i]:SetScript("OnEnter", function()
		Tip(this.kind, this.rank)
	end)
	ui.hand[i]:SetScript("OnLeave", TipNow)
end
for i = 1, 16 do
	ui.sq[i]:SetScript("OnClick", function()
		if Mine() and game.pick and not game.g.cell[this.at] then
			Act(game.pick, this.at)
		end
	end)
	ui.sq[i]:SetScript("OnEnter", function()
		local c = game and (game.cell or game.g.cell)[this.at]
		if c then
			Tip(c.kind, c.rank)
		elseif Mine() then
			Marks(this.at)
		end
	end)
	ui.sq[i]:SetScript("OnLeave", function()
		TipNow()
		if game then
			Marks(game.try)
		end
	end)
end
ui.help:SetScript("OnClick", function()
	if Mine() then
		local rank, square = G.Think(game.g, 8, 0)
		game.pick, game.try = rank, square
		game.say = "Try " .. NameOf(game.g.hand[1][rank], rank) .. " on the gold square."
		Draw()
	end
end)
local function LeaveTable()
	local n = game and game.id - CHAMPION or 0
	if n > 0 then
		if not game.done and not game.sure then              -- a whole championship is easy to lose by one wrong click
			game.sure = true
			game.say = "If you give up, your championship is over. Click once more if you are sure."
			PlaySound("igQuestFailed")
			Draw()
			return
		end
		if game.prize8 then                                  -- OnHide calls the fireworks
			window:Hide()
			return
		end
		if not game.done then
			SendChatMessage(".zcard lost " .. game.id, "SAY")
			champ.place, champ.lost, champ.today = 0, n, open.test
		end
		game, queue = nil, {}
		view = "champ"
		Draw()
		return
	end
	game, queue = nil, {}
	if open.foe == 0 then
		view = "play"
		Draw()
	else
		window:Hide()
	end
end
ui.leave:SetScript("OnClick", LeaveTable)
ui.back:SetScript("OnClick", function()
	local deckNext = game and game.id > CHAMPION
	LeaveTable()
	if deckNext then
		view = "deck"
		Draw()
	end
end)
ui.again:SetScript("OnClick", function()
	if game.id > CHAMPION and G.Winner(game.g) > 0 then
		LeaveTable()
	else
		Begin(game.id)
	end
end)
ui.champGo:SetScript("OnClick", function()
	if not this.ok then
		return
	end
	PlaySound("igMainMenuOptionCheckBoxOn")
	if champ.place > 0 then
		Begin(CHAMPION + champ.place)
	else
		kept = nil
		SendChatMessage(".zcard champ", "SAY")
	end
end)
ui.practice:SetScript("OnClick", function()
	PlaySound("igMainMenuOptionCheckBoxOn")
	Begin(9)
end)

-- ------------------------------------------------------------------ a card found out in the world
local found = CreateFrame("Frame", "ZeldaCardFound", UIParent)
found:SetWidth(330)
found:SetHeight(158)
found:SetPoint("TOP", UIParent, "TOP", 0, -96)
found:SetFrameStrata("DIALOG")
Paint(found, 0.105, 0.09, 0.075, 0.94)
Edge(found, 0.55, 0.44, 0.23, 2)
found:Hide()
found.card = Card(found, 100)
found.card:SetPoint("LEFT", found, "LEFT", 12, 0)
found.lines = {}
found.list, found.left = {}, 0
local function NextFound()
	local card = table.remove(found.list, 1)
	if not card then
		found:Hide()
		return
	end
	local kind = math.floor((card - 1) / 8) + 1
	local rank = card - (kind - 1) * 8
	found.card.Put(kind, rank)
	Lines(found, found.lines, 126, -22, 192, { { 17, 1, 0.84, 0.42, "A Darkmoon card!" }, { 15, 1, 1, 1, NameOf(kind, rank), 8 },
		{ 12, 0.71, 0.64, 0.48, RARITY[G.RARITY[kind]][1] .. ", number " .. rank .. " of " .. DATA[kind].name },
		{ 12, 0.91, 0.87, 0.78, "Professor Thaddeus Paleo keeps it for you.", 10 } })
	found.left = 6
	found:Show()
	PlaySound("LEVELUP")
end
found:SetScript("OnUpdate", function()
	found.left = found.left - arg1
	found:SetAlpha(math.min(1, math.max(0, found.left)))
	if found.left <= 0 then
		NextFound()
	end
end)

-- ------------------------------------------------------------------ the server
local function Hear(line)
	local kind, body = string.sub(line, 7, 7), string.sub(line, 9)
	if kind == "C" then
		local _, _, cards, eight, won = string.find(body, "^([01]+)%^(%d+)%^(.*)$")
		if cards then
			for i = 1, 72 do
				have[i] = string.sub(cards, i, i) == "1"
			end
			for i = 1, 8 do
				deck[i] = tonumber(string.sub(eight, i, i)) or 0
			end
			wins = {}
			string.gsub(won, "(%d+):(%d+)", function(foe, n)
				wins[tonumber(foe)] = tonumber(n)
			end)
			if window:IsVisible() and not game then
				Draw()
			end
		end
	elseif kind == "T" then
		if open.test ~= (body == "1") then
			kept = nil
		end
		open.test = body == "1"
	elseif kind == "H" then
		local _, _, place, faire, today, times, horse, lost, cost = string.find(body, "^(%d+)%^(%d)%^(%d)%^(%d+)%^(%d)%^(%d+)%^(%d+)")
		if place then
			local entered = champ.place == 0 and place == "1"
			champ = { place = tonumber(place), today = today == "1", times = tonumber(times), horse = tonumber(horse), lost = tonumber(lost), cost = tonumber(cost) }
			open.faire = faire == "1"
			if kept and kept.id ~= CHAMPION + champ.place then
				kept = nil
			end
			if window:IsVisible() and not game then
				if entered and view == "champ" then
					PlaySound("LOOTWINDOWCOINSOUND")
				end
				Draw()
			end
		end
	elseif kind == "O" then
		local _, _, foe, faire = string.find(body, "^(%d+)%^(%d)")
		open.foe, open.faire = tonumber(foe) or 0, faire == "1"
		game, queue, look, view = nil, {}, nil, champ.place > 0 and "champ" or "cards"
		if GossipFrame and GossipFrame:IsVisible() then
			HideUIPanel(GossipFrame)
		end
		window:Show()
		if open.foe > 0 and FOES[open.foe] then
			Begin(open.foe)
		else
			Draw()
		end
	elseif kind == "N" and tonumber(body) then
		table.insert(found.list, tonumber(body))
		if not found:IsShown() then
			NextFound()
		end
	end
end

local before = ChatFrame_OnEvent
ChatFrame_OnEvent = function(event)
	if event == "CHAT_MSG_SYSTEM" and arg1 and string.sub(arg1, 1, 6) == "ZCARD:" then
		return
	end
	before(event)
end
local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_SYSTEM")
events:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 6) == "ZCARD:" then
		Hear(arg1)
	end
end)

window:SetScript("OnUpdate", function()
	clock = clock + arg1
	-- the first thing due; a step may put the next one in the row
	for i = 1, table.getn(queue) do
		if queue[i] and queue[i][1] <= clock then
			local what = queue[i][2]
			table.remove(queue, i)
			what()
			return
		end
	end
end)
window:SetScript("OnShow", function()
	PlaySound("igCharacterInfoOpen")
end)
window:SetScript("OnHide", function()
	if game and game.id > CHAMPION then
		if game.prize8 then
			SendChatMessage(".zcard party", "SAY")
		elseif not game.done then                            -- closed in the middle: the game waits
			kept, game.sure = game, nil
		end
	end
	game, queue = nil, {}
	PlaySound("igCharacterInfoClose")
end)
