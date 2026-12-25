-- Zelda Controls: Ocarina of Time style combat for World of Warcraft 1.12.
-- The moves themselves run on the Azeroth Solo server (.zslash, .zspin, .zroll, .zflip, .zshield, .zboomerang, .zbow).
-- Your equipped weapons set the style: one-hander + shield (quick, can block), two-hander like the
-- Biggoron's Sword (slow, wide, long reach, no shield), or two weapons (both hands strike, no shield).

BINDING_HEADER_ZELDA = "Zelda Controls"
BINDING_NAME_ZELDA_ATTACK = "Sword (hold, then release for Spin Attack / Shield Slam in Defensive Stance)"
BINDING_NAME_ZELDA_SHIELD = "Shield (hold)"
BINDING_NAME_ZELDA_ROLL = "Roll forward"
BINDING_NAME_ZELDA_ROLL_LEFT = "Roll left"
BINDING_NAME_ZELDA_ROLL_RIGHT = "Roll right"
BINDING_NAME_ZELDA_FLIP = "Backflip"
BINDING_NAME_ZELDA_BOW = "Fire bow / ranged weapon (hold, then release for a Charged Shot: double damage and a sure critical strike)"
BINDING_NAME_ZELDA_HOOK = "Boomerang (stuns or disarms)"
BINDING_NAME_ZELDA_POTION = "Drink the potion in the potion slot"
BINDING_NAME_ZELDA_MOUNT = "Ride the mount in the mount slot (again to get off)"
BINDING_NAME_ZELDA_INVENTORY = "Character, bags and key ring"
BINDING_NAME_ZELDA_SUBSCREEN = "Subscreen (spellbook, talents, quests, map, menu)"
BINDING_NAME_ZELDA_SUB_PREV = "Subscreen: previous screen"
BINDING_NAME_ZELDA_SUB_NEXT = "Subscreen: next screen"
BINDING_NAME_ZELDA_STANCE_PREV = "Previous stance"
BINDING_NAME_ZELDA_STANCE_NEXT = "Next stance"
BINDING_NAME_ZELDA_TARGET = "Z-Target (hold to lock on) - tapping Shift already toggles it"

local SPIN_HOLD = 0.8
local BOW_HOLD = SPIN_HOLD * 2   -- a Charged Shot takes twice as long to charge as the sword
local attackDownAt = nil
local bowDownAt = nil          -- the bow key is held: a Charged Shot when it is let go after BOW_HOLD
local BOW_DRAW_DELAY = 0.25    -- held this long, the hero stops and draws; a quicker tap shoots on the move
local bowDrawing = false       -- ".zbow draw" went out: the hero stands rooted until the key is let go

-- the roll the Zelda client tumbles the hero through when the server's push lands: 1 forward,
-- 2 left, 3 right, 4 the backflip; locked on, 5 and 6 the side jumps (no tumble) and 7 the jump
-- attack (the leaping strike, sword raised in the air, the slash as he lands)
local ROLL_KINDS = { [".zroll f"] = 1, [".zroll l"] = 2, [".zroll r"] = 3, [".zflip"] = 4,
	[".zroll l 5 j"] = 5, [".zroll r 5 j"] = 6, [".zjump"] = 7 }

-- Dagger mode (the server's hidden "ZDAGGER:1" / "ZDAGGER:0"): no weapon in the main hand (levels 1-4) or
-- disarmed, the hero fights with the dagger slot's dagger - sword swings and rolls only: no charged attacks, no
-- key 2, no shield, no bow, no jump attack (key 5 locked on forward is a forward roll)
ZeldaDaggerMode = false
local daggerEvents = CreateFrame("Frame")
daggerEvents:RegisterEvent("CHAT_MSG_SYSTEM")
daggerEvents:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 8) == "ZDAGGER:" then
		ZeldaDaggerMode = string.sub(arg1, 9, 9) == "1"
	end
end)

-- Charging a Spin Attack or an Earthbreaker the hero stands still (the Zelda client's ZeldaChargeHold: he may
-- turn, not walk or jump), and neither starts to charge while he moves or is in the air (user, 2026-12-24)
local chargeHeld = false
if ZeldaChargeHold then
	ZeldaChargeHold(false)
end
local function ChargeHoldFeet(on)
	if on ~= chargeHeld then
		chargeHeld = on
		if ZeldaChargeHold then
			ZeldaChargeHold(on)
		end
	end
end

