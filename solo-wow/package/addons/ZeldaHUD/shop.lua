-- Zelda HUD: every vendor's window (2026-12-27, the approved picture professions_goblin_concept.png). The shop is the
-- game's own: the stock merchant frame stays open, out of sight, so selling with a right-click in the bags, prices, stock and
-- buying back work as they always did; this draws it. The server (ZeldaShop.cpp) tells which section each thing belongs to
-- with hidden "ZSHOP:" lines, and the dungeon goblin's window lists every profession too (professions.lua opens them).

local Text, Panel, Paint, Edge, EdgeColour, PushButton, Icon, Money, SetMoney, HideMoney, QualityColour =
	ZeldaUI.Text, ZeldaUI.Panel, ZeldaUI.Paint, ZeldaUI.Edge, ZeldaUI.EdgeColour, ZeldaUI.PushButton, ZeldaUI.Icon,
	ZeldaUI.Money, ZeldaUI.SetMoney, ZeldaUI.HideMoney, ZeldaUI.QualityColour
local FONT, UNKNOWN = ZeldaUI.FONT, ZeldaUI.UNKNOWN

local W, H = 860, 552
local ROWS, ROW_H = 11, 36
local SIDE_W, DETAIL_W = 164, 226
local BODY_H = 22 + ROWS * ROW_H + 2
local LIST_W = W - 28 - SIDE_W - DETAIL_W - 20
local BACK = 40                        -- the section of what he can buy back
local OTHER = 31

local GROUPS = {
	{ "Weapons", { { 1, "One-handed" }, { 2, "Two-handed" }, { 3, "Bows and guns" } } },
	{ "Armor", { { 5, "Head" }, { 6, "Shoulders" }, { 7, "Chest" }, { 8, "Wrists" }, { 9, "Hands" }, { 10, "Waist" }, { 11, "Legs" },
		{ 12, "Feet" }, { 13, "Cloaks" }, { 4, "Shields" }, { 18, "Held in hand" }, { 17, "Shirts and tabards" } } },
	{ "Jewelry", { { 14, "Necklaces" }, { 15, "Rings" }, { 16, "Trinkets" } } },
	{ "Shop", { { 20, "Potions" }, { 21, "Food" }, { 22, "Drink" }, { 25, "Arrows and shot" }, { 23, "Bandages" }, { 24, "Scrolls" },
		{ 26, "Bags and quivers" }, { 27, "Recipes" }, { 28, "Books" }, { 29, "Materials" }, { 19, "Tools" }, { 30, "Mounts" }, { OTHER, "Other things" } } },
	{ "Sold", { { BACK, "Buy back" } } },
}

local ui = {}                          -- the window's parts
local info = {}                        -- entry -> { section, level, quality }, as the server said
local trades = {}                      -- the goblin's professions: { skill, value, name }
local goods, shown = {}, {}
local cat, offset, selected, count = nil, 0, nil, 1
local detailLines, useLines = nil, {}
local waiting = false
local unread = 0                       -- how often to try again to read what the thing does
local Refresh, Rebuild, Look

local function Show(frame, on)
	if on then
		frame:Show()
	else
		frame:Hide()
	end
end

-- ------------------------------------------------------------------ the window
local window = CreateFrame("Frame", "ZeldaShopFrame", UIParent)
window:SetWidth(W)
window:SetHeight(H)
window:SetPoint("LEFT", UIParent, "LEFT", 8, 30)       -- the bags open at the right
window:SetFrameStrata("HIGH")
window:SetToplevel(1)
window:EnableMouse(1)
Paint(window, 0.105, 0.09, 0.075, 1)
Edge(window, 0.55, 0.44, 0.23, 3)
window:Hide()
tinsert(UISpecialFrames, "ZeldaShopFrame")

