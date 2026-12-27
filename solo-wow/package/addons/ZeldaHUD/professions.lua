-- Zelda HUD: the profession trainer's window (2026-12-27, the approved pictures professions_trainer_concept.png). The
-- trainer makes the things: Make lists what the hero knows and has the skill for, Learn what the trainer teaches (at any
-- skill), Missing recipes what is still to be found, who has it and where - with a pin on the world map.
-- The server is ZeldaProfessions.cpp: ".zprof ..." and hidden "ZPROF:" lines (their shapes are written there).

local Text, Panel, Paint, Edge, EdgeColour, PushButton, Icon, Money, SetMoney, HideMoney, QualityColour =
	ZeldaUI.Text, ZeldaUI.Panel, ZeldaUI.Paint, ZeldaUI.Edge, ZeldaUI.EdgeColour, ZeldaUI.PushButton, ZeldaUI.Icon,
	ZeldaUI.Money, ZeldaUI.SetMoney, ZeldaUI.HideMoney, ZeldaUI.QualityColour
local FONT, UNKNOWN = ZeldaUI.FONT, ZeldaUI.UNKNOWN
local ENCHANT_ICON = "Interface\\Icons\\Trade_Engraving"

local W, H = 900, 552
local ROWS, ROW_H = 11, 36
local SIDE_W, DETAIL_W = 152, 236
local BODY_H = 22 + ROWS * ROW_H + 2
local DUST = 100                       -- the category that disenchants what is in the bags

-- the categories: the numbers are build_professions.py's
local GROUPS = {
	{ "Weapons", { { 1, "One-handed" }, { 2, "Two-handed" }, { 3, "Bows and guns" } } },
	{ "Armor", { { 5, "Head" }, { 6, "Shoulders" }, { 7, "Chest" }, { 8, "Wrists" }, { 9, "Hands" }, { 10, "Waist" },
		{ 11, "Legs" }, { 12, "Feet" }, { 13, "Cloaks" }, { 4, "Shields" } } },
	{ "Jewelry", { { 14, "Necklaces" }, { 15, "Rings" }, { 16, "Trinkets" } } },
	{ "Enchantments", { { 60, "Weapon" }, { 61, "Two-handed" }, { 62, "Shield" }, { 63, "Chest" }, { 64, "Bracers" },
		{ 65, "Gloves" }, { 66, "Cloak" }, { 67, "Boots" } } },
	{ "Other", { { 44, "Potions" }, { 45, "Elixirs" }, { 46, "Flasks" }, { 47, "Oils and essences" }, { 40, "Sharpening stones" },
		{ 41, "Spikes and buckles" }, { 42, "Rods" }, { 48, "Bombs" }, { 49, "Gadgets" }, { 50, "Scopes" }, { 51, "Ammunition" },
		{ 52, "Fireworks" }, { 53, "Bags" }, { 54, "Shirts" }, { 55, "Armor kits" }, { 56, "Quivers" }, { 68, "Wands and oils" },
		{ 70, "Food" }, { 72, "Drinks" }, { 80, "Bandages" }, { 81, "Antidotes" }, { 90, "Bars" }, { 43, "Parts" },
		{ DUST, "Disenchant" } } },
}
local TIERS = {
	{ 226, "Artisan: level 35, skill 225 to 300" }, { 151, "Expert: level 20, skill 150 to 225" },
	{ 76, "Journeyman: level 10, skill 75 to 150" }, { 0, "Apprentice: skill 1 to 75" },
}
local TABS = { "Make", "Learn", "Missing recipes" }

local skill, skillName, value, limit = 0, "", 0, 75
local recipes, incoming = {}, nil
local have = {}                        -- material -> how many he has
local dust = {}                        -- what in the bags can be disenchanted
local tab, cat = 1, nil
local shown, offset, selected = {}, 0, nil
local count = 1
local onlyNow = { false, false, false }  -- the box of each tab
local working = nil                    -- { spell, left, from, to }: the trainer at work
local status, statusBad = "", false
local tooHard = 0
local detailLines = nil
local confirm = nil
local waiting = false
local atShop = false                   -- with the dungeon goblin: his shop is a button away
local Refresh, Rebuild, Look
local ui = {}                          -- the window's parts (a function may only reach 60 names outside it)

-- ------------------------------------------------------------------ numbers
local function CanMake(r)
	local n = nil
	for i = 1, table.getn(r.mats) do
		local m = r.mats[i]
		local times = math.floor((have[m[1]] or 0) / m[2])
		if not n or times < n then
			n = times
		end
	end
	return n or 0
end

local function Tier(need)
	for i = 1, 4 do
		if need >= TIERS[i][1] then
			return i
		end
	end
	return 4
end

local function InTab(r, t)
	if t == 1 then
		return r.known
	elseif t == 2 then
		return not r.known and r.how <= 1
	end
	return not r.known and r.how >= 2
end

-- ------------------------------------------------------------------ the window
local window = CreateFrame("Frame", "ZeldaProfessionFrame", UIParent)
window:SetWidth(W)
window:SetHeight(H)
window:SetPoint("CENTER", UIParent, "CENTER", 0, 30)
window:SetFrameStrata("HIGH")
window:SetToplevel(1)
window:EnableMouse(1)
Paint(window, 0.105, 0.09, 0.075, 1)
Edge(window, 0.55, 0.44, 0.23, 3)
window:Hide()
tinsert(UISpecialFrames, "ZeldaProfessionFrame")