-- how solid the weapon trails are at the blade, 0 to 1 (the Zelda client's ZeldaTrailOpacity)
local TRAIL_OPACITY = 0.25   -- option B of the approved render (user, 2026-12-24)
if ZeldaTrailOpacity then
	ZeldaTrailOpacity(TRAIL_OPACITY)
end

function ZeldaControls_Command(cmd)
	local base, key5 = string.gsub(cmd, " 5$", "")  -- key 5's rolls carry a " 5" for the server
	if chargeHeld and (ROLL_KINDS[cmd] or ROLL_KINDS[base]) then
		return                                       -- no roll, flip or jump attack out of a charge
	end
	if ROLL_KINDS[cmd] then
		base, key5 = cmd, 1                          -- the locked-on moves: key 5 too
	end
	if ROLL_KINDS[base] and ZeldaRollAnim then
		-- key 5 also tells the client, which strikes the mount as the press spurs it in the saddle
		-- at five red circles the server takes no more spurs, so the rider does not strike the mount
		ZeldaRollAnim(ROLL_KINDS[base], key5 > 0 and not (ZeldaSpurCount and ZeldaSpurCount >= 5))
	end
	SendChatMessage(cmd, "SAY")
end

-- The movement keys held right now, for key 5: every key runs its binding's body, so wrapping the
-- movement functions sees each press (Start) and release (Stop). Turning and strafing both count
-- as going left or right.
local held = {}
local function Track(startName, stopName, way)
	local start, stop = getglobal(startName), getglobal(stopName)
	if not start or not stop then
		return
	end
	setglobal(startName, function(a1, a2, a3)
		held[way] = true
		return start(a1, a2, a3)
	end)
	setglobal(stopName, function(a1, a2, a3)
		held[way] = nil
		return stop(a1, a2, a3)
	end)
end
Track("MoveForwardStart", "MoveForwardStop", "forward")
Track("MoveBackwardStart", "MoveBackwardStop", "back")
Track("TurnLeftStart", "TurnLeftStop", "turnLeft")
Track("TurnRightStart", "TurnRightStop", "turnRight")
Track("StrafeLeftStart", "StrafeLeftStop", "strafeLeft")
Track("StrafeRightStart", "StrafeRightStop", "strafeRight")

-- Key 5: the roll goes the way the hero is moving - backward a backflip, left or right a side
-- roll while the right mouse button is held (A/D then strafe), forward or standing (or A/D alone,
-- which only turn) the forward roll. In the saddle the server spurs the mount instead, whichever
-- way (the " 5" tells it the press came from key 5).
function ZeldaControls_Roll()
	local cmd = ".zroll f"
	local steering = IsMouselooking and IsMouselooking()
	local left = held.turnLeft or held.strafeLeft
	local right = held.turnRight or held.strafeRight
	-- Locked on (Z-targeting) the moves are Link's: back the backflip, left or right the side jump,
	-- forward (or standing) the jump attack at the locked enemy
	if ZeldaLockOn then
		if held.back then
			cmd = ".zflip 5"
		elseif left and not right then
			cmd = ".zroll l 5 j"
		elseif right and not left then
			cmd = ".zroll r 5 j"
		elseif ZeldaDaggerMode then
			cmd = ".zroll f 5"
		else
			cmd = ".zjump"
		end
		ZeldaControls_Command(cmd)
		return
	end
	if held.back then
		cmd = ".zflip"
	elseif steering and (held.turnLeft or held.strafeLeft) and not (held.turnRight or held.strafeRight) then
		cmd = ".zroll l"
	elseif steering and (held.turnRight or held.strafeRight) and not (held.turnLeft or held.strafeLeft) then
		cmd = ".zroll r"
	end
	ZeldaControls_Command(cmd .. " 5")
end

-- The Spin Attack's charge bar: a cast bar (like Slam's) that fills while the sword key is held,
-- and turns green when the spin is ready to be let go.
local SPIN_BAR_DELAY = 0.15        -- a quick tap never shows the bar
local spinBar = CreateFrame("StatusBar", "ZeldaSpinBar", UIParent)
spinBar:SetWidth(195)
spinBar:SetHeight(13)
spinBar:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 175)
spinBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
spinBar:SetMinMaxValues(0, SPIN_HOLD)
spinBar:SetValue(0)
spinBar:Hide()
local spinBg = spinBar:CreateTexture(nil, "BACKGROUND")
spinBg:SetAllPoints(spinBar)
spinBg:SetTexture(0, 0, 0, 0.5)
local spinBorder = spinBar:CreateTexture(nil, "OVERLAY")
spinBorder:SetTexture("Interface\\CastingBar\\UI-CastingBar-Border")
spinBorder:SetWidth(256)
spinBorder:SetHeight(64)
spinBorder:SetPoint("TOP", spinBar, "TOP", 0, 28)
local spinSpark = spinBar:CreateTexture(nil, "OVERLAY")
spinSpark:SetTexture("Interface\\CastingBar\\UI-CastingBar-Spark")
spinSpark:SetBlendMode("ADD")
spinSpark:SetWidth(32)
spinSpark:SetHeight(32)
local spinText = spinBar:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
spinText:SetPoint("TOP", spinBar, "TOP", 0, 5)

