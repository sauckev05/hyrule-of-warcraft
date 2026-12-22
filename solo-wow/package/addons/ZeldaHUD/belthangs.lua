-- Zelda HUD: the key ring becomes the Belt Hangs (user, 2026-12-21): its own small window, symmetric - the dagger
-- slot alone on top (the keyring's first slot, the server's dagger slot), then 3 key slots, then 4, then 4. The
-- keyring's last four slots get a row of their own only while something is in them.

local KEYRING = KEYRING_CONTAINER or -2
local ROWS = { 1, 3, 4, 4 }
local EXTRA_FIRST, EXTRA_LAST = 13, 16
local SIZE = 37
local GAP = 4
local PAD = 12
local TOP = 30
local BOTTOM = 12
local COLUMNS = 4
local DAGGER_ICON = "Interface\\Icons\\INV_Weapon_ShortBlade_01"

local belt = CreateFrame("Frame", "ZeldaBeltFrame", UIParent)
belt:SetFrameStrata("HIGH")
belt:SetToplevel(true)
belt:SetMovable(true)
belt:EnableMouse(true)
belt:SetClampedToScreen(true)
belt:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -60, 380)
belt:SetBackdrop({
	bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
	edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
	tile = true, tileSize = 32, edgeSize = 24,
	insets = { left = 6, right = 6, top = 6, bottom = 6 },
})
belt:RegisterForDrag("LeftButton")
belt:SetScript("OnDragStart", function() this:StartMoving() end)
belt:SetScript("OnDragStop", function() this:StopMovingOrSizing() end)
belt:Hide()
tinsert(UISpecialFrames, "ZeldaBeltFrame")

local title = belt:CreateFontString(nil, "OVERLAY", "GameFontNormal")
title:SetPoint("TOP", belt, "TOP", 0, -12)
title:SetText("Belt Hangs")

local close = CreateFrame("Button", nil, belt, "UIPanelCloseButton")
close:SetPoint("TOPRIGHT", belt, "TOPRIGHT", -2, -2)

-- the item button template finds its bag through its parent's id
local holder = CreateFrame("Frame", "ZeldaBeltHolder", belt)
holder:SetID(KEYRING)
holder:SetAllPoints(belt)

local function Button(slot)
	local name = "ZeldaBeltItem" .. slot
	local b = getglobal(name)
	if not b then
		b = CreateFrame("Button", name, holder, "ContainerFrameItemButtonTemplate")
		b:SetID(slot)
	end
	return b
end

local function Fill(b, slot)
	local texture, count, locked = GetContainerItemInfo(KEYRING, slot)
	local icon = getglobal(b:GetName() .. "IconTexture")
	if not texture and slot == 1 then
		-- the empty dagger slot shows a faint dagger
		SetItemButtonTexture(b, DAGGER_ICON)
		if icon then
			icon:SetAlpha(0.3)
		end
	else
		SetItemButtonTexture(b, texture)
		if icon then
			icon:SetAlpha(1)
		end
	end
	SetItemButtonCount(b, count)
	SetItemButtonDesaturated(b, locked, 0.5, 0.5, 0.5)
end

local function Place(b, row, col, inRow)
	local width = COLUMNS * SIZE + (COLUMNS - 1) * GAP
	local rowWidth = inRow * SIZE + (inRow - 1) * GAP
	b:ClearAllPoints()
	b:SetPoint("TOPLEFT", belt, "TOPLEFT", PAD + (width - rowWidth) / 2 + col * (SIZE + GAP), -(TOP + row * (SIZE + GAP)))
	b:Show()
end

local function Layout()
	local slot, rows = 1, 0
	for r, inRow in ipairs(ROWS) do
		for c = 0, inRow - 1 do
			local b = Button(slot)
			Place(b, r - 1, c, inRow)
			Fill(b, slot)
			slot = slot + 1
		end
		rows = r
	end
	local extra = false
	for s = EXTRA_FIRST, EXTRA_LAST do
		if GetContainerItemInfo(KEYRING, s) then
			extra = true
		end
	end
	for s = EXTRA_FIRST, EXTRA_LAST do
		local b = Button(s)
		if extra then
			Place(b, rows, s - EXTRA_FIRST, COLUMNS)
			Fill(b, s)
		else
			b:Hide()
		end
	end
	if extra then
		rows = rows + 1
	end
	belt:SetWidth(PAD * 2 + COLUMNS * SIZE + (COLUMNS - 1) * GAP)
	belt:SetHeight(TOP + rows * SIZE + (rows - 1) * GAP + BOTTOM)
end

local function Refresh()
	if belt:IsVisible() then Layout() end
end

belt:SetScript("OnShow", function()
	Layout()
	PlaySound("KeyRingOpen")
end)
belt:SetScript("OnHide", function()
	PlaySound("KeyRingClose")
end)
belt:RegisterEvent("BAG_UPDATE")
belt:RegisterEvent("ITEM_LOCK_CHANGED")
belt:RegisterEvent("PLAYER_ENTERING_WORLD")
belt:SetScript("OnEvent", Refresh)

-- the key ring button and every way of opening the key ring open the Belt Hangs
local function Toggle()
	if belt:IsVisible() then belt:Hide() else belt:Show() end
end
ToggleKeyRing = Toggle
local origToggleBag = ToggleBag
ToggleBag = function(id)
	if id == KEYRING then Toggle() elseif origToggleBag then origToggleBag(id) end
end
local origOpenBag = OpenBag
OpenBag = function(id)
	if id == KEYRING then belt:Show() elseif origOpenBag then origOpenBag(id) end
end
local origCloseBag = CloseBag
CloseBag = function(id)
	if id == KEYRING then belt:Hide() elseif origCloseBag then origCloseBag(id) end
end

local function NameTheButton()
	local button = getglobal("KeyRingButton")
	if not button then
		return
	end
	button:SetScript("OnEnter", function()
		GameTooltip:SetOwner(this, "ANCHOR_LEFT")
		GameTooltip:SetText("Belt Hangs")
		GameTooltip:AddLine("Your pocket dagger and your keys", 1, 1, 1)
		GameTooltip:Show()
	end)
	button:SetScript("OnLeave", function() GameTooltip:Hide() end)
end
NameTheButton()
local named = CreateFrame("Frame")
named:RegisterEvent("PLAYER_ENTERING_WORLD")
named:SetScript("OnEvent", NameTheButton)