local bar = CreateFrame("Frame", nil, window)
bar:SetPoint("TOPLEFT", window, "TOPLEFT", 3, -3)
bar:SetPoint("TOPRIGHT", window, "TOPRIGHT", -3, -3)
bar:SetHeight(36)
Paint(bar, 0.23, 0.18, 0.1, 1)
ui.title = Text(bar, 18, 1, 0.84, 0.42, "CENTER")
ui.title:SetPoint("CENTER", bar, "CENTER", 0, 0)
local close = CreateFrame("Button", nil, bar, "UIPanelCloseButton")
close:SetPoint("RIGHT", bar, "RIGHT", 0, 0)
close:SetScript("OnClick", function()
	window:Hide()
end)

local tabButtons = {}
local tabX = 14
for i = 1, 3 do
	local index = i
	local b = PushButton(window, i == 3 and 146 or 80, 30, 15)
	b:SetPoint("TOPLEFT", window, "TOPLEFT", tabX, -48)
	tabX = tabX + (i == 3 and 152 or 86)
	b.label:SetText(TABS[i])
	b:SetScript("OnClick", function()
		if tab ~= index then
			tab = index
			status = ""
			PlaySound("igMainMenuOptionCheckBoxOn")
			Rebuild(true)
		end
	end)
	tabButtons[i] = b
end

-- the skill
ui.meter = CreateFrame("Frame", nil, window)
ui.meter:SetWidth(210)
ui.meter:SetHeight(20)
ui.meter:SetPoint("TOPLEFT", window, "TOPLEFT", tabX + 8, -53)
Paint(ui.meter, 0.05, 0.043, 0.035, 1)
ui.meterFill = ui.meter:CreateTexture(nil, "ARTWORK")
ui.meterFill:SetTexture(0.43, 0.31, 0.09, 1)
ui.meterFill:SetPoint("TOPLEFT", ui.meter, "TOPLEFT", 0, 0)
ui.meterFill:SetPoint("BOTTOMLEFT", ui.meter, "BOTTOMLEFT", 0, 0)
Edge(ui.meter, 0.55, 0.44, 0.23)
ui.meterText = Text(ui.meter, 12, 0.95, 0.9, 0.8, "CENTER")
ui.meterText:SetPoint("CENTER", ui.meter, "CENTER", 0, 0)

-- back to the goblin's shop
ui.shop = PushButton(bar, 110, 26, 13)
ui.shop:SetPoint("LEFT", bar, "LEFT", 6, 0)
ui.shop.label:SetText("< His shop")
ui.shop.Look(true)
ui.shop:SetScript("OnClick", function()
	PlaySound("igMainMenuOptionCheckBoxOn")
	SendChatMessage(".zprof shop", "SAY")
end)

-- the box
ui.check = CreateFrame("Button", nil, window)
ui.check:SetWidth(216)
ui.check:SetHeight(30)
ui.check:SetPoint("TOPRIGHT", window, "TOPRIGHT", -14, -48)
ui.checkBox = CreateFrame("Frame", nil, ui.check)
ui.checkBox:SetWidth(18)
ui.checkBox:SetHeight(18)
ui.checkBox:SetPoint("LEFT", ui.check, "LEFT", 6, 0)
Paint(ui.checkBox, 0.05, 0.043, 0.035, 1)
Edge(ui.checkBox, 0.66, 0.55, 0.3)
ui.checkMark = ui.checkBox:CreateTexture(nil, "OVERLAY")
ui.checkMark:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
ui.checkMark:SetWidth(26)
ui.checkMark:SetHeight(26)
ui.checkMark:SetPoint("CENTER", ui.checkBox, "CENTER", 0, 0)
ui.checkText = Text(ui.check, 14, 0.91, 0.87, 0.78)
ui.checkText:SetPoint("LEFT", ui.checkBox, "RIGHT", 8, 0)
ui.check:SetScript("OnClick", function()
	onlyNow[tab] = not onlyNow[tab]
	PlaySound("igMainMenuOptionCheckBoxOn")
	Rebuild(true)
end)