-- The charged attack follows the stance: in Defensive Stance with a shield a Shield Slam (stuns the
-- enemies in front for 2 seconds, damage = the shield's armor), in Berserker Stance Earthbreaker
-- (a 5 second charge and a full rage bar, all of it spent: the Kneel Smash and Ouro's mound running 16 yd
-- ahead, 3x attack power; Berserk Fury +50% critical strike damage for 10 s), otherwise the Spin Attack.
local EARTHBREAKER_SECONDS = 1.5  -- the Kneel Smash's animation length
local EARTHBREAKER_HOLD = 3.0     -- Earthbreaker charges for 3 seconds (the other charged attacks: SPIN_HOLD)
local EARTHBREAKER_STEP = 11      -- Benilla's ZeldaSwingAnim step for the Kneel Smash (clip 156)
local EARTHBREAKER_GUARD = 6      -- Benilla's ZeldaGuardAnim kind: the Kneel Smash held raised while charging
local EARTHBREAKER_RAISE = 0.2    -- seconds the two-hander takes to come up into the charge pose
local ebCharging = false          -- the charge pose is held (ZeldaGuardAnim kind 6)
local SPIN_CHARGE_GUARD = 8       -- Benilla's ZeldaGuardAnim kind: the Spin Attack's charge pose, Link's sword held back low
local SPIN_CHARGE_RAISE = 0.2     -- seconds the sword takes to come back into the charge pose
local spinCharging = false        -- the Spin Attack's charge pose is held (ZeldaGuardAnim kind 8)
local function ChargedAttackName()
	for i = 1, (GetNumShapeshiftForms and GetNumShapeshiftForms() or 0) do
		local _, name, active = GetShapeshiftFormInfo(i)
		if active and name == "Berserker Stance" then
			return "Earthbreaker"
		end
		if active and name == "Defensive Stance" then
			local link = GetInventoryItemLink("player", 17)
			local _, _, id = string.find(link or "", "item:(%d+)")
			if id then
				local _, _, _, _, _, _, _, equipLoc = GetItemInfo(tonumber(id))
				if equipLoc == "INVTYPE_SHIELD" then
					return "Shield Slam"
				end
			end
		end
	end
	return "Spin Attack"
end

local function SpinRageShort()
	if UnitPowerType("player") ~= 1 then
		return false
	end
	-- Earthbreaker takes a full rage bar, always
	if ChargedAttackName() == "Earthbreaker" then
		return UnitMana("player") < UnitManaMax("player")
	end
	return UnitMana("player") < 50
end

-- how long the sword key charges: Earthbreaker 3 s, the rest SPIN_HOLD
local function ChargeHold()
	if ChargedAttackName() == "Earthbreaker" then
		return EARTHBREAKER_HOLD
	end
	return SPIN_HOLD
end

spinBar:SetScript("OnUpdate", function()
	local downAt = attackDownAt or bowDownAt
	if not downAt then
		this:Hide()
		return
	end
	local held = GetTime() - downAt
	local name = attackDownAt and ChargedAttackName() or "Charged Shot"
	local hold = attackDownAt and ChargeHold() or BOW_HOLD
	this:SetMinMaxValues(0, hold)
	this:SetValue(math.min(held, hold))
	spinSpark:SetPoint("CENTER", this, "LEFT", 195 * math.min(held, hold) / hold, 0)
	if held >= hold then
		if attackDownAt and SpinRageShort() then
			this:SetStatusBarColor(0.6, 0.6, 0.6)
			spinText:SetText(name .. (name == "Earthbreaker" and " - needs full rage" or " - not enough rage"))
		else
			this:SetStatusBarColor(0.0, 1.0, 0.0)
			spinText:SetText(name .. " - release!")
		end
		spinSpark:Hide()
	else
		this:SetStatusBarColor(1.0, 0.7, 0.0)
		spinText:SetText(name)
		spinSpark:Show()
	end
end)

-- shows the bar once the key has been held a moment; a bow held past BOW_DRAW_DELAY starts the draw
-- (the hero stops and the bow comes up in slow motion, full draw as the bar fills)
local spinWatch = CreateFrame("Frame", "ZeldaSpinWatch", UIParent)
-- the press whose charge the server was told of (".zcharge": elites and bosses raise their counter guard)
local chargeTold = nil
spinWatch:SetScript("OnUpdate", function()
	-- held while still moving (or after a hop): the charge starts over until he stands
	if attackDownAt and not ebCharging and not spinCharging and ZeldaOnTheMove and ZeldaOnTheMove() > 0
			and ChargedAttackName() ~= "Shield Slam" then
		attackDownAt = GetTime()
		spinBar:Hide()
	end
	-- (disarmed in the middle of a charge, his feet are free at once)
	ChargeHoldFeet(attackDownAt ~= nil and not ZeldaDaggerMode and (ebCharging or spinCharging))
	local downAt = attackDownAt or bowDownAt
	if downAt and not spinBar:IsVisible() and GetTime() - downAt >= SPIN_BAR_DELAY then
		spinBar:Show()
	end
	if downAt and chargeTold ~= downAt and GetTime() - downAt >= SPIN_BAR_DELAY then
		chargeTold = downAt
		SendChatMessage(".zcharge", "SAY")
	end
	-- Earthbreaker's charge: the two-hander comes up before the hero and stays there until the key is let go
	if attackDownAt and not ebCharging and ZeldaGuardAnim and GetTime() - attackDownAt >= SPIN_BAR_DELAY
			and ChargedAttackName() == "Earthbreaker" and not SpinRageShort() then
		ebCharging = true
		ZeldaGuardAnim(EARTHBREAKER_GUARD, true, EARTHBREAKER_RAISE)
	end
	-- the Spin Attack's charge, as Link charges it: the sword drawn back low, held until the key is let go
	if attackDownAt and not spinCharging and not ebCharging and ZeldaGuardAnim and GetTime() - attackDownAt >= SPIN_BAR_DELAY
			and ChargedAttackName() == "Spin Attack" and not SpinRageShort() then
		spinCharging = true
		ZeldaGuardAnim(SPIN_CHARGE_GUARD, true, SPIN_CHARGE_RAISE)
		ZeldaControls_Command(".zshine on")     -- the sword shines as a sharpening stone leaves it
	end
	if bowDownAt and not bowDrawing and not attackDownAt and GetTime() - bowDownAt >= BOW_DRAW_DELAY then
		bowDrawing = true
		ZeldaControls_Command(".zbow draw")
		if ZeldaGuardAnim then
			ZeldaGuardAnim(3, true, math.max(0.1, BOW_HOLD - (GetTime() - bowDownAt)))
		end
	end
end)

-- The sword combo, as Link swings: a right slash, a left slash, then a special strike (Heroic
-- Strike's). A swing locks the sword until its animation is done - pressing mid-swing does
-- nothing - and how long that takes follows the weapon's speed. Keep in step with the server's
-- SlashDurationMs (ZeldaCommands.cpp).
local COMBO_STEPS = 3
-- Two weapons: right, left, right, left, then the Cross Cut with both (user, 2026-12-25). The client and the
-- server know the three kinds of swing (1 right, 2 left, 3 the finishing blow); this is their order.
local DUAL_COMBO = { 1, 2, 1, 2, 3 }
local COMBO_CHAIN = 1.1          -- seconds after a swing ends that the next one still continues the combo
local swingReadyAt = 0
local comboStep = 0

local TWO_HANDED_SLOWER = 1.5   -- a two-handed weapon swings 50% slower

local function MainHandTwoHanded()
	if ZeldaDaggerMode then
		return false
	end
	local link = GetInventoryItemLink("player", 16)
	if not link then return false end
	local _, _, id = string.find(link, "item:(%d+)")
	if not id then return false end
	local _, _, _, _, _, _, _, equipLoc = GetItemInfo(tonumber(id))
	return equipLoc == "INVTYPE_2HWEAPON"
end

-- a one-handed weapon in each hand (never in dagger mode, where the dagger is alone)
local function DualWielding()
	if ZeldaDaggerMode or not GetInventoryItemLink("player", 16) or MainHandTwoHanded() then
		return false
	end
	local _, _, id = string.find(GetInventoryItemLink("player", 17) or "", "item:(%d+)")
	if not id then
		return false
	end
	local _, _, _, _, _, _, _, equipLoc = GetItemInfo(tonumber(id))
	return equipLoc == "INVTYPE_WEAPON" or equipLoc == "INVTYPE_WEAPONOFFHAND"
end

-- Flurry speeds every combo swing by its percentage (10% per rank step: 10/15/20/25/30) instead
-- of the auto attack. Keep in step with the server's ZeldaFlurryPercent.
local function FlurryPercent()
	local up = false
	for i = 1, 32 do
		local texture = UnitBuff("player", i)
		if not texture then break end
		if string.find(string.lower(texture), "ghoulfrenzy") then
			up = true
			break
		end
	end
	if not up then return 0 end
	for tab = 1, (GetNumTalentTabs() or 0) do
		for i = 1, (GetNumTalents(tab) or 0) do
			local name, _, _, _, rank = GetTalentInfo(tab, i)
			if name == "Flurry" then
				return (rank and rank > 0) and (5 + 5 * rank) or 0
			end
		end
	end
	return 0
end

function ZeldaControls_SwingTime(step)
	local speed = UnitAttackSpeed("player") or 2.0
	local t
	if step >= COMBO_STEPS then
		t = math.min(1.4, math.max(0.4, speed * 0.35))
	else
		t = math.min(1.0, math.max(0.3, speed * 0.25))
	end
	if MainHandTwoHanded() then
		t = t * TWO_HANDED_SLOWER
	end
	return t / (1 + FlurryPercent() / 100)
end

-- Flurry Rush (after a Dash Step just before a heavy blow, the server's "ZFLURRY:ms"): for its few seconds
-- every sword press is an instant hit, the hands taking turns, and the screen is tinted blue
local FLURRY_SWING = 0.18
local flurryUntil = 0
local flurryHand = 0

function ZeldaControls_Slash()
	local now = GetTime()
	if now < flurryUntil then
		if now < swingReadyAt then
			return
		end
		flurryHand = 3 - (flurryHand == 1 and 1 or 2)   -- right, left, right, left until it ends
		swingReadyAt = now + FLURRY_SWING
		if ZeldaSwingAnim then
			ZeldaSwingAnim(ZeldaDaggerMode and 1 or flurryHand, FLURRY_SWING)
			ZeldaControls_Command(".zslash " .. flurryHand .. " 1 0")
		else
			ZeldaControls_Command(".zslash " .. flurryHand .. " 0")
		end
		return
	end
	if now < swingReadyAt then
		return
	end
	-- dagger mode only stabs, never the finishing blow; two weapons take turns, then cross (DUAL_COMBO)
	local dual = DualWielding()
	local steps = ZeldaDaggerMode and 1 or dual and table.getn(DUAL_COMBO) or COMBO_STEPS
	if now > swingReadyAt + COMBO_CHAIN or comboStep >= steps then
		comboStep = 0
	end
	comboStep = comboStep + 1
	local swing = dual and DUAL_COMBO[comboStep] or comboStep
	local duration = ZeldaControls_SwingTime(swing)
	swingReadyAt = now + duration
	-- the Zelda of Warcraft client (Benilla) plays the exact swing; the stock client gets the
	-- server's usual swing animation
	if ZeldaSwingAnim then
		-- in the air the press is the plunge only from double-jump height (Benilla says so); the
		-- server takes the client's word, so a single jump just swings on both sides
		local plunge = (ZeldaPlungeReady and ZeldaPlungeReady()) and 1 or 0
		ZeldaSwingAnim(swing, duration)
		ZeldaControls_Command(".zslash " .. swing .. " 1 " .. plunge)
	else
		ZeldaControls_Command(".zslash " .. swing .. " 0")
	end
end

function ZeldaControls_Attack(state)
	if state == "down" then
		-- no charged attack can even start charging without its rage (Earthbreaker a full bar, the Spin Attack and
		-- Shield Slam's charge their share): the press is just a swing (no bar, no pose), so holding the key never
		-- wastes time
		-- pressed in the air it never charges (the server refuses that spin too)
		if SpinRageShort() or ZeldaDaggerMode or (ZeldaOnTheMove and ZeldaOnTheMove() == 2) then
			attackDownAt = nil
		else
			attackDownAt = GetTime()
		end
		ZeldaControls_Slash()
	else
		if attackDownAt and GetTime() - attackDownAt >= ChargeHold() then
			-- the Zelda client plays Earthbreaker's Kneel Smash itself: from the held charge pose (letting
			-- go plays the rest, the smash), or whole when the pose never came up
			if ebCharging and not SpinRageShort() then
				ebCharging = false
				ZeldaGuardAnim(EARTHBREAKER_GUARD, false)
				ZeldaControls_Command(".zspin 1")
			elseif ChargedAttackName() == "Earthbreaker" and ZeldaSwingAnim and not SpinRageShort() then
				ZeldaSwingAnim(EARTHBREAKER_STEP, EARTHBREAKER_SECONDS)
				ZeldaControls_Command(".zspin 1")
			else
				ZeldaControls_Command(".zspin")
			end
		end
		-- let go before the bar filled (or without the rage): the charge pose goes, no smash
		if ebCharging then
			ebCharging = false
			ZeldaGuardAnim(EARTHBREAKER_GUARD, false, -1)
		end
		-- the Spin Attack's charge pose goes either way (straight back to the stance): the spin, when the bar
		-- was full, is the server's
		if spinCharging then
			spinCharging = false
			ZeldaGuardAnim(SPIN_CHARGE_GUARD, false, -1)
			ZeldaControls_Command(".zshine off")
		end
		attackDownAt = nil
		ChargeHoldFeet(false)
		spinBar:Hide()
	end
end

-- The bow key: a tap fires at once when it is let go, and the hero keeps walking or running; held
-- past BOW_DRAW_DELAY the hero stops to draw (spinWatch), and held until the bar is full it lets fly a
-- Charged Shot with double damage that always strikes critically (".zbow 1"). Works from the saddle too.
local function Riding()
	return ZeldaSpurCount and ZeldaSpurCount >= 0      -- ZeldaHUD's spur circles show while he rides
end

function ZeldaControls_Bow(state)
	if ZeldaDaggerMode then
		bowDownAt = nil
		return
	end
	-- in the saddle the bow only shoots, on the key's release: no draw, no Charged Shot
	if Riding() then
		if state ~= "down" and not bowDownAt and not attackDownAt then
			ZeldaControls_Command(".zbow")
			return
		end
		if state == "down" then
			bowDownAt = nil
			return
		end
	end
	if state == "down" then
		if not attackDownAt then
			bowDownAt = GetTime()
			bowDrawing = false
		end
		return
	end
	if not bowDownAt then
		return
	end
	local charged = GetTime() - bowDownAt >= BOW_HOLD
	bowDownAt = nil
	if bowDrawing and ZeldaGuardAnim then
		ZeldaGuardAnim(3, false)
	end
	bowDrawing = false
	if not attackDownAt then
		spinBar:Hide()
	end
	ZeldaControls_Command(charged and ".zbow 1" or ".zbow")
end

-- The guard key: with a shield it raises the shield (80% less damage from the front). Holding the key
-- holds the guard pose - the Zelda of Warcraft client stops the block clip at its highest point
-- (ZeldaGuardAnim) - and a quick click plays the whole clip once. Without a shield it is Guard Crush or
-- Dash Step (below).
local shieldUp = false
local guardKind = 1

-- The guard key without a shield (the weapon parry is gone):
-- - a two-hander: Guard Crush (".zcrush", locked on ".zcrush l"), a 20-yard charge straight ahead with
--   Intercept's look, striking every enemy in the way - a heavy blow being wound up (the red glow) or an
--   enemy's guard is broken, the enemy staggered 2 s (an elite or dungeon boss winding up: staggered); 20 rage,
--   no cooldown; the trail blue;
-- - one-handers: Dash Step (".zdash"), only while an enemy near is winding up or on guard - the server says
--   so ("ZDASH:1" / "ZDASH:0") and a blue "!" shows over the hero's head - a dash round to its back into a Flurry Rush;
--   10 s cooldown, no "!" until it is over.
local dashOpen = false
-- the cue: a blue "!" over the hero's head (the Zelda client's ZeldaGuardAnim(7, on))
local function DashCue(on)
	if ZeldaGuardAnim then
		ZeldaGuardAnim(7, on)
	end
end
local dashEvents = CreateFrame("Frame")
dashEvents:RegisterEvent("CHAT_MSG_SYSTEM")
dashEvents:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 6) == "ZDASH:" then
		dashOpen = string.sub(arg1, 7, 7) == "1"
		DashCue(dashOpen)
	end
end)

