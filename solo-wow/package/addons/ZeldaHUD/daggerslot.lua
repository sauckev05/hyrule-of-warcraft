-- Zelda HUD: the dagger slot on the character sheet (disarm and dagger mode, 2026-12-21). A small slot like
-- the ammo slot, beside the weapons: any dagger in the game goes here and nowhere else in the hands. It is the
-- keyring's first slot on the server (KEYRING_CONTAINER, slot 1), so a dagger is dropped on it, dragged off it,
-- and shown from there. With no weapon in the main hand (levels 1-4) or disarmed, the hero fights with it.

local KEYRING = KEYRING_CONTAINER or -2
local EMPTY_ICON = "Interface\\Icons\\INV_Weapon_ShortBlade_01"

local slot = CreateFrame("Button", "ZeldaDaggerSlot", UIParent)
slot:SetWidth(26)
slot:SetHeight(26)
slot:SetFrameStrata("HIGH")
slot:RegisterForClicks("LeftButtonUp", "RightButtonUp")
slot:RegisterForDrag("LeftButton")
slot:Hide()

local border = slot:CreateTexture(nil, "BACKGROUND")
border:SetTexture("Interface\\Buttons\\UI-Quickslot2")
border:SetWidth(44)
border:SetHeight(44)
border:SetPoint("CENTER", slot, "CENTER", 0, 0)

local icon = slot:CreateTexture(nil, "ARTWORK")
icon:SetAllPoints(slot)

local label = slot:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
label:SetPoint("TOP", slot, "BOTTOM", 0, -2)
label:SetText("Dagger")

local function Refresh()
	local texture = GetContainerItemInfo(KEYRING, 1)
	if texture then
		icon:SetTexture(texture)
		icon:SetAlpha(1)
		icon:SetVertexColor(1, 1, 1)
	else
		icon:SetTexture(EMPTY_ICON)
		icon:SetAlpha(0.35)
		icon:SetVertexColor(0.6, 0.6, 0.6)
	end
end

-- beside the weapons: right of the ammo slot when the sheet has one, else right of the ranged slot
local function Place()
	local anchor = getglobal("CharacterAmmoSlot") or getglobal("CharacterRangedSlot")
	if not anchor then
		return false
	end
	slot:SetParent(anchor:GetParent() or PaperDollFrame)
	slot:ClearAllPoints()
	slot:SetPoint("LEFT", anchor, "RIGHT", 10, 0)
	return true
end

slot:SetScript("OnClick", function()
	-- a dagger on the cursor goes in (swapping out the one there); otherwise the dagger comes up on the cursor
	PickupContainerItem(KEYRING, 1)
	Refresh()
end)
slot:SetScript("OnDragStart", function()
	PickupContainerItem(KEYRING, 1)
	Refresh()
end)
slot:SetScript("OnReceiveDrag", function()
	PickupContainerItem(KEYRING, 1)
	Refresh()
end)
slot:SetScript("OnEnter", function()
	GameTooltip:SetOwner(this, "ANCHOR_RIGHT")
	local link = GetContainerItemLink(KEYRING, 1)
	if link then
		local _, _, item = string.find(link, "|H(item:[%d:]+)|h")
		if item then
			GameTooltip:SetHyperlink(item)
		end
	else
		GameTooltip:SetText("Dagger slot")
		GameTooltip:AddLine("Any dagger. With no weapon in your main hand, or when you are disarmed,", 1, 1, 1)
		GameTooltip:AddLine("you fight with it: fast swings and rolls only.", 1, 1, 1)
	end
	GameTooltip:Show()
end)
slot:SetScript("OnLeave", function()
	GameTooltip:Hide()
end)

local events = CreateFrame("Frame")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("BAG_UPDATE")
events:RegisterEvent("UNIT_INVENTORY_CHANGED")
events:RegisterEvent("ITEM_LOCK_CHANGED")
events:SetScript("OnEvent", function()
	Refresh()
end)

-- shown with the character sheet only
local watch = CreateFrame("Frame")
local placed = false
watch:SetScript("OnUpdate", function()
	local sheet = getglobal("PaperDollFrame")
	if sheet and sheet:IsVisible() then
		if not placed then
			placed = Place()
		end
		if placed and not slot:IsVisible() then
			Refresh()
			slot:Show()
		end
	elseif slot:IsVisible() then
		slot:Hide()
	end
end)