-- the categories
local side = Panel(window, SIDE_W, BODY_H)
side:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -88)
local sideRows = {}
for i = 1, 20 do
	local b = CreateFrame("Button", nil, side)
	b:SetWidth(SIDE_W - 2)
	b:SetHeight(20)
	b:SetPoint("TOPLEFT", side, "TOPLEFT", 1, -9 - (i - 1) * 20)
	b.paint = Paint(b, 0.42, 0.12, 0.09, 1)
	b.label = Text(b, 13, 1, 1, 1)
	b:SetScript("OnClick", function()
		if this.cat then
			cat = this.cat
			status = ""
			PlaySound("igMainMenuOptionCheckBoxOn")
			if cat == DUST then
				SendChatMessage(".zprof bag", "SAY")
			end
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
local X_LEVEL, X_SKILL, X_NAME = -222, -172, 46
local function Head(text, point, x, justify)
	local f = Text(list, 12, 0.71, 0.64, 0.48, justify)
	f:SetPoint(point, list, point == "LEFT" and "TOPLEFT" or "TOPRIGHT", x, -11)
	f:SetText(text)
	return f
end
Head("Item", "LEFT", X_NAME, "LEFT")
ui.headLevel = Head("Level", "CENTER", X_LEVEL, "CENTER")
ui.headSkill = Head("Skill", "CENTER", X_SKILL, "CENTER")
ui.headLast = Head("", "RIGHT", -28, "RIGHT")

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
	r.icon = Icon(r, 28)
	r.icon:SetPoint("LEFT", r, "LEFT", 8, 0)
	r.head = Text(r, 13, 0.82, 0.64, 0.29)
	r.head:SetPoint("LEFT", r, "LEFT", 10, 0)
	r.name = Text(r, 13, 1, 1, 1)
	r.name:SetPoint("LEFT", r, "LEFT", X_NAME - 1, 0)
	r.name:SetHeight(ROW_H - 4)
	r.level = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.level:SetPoint("CENTER", r, "RIGHT", X_LEVEL + 19, 0)
	r.need = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.need:SetPoint("CENTER", r, "RIGHT", X_SKILL + 19, 0)
	r.last = Text(r, 13, 0.91, 0.87, 0.78, "RIGHT")
	r.last:SetPoint("RIGHT", r, "RIGHT", -8, 0)
	r.who = Text(r, 12, 0.91, 0.87, 0.78, "RIGHT")
	r.who:SetPoint("RIGHT", r, "RIGHT", -8, 7)
	r.place = Text(r, 11, 0.71, 0.64, 0.48, "RIGHT")
	r.place:SetPoint("RIGHT", r, "RIGHT", -8, -8)
	r.money = Money(r, 13)
	r:SetScript("OnClick", function()
		if this.thing and not this.thing.header then
			PlaySound("igMainMenuOptionCheckBoxOn")
			status = ""
			Look(this.thing)
		end
	end)
	rows[i] = r
end
ui.empty = Text(list, 14, 0.58, 0.53, 0.43, "CENTER")
ui.empty:SetWidth(LIST_W - 60)
ui.empty:SetPoint("CENTER", list, "CENTER", 0, 0)

ui.slider = CreateFrame("Slider", nil, list)
ui.slider:SetOrientation("VERTICAL")
ui.slider:SetWidth(14)
ui.slider:SetPoint("TOPRIGHT", list, "TOPRIGHT", -3, -26)
ui.slider:SetPoint("BOTTOMRIGHT", list, "BOTTOMRIGHT", -3, 4)
Paint(ui.slider, 0.05, 0.043, 0.035, 1)
ui.slider:SetThumbTexture(0.55, 0.44, 0.23, 1)
local knob = ui.slider:GetThumbTexture()
knob:SetWidth(12)
knob:SetHeight(44)
ui.slider:SetMinMaxValues(0, 1)
ui.slider:SetValueStep(1)
ui.slider:SetValue(0)
ui.slider:SetScript("OnValueChanged", function()
	local at = math.floor(this:GetValue() + 0.5)
	if at ~= offset then
		offset = at
		Refresh()
	end
end)
list:SetScript("OnMouseWheel", function()
	ui.slider:SetValue(math.max(0, math.min(math.max(0, table.getn(shown) - ROWS), offset - arg1 * 3)))
end)

-- the panel on the right
local detail = Panel(window, DETAIL_W, BODY_H)
detail:SetPoint("TOPLEFT", list, "TOPRIGHT", 10, 0)
ui.bigIcon = Icon(detail, 46)
ui.bigIcon:SetPoint("TOPLEFT", detail, "TOPLEFT", 12, -12)
ui.bigIcon:EnableMouse(1)
ui.bigIcon:SetScript("OnEnter", function()
	if selected and selected.item > 0 then
		GameTooltip:SetOwner(this, "ANCHOR_LEFT")
		GameTooltip:SetHyperlink("item:" .. selected.item .. ":0:0:0")
		GameTooltip:Show()
	end
end)
ui.bigIcon:SetScript("OnLeave", function()
	GameTooltip:Hide()
end)
ui.bigName = Text(detail, 15, 1, 1, 1)
ui.bigName:SetWidth(DETAIL_W - 80)
ui.bigName:SetPoint("TOPLEFT", ui.bigIcon, "TOPRIGHT", 10, 0)
ui.bigKind = Text(detail, 12, 0.71, 0.64, 0.48)
ui.bigKind:SetWidth(DETAIL_W - 80)
ui.bigKind:SetPoint("TOPLEFT", ui.bigName, "BOTTOMLEFT", 0, -3)

local LINES_W = DETAIL_W - 24
local scroll = CreateFrame("ScrollFrame", nil, detail)
scroll:SetPoint("TOPLEFT", detail, "TOPLEFT", 12, -70)
scroll:SetWidth(LINES_W)
scroll:SetHeight(BODY_H - 70 - 92)
scroll:EnableMouseWheel(1)
local lines = CreateFrame("Frame", nil, scroll)
lines:SetWidth(LINES_W)
lines:SetHeight(10)
scroll:SetScrollChild(lines)
scroll:SetScript("OnMouseWheel", function()
	local top = math.max(0, lines:GetHeight() - scroll:GetHeight())
	scroll:SetVerticalScroll(math.max(0, math.min(top, scroll:GetVerticalScroll() - arg1 * 24)))
end)
local lineTexts, matRows = {}, {}
local KIND = {
	t = { 13, 0.91, 0.87, 0.78 }, h = { 13, 0.82, 0.64, 0.29 }, g = { 13, 0.37, 0.83, 0.37 },
	r = { 13, 1, 0.4, 0.35 }, n = { 13, 0.58, 0.53, 0.43 },
}

-- the buttons under it: how many, the work's bar, and one or two red buttons
ui.less = PushButton(detail, 30, 24, 15)
ui.less.label:SetText("-")
ui.less:SetPoint("BOTTOMLEFT", detail, "BOTTOMLEFT", 40, 54)
ui.howMany = CreateFrame("Frame", nil, detail)
ui.howMany:SetWidth(46)
ui.howMany:SetHeight(24)
ui.howMany:SetPoint("LEFT", ui.less, "RIGHT", 6, 0)
Paint(ui.howMany, 0.05, 0.043, 0.035, 1)
Edge(ui.howMany, 0.34, 0.28, 0.17)
ui.howManyText = Text(ui.howMany, 14, 0.95, 0.9, 0.8, "CENTER")
ui.howManyText:SetPoint("CENTER", ui.howMany, "CENTER", 0, 0)
ui.more = PushButton(detail, 30, 24, 15)
ui.more.label:SetText("+")
ui.more:SetPoint("LEFT", ui.howMany, "RIGHT", 6, 0)
ui.all = PushButton(detail, 40, 24, 13)
ui.all.label:SetText("All")
ui.all:SetPoint("LEFT", ui.more, "RIGHT", 6, 0)
ui.workBar = CreateFrame("Frame", nil, detail)
ui.workBar:SetWidth(DETAIL_W - 24)
ui.workBar:SetHeight(20)
ui.workBar:SetPoint("BOTTOM", detail, "BOTTOM", 0, 56)
Paint(ui.workBar, 0.05, 0.043, 0.035, 1)
ui.workFill = ui.workBar:CreateTexture(nil, "ARTWORK")
ui.workFill:SetTexture(0.55, 0.2, 0.1, 1)
ui.workFill:SetPoint("TOPLEFT", ui.workBar, "TOPLEFT", 0, 0)
ui.workFill:SetPoint("BOTTOMLEFT", ui.workBar, "BOTTOMLEFT", 0, 0)
Edge(ui.workBar, 0.55, 0.44, 0.23)
ui.workText = Text(ui.workBar, 12, 0.95, 0.9, 0.8, "CENTER")
ui.workText:SetPoint("CENTER", ui.workBar, "CENTER", 0, 0)
ui.price = Money(detail, 16)
ui.go = PushButton(detail, DETAIL_W - 24, 34, 15)
ui.go:SetPoint("BOTTOM", detail, "BOTTOM", 0, 12)
ui.mapButton = PushButton(detail, DETAIL_W - 24, 28, 14)
ui.mapButton:SetPoint("BOTTOM", detail, "BOTTOM", 0, 52)
ui.mapButton.label:SetText("Show on the map")
ui.mapButton.Look(true)

ui.footText = Text(window, 13, 0.71, 0.64, 0.48)
ui.footText:SetPoint("BOTTOMLEFT", window, "BOTTOMLEFT", 18, 16)
ui.footMoney = Money(window, 14)
ui.footLabel = Text(window, 13, 0.71, 0.64, 0.48, "RIGHT")
ui.footLabel:SetText("Your money")

-- ------------------------------------------------------------------ the pin on the world map
local pinned = nil
local pin = nil
local function PlacePin()
	if not pinned or not WorldMapFrame:IsVisible() or GetCurrentMapContinent() ~= pinned.continent or GetCurrentMapZone() ~= pinned.zoneIndex then
		if pin then
			pin:Hide()
		end
		return
	end
	if not pin then
		pin = CreateFrame("Frame", "ZeldaRecipePin", WorldMapButton)
		pin:SetWidth(30)
		pin:SetHeight(30)
		pin:SetFrameLevel(WorldMapButton:GetFrameLevel() + 5)
		pin.picture = pin:CreateTexture(nil, "OVERLAY")
		pin.picture:SetTexture("Interface\\Icons\\INV_Scroll_03")
		pin.picture:SetAllPoints(pin)
		pin.edge = Edge(pin, 1, 0.84, 0.2, 2)
		pin.label = Text(pin, 15, 1, 0.84, 0.42, "CENTER")
		pin.label:SetPoint("BOTTOM", pin, "TOP", 0, 4)
		pin.under = Text(pin, 12, 1, 1, 1, "CENTER")
		pin.under:SetPoint("TOP", pin, "BOTTOM", 0, -3)
	end
	pin:ClearAllPoints()
	pin:SetPoint("CENTER", WorldMapDetailFrame, "TOPLEFT", pinned.x * WorldMapDetailFrame:GetWidth(), -pinned.y * WorldMapDetailFrame:GetHeight())
	pin.label:SetText(pinned.who)
	pin.under:SetText(pinned.place == pinned.zone and pinned.name or pinned.place)
	pin:Show()
end

local mapEvents = CreateFrame("Frame")
mapEvents:RegisterEvent("WORLD_MAP_UPDATE")
mapEvents:SetScript("OnEvent", function()
	if pinned then
		PlacePin()
	end
end)

local function ShowOnMap(r)
	if r.continent == 0 or not WorldMapFrame then
		return
	end
	ShowUIPanel(WorldMapFrame)
	local zones = { GetMapZones(r.continent) }
	r.zoneIndex = 0
	for i = 1, table.getn(zones) do
		if zones[i] == r.zone then
			r.zoneIndex = i
		end
	end
	pinned = r
	SetMapZoom(r.continent, r.zoneIndex)
	PlacePin()
end
ui.mapButton:SetScript("OnClick", function()
	if selected then
		ShowOnMap(selected)
	end
end)

-- ------------------------------------------------------------------ the panel's lines and the materials
local function ShowLines()
	local out = {}
	if detailLines then
		for i = 1, table.getn(detailLines) do
			if detailLines[i][1] == "s" then
				ui.bigKind:SetText(detailLines[i][2])
			else
				table.insert(out, detailLines[i])
			end
		end
	end
	local r = selected
	if r and not r.dust and tab == 3 then
		table.insert(out, { "h", "Where to find it" })
		table.insert(out, { "t", r.who })
		if r.place ~= "" and r.place ~= r.who then
			table.insert(out, { "t", r.place })
		end
		if r.how == 2 then
			table.insert(out, { "t", r.chance >= 100 and "Always drops" or "Drops " .. r.chance .. "% of the time" })
		elseif r.how == 3 then
			table.insert(out, { "t", "Sells it" })
		end
	end
	local mats = r and not r.dust and r.mats or {}
	if table.getn(mats) > 0 then
		table.insert(out, { "h", "Materials" })
	end
	local y = 0
	for i = 1, math.max(table.getn(out), table.getn(lineTexts)) do
		local l = out[i]
		if l and not lineTexts[i] then
			lineTexts[i] = Text(lines, 13, 1, 1, 1)
			lineTexts[i]:SetWidth(LINES_W)
		end
		if l then
			local kind, f = KIND[l[1]] or KIND.t, lineTexts[i]
			f:SetFont(FONT, kind[1])
			f:SetTextColor(kind[2], kind[3], kind[4])
			f:SetText(l[2])
			if l[1] == "h" and i > 1 then
				y = y + 8
			end
			f:ClearAllPoints()
			f:SetPoint("TOPLEFT", lines, "TOPLEFT", 0, -y)
			f:Show()
			y = y + f:GetHeight() + 3
		else
			lineTexts[i]:Hide()
		end
	end
	for i = 1, math.max(table.getn(mats), table.getn(matRows)) do
		local m, f = mats[i], matRows[i]
		if m and not f then
			f = CreateFrame("Frame", nil, lines)
			f:SetWidth(LINES_W)
			f:SetHeight(25)
			f.icon = Icon(f, 22)
			f.icon:SetPoint("LEFT", f, "LEFT", 0, 0)
			f.name = Text(f, 12, 0.91, 0.87, 0.78)
			f.name:SetPoint("LEFT", f, "LEFT", 28, 0)
			f.name:SetWidth(LINES_W - 90)
			f.count = Text(f, 12, 1, 1, 1, "RIGHT")
			f.count:SetPoint("RIGHT", f, "RIGHT", 0, 0)
			matRows[i] = f
		end
		if m then
			local name, _, _, _, _, _, _, _, texture = GetItemInfo(m[1])
			waiting = waiting or not name
			f.icon.picture:SetTexture(texture or UNKNOWN)
			f.name:SetText(name or "...")
			local has = have[m[1]] or 0
			f.count:SetText(has .. " / " .. m[2])
			if has >= m[2] then
				f.count:SetTextColor(0.37, 0.83, 0.37)
			else
				f.count:SetTextColor(0.89, 0.6, 0.35)
			end
			f:ClearAllPoints()
			f:SetPoint("TOPLEFT", lines, "TOPLEFT", 0, -y)
			f:Show()
			y = y + 25
		elseif f then
			f:Hide()
		end
	end
	lines:SetHeight(math.max(1, y))
	local top = math.max(0, y - scroll:GetHeight())
	if scroll:GetVerticalScroll() > top then
		scroll:SetVerticalScroll(top)
	end
end

-- ------------------------------------------------------------------ the list
Rebuild = function(top)
	-- the category must have something in this profession
	local has = {}
	for i = 1, table.getn(recipes) do
		has[recipes[i].cat] = true
	end
	if skill == 333 then
		has[DUST] = true
	end
	if not cat or not has[cat] or (cat == DUST and tab ~= 1) then
		cat = nil
		for g = 1, table.getn(GROUPS) do
			for c = 1, table.getn(GROUPS[g][2]) do
				if not cat and has[GROUPS[g][2][c][1]] then
					cat = GROUPS[g][2][c][1]
				end
			end
		end
	end
	shown = {}
	tooHard = 0
	local mine = {}
	if cat == DUST then
		mine = dust
	else
		local level = UnitLevel("player") or 60
		for i = 1, table.getn(recipes) do
			local r = recipes[i]
			if r.cat == cat and InTab(r, tab) then
				if tab == 1 and r.need > value then
					tooHard = tooHard + 1           -- he knows it, but it takes more skill: not shown (user, 2026-12-26)
				elseif not (onlyNow[tab] and ((tab == 1 and CanMake(r) == 0) or (tab > 1 and r.level > level))) then
					table.insert(mine, r)
				end
			end
		end
		table.sort(mine, function(a, b)
			if a.need ~= b.need then
				return a.need > b.need
			end
			if a.name ~= b.name then
				return a.name < b.name
			end
			return a.spell < b.spell
		end)
	end
	local tier = nil
	for i = 1, table.getn(mine) do
		if cat ~= DUST and Tier(mine[i].need) ~= tier then
			tier = Tier(mine[i].need)
			table.insert(shown, { header = TIERS[tier][2] })
		end
		table.insert(shown, mine[i])
	end
	local most = math.max(0, table.getn(shown) - ROWS)
	offset = top and 0 or math.min(offset, most)
	ui.slider:SetMinMaxValues(0, most)
	ui.slider:SetValue(offset)
	if most > 0 then
		ui.slider:Show()
	else
		ui.slider:Hide()
	end
	local there = false
	for i = 1, table.getn(mine) do
		there = there or mine[i] == selected
	end
	if there then
		Refresh()
	else
		Look(mine[1])
	end
end

local function SetPicture(icon, r)
	local texture = r.item == 0 and ENCHANT_ICON or nil
	if r.item > 0 then
		local _, _, _, _, _, _, _, _, t = GetItemInfo(r.item)
		texture = t
		waiting = waiting or not t
	end
	icon.picture:SetTexture(texture or UNKNOWN)
	if r.quality > 1 then
		EdgeColour(icon.edge, QualityColour(r.quality))
	else
		EdgeColour(icon.edge, 0.47, 0.44, 0.37)
	end
end

local function Show(frame, on)
	if on then
		frame:Show()
	else
		frame:Hide()
	end
end

Refresh = function()
	waiting = false
	ui.title:SetText(skillName)
	Show(ui.shop, atShop)
	for i = 1, 3 do
		tabButtons[i].Look(i == tab)
	end
	ui.meterText:SetText("Skill " .. value .. " of " .. limit)
	ui.meterFill:SetWidth(math.max(1, 210 * value / math.max(1, limit)))
	-- the categories this profession has
	local has = {}
	for i = 1, table.getn(recipes) do
		has[recipes[i].cat] = true
	end
	has[DUST] = skill == 333 and tab == 1
	local n = 0
	for g = 1, table.getn(GROUPS) do
		local named = false
		for c = 1, table.getn(GROUPS[g][2]) do
			local one = GROUPS[g][2][c]
			if has[one[1]] and n < table.getn(sideRows) then
				local b
				if not named then
					named = true
					n = n + 1
					b = sideRows[n]
					b.cat = nil
					b.paint:Hide()
					b.label:ClearAllPoints()
					b.label:SetPoint("LEFT", b, "LEFT", 10, 0)
					b.label:SetTextColor(0.82, 0.64, 0.29)
					b.label:SetText(GROUPS[g][1])
					b:Show()
				end
				n = n + 1
				b = sideRows[n]
				if b then
					b.cat = one[1]
					b.label:ClearAllPoints()
					b.label:SetPoint("LEFT", b, "LEFT", 22, 0)
					b.label:SetText(one[2])
					if one[1] == cat then
						b.paint:Show()
						b.label:SetTextColor(1, 0.89, 0.6)
					else
						b.paint:Hide()
						b.label:SetTextColor(0.91, 0.87, 0.78)
					end
					b:Show()
				end
			end
		end
	end
	for i = n + 1, table.getn(sideRows) do
		sideRows[i]:Hide()
	end
	Show(ui.check, table.getn(recipes) > 0 and cat ~= DUST)
	ui.checkText:SetText(tab == 1 and "Only what I can make now" or "Only for my level")
	Show(ui.checkMark, onlyNow[tab])
	Show(ui.headLevel, cat ~= DUST)
	Show(ui.headSkill, tab < 3 and cat ~= DUST)
	ui.headLevel:ClearAllPoints()
	ui.headLevel:SetPoint("CENTER", list, "TOPRIGHT", X_LEVEL, -11)
	ui.headLast:SetText(cat == DUST and "" or tab == 2 and "Price" or tab == 3 and "Where to find it" or "")
	local level = UnitLevel("player") or 60
	for i = 1, ROWS do
		local r, t = rows[i], shown[offset + i]
		r.thing = t
		HideMoney(r.money)
		r.last:SetText("")
		r.who:SetText("")
		r.place:SetText("")
		r.level:SetText("")
		r.need:SetText("")
		r.name:SetText("")
		r.head:SetText("")
		if t and t.header then
			r.icon:Hide()
			r.paint:Show()
			for e = 1, 4 do r.edge[e]:Hide() end
			r.paint:SetTexture(0.14, 0.11, 0.07, 1)
			r.head:SetText(t.header)
			r:Show()
		elseif t then
			r.icon:Show()
			r.paint:SetTexture(0.23, 0.18, 0.09, 1)
			for e = 1, 4 do Show(r.edge[e], t == selected) end
			Show(r.paint, t == selected)
			SetPicture(r.icon, t)
			r.name:SetWidth(LIST_W - 20 - X_NAME + X_LEVEL + 19 - 16)
			r.name:SetText(t.name)
			r.name:SetTextColor(QualityColour(t.quality))
			if not t.dust then
				r.level:SetText(t.level > 0 and t.level or "")
				if t.level > level then
					r.level:SetTextColor(1, 0.35, 0.3)
				else
					r.level:SetTextColor(0.91, 0.87, 0.78)
				end
				if tab < 3 then
					r.need:SetText(t.need)
				end
				if tab == 1 then
					local times = CanMake(t)
					r.last:SetText(times > 0 and "Can make " .. times or "Needs materials")
					if times > 0 then
						r.last:SetTextColor(0.37, 0.83, 0.37)
					else
						r.last:SetTextColor(0.58, 0.53, 0.43)
					end
				elseif tab == 2 then
					if t.cost > 0 then
						SetMoney(r.money, t.cost, r, "RIGHT", -8, 0)
					else
						r.last:SetText("Free")
						r.last:SetTextColor(0.37, 0.83, 0.37)
					end
				elseif t.paper then
					r.last:SetText("You have it!")
					r.last:SetTextColor(0.37, 0.83, 0.37)
				else
					r.who:SetText(t.who)
					r.place:SetText(t.place .. (t.how == 2 and ", " .. t.chance .. "%" or t.how == 3 and ", vendor" or ""))
				end
			end
			r:Show()
		else
			r:Hide()
		end
	end
	if table.getn(shown) == 0 then
		ui.empty:SetText(incoming and "The trainer is getting the list..." or
			table.getn(recipes) == 0 and "There is nothing to make here: the skill grows as you gather." or
			cat == DUST and "Nothing in your bags can be disenchanted." or
			tab == 1 and (tooHard > 0 and "You need more skill for what you know here." or "You know nothing here yet.") or
			tab == 2 and "The trainer has nothing more to teach here." or "Nothing is missing here.")
		ui.empty:Show()
	else
		ui.empty:Hide()
	end
	-- the panel
	local r = selected
	Show(ui.bigIcon, r)
	local making = working and r and working.spell == r.spell
	Show(ui.workBar, working ~= nil)
	Show(ui.go, r)
	HideMoney(ui.price)
	local counting = r and tab == 1 and not r.dust and r.item > 0 and not working
	Show(ui.less, counting)
	Show(ui.howMany, counting)
	Show(ui.more, counting)
	Show(ui.all, counting)
	Show(ui.mapButton, r and tab == 3 and not r.dust and r.continent > 0 and not working)
	if r then
		SetPicture(ui.bigIcon, r)
		ui.bigName:SetText(r.name)
		ui.bigName:SetTextColor(QualityColour(r.quality))
		if r.dust then
			ui.bigKind:SetText("In your bags")
			ui.go.label:SetText(confirm == r and "Click again to destroy it" or "Disenchant")
			ui.go.Look(true)
		elseif working then
			ui.go.label:SetText("Stop")
			ui.go.Look(true)
		elseif tab == 1 then
			local most = CanMake(r)
			count = math.max(1, math.min(count, math.max(1, most)))
			ui.howManyText:SetText(count)
			ui.less.Look(count > 1)
			ui.more.Look(count < most)
			ui.all.Look(most > 1)
			ui.go.label:SetText(r.item > 0 and "Make" or "Enchant")
			ui.go.Look(most > 0)
		elseif tab == 2 then
			if r.cost > 0 then
				SetMoney(ui.price, r.cost, detail, "BOTTOM", 0, 64, true)
			end
			ui.go.label:SetText("Learn")
			ui.go.Look(GetMoney() >= r.cost)
		else
			ui.go.label:SetText(r.paper and "Learn" or "Not found yet")
			ui.go.Look(r.paper)
		end
	else
		ui.bigName:SetText("")
		ui.bigKind:SetText("")
	end
	ShowLines()
	-- the foot
	if status == "" and tab == 1 and tooHard > 0 then
		ui.footText:SetText(tooHard .. (tooHard == 1 and " recipe you know here needs" or " recipes you know here need") .. " more skill.")
		ui.footText:SetTextColor(0.71, 0.64, 0.48)
	else
		ui.footText:SetText(status)
		if statusBad then
			ui.footText:SetTextColor(1, 0.4, 0.35)
		else
			ui.footText:SetTextColor(0.37, 0.83, 0.37)
		end
	end
	SetMoney(ui.footMoney, GetMoney(), window, "BOTTOMRIGHT", -18, 22)
	local first = ui.footMoney.num[1]:IsShown() and ui.footMoney.num[1] or ui.footMoney.num[2]:IsShown() and ui.footMoney.num[2] or ui.footMoney.num[3]
	ui.footLabel:ClearAllPoints()
	ui.footLabel:SetPoint("RIGHT", first, "LEFT", -10, 0)
end

Look = function(r)
	selected = r
	detailLines = nil
	confirm = nil
	count = 1
	ui.bigKind:SetText("")
	scroll:SetVerticalScroll(0)
	if r and not r.dust then
		SendChatMessage(".zprof look " .. r.spell, "SAY")
	end
	Refresh()
end

ui.less:SetScript("OnClick", function()
	count = math.max(1, count - 1)
	Refresh()
end)
ui.more:SetScript("OnClick", function()
	count = count + 1
	Refresh()
end)
ui.all:SetScript("OnClick", function()
	count = selected and CanMake(selected) or 1
	Refresh()
end)
ui.go:SetScript("OnClick", function()
	local r = selected
	if not r then
		return
	end
	status = ""
	if r.dust then
		if confirm ~= r then
			confirm = r
			Refresh()
			return
		end
		confirm = nil
		SendChatMessage(".zprof dust " .. r.bag .. " " .. r.slot .. " " .. r.item, "SAY")
	elseif working then
		SendChatMessage(".zprof stop", "SAY")
	elseif tab == 1 then
		if CanMake(r) == 0 then
			status, statusBad = "You don't have enough materials.", true
		else
			PlaySound("igMainMenuOptionCheckBoxOn")
			SendChatMessage(".zprof make " .. r.spell .. " " .. (r.item > 0 and count or 1), "SAY")
		end
	elseif tab == 2 or r.paper then
		SendChatMessage(".zprof learn " .. r.spell, "SAY")
	end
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

local function Pairs(text)
	local out = {}
	if text ~= "" then
		local list = Split(text, ",")
		for i = 1, table.getn(list) do
			local p = Split(list[i], ":")
			table.insert(out, { tonumber(p[1]), tonumber(p[2]) })
		end
	end
	return out
end

local function Hear(line)
	local kind, body = string.sub(line, 7, 7), string.sub(line, 9)
	if kind == "T" then
		if GossipFrame and GossipFrame:IsVisible() then
			HideUIPanel(GossipFrame)
		end
		local f = Split(body, "^")
		local first = tonumber(f[1])
		atShop = f[2] == "1"
		if ZeldaShopFrame then
			ZeldaShopFrame:Hide()
		end
		if first ~= skill then
			cat, tab = nil, 1
		end
		skill, recipes, have, dust, selected, working = first, {}, {}, {}, nil, nil
		skillName, value, limit, status, incoming = "", 0, 75, "", {}
		window:Show()
		Rebuild(true)
		SendChatMessage(".zprof list " .. first, "SAY")
	elseif not window:IsVisible() then
		return
	elseif kind == "X" then
		window:Hide()
	elseif kind == "B" then
		local f = Split(body, "^")
		skill, value, limit, skillName = tonumber(f[1]), tonumber(f[2]), tonumber(f[3]), f[4]
		incoming = {}
	elseif kind == "L" and incoming then
		local list = Split(body, "~")
		for i = 1, table.getn(list) do
			local f = Split(list[i], "^")
			if table.getn(f) == 21 then
				table.insert(incoming, { spell = tonumber(f[1]), cat = tonumber(f[2]), need = tonumber(f[3]), how = tonumber(f[4]),
					cost = tonumber(f[5]), known = f[6] == "1", quality = tonumber(f[7]), level = tonumber(f[8]), value = tonumber(f[9]),
					item = tonumber(f[10]), count = tonumber(f[11]), chance = tonumber(f[12]), continent = tonumber(f[13]),
					x = tonumber(f[14]), y = tonumber(f[15]), who = f[16], place = f[17], zone = f[18], paper = f[19] == "1",
					mats = Pairs(f[20]), name = f[21] })
			end
		end
	elseif kind == "H" then
		local list = Pairs(body)
		for i = 1, table.getn(list) do
			have[list[i][1]] = list[i][2]
		end
		if not incoming then
			Rebuild(false)
		end
	elseif kind == "E" and incoming then
		local was = selected and selected.spell
		recipes, incoming, selected = incoming, nil, nil
		for i = 1, table.getn(recipes) do
			if recipes[i].spell == was and InTab(recipes[i], tab) then
				selected = recipes[i]
			end
		end
		Rebuild(false)
		if selected and was == selected.spell then
			Look(selected)
		end
	elseif kind == "D" then
		local f = Split(body, "^")
		if selected and tonumber(f[1]) == selected.spell then
			detailLines = {}
			for i = 2, table.getn(f) do
				table.insert(detailLines, { string.sub(f[i], 1, 1), string.sub(f[i], 2) })
			end
			ShowLines()
		end
	elseif kind == "Q" then
		dust = {}
		if body ~= "" then
			local list = Split(body, "~")
			for i = 1, table.getn(list) do
				local f = Split(list[i], ":")
				table.insert(dust, { dust = true, bag = f[1], slot = f[2], item = tonumber(f[3]), quality = tonumber(f[4]), name = f[5], spell = -i, level = 0, need = 0, mats = {} })
			end
		end
		if cat == DUST then
			Rebuild(false)
		end
	elseif kind == "P" then
		local f = Split(body, "^")
		if f[1] == "0" then
			working = nil
		else
			working = { spell = tonumber(f[1]), left = tonumber(f[2]), from = GetTime(), to = GetTime() + tonumber(f[3]) / 1000 }
		end
		Refresh()
	elseif kind == "F" then
		status = body
		statusBad = not (string.find(body, "done%.") or string.find(body, "dust%.") or string.find(body, "learned it"))
		if statusBad then
			working = nil
		else
			PlaySound(string.find(body, "learned it") and "igQuestListComplete" or "LOOTWINDOWCOINSOUND")
		end
		Refresh()
	elseif kind == "S" then
		local f = Split(body, "^")
		if tonumber(f[1]) == skill then
			value, limit = tonumber(f[2]), tonumber(f[3])
			Rebuild(false)
		end
	end
end

local origChatFrameOnEvent = ChatFrame_OnEvent
ChatFrame_OnEvent = function(event)
	if event == "CHAT_MSG_SYSTEM" and arg1 and string.sub(arg1, 1, 6) == "ZPROF:" then
		return
	end
	origChatFrameOnEvent(event)
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_SYSTEM")
events:RegisterEvent("PLAYER_MONEY")
events:SetScript("OnEvent", function()
	if event == "CHAT_MSG_SYSTEM" then
		if arg1 and string.sub(arg1, 1, 6) == "ZPROF:" then
			Hear(arg1)
		end
	elseif window:IsVisible() then
		Refresh()
	end
end)

window:SetScript("OnShow", function()
	PlaySound("igCharacterInfoOpen")
end)
window:SetScript("OnHide", function()
	GameTooltip:Hide()
	PlaySound("igCharacterInfoClose")
	SendChatMessage(".zprof close", "SAY")
end)

local sinceTick = 0
window:SetScript("OnUpdate", function()
	if working then
		local part = math.min(1, (GetTime() - working.from) / math.max(0.1, working.to - working.from))
		ui.workFill:SetWidth(math.max(1, (DETAIL_W - 24) * part))
		ui.workText:SetText(working.left > 1 and "Working... " .. working.left .. " to go" or "Working...")
	end
	sinceTick = sinceTick + arg1
	if waiting and sinceTick > 0.25 then
		sinceTick = 0
		Refresh()
	end
end)