function ZeldaControls_GuardMove()
	if chargeHeld or (IsFalling and IsFalling()) then
		return                                       -- nor a Guard Crush or Dash Step out of a charge
	end
	if MainHandTwoHanded() then
		ZeldaControls_Command(ZeldaLockOn and ".zcrush l" or ".zcrush")
		return
	end
	if dashOpen then
		dashOpen = false
		DashCue(false)
		ZeldaControls_Command(".zdash")
	end
end

local function HasShield()
	local link = GetInventoryItemLink("player", 17)
	local _, _, id = string.find(link or "", "item:(%d+)")
	if not id then
		return false
	end
	local _, _, _, _, _, _, _, equipLoc = GetItemInfo(tonumber(id))
	return equipLoc == "INVTYPE_SHIELD"
end

function ZeldaControls_Shield(state)
	local wanted = (state == "down")
	-- dagger mode: no shield, no key-2 move (a raised guard still comes down)
	if ZeldaDaggerMode and wanted then
		return
	end
	-- no guard in the air: the server refuses one mid-jump too, so the pose never starts there
	if wanted and IsFalling and IsFalling() then
		return
	end
	-- without a shield the key is a move of its own: Guard Crush with a two-hander, Dash Step with
	-- one-handers (ZeldaControls_GuardMove); letting go does nothing
	if not HasShield() then
		if wanted then
			ZeldaControls_GuardMove()
		end
		return
	end
	if wanted ~= shieldUp then
		shieldUp = wanted
		if wanted then
			guardKind = 1
		end
		if ZeldaGuardAnim and guardKind > 0 then
			ZeldaGuardAnim(guardKind, wanted)
		end
		ZeldaControls_Command(wanted and ".zshield on" or ".zshield off")
	end
