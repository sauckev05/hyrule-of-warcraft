-- Zelda HUD: the auction house (2026-12-26, the approved picture auction_house_concept.png). A shop instead of auctions:
-- one of each thing, a fixed price, no bids and no selling. Gear is gone for good once bought; goods come as a pack and
-- are back 24 in-game hours later. The server (ZeldaCommands.cpp, "auction house") keeps the stock and answers
-- ".zauction list", ".zauction look <entry>" and ".zauction buy <entry>" with hidden "ZAUCTION:" lines.
-- The stock window (Blizzard_AuctionUI) is never loaded: UIParent calls the three functions at the end of this file.

local W, H = 900, 534
local ROWS, ROW_H = 10, 38
local SIDE_W, DETAIL_W = 152, 226
local FONT = "Fonts\\FRIZQT__.TTF"
local UNKNOWN = "Interface\\Icons\\INV_Misc_QuestionMark"

-- the categories: the numbers are build_auction.py's
local TABS = {
	{ name = "Gear", groups = {
		{ "Weapons", { { 1, "One-handed" }, { 2, "Two-handed" }, { 3, "Bows and guns" }, { 4, "Shields" } } },
		{ "Armor", { { 5, "Head" }, { 6, "Shoulders" }, { 7, "Chest" }, { 8, "Wrists" }, { 9, "Hands" }, { 10, "Waist" },
			{ 11, "Legs" }, { 12, "Feet" }, { 13, "Cloaks" } } },
		{ "Jewelry", { { 14, "Necklaces" }, { 15, "Rings" }, { 16, "Trinkets" } } },
	} },
	{ name = "Goods", groups = {
		{ "Crafting", { { 21, "Cloth and silk" }, { 22, "Ore and stone" }, { 23, "Gems and pearls" }, { 24, "Herbs" },
			{ 25, "Hides and scales" }, { 26, "Meat and fish" }, { 27, "Monster parts" }, { 28, "Elements" }, { 29, "Enchanting" } } },
		{ "Quests", { { 30, "Quest items" } } },
		{ "Other", { { 31, "Scrolls and food" }, { 32, "Recipes" }, { 33, "Bags" }, { 34, "Pets" } } },
	} },
}
local GOODS = 20                       -- categories above this are goods

local things = {}                      -- every thing for sale, as the server listed it
local incoming = nil                   -- the list while it arrives
local daySeconds = 3600                -- real seconds in 24 in-game hours
local tab = 1
local picked = { 1, 21 }               -- the category of each tab
local shown = {}                       -- the rows that pass the category, the search and the box
local offset = 0
local selected = nil
local confirm = false                  -- gear asks once more before the money goes
local usable, hideSold = true, false
local sortBy = { "level", "price" }
local sortUp = { false, false }
local status, statusBad = "", false
local above = 0                        -- gear left out of this list because its level is too high (the box)
local askedAt = nil                    -- a purchase is on its way since then
local Refresh, Rebuild, Look           -- below

-- ------------------------------------------------------------------ drawing helpers
local function Paint(frame, r, g, b, a)
	local t = frame:CreateTexture(nil, "BACKGROUND")
	t:SetTexture(r, g, b, a or 1)
	t:SetAllPoints(frame)
	return t
end

-- a line of colour round a frame
local function Edge(frame, r, g, b, size)
	size = size or 1
	local list = {}
	for i = 1, 4 do
		local t = frame:CreateTexture(nil, "BORDER")
		t:SetTexture(r, g, b, 1)
		list[i] = t
	end
	list[1]:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
	list[1]:SetPoint("TOPRIGHT", frame, "TOPRIGHT", 0, 0)
	list[1]:SetHeight(size)
	list[2]:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 0, 0)
	list[2]:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, 0)
	list[2]:SetHeight(size)
	list[3]:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
	list[3]:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 0, 0)
	list[3]:SetWidth(size)
	list[4]:SetPoint("TOPRIGHT", frame, "TOPRIGHT", 0, 0)
	list[4]:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, 0)
	list[4]:SetWidth(size)
	return list
end

local function EdgeColour(list, r, g, b)
	for i = 1, 4 do
		list[i]:SetTexture(r, g, b, 1)
	end
end

local function Text(parent, size, r, g, b, justify)
	local f = parent:CreateFontString(nil, "OVERLAY", "GameFontNormal")
	f:SetFont(FONT, size)
	f:SetTextColor(r, g, b)
	f:SetJustifyH(justify or "LEFT")
	return f
end

local function Panel(parent, w, h)
	local f = CreateFrame("Frame", nil, parent)
	f:SetWidth(w)
	f:SetHeight(h)
	Paint(f, 0.07, 0.06, 0.047, 1)
	Edge(f, 0.27, 0.23, 0.14)
	return f
end