local bar = CreateFrame("Frame", nil, window)
bar:SetPoint("TOPLEFT", window, "TOPLEFT", 3, -3)
bar:SetPoint("TOPRIGHT", window, "TOPRIGHT", -3, -3)
bar:SetHeight(36)
Paint(bar, 0.23, 0.18, 0.1, 1)
ui.title = Text(bar, 18, 1, 0.84, 0.42, "CENTER")
ui.title:SetPoint("CENTER", bar, "CENTER", 0, 0)
ui.close = CreateFrame("Button", nil, bar, "UIPanelCloseButton")
ui.close:SetPoint("RIGHT", bar, "RIGHT", 0, 0)
ui.close:SetScript("OnClick", function()
	window:Hide()
end)

-- the search
local searchBox = CreateFrame("Frame", nil, window)
searchBox:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -48)
searchBox:SetHeight(30)
Paint(searchBox, 0.05, 0.043, 0.035, 1)
Edge(searchBox, 0.34, 0.28, 0.17)
ui.search = CreateFrame("EditBox", "ZeldaShopSearch", searchBox)
ui.search:SetPoint("TOPLEFT", searchBox, "TOPLEFT", 10, 0)
ui.search:SetPoint("BOTTOMRIGHT", searchBox, "BOTTOMRIGHT", -10, 0)
ui.search:SetFont(FONT, 14)
ui.search:SetTextColor(0.95, 0.9, 0.8)
ui.search:SetAutoFocus(false)
ui.search:SetMaxLetters(40)
ui.searchHint = Text(searchBox, 14, 0.45, 0.41, 0.33)
ui.searchHint:SetPoint("LEFT", searchBox, "LEFT", 12, 0)
ui.searchHint:SetText("Search the shop")
ui.search:SetScript("OnEscapePressed", function()
	this:SetText("")
	this:ClearFocus()
end)
ui.search:SetScript("OnEnterPressed", function()
	this:ClearFocus()
end)
ui.search:SetScript("OnEditFocusGained", function()
	ui.searchHint:Hide()
end)
ui.search:SetScript("OnEditFocusLost", function()
	Show(ui.searchHint, this:GetText() == "")
end)
ui.search:SetScript("OnTextChanged", function()
	if window:IsVisible() then
		Rebuild(true)
	end
end)

-- mending (the smiths and the like; the dungeon goblin does not)
ui.repair = PushButton(window, 210, 30, 14)
ui.repair:SetPoint("TOPRIGHT", window, "TOPRIGHT", -14, -48)
ui.repair.label:ClearAllPoints()
ui.repair.label:SetPoint("LEFT", ui.repair, "LEFT", 14, 0)
ui.repairCost = Money(ui.repair, 14)
ui.repair:SetScript("OnClick", function()
	local _, can = GetRepairAllCost()
	if can then
		PlaySound("ITEM_REPAIR")
		RepairAllItems()
	end
end)

-- the sections
ui.side = Panel(window, SIDE_W, BODY_H)
ui.side:SetPoint("TOPLEFT", window, "TOPLEFT", 14, -88)
local sideRows = {}
for i = 1, 20 do
	local b = CreateFrame("Button", nil, ui.side)
	b:SetWidth(SIDE_W - 2)
	b:SetHeight(20)
	b:SetPoint("TOPLEFT", ui.side, "TOPLEFT", 1, -9 - (i - 1) * 20)
	b.paint = Paint(b, 0.42, 0.12, 0.09, 1)
	b.label = Text(b, 13, 1, 1, 1)
	b.value = Text(b, 12, 0.58, 0.53, 0.43, "RIGHT")
	b.value:SetPoint("RIGHT", b, "RIGHT", -10, 0)
	b:SetScript("OnClick", function()
		if this.trade then
			PlaySound("igMainMenuOptionCheckBoxOn")
			SendChatMessage(".zprof open " .. this.trade, "SAY")
		elseif this.cat then
			cat = this.cat
			ui.search:SetText("")
			PlaySound("igMainMenuOptionCheckBoxOn")
			Rebuild(true)
		end
	end)
	sideRows[i] = b
end

-- the list
local list = Panel(window, LIST_W, BODY_H)
list:SetPoint("TOPLEFT", ui.side, "TOPRIGHT", 10, 0)
list:EnableMouseWheel(1)
local X_LEVEL, X_NAME = -152, 46
local function Head(text, point, x, justify)
	local f = Text(list, 12, 0.71, 0.64, 0.48, justify)
	f:SetPoint(point, list, point == "LEFT" and "TOPLEFT" or "TOPRIGHT", x, -11)
	f:SetText(text)
	return f