end

-- A Shift combo (side roll, backflip) was used during this Shift press, so releasing Shift must
-- not toggle the lock.
local shiftComboUsed = false
function ZeldaControls_ShiftMove(cmd)
	shiftComboUsed = true
	ZeldaControls_Command(cmd)
end

-- Tap Shift to lock on, again to let go (or hold the right mouse button): ZeldaControls_ToggleLock in
-- lockon.lua, which picks the nearest enemy in front when nothing hostile is selected.

-- Hold to lock on, as in Ocarina of Time. The camera lock exists in the Zelda of Warcraft client
-- (Benilla); in the stock client this simply targets the nearest enemy.
function ZeldaControls_Target(state)
	if state == "up" then
		if ZeldaLock then ZeldaLock(0) end
		return
	end
	if not UnitExists("target") or UnitIsDead("target") or not UnitCanAttack("player", "target") then
		TargetNearestEnemy()
	end
	-- enemies only: never a friend or a critter
	if ZeldaLock and UnitExists("target") and not UnitIsDead("target") and UnitCanAttack("player", "target") then
		ZeldaLock(1)
	end
end

-- default keys, applied once per account (version 5: sword 1, bow 2, shield 3, boomerang 4, roll 5 - since
-- version 10 the guard key is 2 and the bow 3,
-- Shift+Q/E side roll, Shift+S backflip; lock-on is a tap of the Shift key itself, watched below,
-- since WoW cannot bind a lone modifier key)
local DEFAULT_KEYS = {
	{ "1", "ZELDA_ATTACK" },
	{ "2", "ZELDA_SHIELD" },
	{ "3", "ZELDA_BOW" },
	{ "4", "ZELDA_HOOK" },
	{ "5", "ZELDA_ROLL" },
	{ "6", "ZELDA_POTION" },
	{ "7", "ZELDA_MOUNT" },
	{ "8", "ZELDA_INVENTORY" },
	{ "9", "ZELDA_SUBSCREEN" },
	-- the number pad's 1-9 do the same as the top row's
	{ "NUMPAD1", "ZELDA_ATTACK" },
	{ "NUMPAD2", "ZELDA_SHIELD" },
	{ "NUMPAD3", "ZELDA_BOW" },
	{ "NUMPAD4", "ZELDA_HOOK" },
	{ "NUMPAD5", "ZELDA_ROLL" },
	{ "NUMPAD6", "ZELDA_POTION" },
	{ "NUMPAD7", "ZELDA_MOUNT" },
	{ "NUMPAD8", "ZELDA_INVENTORY" },
	{ "NUMPAD9", "ZELDA_SUBSCREEN" },
	{ "Q", "ZELDA_STANCE_PREV" },
	{ "E", "ZELDA_STANCE_NEXT" },
	{ "SHIFT-Q", "ZELDA_ROLL_LEFT" },
	{ "SHIFT-E", "ZELDA_ROLL_RIGHT" },
	{ "SHIFT-S", "ZELDA_FLIP" },
}
-- keys older versions used; freed if they still hold a Zelda move
local OLD_KEYS = { "F", "G", "R", "V", "H", "Z", "SHIFT-W", "SHIFT-A", "SHIFT-D" }
local KEYS_VERSION = 10
local HELP = "|cff33ff99Zelda Controls|r: tap the right mouse button to pick an enemy (again for the next one), hold it to lock on (or tap Shift to toggle it), 1 sword (hold = spin attack; shield slam in Defensive Stance; Earthbreaker in Berserker Stance: 3 s charge, only with full rage; 50 rage), 2 shield (hold; without a shield: Guard Crush with a two-hander, a 20-yard charge; Guard Crush needs 20 rage; Dash Step with one-handers when a blue ! shows over your head - round the enemy's back into a Flurry Rush, 10 s cooldown), 3 bow (hold = charged shot: double damage, a sure critical strike), 4 boomerang, 5 roll (locked on: forward jump attack, left/right side jump, back backflip), 6 potion slot (right-click a healing or mana potion to put it there), 7 mount slot (right-click a mount), 8 character and bags, 9 Subscreen (Left/Right arrows to turn), the number pad's 1-9 work the same, Q/E previous/next stance, Shift+Q/E side roll, Shift+S backflip."