local QUALITY = { [1] = { 0.95, 0.95, 0.95 }, [2] = { 0.12, 1, 0 }, [3] = { 0.29, 0.61, 1 }, [4] = { 0.71, 0.4, 1 }, [5] = { 1, 0.5, 0 } }
local function QualityColour(q)
	local c = QUALITY[q] or QUALITY[1]
	return c[1], c[2], c[3]
end

-- an amount of money with the coins, its right edge (or its middle) at one place
local COIN = { 0, 0.25, 0.5 }          -- gold, silver, copper in UI-MoneyIcons
local function Commas(n)
	local s = tostring(n)
	local out = ""
	while string.len(s) > 3 do
		out = "," .. string.sub(s, -3) .. out
		s = string.sub(s, 1, -4)
	end
	return s .. out
end

local function Money(parent, size)
	local m = { num = {}, coin = {}, size = size, parent = parent }
	for i = 1, 3 do
		local coin = parent:CreateTexture(nil, "OVERLAY")
		coin:SetTexture("Interface\\MoneyFrame\\UI-MoneyIcons")
		coin:SetTexCoord(COIN[i], COIN[i] + 0.25, 0, 1)
		coin:SetWidth(size)
		coin:SetHeight(size)
		m.coin[i] = coin
		m.num[i] = Text(parent, size, 0.95, 0.9, 0.8, "RIGHT")
	end
	return m
end

-- right: the frame corner the amount ends at; centred: that point is its middle
local function SetMoney(m, copper, anchor, point, x, y, centred)
	local part = { math.floor(copper / 10000), math.floor(math.mod(copper, 10000) / 100), math.mod(copper, 100) }
	local width = 0
	local use = {}
	for i = 1, 3 do
		use[i] = part[i] > 0 or (i == 3 and copper == 0)
		if use[i] then
			m.num[i]:SetText(i == 1 and Commas(part[i]) or tostring(part[i]))
			width = width + m.num[i]:GetStringWidth() + m.size + 2
			if width > m.num[i]:GetStringWidth() + m.size + 2 then
				width = width + 6
			end
		end
	end
	local right = centred and x + width / 2 or x
	for i = 3, 1, -1 do
		if use[i] then
			m.coin[i]:ClearAllPoints()
			m.coin[i]:SetPoint("RIGHT", anchor, point, right, y)
			m.num[i]:ClearAllPoints()
			m.num[i]:SetPoint("RIGHT", anchor, point, right - m.size - 2, y)
			right = right - m.size - 2 - m.num[i]:GetStringWidth() - 6
			m.coin[i]:Show()
			m.num[i]:Show()
		else
			m.coin[i]:Hide()
			m.num[i]:Hide()
		end
	end
end

local function HideMoney(m)
	for i = 1, 3 do
		m.coin[i]:Hide()
		m.num[i]:Hide()
	end
end

local function Icon(parent, size)
	local f = CreateFrame("Frame", nil, parent)
	f:SetWidth(size)
	f:SetHeight(size)
	f.picture = f:CreateTexture(nil, "ARTWORK")
	f.picture:SetPoint("TOPLEFT", f, "TOPLEFT", 1, -1)
	f.picture:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -1, 1)
	f.edge = Edge(f, 0.47, 0.44, 0.37)
	return f
end

-- the item's picture; false while the client is still asking the server for it
local function SetIcon(icon, thing, dim)
	local _, _, _, _, _, _, _, _, texture = GetItemInfo(thing.entry)
	icon.picture:SetTexture(texture or UNKNOWN)
	local light = dim and 0.35 or 1
	icon.picture:SetVertexColor(light, light, light)
	if thing.quality > 1 then
		EdgeColour(icon.edge, QualityColour(thing.quality))
	else
		EdgeColour(icon.edge, 0.47, 0.44, 0.37)
	end
	return texture ~= nil
end

local function PushButton(parent, w, h, size)
	local b = CreateFrame("Button", nil, parent)
	b:SetWidth(w)
	b:SetHeight(h)
	b.paint = Paint(b, 0.17, 0.14, 0.1, 1)
	b.edge = Edge(b, 0.34, 0.28, 0.17)
	b.label = Text(b, size, 0.75, 0.68, 0.53, "CENTER")
	b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
	function b.Look(on)
		if on then
			b.paint:SetTexture(0.42, 0.12, 0.09, 1)
			EdgeColour(b.edge, 0.82, 0.64, 0.29)
			b.label:SetTextColor(1, 0.89, 0.6)
		else
			b.paint:SetTexture(0.17, 0.14, 0.1, 1)
			EdgeColour(b.edge, 0.34, 0.28, 0.17)
			b.label:SetTextColor(0.75, 0.68, 0.53)
		end
	end
	return b
end

-- ------------------------------------------------------------------ the window
local window = CreateFrame("Frame", "ZeldaAuctionFrame", UIParent)
window:SetWidth(W)
window:SetHeight(H)
window:SetPoint("CENTER", UIParent, "CENTER", 0, 30)
window:SetFrameStrata("HIGH")
window:SetToplevel(1)
window:EnableMouse(1)
Paint(window, 0.105, 0.09, 0.075, 1)
Edge(window, 0.55, 0.44, 0.23, 3)
window:Hide()
tinsert(UISpecialFrames, "ZeldaAuctionFrame")

