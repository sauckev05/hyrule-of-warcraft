-- Zelda of Warcraft: lock-on (Z-targeting). The Zelda of Warcraft client (Benilla) holds the lock and
-- its camera; this file answers its two events:
--   ZELDA_RIGHT_BUTTON (arg1): the right mouse button, pressed over an enemy ("enemy", already selected
--     by the client), the ground ("world") or a friend or object ("friend", left alone, so a click still
--     talks to it), or let go ("up"). A quick tap picks a target: the enemy under the cursor, else the next
--     enemy nearby (each tap cycles on, as Tab does); locked on with Shift, the lock moves to it. Held past
--     HOLD_DELAY it locks on, as Ocarina's Z: the enemy picked (so tap until the right one is picked, then
--     hold), else the nearest in front; letting go ends a lock the button started.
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

local HOLD_DELAY = 0.25          -- held this long, the right button locks on; a quicker tap picks a target
local heldLock = false           -- the lock was started by holding the right mouse button
local pressedAt = nil            -- the right button is down over an enemy or the ground, since then
local pressedOver = nil          -- "enemy" or "world"
local rightDown = false          -- the right button is down (over an enemy or the ground)

-- TargetNearestEnemy takes effect after this code returns (the client applies it with the frame), so what
-- follows a pick waits a moment for it: "lock" locks on if an enemy is picked, "mark" moves the lock's arrow
local after, afterAt = nil, 0
local AFTER_DELAY = 0.05

-- held long enough: lock on to the enemy picked, else the nearest in front
local function LockHeld()
	pressedAt = nil
	if ZeldaLockOn then
		return
	end
	if enemyTargeted() then
		heldLock = true
		if ZeldaLock then ZeldaLock(1) end
		return
	end
	TargetNearestEnemy()
	after, afterAt = "lock", GetTime()
end

-- a quick tap: the enemy under the cursor (the client selected it already), else the next one nearby;
-- while locked on, the lock (and its arrow) moves to the new pick
local function TapPick(over)
	if over ~= "enemy" or not enemyTargeted() then
		TargetNearestEnemy()
	end
	if ZeldaLockOn then
		after, afterAt = "mark", GetTime()
	end
end

local function RunAfter()
	local what = after
	after = nil
	if not enemyTargeted() then
		return
	end
	if what == "lock" then
		if rightDown and not ZeldaLockOn and ZeldaLock then
			heldLock = true
			ZeldaLock(1)
		end
	elseif what == "mark" and ZeldaLockOn then
		SendChatMessage(".zlock 1", "SAY")
	end
end

local events = CreateFrame("Frame", "ZeldaLockEvents", UIParent)
events:RegisterEvent("ZELDA_RIGHT_BUTTON")
events:RegisterEvent("ZELDA_LOCK")
events:SetScript("OnUpdate", function()
	if pressedAt and GetTime() - pressedAt >= HOLD_DELAY then
		LockHeld()
	end
	if after and GetTime() - afterAt >= AFTER_DELAY then
		RunAfter()
	end
end)
events:SetScript("OnEvent", function()
	if event == "ZELDA_RIGHT_BUTTON" then
		if arg1 == "up" then
			rightDown = false
			if pressedAt then
				pressedAt = nil
				TapPick(pressedOver)
			elseif heldLock then
				heldLock = false
				if ZeldaLock then ZeldaLock(0) end
			end
		elseif arg1 == "enemy" or arg1 == "world" then
			pressedAt = GetTime()
			pressedOver = arg1
			rightDown = true
		end
	elseif event == "ZELDA_LOCK" then
		ZeldaLockOn = (tonumber(arg1) or 0) == 1
		goal = ZeldaLockOn and 1 or 0
		bars:Show()
		SendChatMessage(ZeldaLockOn and ".zlock 1" or ".zlock 0", "SAY")
	end
end)