local frame = CreateFrame("Frame", "ZeldaControlsFrame", UIParent)
frame:RegisterEvent("VARIABLES_LOADED")
frame:RegisterEvent("PLAYER_ENTERING_WORLD")
frame:SetScript("OnEvent", function()
	if event == "VARIABLES_LOADED" then
		if not ZeldaControlsDB then ZeldaControlsDB = {} end
		local was = ZeldaControlsDB.keysVersion or 0
		if was >= 5 and was < KEYS_VERSION then
			-- versions 6 to 8 only add keys (6 potion; 7 mount, 8 inventory, 9 Subscreen; Q and E
			-- stances): the rest stays as it was set
			if was < 6 then SetBinding("6", "ZELDA_POTION") end
			if was < 7 then
				SetBinding("7", "ZELDA_MOUNT")
				SetBinding("8", "ZELDA_INVENTORY")
				SetBinding("9", "ZELDA_SUBSCREEN")
			end
			if was < 8 then
				SetBinding("Q", "ZELDA_STANCE_PREV")
				SetBinding("E", "ZELDA_STANCE_NEXT")
			end
			-- version 10: the guard key (shield, Guard Crush, Dash Step) on 2 and the bow on 3
			if was < 10 then
				SetBinding("2", "ZELDA_SHIELD")
				SetBinding("3", "ZELDA_BOW")
			end
			-- version 9: the number pad's 1-9 copy whatever the top row's 1-9 do
			for i = 1, 9 do
				local action = GetBindingAction and GetBindingAction(tostring(i))
				if action and action ~= "" then
					SetBinding("NUMPAD" .. i, action)
				end
			end
			SaveBindings(1)
			ZeldaControlsDB.keysVersion = KEYS_VERSION
		elseif (ZeldaControlsDB.keysVersion or 0) < KEYS_VERSION then
			if GetBindingAction then
				for _, key in ipairs(OLD_KEYS) do
					local action = GetBindingAction(key)
					if action and string.find(action, "^ZELDA_") then
						SetBinding(key)
					end
				end
			end
			for _, kv in ipairs(DEFAULT_KEYS) do
				SetBinding(kv[1], kv[2])
			end
			SaveBindings(1)
			ZeldaControlsDB.keysVersion = KEYS_VERSION
		end
	elseif event == "PLAYER_ENTERING_WORLD" then
		DEFAULT_CHAT_FRAME:AddMessage(HELP .. " Change them in Key Bindings.")
	end
end)