local bar = CreateFrame("Frame", nil, window)
bar:SetPoint("TOPLEFT", window, "TOPLEFT", 3, -3)
bar:SetPoint("TOPRIGHT", window, "TOPRIGHT", -3, -3)
bar:SetHeight(36)
Paint(bar, 0.23, 0.18, 0.1, 1)
local title = Text(bar, 18, 1, 0.84, 0.42, "CENTER")
title:SetPoint("CENTER", bar, "CENTER", 0, 0)
title:SetText("Auction House")
local close = CreateFrame("Button", nil, bar, "UIPanelCloseButton")
close:SetPoint("RIGHT", bar, "RIGHT", 0, 0)
close:SetScript("OnClick", function()
	window:Hide()
end)

local tabButtons = {}
for i = 1, 2 do
	local index = i
	local b = PushButton(window, 86, 30, 15)
	b:SetPoint("TOPLEFT", window, "TOPLEFT", 14 + (i - 1) * 92, -48)
	b.label:SetText(TABS[i].name)
	b:SetScript("OnClick", function()
		if tab ~= index then
			tab = index
			status = ""
			PlaySound("igMainMenuOptionCheckBoxOn")
			ZeldaAuctionSearch:SetText("")
			Rebuild(true)
		end
	end)
	tabButtons[i] = b
end

-- the search box
local searchFrame = CreateFrame("Frame", nil, window)
searchFrame:SetPoint("TOPLEFT", window, "TOPLEFT", 212, -48)
searchFrame:SetWidth(470)
searchFrame:SetHeight(30)
Paint(searchFrame, 0.05, 0.043, 0.035, 1)
Edge(searchFrame, 0.34, 0.28, 0.17)
local search = CreateFrame("EditBox", "ZeldaAuctionSearch", searchFrame)
search:SetPoint("TOPLEFT", searchFrame, "TOPLEFT", 10, -2)
search:SetPoint("BOTTOMRIGHT", searchFrame, "BOTTOMRIGHT", -10, 2)
search:SetFont(FONT, 14)
search:SetTextColor(0.95, 0.9, 0.8)
search:SetAutoFocus(false)
search:SetMaxLetters(40)
local searchHint = Text(searchFrame, 14, 0.58, 0.53, 0.43)
searchHint:SetPoint("LEFT", searchFrame, "LEFT", 10, 0)
search:SetScript("OnEscapePressed", function()
	this:SetText("")
	this:ClearFocus()
end)
search:SetScript("OnEnterPressed", function()
	this:ClearFocus()
end)
search:SetScript("OnTextChanged", function()
	Rebuild(true)
end)

-- the box on the right: only what I can use / hide sold out
local check = CreateFrame("Button", nil, window)
check:SetWidth(190)
check:SetHeight(30)
check:SetPoint("TOPRIGHT", window, "TOPRIGHT", -14, -48)
local checkBox = CreateFrame("Frame", nil, check)
checkBox:SetWidth(18)
checkBox:SetHeight(18)
checkBox:SetPoint("LEFT", check, "LEFT", 6, 0)
Paint(checkBox, 0.05, 0.043, 0.035, 1)
Edge(checkBox, 0.66, 0.55, 0.3)
local checkMark = checkBox:CreateTexture(nil, "OVERLAY")
checkMark:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
checkMark:SetWidth(26)
checkMark:SetHeight(26)
checkMark:SetPoint("CENTER", checkBox, "CENTER", 0, 0)
local checkText = Text(check, 14, 0.91, 0.87, 0.78)
checkText:SetPoint("LEFT", checkBox, "RIGHT", 8, 0)
check:SetScript("OnClick", function()
	if tab == 1 then
		usable = not usable
	else
		hideSold = not hideSold
	end
	PlaySound("igMainMenuOptionCheckBoxOn")
	Rebuild(true)
end)

-- the categories
local BODY_H = 22 + ROWS * ROW_H + 2
local side = Panel(window, SIDE_W, BODY_H)
side:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -88)
local sideRows = {}
for i = 1, 19 do
	local b = CreateFrame("Button", nil, side)
	b:SetWidth(SIDE_W - 2)
	b:SetHeight(20)
	b:SetPoint("TOPLEFT", side, "TOPLEFT", 1, -10 - (i - 1) * 20)
	b.paint = Paint(b, 0.42, 0.12, 0.09, 1)
	b.label = Text(b, 13, 1, 1, 1)
	b:SetScript("OnClick", function()
		if this.cat then
			picked[tab] = this.cat
			status = ""
			PlaySound("igMainMenuOptionCheckBoxOn")
			search:SetText("")
			search:ClearFocus()
			Rebuild(true)
		end
	end)
	sideRows[i] = b
end

