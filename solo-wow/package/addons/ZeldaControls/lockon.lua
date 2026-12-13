-- Zelda of Warcraft: lock-on (Z-targeting). The Zelda of Warcraft client (Benilla) holds the lock and
-- its camera; this file answers its two events:
--   ZELDA_RIGHT_BUTTON (arg1): holding the right mouse button keeps the lock, as Ocarina's Z. Pressed
--     over an enemy ("enemy", already selected by the client) it locks that enemy; over the ground
--     ("world") the nearest enemy in front; over a friend or an object ("friend") nothing, so a click
--     still talks to it. Letting go ("up") ends a lock the button started.
--   ZELDA_LOCK (arg1 1 or 0): the lock came on or let go (also on death, 30 yards, out of sight): the
--     black bars slide in or out, and the server puts Hunter's Mark's arrow over the enemy (.zlock).
-- A Shift tap still toggles the lock on its own.

local BAR_HEIGHT = 0.08          -- each bar, as a share of the screen's height
local SLIDE = 0.25               -- seconds to slide in or out

local function enemyTargeted()
	return UnitExists("target") and not UnitIsDead("target") and UnitCanAttack("player", "target")
end

-- Lock on to the enemy in front, or let go; never onto a friend or a critter.
function ZeldaControls_ToggleLock()
	if ZeldaLockOn then
		if ZeldaLock then ZeldaLock(0) end
		return
	end
	if not enemyTargeted() then
		TargetNearestEnemy()
	end
	if enemyTargeted() and ZeldaLock then
		ZeldaLock(1)
	end
end

-- the black bars, above the world and below the interface
local bars = CreateFrame("Frame", "ZeldaLockBars", UIParent)
bars:SetFrameStrata("BACKGROUND")
bars:SetAllPoints(UIParent)
local top = bars:CreateTexture(nil, "BACKGROUND")
top:SetTexture(0, 0, 0, 1)
top:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
top:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", 0, 0)
local bottom = bars:CreateTexture(nil, "BACKGROUND")
bottom:SetTexture(0, 0, 0, 1)
bottom:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 0, 0)
bottom:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", 0, 0)
local shown, goal = 0, 0
local function place()
	local h = UIParent:GetHeight() * BAR_HEIGHT * shown
	top:SetHeight(math.max(h, 0.01))
	bottom:SetHeight(math.max(h, 0.01))
	if shown <= 0 then bars:Hide() else bars:Show() end
end
bars:SetScript("OnUpdate", function()
	if shown == goal then return end
	local step = (arg1 or 0.016) / SLIDE
	if goal > shown then shown = math.min(goal, shown + step) else shown = math.max(goal, shown - step) end
	place()
end)
place()

local heldLock = false           -- the lock was started by holding the right mouse button

local events = CreateFrame("Frame", "ZeldaLockEvents", UIParent)
events:RegisterEvent("ZELDA_RIGHT_BUTTON")
events:RegisterEvent("ZELDA_LOCK")
events:SetScript("OnEvent", function()
	if event == "ZELDA_RIGHT_BUTTON" then
		if arg1 == "up" then
			if heldLock then
				heldLock = false
				if ZeldaLock then ZeldaLock(0) end
			end
		elseif arg1 == "enemy" or arg1 == "world" then
			if arg1 == "world" and not enemyTargeted() then
				TargetNearestEnemy()
			end
			if enemyTargeted() and ZeldaLock then
				heldLock = true
				ZeldaLock(1)
			end
		end
	elseif event == "ZELDA_LOCK" then
		ZeldaLockOn = (tonumber(arg1) or 0) == 1
		goal = ZeldaLockOn and 1 or 0
		bars:Show()
		SendChatMessage(ZeldaLockOn and ".zlock 1" or ".zlock 0", "SAY")
	end
end)