-- Z-targeting on Shift: a quick tap toggles the lock (on, then off with the next tap). Holding
-- Shift for a Shift combo (side roll, backflip) or for longer than a tap does not toggle it. Not
-- while typing in chat.
local SHIFT_TAP = 0.35
local shiftHeld = false
local shiftDownAt = 0
local shiftWatcher = CreateFrame("Frame", "ZeldaControlsShiftWatcher", UIParent)
shiftWatcher:SetScript("OnUpdate", function()
	local down = IsShiftKeyDown() and true or false
	if down and ChatFrameEditBox and ChatFrameEditBox:IsVisible() then
		down = false
		shiftComboUsed = true
	end
	if down == shiftHeld then return end
	shiftHeld = down
	if down then
		shiftDownAt = GetTime()
		shiftComboUsed = false
	elseif not shiftComboUsed and GetTime() - shiftDownAt <= SHIFT_TAP then
		ZeldaControls_ToggleLock()
	end
end)

-- (the "SHIELD UP" text above the action bar is gone, user 2026-12-20: the raised shield shows on the hero)

-- the server answers moves silently; hide the rare system replies about cooldowns from spamming
SLASH_ZELDA1 = "/zelda"
SlashCmdList["ZELDA"] = function()
	DEFAULT_CHAT_FRAME:AddMessage(HELP)