-- the list
local LIST_W = W - 28 - SIDE_W - DETAIL_W - 20
local list = Panel(window, LIST_W, BODY_H)
list:SetPoint("TOPLEFT", side, "TOPRIGHT", 10, 0)
list:EnableMouseWheel(1)
local X_VALUE, X_LEVEL, X_NAME = -196, -246, 48      -- the columns' middles from the right, the name from the left

local function Header(key, x, justify)
	local b = CreateFrame("Button", nil, list)
	b:SetHeight(21)
	b.label = Text(b, 12, 0.71, 0.64, 0.48, justify)
	if justify == "LEFT" then
		b:SetWidth(120)
		b:SetPoint("TOPLEFT", list, "TOPLEFT", x, -1)
		b.label:SetPoint("LEFT", b, "LEFT", 0, 0)
	elseif justify == "RIGHT" then
		b:SetWidth(100)
		b:SetPoint("TOPRIGHT", list, "TOPRIGHT", x, -1)
		b.label:SetPoint("RIGHT", b, "RIGHT", 0, 0)
	else
		b:SetWidth(50)
		b:SetPoint("TOP", list, "TOPRIGHT", x, -1)
		b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
	end
	b:SetScript("OnClick", function()
		if sortBy[tab] == key then
			sortUp[tab] = not sortUp[tab]
		else
			sortBy[tab] = key
			sortUp[tab] = key == "name"
		end
		PlaySound("igMainMenuOptionCheckBoxOn")
		Rebuild(true)
	end)
	return b
end
local headName = Header("name", X_NAME, "LEFT")
headName.label:SetText("Item")
local headLevel = Header("level", X_LEVEL, "CENTER")
headLevel.label:SetText("Level")
local headValue = Header("value", X_VALUE, "CENTER")
local headPrice = Header("price", -26, "RIGHT")
headPrice.label:SetText("Price")
local headStock = Text(list, 12, 0.71, 0.64, 0.48, "CENTER")
headStock:SetPoint("CENTER", list, "TOPRIGHT", X_VALUE - 10, -11)
headStock:SetText("Stock")

local rows = {}
for i = 1, ROWS do
	local r = CreateFrame("Button", nil, list)
	r:SetWidth(LIST_W - 20)
	r:SetHeight(ROW_H)
	r:SetPoint("TOPLEFT", list, "TOPLEFT", 1, -22 - (i - 1) * ROW_H)
	r.paint = Paint(r, 0.23, 0.18, 0.09, 1)
	r.edge = Edge(r, 0.82, 0.64, 0.29)
	local line = r:CreateTexture(nil, "BACKGROUND")
	line:SetTexture(0.16, 0.13, 0.1, 1)
	line:SetHeight(1)
	line:SetPoint("BOTTOMLEFT", r, "BOTTOMLEFT", 0, 0)
	line:SetPoint("BOTTOMRIGHT", r, "BOTTOMRIGHT", 0, 0)
	r.icon = Icon(r, 30)
	r.icon:SetPoint("LEFT", r, "LEFT", 8, 0)
	r.name = Text(r, 13, 1, 1, 1)
	r.name:SetPoint("LEFT", r, "LEFT", X_NAME - 1, 0)
	r.name:SetHeight(ROW_H - 4)
	r.level = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.level:SetPoint("CENTER", r, "RIGHT", X_LEVEL + 19, 0)
	r.value = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.value:SetPoint("CENTER", r, "RIGHT", X_VALUE + 19, 0)
	r.stock = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.stock:SetPoint("CENTER", r, "RIGHT", X_VALUE + 9, 0)
	r.back = Text(r, 13, 0.55, 0.52, 0.44, "RIGHT")
	r.back:SetPoint("RIGHT", r, "RIGHT", -8, 0)
	r.money = Money(r, 13)
	r:SetScript("OnClick", function()
		if this.thing then
			PlaySound("igMainMenuOptionCheckBoxOn")
			search:ClearFocus()
			status = ""
			Look(this.thing)
		end
	end)
	rows[i] = r
end

local empty = Text(list, 14, 0.58, 0.53, 0.43, "CENTER")
empty:SetWidth(LIST_W - 60)
empty:SetPoint("CENTER", list, "CENTER", 0, 0)

local slider = CreateFrame("Slider", nil, list)
slider:SetOrientation("VERTICAL")
slider:SetWidth(14)
slider:SetPoint("TOPRIGHT", list, "TOPRIGHT", -3, -26)
slider:SetPoint("BOTTOMRIGHT", list, "BOTTOMRIGHT", -3, 4)
Paint(slider, 0.05, 0.043, 0.035, 1)
slider:SetThumbTexture(0.55, 0.44, 0.23, 1)
local knob = slider:GetThumbTexture()
knob:SetWidth(12)
knob:SetHeight(44)
slider:SetMinMaxValues(0, 1)
slider:SetValueStep(1)
slider:SetValue(0)
slider:SetScript("OnValueChanged", function()
	local at = math.floor(this:GetValue() + 0.5)
	if at ~= offset then
		offset = at
		Refresh()
	end
end)
local function Wheel(delta)
	local top = math.max(0, table.getn(shown) - ROWS)
	slider:SetValue(math.max(0, math.min(top, offset - delta * 3)))