end
Head("Item", "LEFT", X_NAME, "LEFT")
ui.headLevel = Head("Level", "CENTER", X_LEVEL, "CENTER")
Head("Price", "RIGHT", -28, "RIGHT")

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
	r.name = Text(r, 13, 1, 1, 1)
	r.name:SetPoint("LEFT", r, "LEFT", X_NAME - 1, 0)
	r.name:SetWidth(LIST_W - 20 - X_NAME + X_LEVEL + 19 - 16)
	r.name:SetHeight(ROW_H - 4)
	r.level = Text(r, 13, 0.91, 0.87, 0.78, "CENTER")
	r.level:SetPoint("CENTER", r, "RIGHT", X_LEVEL + 19, 0)
	r.last = Text(r, 13, 0.58, 0.53, 0.43, "RIGHT")
	r.last:SetPoint("RIGHT", r, "RIGHT", -8, 0)
	r.money = Money(r, 13)
	r:SetScript("OnClick", function()
		if this.thing then
			PlaySound("igMainMenuOptionCheckBoxOn")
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
ui.slider:GetThumbTexture():SetWidth(12)
ui.slider:GetThumbTexture():SetHeight(44)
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
	if selected then
		GameTooltip:SetOwner(this, "ANCHOR_LEFT")
		if selected.back then
			GameTooltip:SetBuybackItem(selected.back)
		else
			GameTooltip:SetMerchantItem(selected.index)
		end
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
ui.scroll = CreateFrame("ScrollFrame", nil, detail)
ui.scroll:SetPoint("TOPLEFT", detail, "TOPLEFT", 12, -78)
ui.scroll:SetWidth(LINES_W)
ui.scroll:SetHeight(BODY_H - 78 - 126)
ui.scroll:EnableMouseWheel(1)
ui.lines = CreateFrame("Frame", nil, ui.scroll)
ui.lines:SetWidth(LINES_W)
ui.lines:SetHeight(10)
ui.scroll:SetScrollChild(ui.lines)
ui.scroll:SetScript("OnMouseWheel", function()
	local top = math.max(0, ui.lines:GetHeight() - ui.scroll:GetHeight())
	ui.scroll:SetVerticalScroll(math.max(0, math.min(top, ui.scroll:GetVerticalScroll() - arg1 * 24)))
end)
local lineTexts = {}
local KIND = {
	t = { 13, 0.91, 0.87, 0.78 }, h = { 13, 0.82, 0.64, 0.29 }, g = { 13, 0.37, 0.83, 0.37 },
	r = { 13, 1, 0.4, 0.35 }, n = { 13, 0.58, 0.53, 0.43 },
}

-- how many, the price of them, and the button
ui.less = PushButton(detail, 30, 24, 15)
ui.less.label:SetText("-")
ui.less:SetPoint("BOTTOMLEFT", detail, "BOTTOMLEFT", 24, 88)
ui.howMany = CreateFrame("Frame", nil, detail)
ui.howMany:SetWidth(50)
ui.howMany:SetHeight(24)
ui.howMany:SetPoint("LEFT", ui.less, "RIGHT", 6, 0)
Paint(ui.howMany, 0.05, 0.043, 0.035, 1)
Edge(ui.howMany, 0.34, 0.28, 0.17)
ui.howManyText = Text(ui.howMany, 14, 0.95, 0.9, 0.8, "CENTER")
ui.howManyText:SetPoint("CENTER", ui.howMany, "CENTER", 0, 0)
ui.more = PushButton(detail, 30, 24, 15)
ui.more.label:SetText("+")
ui.more:SetPoint("LEFT", ui.howMany, "RIGHT", 6, 0)
ui.stack = PushButton(detail, 50, 24, 13)
ui.stack.label:SetText("Stack")
ui.stack:SetPoint("LEFT", ui.more, "RIGHT", 6, 0)
ui.price = Money(detail, 16)
ui.go = PushButton(detail, DETAIL_W - 24, 34, 15)
ui.go:SetPoint("BOTTOM", detail, "BOTTOM", 0, 12)

ui.foot = Text(window, 13, 0.71, 0.64, 0.48)
ui.foot:SetPoint("BOTTOMLEFT", window, "BOTTOMLEFT", 18, 16)
ui.foot:SetText("Right-click something in your bags to sell it.")
ui.footMoney = Money(window, 14)
ui.footLabel = Text(window, 13, 0.71, 0.64, 0.48, "RIGHT")
ui.footLabel:SetText("Your money")

-- a tooltip nobody sees: what a thing does when used, in the game's own words
local reader = CreateFrame("GameTooltip", "ZeldaShopReader", UIParent, "GameTooltipTemplate")
local function ReadUse(thing)
	useLines = {}
	reader:SetOwner(UIParent, "ANCHOR_NONE")
	reader:ClearLines()
	if thing.back then
		reader:SetBuybackItem(thing.back)
	else
		reader:SetMerchantItem(thing.index)
	end
	for i = 2, reader:NumLines() do
		local f = getglobal("ZeldaShopReaderTextLeft" .. i)
		local text = f and f:GetText()
		if text then
			local _, _, use = string.find(text, "^Use: (.+)")
			if use then
				table.insert(useLines, { "t", use })
			elseif string.sub(text, 1, 1) == "\"" then
				table.insert(useLines, { "n", text })
			end
		end
	end
	reader:Hide()
end

-- ------------------------------------------------------------------ the goods
-- the most of a thing the server gives at once: the stock, the purse, and 20 stacks of the counter's 255
local function Most(t)
	local most = math.max(1, t.stack or 1)
	if t.pack > 1 then
		most = 20
	end
	if t.left >= 0 then
		most = math.min(most, math.floor(t.left / t.pack))
	end
	if t.price > 0 then
		most = math.min(most, math.floor(GetMoney() / t.price))
	end
	return math.max(1, most)
end

local function Load()
	goods = {}
	waiting = false
	for i = 1, GetMerchantNumItems() do
		local name, texture, price, pack, left, usable = GetMerchantItemInfo(i)
		local link = GetMerchantItemLink(i)
		local _, _, entry = string.find(link or "", "item:(%d+)")
		entry = tonumber(entry)
		if not name or not entry then
			waiting = true
		else
			local known = info[entry]
			table.insert(goods, {
				index = i, entry = entry, name = name, texture = texture, price = price, pack = pack, left = left, usable = usable,
				stack = GetMerchantItemMaxStack(i), cat = known and known[1] or OTHER, level = known and known[2] or 0,
				quality = known and known[3] or 1,
			})
		end
	end
	for i = GetNumBuybackItems(), 1, -1 do
		local name, texture, price, pack = GetBuybackItemInfo(i)
		if name then
			table.insert(goods, { back = i, entry = -i, name = name, texture = texture, price = price, pack = pack, left = -1, usable = 1,
				stack = 1, cat = BACK, level = 0, quality = 1 })
		end
	end
end

Rebuild = function(top)
	local has = {}
	for i = 1, table.getn(goods) do
		has[goods[i].cat] = true
	end
	if not cat or not has[cat] then
		cat = nil
		for g = 1, table.getn(GROUPS) do
			for c = 1, table.getn(GROUPS[g][2]) do
				if not cat and has[GROUPS[g][2][c][1]] then
					cat = GROUPS[g][2][c][1]
				end
			end
		end
	end
	local find = string.lower(ui.search:GetText() or "")
	shown = {}
	for i = 1, table.getn(goods) do
		local t = goods[i]
		if (find == "" and t.cat == cat) or (find ~= "" and string.find(string.lower(t.name), find, 1, true)) then
			table.insert(shown, t)
		end
	end
	local most = math.max(0, table.getn(shown) - ROWS)
	offset = top and 0 or math.min(offset, most)
	ui.slider:SetMinMaxValues(0, most)
	ui.slider:SetValue(offset)
	Show(ui.slider, most > 0)
	local keep = nil
	for i = 1, table.getn(shown) do
		if selected and shown[i].entry == selected.entry and shown[i].name == selected.name then
			keep = shown[i]
		end
	end
	if keep then
		selected = keep
		Refresh()
	else
		Look(shown[1])
	end
end

local function SideLine(n, text, heading, section, trade, value)
	local b = sideRows[n]
	if not b then
		return
	end
	b.cat, b.trade = section, trade
	b.label:ClearAllPoints()
	b.label:SetPoint("LEFT", b, "LEFT", heading and 10 or 22, 0)
	b.label:SetText(text)
	b.value:SetText(value or "")
	Show(b.paint, section and section == cat and ui.search:GetText() == "")
	if heading then
		b.label:SetTextColor(0.82, 0.64, 0.29)
	elseif section and section == cat then
		b.label:SetTextColor(1, 0.89, 0.6)
	else
		b.label:SetTextColor(0.91, 0.87, 0.78)
	end
	b:Show()
end

local function ShowLines()
	local out = {}
	for i = 1, table.getn(useLines) do
		table.insert(out, useLines[i])
	end
	if detailLines then
		for i = 1, table.getn(detailLines) do
			if detailLines[i][1] == "s" then
				ui.bigKind:SetText(detailLines[i][2])
			else
				table.insert(out, detailLines[i])
			end
		end
	end
	if selected and selected.left > 0 then
		table.insert(out, { "t", "Only " .. selected.left .. " left" })
	end
	local y = 0
	for i = 1, math.max(table.getn(out), table.getn(lineTexts)) do
		local l = out[i]
		if l and not lineTexts[i] then
			lineTexts[i] = Text(ui.lines, 13, 1, 1, 1)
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
			f:SetPoint("TOPLEFT", ui.lines, "TOPLEFT", 0, -y)
			f:Show()
			y = y + f:GetHeight() + 3
		else
			lineTexts[i]:Hide()
		end
	end
	ui.lines:SetHeight(math.max(1, y))
	if ui.scroll:GetVerticalScroll() > math.max(0, y - ui.scroll:GetHeight()) then
		ui.scroll:SetVerticalScroll(math.max(0, y - ui.scroll:GetHeight()))
	end
end

local function SetPicture(icon, t)
	icon.picture:SetTexture(t.texture or UNKNOWN)
	local light = t.left == 0 and 0.35 or 1
	icon.picture:SetVertexColor(light, light, light)
	if t.quality > 1 then
		EdgeColour(icon.edge, QualityColour(t.quality))
	else
		EdgeColour(icon.edge, 0.47, 0.44, 0.37)
	end
end

Refresh = function()
	ui.title:SetText(UnitName("NPC") or "Shop")
	-- the sections he has things in, then the professions
	local has, n = {}, 0
	for i = 1, table.getn(goods) do
		has[goods[i].cat] = true
	end
	for g = 1, table.getn(GROUPS) do
		local named = false
		for c = 1, table.getn(GROUPS[g][2]) do
			local one = GROUPS[g][2][c]
			if has[one[1]] then
				if not named then
					named = true
					n = n + 1
					SideLine(n, GROUPS[g][1], true)
				end
				n = n + 1
				SideLine(n, one[2], false, one[1])
			end
		end
	end
	if table.getn(trades) > 0 then
		n = n + 1
		SideLine(n, "Professions", true)
		for i = 1, table.getn(trades) do
			n = n + 1
			SideLine(n, trades[i][3], false, nil, trades[i][1], trades[i][2])
		end
	end
	for i = n + 1, table.getn(sideRows) do
		sideRows[i]:Hide()
	end
	-- mending
	local mends = CanMerchantRepair()
	Show(ui.repair, mends)
	searchBox:SetWidth(W - 28 - (mends and 220 or 0))
	if mends then
		local cost, can = GetRepairAllCost()
		ui.repair.Look(can)
		if can then
			ui.repair.label:SetText("Repair all")
			SetMoney(ui.repairCost, cost, ui.repair, "RIGHT", -12, 0)
		else
			ui.repair.label:SetText("Nothing to repair")
			HideMoney(ui.repairCost)
		end
	end
	-- the list
	local level, purse = UnitLevel("player") or 60, GetMoney()
	for i = 1, ROWS do
		local r, t = rows[i], shown[offset + i]
		r.thing = t
		HideMoney(r.money)
		r.last:SetText("")
		if t then
			for e = 1, 4 do Show(r.edge[e], t == selected) end
			Show(r.paint, t == selected)
			SetPicture(r.icon, t)
			r.name:SetText(t.pack > 1 and t.name .. "  (" .. t.pack .. ")" or t.name)
			r.name:SetTextColor(QualityColour(t.quality))
			r.level:SetText(t.level > 1 and t.level or "")
			if t.level > level then
				r.level:SetTextColor(1, 0.35, 0.3)
			else
				r.level:SetTextColor(0.91, 0.87, 0.78)
			end
			if t.left == 0 then
				r.last:SetText("Sold out")
			else
				SetMoney(r.money, t.price, r, "RIGHT", -8, 0)
			end
			r:Show()
		else
			r:Hide()
		end
	end
	Show(ui.empty, table.getn(shown) == 0)
	ui.empty:SetText(waiting and "One moment..." or table.getn(goods) == 0 and "Nothing for sale right now." or "Nothing like that here.")
	-- the panel
	local t = selected
	Show(ui.bigIcon, t)
	Show(ui.go, t)
	HideMoney(ui.price)
	local most = t and not t.back and t.left ~= 0 and Most(t) or 1
	local many = t and not t.back and t.left ~= 0 and (t.stack > 1 or t.pack > 1)
	Show(ui.less, many)
	Show(ui.howMany, many)
	Show(ui.more, many)
	Show(ui.stack, many and t.stack > 1)
	if t then
		SetPicture(ui.bigIcon, t)
		ui.bigName:SetText(t.name)
		ui.bigName:SetTextColor(QualityColour(t.quality))
		count = math.max(1, math.min(count, most))
		ui.howManyText:SetText(count * (t.back and 1 or t.pack))
		ui.less.Look(count > 1)
		ui.more.Look(count < most)
		ui.stack.Look(count < most)
		if t.left ~= 0 then
			SetMoney(ui.price, t.price * count, detail, "BOTTOM", 0, 66, true)
		end
		ui.go.label:SetText(t.left == 0 and "Sold out" or t.back and "Buy back" or "Buy")
		ui.go.Look(t.left ~= 0 and purse >= t.price * count)
	else
		ui.bigName:SetText("")
		ui.bigKind:SetText("")
	end
	ShowLines()
	SetMoney(ui.footMoney, purse, window, "BOTTOMRIGHT", -18, 22)
	local num = ui.footMoney.num
	ui.footLabel:ClearAllPoints()
	ui.footLabel:SetPoint("RIGHT", num[1]:IsShown() and num[1] or num[2]:IsShown() and num[2] or num[3], "LEFT", -10, 0)
end

Look = function(t)
	selected = t
	detailLines, useLines = nil, {}
	count = 1
	ui.bigKind:SetText("")
	ui.scroll:SetVerticalScroll(0)
	if t then
		if t.back then
			ui.bigKind:SetText("You sold it" .. (t.pack > 1 and ", " .. t.pack .. " of them" or ""))
		else
			if t.level > 1 then
				ui.bigKind:SetText("Level " .. t.level)
			end
			SendChatMessage(".zshop look " .. t.entry, "SAY")
		end
		if t.cat > 16 then                     -- of gear the server tells the numbers
			ReadUse(t)
			unread = 8
		else
			unread = 0
		end
	end
	Refresh()
end

ui.less:SetScript("OnClick", function()
	count = count - 1
	Refresh()
end)
ui.more:SetScript("OnClick", function()
	count = count + 1
	Refresh()
end)
ui.stack:SetScript("OnClick", function()
	count = 255
	Refresh()
end)
ui.go:SetScript("OnClick", function()
	local t = selected
	if not t or t.left == 0 then
		return
	end
	PlaySound("igMainMenuOptionCheckBoxOn")
	if t.back then
		BuybackItem(t.back)
	else
		BuyMerchantItem(t.index, count)            -- too little money, full bags: the game says so itself
	end
end)

-- ------------------------------------------------------------------ the stock frame, out of sight
-- it stays the shop: its OnHide closes the session, and the bags look at it to know a right-click sells
UIPanelWindows["MerchantFrame"] = nil
MerchantFrame:ClearAllPoints()
MerchantFrame:SetPoint("TOPRIGHT", UIParent, "TOPLEFT", -2000, 0)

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
	local kind, body = string.sub(line, 7, 7), string.sub(line, 9)
	if kind == "O" then
		trades = {}
		if body ~= "" then
			local all = Split(body, "~")
			for i = 1, table.getn(all) do
				local f = Split(all[i], "^")
				trades[i] = { tonumber(f[1]), tonumber(f[2]), f[3] }
			end
		end
	elseif kind == "I" then
		local all = Split(body, "~")
		for i = 1, table.getn(all) do
			local f = Split(all[i], "^")
			info[tonumber(f[1])] = { tonumber(f[2]), tonumber(f[3]), tonumber(f[4]) }
		end
		if window:IsVisible() then
			Load()
			Rebuild(false)
		end
	elseif kind == "D" and window:IsVisible() then
		local f = Split(body, "^")
		if selected and tonumber(f[1]) == selected.entry then
			detailLines = {}
			for i = 2, table.getn(f) do
				table.insert(detailLines, { string.sub(f[i], 1, 1), string.sub(f[i], 2) })
			end
			ShowLines()
		end
	end
end

local origChatFrameOnEvent = ChatFrame_OnEvent
ChatFrame_OnEvent = function(event)
	if event == "CHAT_MSG_SYSTEM" and arg1 and string.sub(arg1, 1, 6) == "ZSHOP:" then
		return
	end
	origChatFrameOnEvent(event)
end

local events = CreateFrame("Frame")
for _, e in ipairs({ "CHAT_MSG_SYSTEM", "MERCHANT_SHOW", "MERCHANT_UPDATE", "MERCHANT_CLOSED", "PLAYER_MONEY", "BAG_UPDATE", "UPDATE_INVENTORY_ALERTS" }) do
	events:RegisterEvent(e)
end
events:SetScript("OnEvent", function()
	if event == "CHAT_MSG_SYSTEM" then
		if arg1 and string.sub(arg1, 1, 6) == "ZSHOP:" then
			Hear(arg1)
		end
	elseif event == "MERCHANT_SHOW" then
		if ZeldaProfessionFrame then
			ZeldaProfessionFrame:Hide()
		end
		cat, selected = nil, nil
		ui.search:SetText("")
		Load()
		window:Show()
		Rebuild(true)
	elseif event == "MERCHANT_CLOSED" then
		window:Hide()
	elseif window:IsVisible() then
		local had = selected and selected.entry
		Load()
		Rebuild(false)
		if (event == "BAG_UPDATE") and selected and selected.entry == had and not selected.back then
			SendChatMessage(".zshop look " .. had, "SAY")      -- "you have" is another number now
		end
	end
end)

window:SetScript("OnShow", function()
	PlaySound("igCharacterInfoOpen")
end)
window:SetScript("OnHide", function()
	GameTooltip:Hide()
	ui.search:ClearFocus()
	PlaySound("igCharacterInfoClose")
	if MerchantFrame:IsVisible() then
		HideUIPanel(MerchantFrame)
	end
end)

local sinceTick = 0
window:SetScript("OnUpdate", function()
	sinceTick = sinceTick + arg1
	if sinceTick > 0.25 then
		sinceTick = 0
		if waiting then
			Load()
			Rebuild(false)
		elseif selected and unread > 0 and table.getn(useLines) == 0 then
			unread = unread - 1                        -- the game was still asking the server what it does
			ReadUse(selected)
			if table.getn(useLines) > 0 then
				ShowLines()
			end
		end
	end
end)