end

-- The sword pressed in the air is the plunge (the server's ".zslash" makes it one, and says so in a
-- hidden "ZPLUNGE:1" line, which ZeldaHUD keeps off the screen): its hold charges nothing, so the
-- charge bar goes and the key's release does nothing.
local plungeEvents = CreateFrame("Frame")
plungeEvents:RegisterEvent("CHAT_MSG_SYSTEM")
plungeEvents:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 8) == "ZPLUNGE:" then
		attackDownAt = nil
		spinBar:Hide()
	end
end)

-- Flurry Rush's blue screen (the server's hidden "ZFLURRY:ms" line): it fades out over the last moments
local FLURRY_TINT_ALPHA, FLURRY_FADE = 0.22, 0.5
local flurryTint = CreateFrame("Frame", "ZeldaFlurryTint", UIParent)
flurryTint:SetAllPoints(UIParent)
flurryTint:SetFrameStrata("BACKGROUND")
local flurryTex = flurryTint:CreateTexture(nil, "BACKGROUND")
flurryTex:SetAllPoints(flurryTint)
flurryTex:SetTexture(0.35, 0.6, 1.0)
flurryTint:Hide()
flurryTint:SetScript("OnUpdate", function()
	local left = flurryUntil - GetTime()
	if left <= 0 then
		this:Hide()
		return
	end
	this:SetAlpha(FLURRY_TINT_ALPHA * math.min(1, left / FLURRY_FADE))
end)
local flurryEvents = CreateFrame("Frame")
flurryEvents:RegisterEvent("CHAT_MSG_SYSTEM")
flurryEvents:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 8) == "ZFLURRY:" then
		local ms = tonumber(string.sub(arg1, 9)) or 3000
		flurryUntil = GetTime() + ms / 1000
		flurryHand = 0
		comboStep = 0                   -- the combo starts over after it
		swingReadyAt = 0
		flurryTint:SetAlpha(FLURRY_TINT_ALPHA)
		flurryTint:Show()
	end
end)

-- Shield Cleave (One-Handed Weapon Specialization: the fifth block in a row strikes every enemy around;
-- the server's hidden "ZCLEAVE:1" line): the hero's sword swing plays over the raised shield, and the
-- Zelda client brings the shield back up after it
local CLEAVE_STEP = 1
local cleaveEvents = CreateFrame("Frame")
cleaveEvents:RegisterEvent("CHAT_MSG_SYSTEM")
cleaveEvents:SetScript("OnEvent", function()
	if arg1 and string.sub(arg1, 1, 8) == "ZCLEAVE:" and ZeldaSwingAnim then
		ZeldaSwingAnim(CLEAVE_STEP, ZeldaControls_SwingTime(CLEAVE_STEP))
	end
end)