end
list:SetScript("OnMouseWheel", function()
	Wheel(arg1)
end)

-- the panel on the right
local detail = Panel(window, DETAIL_W, BODY_H)
detail:SetPoint("TOPLEFT", list, "TOPRIGHT", 10, 0)
local bigIcon = Icon(detail, 46)
bigIcon:SetPoint("TOPLEFT", detail, "TOPLEFT", 12, -12)
bigIcon:EnableMouse(1)
bigIcon:SetScript("OnEnter", function()
	if selected then
		GameTooltip:SetOwner(this, "ANCHOR_LEFT")
		GameTooltip:SetHyperlink("item:" .. selected.entry .. ":0:0:0")
		GameTooltip:Show()
	end
end)
bigIcon:SetScript("OnLeave", function()
	GameTooltip:Hide()
end)
local bigName = Text(detail, 15, 1, 1, 1)
bigName:SetWidth(DETAIL_W - 80)
bigName:SetPoint("TOPLEFT", bigIcon, "TOPRIGHT", 10, 0)
local bigKind = Text(detail, 12, 0.71, 0.64, 0.48)
bigKind:SetWidth(DETAIL_W - 80)
bigKind:SetPoint("TOPLEFT", bigName, "BOTTOMLEFT", 0, -3)

-- its lines scroll with the mouse wheel when they are many
local LINES_W = DETAIL_W - 24
local scroll = CreateFrame("ScrollFrame", nil, detail)
scroll:SetPoint("TOPLEFT", detail, "TOPLEFT", 12, -70)
scroll:SetWidth(LINES_W)
scroll:SetHeight(BODY_H - 70 - 116)
scroll:EnableMouseWheel(1)
local lines = CreateFrame("Frame", nil, scroll)
lines:SetWidth(LINES_W)
lines:SetHeight(10)
scroll:SetScrollChild(lines)
scroll:SetScript("OnMouseWheel", function()
	local top = math.max(0, lines:GetHeight() - scroll:GetHeight())
	scroll:SetVerticalScroll(math.max(0, math.min(top, scroll:GetVerticalScroll() - arg1 * 24)))
end)
local lineTexts = {}
local KIND = {
	t = { 13, 0.91, 0.87, 0.78 }, h = { 13, 0.82, 0.64, 0.29 }, g = { 13, 0.37, 0.83, 0.37 },
	r = { 13, 1, 0.4, 0.35 }, n = { 13, 0.58, 0.53, 0.43 }, e = { 12, 0.37, 0.83, 0.37 },
}

local note = Text(detail, 12, 0.85, 0.78, 0.61)
note:SetWidth(DETAIL_W - 24)
note:SetPoint("BOTTOMLEFT", detail, "BOTTOMLEFT", 12, 78)
local bigMoney = Money(detail, 16)
local buy = PushButton(detail, DETAIL_W - 24, 34, 15)
buy:SetPoint("BOTTOM", detail, "BOTTOM", 0, 12)

local footText = Text(window, 13, 0.71, 0.64, 0.48)
footText:SetPoint("BOTTOMLEFT", window, "BOTTOMLEFT", 18, 16)
local footMoney = Money(window, 14)
local footLabel = Text(window, 13, 0.71, 0.64, 0.48, "RIGHT")
footLabel:SetText("Your money")

-- ------------------------------------------------------------------ the numbers
-- the real seconds until a sold-out thing is back (0: for sale)
local function Left(thing)
	return math.max(0, thing.back - GetTime())
end

local function BackText(thing)
	local hours = math.ceil(Left(thing) * 24 / daySeconds)
	return hours <= 1 and "Back in 1 hour" or "Back in " .. hours .. " hours"
end

local function Searching()
	return string.len(search:GetText() or "") > 0
end

