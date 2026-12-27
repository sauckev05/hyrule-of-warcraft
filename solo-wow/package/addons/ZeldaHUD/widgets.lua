-- Zelda HUD: the parts the shop windows are made of (the auction house, the profession trainers, the vendors): dark
-- panels, thin gold edges, red buttons, prices with coins. Moved out of auction.lua (2026-12-27).

local FONT = "Fonts\\FRIZQT__.TTF"
local UNKNOWN = "Interface\\Icons\\INV_Misc_QuestionMark"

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

ZeldaUI = {
	FONT = FONT, UNKNOWN = UNKNOWN,
	Paint = Paint,
	Edge = Edge,
	EdgeColour = EdgeColour,
	Text = Text,
	Panel = Panel,
	QualityColour = QualityColour,
	Commas = Commas,
	Money = Money,
	SetMoney = SetMoney,
	HideMoney = HideMoney,
	Icon = Icon,
	SetIcon = SetIcon,
	PushButton = PushButton,
}