Rebuild = function(top)
	local wanted = string.lower(search:GetText() or "")
	local level = UnitLevel("player") or 60
	shown, above = {}, 0
	for i = 1, table.getn(things) do
		local t = things[i]
		local ok = (t.cat < GOODS) == (tab == 1)
		if ok and wanted ~= "" then
			ok = string.find(string.lower(t.name), wanted, 1, true) ~= nil
		elseif ok then
			ok = t.cat == picked[tab]
		end
		-- a search finds everything, its level in red when it is too high (user, 2026-12-26: "there is not Teebu's
		-- Blazing Longsword" - level 60, hidden by the box)
		if ok and tab == 1 and usable and wanted == "" and t.level > level then
			ok = false
			above = above + 1
		end
		if ok and tab == 2 and hideSold and Left(t) > 0 then
			ok = false
		end
		if ok then
			table.insert(shown, t)
		end
	end
	local key, up = sortBy[tab], sortUp[tab]
	table.sort(shown, function(a, b)
		if a[key] ~= b[key] then
			if up then
				return a[key] < b[key]
			end
			return a[key] > b[key]
		end
		if a.name ~= b.name then
			return a.name < b.name
		end
		return a.entry < b.entry
	end)
	local most = math.max(0, table.getn(shown) - ROWS)
	offset = top and 0 or math.min(offset, most)
	slider:SetMinMaxValues(0, most)
	slider:SetValue(offset)
	if most > 0 then
		slider:Show()
	else
		slider:Hide()
	end
	-- the panel shows something from this list
	local there = false
	for i = 1, table.getn(shown) do
		there = there or shown[i] == selected
	end
	if not there then
		Look(shown[1])
	else
		Refresh()
	end
end

local waiting = false                  -- a picture on screen has not come from the server yet

Refresh = function()
	waiting = false
	for i = 1, 2 do
		tabButtons[i].Look(i == tab)
	end
	-- the categories
	local n = 0
	for g = 1, 3 do
		local group = TABS[tab].groups[g]
		n = n + 1
		local b = sideRows[n]
		b.cat = nil
		b.paint:Hide()
		b.label:ClearAllPoints()
		b.label:SetPoint("LEFT", b, "LEFT", 10, 0)
		b.label:SetTextColor(0.82, 0.64, 0.29)
		b.label:SetText(group[1])
		b:Show()
		for c = 1, table.getn(group[2]) do
			n = n + 1
			b = sideRows[n]
			b.cat = group[2][c][1]
			b.label:ClearAllPoints()
			b.label:SetPoint("LEFT", b, "LEFT", 22, 0)
			b.label:SetText(group[2][c][2])
			if b.cat == picked[tab] and not Searching() then
				b.paint:Show()
				b.label:SetTextColor(1, 0.89, 0.6)
			else
				b.paint:Hide()
				b.label:SetTextColor(0.91, 0.87, 0.78)
			end
			b:Show()
		end
	end
	for i = n + 1, table.getn(sideRows) do
		sideRows[i]:Hide()
	end
	-- the search box and the check box
	searchHint:SetText(tab == 1 and "Search gear" or "Search goods")
	if Searching() then
		searchHint:Hide()
	else
		searchHint:Show()
	end
	checkText:SetText(tab == 1 and "Only what I can use" or "Hide sold out")
	if (tab == 1 and usable) or (tab == 2 and hideSold) then
		checkMark:Show()
	else
		checkMark:Hide()
	end
	-- the list's columns
	local cat = picked[tab]
	local value = nil
	if tab == 1 and not Searching() then
		value = cat <= 3 and "DPS" or cat <= 13 and "Armor" or nil
	end
	if tab == 1 then
		headLevel:Show()
		headStock:Hide()
	else
		headLevel:Hide()
		headStock:Show()
	end
	if value then
		headValue.label:SetText(value)
		headValue:Show()
	else
		headValue:Hide()
	end
	local level = UnitLevel("player") or 60
	for i = 1, ROWS do
		local r, t = rows[i], shown[offset + i]
		r.thing = t
		if t then
			local out = Left(t) > 0
			if t == selected then
				r.paint:Show()
				for e = 1, 4 do r.edge[e]:Show() end
			else
				r.paint:Hide()
				for e = 1, 4 do r.edge[e]:Hide() end
			end
			waiting = not SetIcon(r.icon, t, out) or waiting
			r.name:SetText(t.name)
			r.name:SetWidth(LIST_W - 20 - X_NAME + (tab == 1 and X_LEVEL or X_VALUE - 36) + 19 - 14)
			if out then
				r.name:SetTextColor(0.55, 0.52, 0.44)
			else
				r.name:SetTextColor(QualityColour(t.quality))
			end
			if tab == 1 then
				r.level:SetText(t.level > 0 and t.level or "")
				if t.level > level then
					r.level:SetTextColor(1, 0.35, 0.3)
				else
					r.level:SetTextColor(0.91, 0.87, 0.78)
				end
				r.stock:SetText("")
			else
				r.level:SetText("")
				r.stock:SetText(out and "Sold out" or t.pack > 1 and "Pack of " .. t.pack or "One")
				if out then
					r.stock:SetTextColor(0.55, 0.52, 0.44)
				else
					r.stock:SetTextColor(0.91, 0.87, 0.78)
				end
			end
			if value == "DPS" then
				r.value:SetText(string.format("%.1f", t.value / 10))
			elseif value then
				r.value:SetText(t.value)
			else
				r.value:SetText("")
			end
			if out then
				HideMoney(r.money)
				r.back:SetText(BackText(t))
			else
				r.back:SetText("")
				SetMoney(r.money, t.price, r, "RIGHT", -8, 0)
			end
			r:Show()
		else
			r:Hide()
		end
	end
	if table.getn(shown) == 0 then
		empty:SetText(table.getn(things) == 0 and "The auctioneer is getting the list..." or
			Searching() and "Nothing here has that name." or
			tab == 1 and usable and "Nothing here you can use yet." or "Nothing for sale here right now.")
		empty:Show()
	else
		empty:Hide()
	end
	-- the panel
	if selected then
		local out = Left(selected) > 0
		local gear = selected.cat < GOODS
		waiting = not SetIcon(bigIcon, selected, out) or waiting
		bigIcon:Show()
		bigName:SetText(selected.name)
		bigName:SetTextColor(QualityColour(selected.quality))
		if gear then
			note:SetText("Only one. Once bought, it never comes back for this hero.")
		elseif out then
			note:SetText("Sold out. " .. BackText(selected) .. ".")
		else
			note:SetText("After you buy it, a new one comes in 24 game hours.")
		end
		SetMoney(bigMoney, selected.price, detail, "BOTTOM", 0, 62, true)
		buy.label:SetText(out and "Sold out" or confirm and "Click again to buy" or selected.pack > 1 and "Buy pack" or "Buy")
		buy.Look(not out and GetMoney() >= selected.price)
		buy:Show()
	else
		bigIcon:Hide()
		bigName:SetText("")
		bigKind:SetText("")
		note:SetText("")
		HideMoney(bigMoney)
		buy:Hide()
	end
	-- the foot
	if status == "" and above > 0 then
		footText:SetText(above .. " more here " .. (above == 1 and "needs" or "need") .. " a higher level. Uncheck the box to see " .. (above == 1 and "it." or "them."))
		footText:SetTextColor(0.71, 0.64, 0.48)
	elseif statusBad then
		footText:SetText(status)
		footText:SetTextColor(1, 0.4, 0.35)
	else
		footText:SetText(status)
		footText:SetTextColor(0.37, 0.83, 0.37)
	end
	SetMoney(footMoney, GetMoney(), window, "BOTTOMRIGHT", -18, 22)
	local first = footMoney.num[1]
	if not first:IsShown() then
		first = footMoney.num[2]:IsShown() and footMoney.num[2] or footMoney.num[3]
	end
	footLabel:ClearAllPoints()
	footLabel:SetPoint("RIGHT", first, "LEFT", -10, 0)
end

-- ------------------------------------------------------------------ the panel's lines
local function ShowLines(list)
	local y = 0
	for i = 1, math.max(table.getn(list), table.getn(lineTexts)) do
		local l = list[i]
		if l and not lineTexts[i] then
			lineTexts[i] = Text(lines, 13, 1, 1, 1)
			lineTexts[i]:SetWidth(LINES_W)
		end
		if l then
			local kind = KIND[l[1]] or KIND.t
			local f = lineTexts[i]
			f:SetFont(FONT, kind[1])
			f:SetTextColor(kind[2], kind[3], kind[4])
			f:SetText(l[2])
			if l[1] == "h" then
				y = y + 9
			end
			f:ClearAllPoints()
			f:SetPoint("TOPLEFT", lines, "TOPLEFT", 0, -y)
			f:Show()
			y = y + f:GetHeight() + 3
		else
			lineTexts[i]:Hide()
		end
	end
	lines:SetHeight(math.max(1, y))
	scroll:SetVerticalScroll(0)
end

-- the green effects ("Equip:", "Use:", "Chance on hit:") come from the item's own tooltip
local scan = CreateFrame("GameTooltip", "ZeldaAuctionScan", nil, "GameTooltipTemplate")
local function Effects(entry)
	local found = {}
	scan:SetOwner(UIParent, "ANCHOR_NONE")
	scan:ClearLines()
	scan:SetHyperlink("item:" .. entry .. ":0:0:0")
	for i = 2, scan:NumLines() do
		local f = getglobal("ZeldaAuctionScanTextLeft" .. i)
		local text = f and f:GetText()
		if text and (string.find(text, "^Equip:") or string.find(text, "^Use:") or string.find(text, "^Chance on hit:")) then
			table.insert(found, { "e", text })
		end
	end
	scan:Hide()
	return found
end

local detailLines = nil                -- what the server said about the selected thing
local function ShowDetail()
	if not detailLines or not selected then
		ShowLines({})
		return
	end
	local out, effects, placed = {}, {}, false
	if selected.cat < GOODS or selected.cat == 31 then
		effects = Effects(selected.entry)
	end
	for i = 1, table.getn(detailLines) do
		local l = detailLines[i]
		if l[1] == "s" then
			bigKind:SetText(l[2])
		else
			if l[1] == "h" and not placed then
				placed = true
				for e = 1, table.getn(effects) do
					table.insert(out, effects[e])
				end
			end
			table.insert(out, l)
		end
	end
	ShowLines(out)
end

Look = function(thing)
	selected = thing
	confirm = false
	detailLines = nil
	bigKind:SetText("")
	ShowDetail()
	if thing then
		SendChatMessage(".zauction look " .. thing.entry, "SAY")
	end
	Refresh()
end

buy:SetScript("OnClick", function()
	if not selected or Left(selected) > 0 or (askedAt and GetTime() - askedAt < 3) then
		return
	end
	if GetMoney() < selected.price then
		status, statusBad = "You don't have enough money.", true
		Refresh()
		return
	end
	if selected.cat < GOODS and not confirm then
		confirm = true
		Refresh()
		return
	end
	confirm = false
	askedAt = GetTime()
	SendChatMessage(".zauction buy " .. selected.entry, "SAY")
	Refresh()
end)

-- ------------------------------------------------------------------ what the server says
local function Split(text, mark)
	local out = {}
	local from = 1
	while true do
		local at = string.find(text, mark, from, true)
		if not at then
			table.insert(out, string.sub(text, from))
			return out
		end
		table.insert(out, string.sub(text, from, at - 1))
		from = at + 1
	end
end

local function Hear(line)
	local kind, body = string.sub(line, 10, 10), string.sub(line, 12)
	if kind == "B" then
		incoming = {}
		daySeconds = math.max(1, tonumber(body) or 3600)
	elseif kind == "L" and incoming then
		local list = Split(body, "~")
		for i = 1, table.getn(list) do
			local f = Split(list[i], "^")
			if table.getn(f) == 10 then
				table.insert(incoming, { entry = tonumber(f[1]), cat = tonumber(f[2]), quality = tonumber(f[3]), level = tonumber(f[4]),
					value = tonumber(f[5]), price = tonumber(f[6]), pack = tonumber(f[7]), back = GetTime() + tonumber(f[8]), name = f[10] })
			end
		end
	elseif kind == "E" and incoming then
		things = incoming
		incoming = nil
		selected = nil
		Rebuild(true)
	elseif kind == "D" then
		local f = Split(body, "^")
		if selected and tonumber(f[1]) == selected.entry then
			detailLines = {}
			for i = 2, table.getn(f) do
				table.insert(detailLines, { string.sub(f[i], 1, 1), string.sub(f[i], 2) })
			end
			ShowDetail()
		end
	elseif kind == "O" then
		askedAt = nil
		local f = Split(body, "^")
		local entry, left = tonumber(f[1]), tonumber(f[2])
		PlaySound("LOOTWINDOWCOINSOUND")
		for i = 1, table.getn(things) do
			local t = things[i]
			if t.entry == entry then
				status, statusBad = t.name .. " is yours.", false
				if left < 0 then
					table.remove(things, i)
				else
					t.back = GetTime() + left
				end
				break
			end
		end
		-- the panel stays on what he bought (its count, "sold out"); when that is gone, on the one below it
		local was, at = selected, 1
		for i = 1, table.getn(shown) do
			if shown[i] == was then
				at = i
			end
		end
		Rebuild(false)
		if selected == was then
			Look(selected)
		else
			Look(shown[math.min(at, table.getn(shown))])
		end
	elseif kind == "X" then
		askedAt = nil
		status, statusBad = body, true
		Refresh()
	end
end

local origChatFrameOnEvent = ChatFrame_OnEvent
ChatFrame_OnEvent = function(event)
	if event == "CHAT_MSG_SYSTEM" and arg1 and string.sub(arg1, 1, 9) == "ZAUCTION:" then
		return
	end
	origChatFrameOnEvent(event)
end

window:RegisterEvent("CHAT_MSG_SYSTEM")
window:RegisterEvent("PLAYER_MONEY")
window:SetScript("OnEvent", function()
	if event == "CHAT_MSG_SYSTEM" then
		if arg1 and string.sub(arg1, 1, 9) == "ZAUCTION:" and window:IsVisible() then
			Hear(arg1)
		end
	elseif window:IsVisible() then
		Refresh()
	end
end)

window:SetScript("OnShow", function()
	things, selected, incoming, confirm, askedAt = {}, nil, nil, false, nil
	status, statusBad = "", false
	detailLines = nil
	search:SetText("")
	Rebuild(true)
	PlaySound("AuctionWindowOpen")
	SendChatMessage(".zauction list", "SAY")
end)
window:SetScript("OnHide", function()
	search:ClearFocus()
	GameTooltip:Hide()
	PlaySound("AuctionWindowClose")
	CloseAuctionHouse()
end)

-- the hours tick down, and pictures the server was still sending come in
local sinceTick = 0
window:SetScript("OnUpdate", function()
	sinceTick = sinceTick + arg1
	if sinceTick < (waiting and 0.25 or 1) then
		return
	end
	sinceTick = 0
	local pictures = waiting
	Refresh()
	if pictures and not waiting then
		ShowDetail()                   -- the effects too, now that the client knows the item
	end
end)

-- ------------------------------------------------------------------ in place of the stock window
function AuctionFrame_LoadUI()
end

function AuctionFrame_Show()
	if GossipFrame and GossipFrame:IsVisible() then
		HideUIPanel(GossipFrame)
	end
	window:Show()
end

function AuctionFrame_Hide()
	window:Hide()
end
