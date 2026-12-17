"""Checks Fieldnotes' Lua with real Lua 5.1 (the game's version).

1. Compiles every file in the .toc: catches syntax slips and Lua's 200-local limit.
2. Loads them against a small stand-in for the WoW API and plays a few skins:
   a real skin is recorded once (even when both loot events fire), an ordinary kill's loot
   and a failed cast are not, and /fn runs without errors.
3. Plays it all twice: as Classic Era (the old item globals, GetItemInfo) and as Forever (only
   C_Item, and the game's side tab template). Forever dropped the old globals, which broke every
   item page there while these checks, Era-only, still passed (2026-11-05).

Run from the repository folder:  python3 tools/check.py
Needs lupa. It reuses Forever Goal Tracker's copy (tools/.py) when that checkout sits next to
this one; otherwise:  pip3 install --target tools/.py lupa
"""
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
for p in (os.path.join(here, ".py"), os.path.join(root, "..", "ForeverGoalTracker", "tools", ".py")):
    if os.path.isdir(p):
        sys.path.insert(0, p)
from lupa import lua51  # noqa: E402

toc = open(os.path.join(root, "Fieldnotes.toc"), encoding="utf-8").read().splitlines()
FILES = [l.strip() for l in toc if l.strip().endswith(".lua")]

STUB = r"""
chat, handlers, now, clock = {}, {}, 100, 1700000000
DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) chat[#chat + 1] = m end }
-- frames, textures and font strings: any method not listed does nothing
local Widget = {}
Widget.__index = function(t, k)
  local m = rawget(Widget, k)
  if m then return m end
  return function() end
end
function NewWidget(kind) return setmetatable({ kind = kind, events = {}, scripts = {}, shown = true, w = 0, h = 0, text = "" }, Widget) end
function Widget:RegisterEvent(e)
  if not next(self.events) then handlers[#handlers + 1] = self end -- (once per frame, as the game calls it)
  self.events[e] = true
end
function Widget:UnregisterEvent(e) self.events[e] = nil end
function Widget:SetScript(name, fn) self.scripts[name] = fn end
function Widget:HookScript(name, fn) self.scripts[name] = fn end
function Widget:Show() self.shown = true end
function Widget:Hide() self.shown = false end
function Widget:SetShown(v) self.shown = v and true or false end
function Widget:IsShown() return self.shown end
function Widget:SetSize(w, h) self.w, self.h = w, h end
function Widget:SetWidth(w) self.w = w end
function Widget:SetHeight(h) self.h = h end
function Widget:GetSize() return self.w, self.h end
function Widget:SetAllPoints(t) if t and t.w then self.w, self.h = t.w, t.h end end
function Widget:GetWidth() return self.w end
function Widget:GetHeight() return self.h end
function Widget:GetFrameLevel() return 1 end
function Widget:GetEffectiveScale() return 1 end
function Widget:SetText(t) self.text = tostring(t) end
function Widget:GetText() return self.text end
function Widget:GetStringWidth() return #self.text * 6 end
function Widget:GetStringHeight() return 12 end
function Widget:SetColorTexture(r, g, b, a) self.color = { r, g, b, a } end
function Widget:CreateTexture() local t = NewWidget("texture"); t.owner = self; textures[#textures + 1] = t; return t end
function Widget:CreateFontString() return NewWidget("fontstring") end
function Widget:CreateLine() local l = NewWidget("line"); l.owner = self; return l end
function Widget:SetPoint(...) local n = select("#", ...); self.pn, self.py = (...), select(n, ...) end
function Widget:Click() if self.scripts.OnClick then self.scripts.OnClick(self) end end
textures = {}
function CreateFrame(kind, name, parent) local f = NewWidget(kind); f.parent = parent; return f end
function Fire(e, ...)
  for _, f in ipairs(handlers) do if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end end
end
function hooksecurefunc(t, k, fn) local old = t[k]; t[k] = function(...) old(...); fn() end end
GameTooltip = NewWidget("tooltip")
canvas = NewWidget("frame"); canvas.w, canvas.h = 1002, 668
WorldMapFrame = NewWidget("frame")
WorldMapFrame.ScrollContainer = NewWidget("frame")
WorldMapFrame.mapID = 1426
function WorldMapFrame:GetCanvas() return canvas end
function WorldMapFrame:GetMapID() return self.mapID end
function WorldMapFrame:OnMapChanged() end
Enum = { UIMapType = { Zone = 3 } }
-- textures on the map canvas that are showing (heat squares and dots)
function ShownOnMap()
  local n = 0
  for _, t in ipairs(textures) do if t.shown and t.owner and t.owner.parent == canvas then n = n + 1 end end
  return n
end
function GetTime() return now end
function time() return clock end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function strsplit(sep, s)
  local out = {}
  for part in (s .. sep):gmatch("(.-)%" .. sep) do out[#out + 1] = part end
  return unpack(out)
end
function UnitName(u) if u == "player" then return "Tester" end return units[u] and units[u].name end
function GetRealmName() return "Realm" end
units = {}
function UnitExists(u) return units[u] ~= nil end
function UnitIsPlayer(u) return false end
function UnitIsDead(u) return units[u] and units[u].dead end
function UnitGUID(u) return units[u] and units[u].guid end
function UnitCreatureType(u) return units[u] and units[u].type or "Beast" end
function UnitLevel(u) return units[u] and units[u].level or 0 end
SPELLS = { [8613] = "Skinning", [8618] = "Skinning", [2575] = "Mining", [2366] = "Herb Gathering",
  [7620] = "Fishing", [921] = "Pick Pocket", [3365] = "Opening" }
function GetSpellInfo(id) return SPELLS[id] or "Other" end
function IsFishingLoot() return fishingLoot end
function GetNumSkillLines() return 1 end
function GetSkillLineInfo() return "Skinning", false, false, skillRank or 225, 0, 0, skillMax or 300 end
C_Map = {
  GetBestMapForUnit = function() return 1434 end,
  GetPlayerMapPosition = function() return { GetXY = function() return 0.4712, 0.2201 end } end,
  GetMapInfo = function(id) return { name = "Stranglethorn Vale", mapType = id == 1415 and 2 or 3 } end,
  -- Eastern Kingdoms (1415) and a few of its zones, each with its rectangle on the continent
  GetMapChildrenInfo = function(id)
    if id ~= 1415 then return {} end
    local out = {}
    for _, z in ipairs({ 1426, 1429, 1434, 1436, 1417, 1418 }) do out[#out + 1] = { mapID = z, name = "Zone " .. z, mapType = 3 } end
    return out
  end,
  GetMapRectOnMap = function(z) local x = (z % 7) / 8; return x, x + 0.1, x * 0.8, x * 0.8 + 0.1 end,
}
function GetZoneText() return "Stranglethorn Vale" end
loot = {}
function GetNumLootItems() return #loot end
function LootSlotHasItem(i) return loot[i] ~= nil and not loot[i].money end
function GetLootSlotLink(i) return "|cffffffff|Hitem:" .. loot[i].id .. "::::::::|h[x]|h|r" end
function GetLootSlotInfo(i) return "icon", "x", loot[i].n, nil, 1, false, loot[i].quest end
function GetLootSourceInfo(i) return loot[i] and loot[i].guid, 1 end
function GetItemInfo(id) return nil end
SlashCmdList = {}
UIParent = NewWidget("frame")
UISpecialFrames = {}
function GetItemIcon() return 134400 end
C_Timer = { After = function(_, fn) fn() end }
function UnitClass(u) if u == "player" then return "Hunter", "HUNTER" end end
function GetMoney() return 123456 end
playedAsked = 0
function RequestTimePlayed() playedAsked = playedAsked + 1 end
playedLines = 0
function ChatFrame_DisplayTimePlayed() playedLines = playedLines + 1 end
"""

# Forever, over the Era stand-in above: no old item globals (only C_Item), and the game's side tab
# (LargeSideTabButtonTemplate: a Frame, clicked through its own handler, with no OnClick script)
FOREVER = r"""
GetItemInfo, GetItemIcon = nil, nil
C_Item = { GetItemInfo = function(id) return nil end, GetItemIconByID = function() return 134400 end }
local plainFrame = CreateFrame
function CreateFrame(kind, name, parent, tmpl)
  local f = plainFrame(kind, name, parent)
  if tmpl == "LargeSideTabButtonTemplate" then
    f.Icon = NewWidget("texture"); f.w, f.h = 54, 54
    f.SetCustomOnMouseUpHandler = function(self, fn) self.scripts.OnClick = fn end
    f.SetChecked = function(self, v) assert(type(v) == "boolean", "SetChecked wants true or false") end
    f.SetScript = function(self, k, fn)
      if k == "OnClick" or k == "OnEnter" or k == "OnLeave" then error("the side tab has no " .. k .. " script") end
      self.scripts[k] = fn
    end
  end
  return f
end
"""

PLAY = r"""
local ns = {}
for _, name in ipairs(FILES) do
  local fn = assert(loadstring(SOURCES[name], "@" .. name))
  fn("Fieldnotes", ns)
end
Fire("ADDON_LOADED", "Fieldnotes")
Fire("PLAYER_LOGIN")

local tiger = "Creature-0-1-0-1-682-00000ABC"
units.mouseover = { name = "Stranglethorn Tiger", guid = tiger, dead = true, level = 33 }
Fire("UPDATE_MOUSEOVER_UNIT")

-- 1. a real skin, both loot events firing
Fire("UNIT_SPELLCAST_SENT", "player", "Stranglethorn Tiger", "cast-1", 8618)
now = now + 2
loot = { { id = 2319, n = 2, guid = tiger }, { id = 2934, n = 1, guid = tiger } }
Fire("LOOT_READY"); Fire("LOOT_OPENED"); Fire("LOOT_CLOSED")

-- 2. ordinary kill loot, no Skinning cast
now = now + 5
loot = { { id = 4306, n = 1, guid = tiger } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")

-- 3. a cast that fails, then loot
Fire("UNIT_SPELLCAST_SENT", "player", "Stranglethorn Tiger", "cast-2", 8618)
Fire("UNIT_SPELLCAST_FAILED", "player", "cast-2", 8618)
loot = { { id = 2319, n = 1, guid = tiger } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")

-- 4. a cast whose loot comes too late
Fire("UNIT_SPELLCAST_SENT", "player", "Stranglethorn Tiger", "cast-3", 8618)
now = now + 30
Fire("LOOT_READY"); Fire("LOOT_CLOSED")

-- 6. the other professions
local function Count(prof) local n = 0 for _, l in pairs(FieldnotesDB.events[prof] or {}) do n = n + #l end return n end
local function Last(prof) local l = FieldnotesDB.events[prof][1434] return l[#l] end
local vein = "GameObject-0-1-0-1-1731-00000DEF"
now = now + 10
Fire("UNIT_SPELLCAST_SENT", "player", "Copper Vein", "cast-4", 2575)
now = now + 3
loot = { { id = 2770, n = 3, guid = vein } }
Fire("LOOT_READY"); Fire("LOOT_OPENED"); Fire("LOOT_CLOSED")
local mined = Count("mining") == 1 and Last("mining"):find(":1731:1:0:2770=3$") ~= nil
  and FieldnotesDB.nodes[1731].name == "Copper Vein"
now = now + 10
Fire("UNIT_SPELLCAST_SENT", "player", "", "cast-5", 7620)
now = now + 18
fishingLoot = true
loot = { { id = 6291, n = 1, guid = "GameObject-0-1-0-1-35591-0000BBB" } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
fishingLoot = false
local fished = Count("fishing") == 1 and Last("fishing"):find(":0:1:0:6291=1$") ~= nil
-- a humanoid with Linen, the same corpse again, a humanoid with nothing, a pickpocket
local thug = "Creature-0-1-0-1-116-00000AAA"
units.target = { name = "Defias Thug", guid = thug, dead = true, level = 10, type = "Humanoid" }
Fire("PLAYER_TARGET_CHANGED")
now = now + 10
loot = { { id = 2589, n = 2, guid = thug }, { id = 117, n = 1, guid = thug } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
local thug2 = "Creature-0-1-0-1-116-00000AAB"
units.target = { name = "Defias Thug", guid = thug2, dead = true, level = 10, type = "Humanoid" }
Fire("PLAYER_TARGET_CHANGED")
loot = { { id = 117, n = 1, guid = thug2 } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
local thug3 = "Creature-0-1-0-1-116-00000AAC"
Fire("UNIT_SPELLCAST_SENT", "player", "Defias Thug", "cast-6", 921)
loot = { { id = 2589, n = 1, guid = thug3 } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
-- (the tiger's Silk in 2. counts too: a creature of any type that drops cloth)
local cl = {}
for _, r in ipairs(FieldnotesDB.events.cloth[1434]) do if r:find(":116:") then cl[#cl + 1] = r end end
local clothOk = #FieldnotesDB.events.cloth[1434] == 3 and #cl == 2 and cl[1]:find(":116:1:0:2589=2$") ~= nil and cl[2]:find(":116:1:0:$") ~= nil
gatherResult = (mined and "m" or "-") .. (fished and "f" or "-") .. (clothOk and "c" or "-")
  .. (Count("skinning") == 1 and "s" or "-")
units.target = nil
-- the tracker: one session, a row per profession in the order first gathered
sessionOrder = table.concat(ns.session.order, ",")

-- treasure: a chest opened (money in it) counts once though opened twice; a quest crate does not
local chest = "GameObject-0-1-0-1-2843-00000CCC"
now = now + 10
Fire("UNIT_SPELLCAST_SENT", "player", "Battered Chest", "cast-7", 3365)
now = now + 2
loot = { { id = 118, n = 1, guid = chest }, { money = true, guid = chest } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
now = now + 5
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
now = now + 5
Fire("UNIT_SPELLCAST_SENT", "player", "Crate of Supplies", "cast-8", 3365)
now = now + 2
loot = { { id = 5000, n = 1, guid = "GameObject-0-1-0-1-9999-00000DDD" } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
-- a quest's box named like a chest, holding only the quest's item, is not treasure either
now = now + 5
Fire("UNIT_SPELLCAST_SENT", "player", "Sealed Supply Chest", "cast-9", 3365)
now = now + 2
loot = { { id = 5001, n = 1, quest = true, guid = "GameObject-0-1-0-1-9998-00000DDE" } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
-- a rogue's picked footlocker: no coin, no Opening cast, named by the Pick Lock before it
now = now + 5
Fire("UNIT_SPELLCAST_SENT", "player", "Battered Footlocker", "cast-10", 1804)
now = now + 20
loot = { { id = 858, n = 1, guid = "GameObject-0-1-0-1-2844-00000DDF" } }
Fire("LOOT_READY"); Fire("LOOT_CLOSED")
treasureOk = Count("treasure") == 2 and Last("treasure"):find(":2844:1:0:858=1$") ~= nil
  and FieldnotesDB.nodes[2843].name == "Battered Chest" and FieldnotesDB.nodes[2844].name == "Battered Footlocker"

-- money: coin from a loot window, read from the game's loot line, once, with its source; a line
-- that is not a loot (a quest's reward) does not count
YOU_LOOT_MONEY, LOOT_MONEY_SPLIT = "You loot %s", "Your share of the loot is %s."
local moneyBefore = Count("money")
now = now + 5
loot = { { money = true, guid = "Creature-0-1-0-1-116-00000EEE" } }
Fire("LOOT_READY")
Fire("CHAT_MSG_MONEY", "You loot 2 Silver, 14 Copper")
Fire("LOOT_CLOSED")
Fire("CHAT_MSG_MONEY", "You receive 5 Silver.")
now = now + 3
Fire("CHAT_MSG_MONEY", "Your share of the loot is 7 Copper.")
local moneyRecs = FieldnotesDB.events.money and FieldnotesDB.events.money[1434] or {}
moneyOk = Count("money") == moneyBefore + 2 and moneyRecs[1] and moneyRecs[1]:find(":116:1:0:0=214$") ~= nil
  and moneyRecs[2]:find(":0=7$") ~= nil

SlashCmdList.FIELDNOTES("summary")
SlashCmdList.FIELDNOTES("")
local trackerShown = ns.session.count == 1
-- the skill cap: one trainer alert in chat, not two; the tracker folds and opens without an error
skillRank, skillMax = 75, 75
local said = 0
local before = #chat
Fire("SKILL_LINES_CHANGED")
Fire("SKILL_LINES_CHANGED")
for i = before + 1, #chat do if chat[i]:find("trainer to learn Journeyman") then said = said + 1 end end
FieldnotesDB.settings.trackerCompact = true
ns.UpdateTracker()
FieldnotesDB.settings.trackerCompact = false
ns.UpdateTracker()
skillRank, skillMax = nil, nil
local capAlert = said == 1
SlashCmdList.FIELDNOTES("chat")
SlashCmdList.FIELDNOTES("help")

-- 5. demo mode: sample data apart from the real records, fake skins only into the demo
local realBefore = #FieldnotesDB.events.skinning[1434]
SlashCmdList.FIELDNOTES("fake") -- refused before /fn demo
local refused = #FieldnotesDB.events.skinning[1434] == realBefore and FieldnotesDB.demo == nil
SlashCmdList.FIELDNOTES("demo")
local demoCount = 0
for _, l in pairs(FieldnotesDB.demo.events.skinning) do demoCount = demoCount + #l end
local demoStv = #FieldnotesDB.demo.events.skinning[1434]
SlashCmdList.FIELDNOTES("fake")
local faked = #FieldnotesDB.demo.events.skinning[1434] == demoStv + 1
local realAfter = #FieldnotesDB.events.skinning[1434]
for _, l in pairs(FieldnotesDB.demo.events.skinning) do
  for _, s in ipairs(l) do assert(ns.Decode(s), "bad demo record " .. s) end
end
-- 6. the map overlay, on the demo's Dun Morogh
local function Open(mode, show)
  FieldnotesDB.settings.map = FieldnotesDB.settings.map or {}
  if mode then FieldnotesDB.settings.map.mode = mode end
  if show then FieldnotesDB.settings.map.show = show end
  ns.Map.Refresh()
  return ShownOnMap()
end
WorldMapFrame.scripts.OnShow()
local heat = Open("heat", "account")
-- the dock lists the hot spots the map pins; Every skin lays dots over the heat
local spotsListed = ns.Map.model.spots and #ns.Map.model.spots or 0
FieldnotesDB.settings.map.dots = true
local heatDots = Open("heat", "account")
FieldnotesDB.settings.map.dots = false
local pointsMe, pointsAll = Open("points", "me"), Open("points", "account")
Open("points", "community") -- saved before sharing was removed: reads as Account
local oldShowOk = FieldnotesDB.settings.map.show == "account"
WorldMapFrame.mapID = 947 -- a map with no notes
local empty = Open("heat", "account")
WorldMapFrame.mapID = 1426
FieldnotesDB.settings.map.on = false
local off = Open("heat", "account")
FieldnotesDB.settings.map.on = true
-- settings: Spotlight, Heat by Hides, every color scheme, the settings panel open
local spot = Open("spotlight", "account")
FieldnotesDB.settings.map.leather = "hides" -- hides are an entry in the leather list now
local hides = Open("heat", "account")
FieldnotesDB.settings.map.leather = 0
for _, c in ipairs({ "solar", "frost", "plasma", "viridis", "thermal" }) do
  FieldnotesDB.settings.map.colors = c
  Open("heat", "account")
end
local gear = ns.Map.ui.gear
gear.scripts.OnClick(gear)
Open("heat", "account")
local settingsOpen = ns.Map.ui.reset.shown and 1 or 0
-- Darken map: a saved value past the most is held to it, and the map still draws
FieldnotesDB.settings.map.dim = 5
dimHeld = ns.Map.S().dim == ns.Map.DIM_MAX
FieldnotesDB.settings.map.colors = "snowfall" -- the old name of Frost, in a saved setting
frostKept = ns.Map.S().colors == "frost"
FieldnotesDB.settings.map.colors = "thermal"
FieldnotesDB.settings.map.dim = 0.6
Open("heat", "account")
FieldnotesDB.settings.map.dim = ns.Map.DEFAULTS.dim
FieldnotesDB.settings.map.when = 7
local recent = Open("heat", "account")
FieldnotesDB.settings.map.when = 0
WorldMapFrame.mapID = 1415 -- the continent: a badge per zone with notes
Open("heat", "account")
local continentBadges = ns.Map.ui.badgeCount
WorldMapFrame.mapID = 1426
-- the small map: a dock beside it (room on the right), the toolbar when maximized
local toolbarLayout = ns.Map.ui.layout
-- the full-screen Home key: clicking a profession's row opens its page, with all of its material
-- (a leather filter left over from another page must not carry across)
FieldnotesDB.settings.map.prof = "all"
FieldnotesDB.settings.map.leather = "hides"
Open("heat", "account")
local homeKey = ns.MapUI.key
local miningRow
for _, l in ipairs(homeKey.legend) do
  if l.b.entry and l.b.entry.prof == "mining" then miningRow = l.b end
end
miningRow.scripts.OnEnter(miningRow)
miningRow.scripts.OnClick(miningRow)
keyOpens = FieldnotesDB.settings.map.prof == "mining" and FieldnotesDB.settings.map.leather == 0
-- a leather filter (Hides) chosen on Skinning does not follow you back to it
FieldnotesDB.settings.map.prof = "all"
FieldnotesDB.settings.map.leather = "hides"
ns.Map.SetProf("skinning")
keyOpens = keyOpens and FieldnotesDB.settings.map.leather == 0 and FieldnotesDB.settings.map.prof == "skinning"
-- Money: its page draws, leads with an amount, and the dashboard sums its copper
FieldnotesDB.settings.map.prof = "money"
Open("heat", "account")
local mm = ns.Map.model
moneyMapOk = mm.prof == "money" and mm.p.money == true and (mm.skins == 0 or (mm.copper or 0) > 0)
  and (ns.Map.Summary("account", 0).money.copper or 0) > 0
-- Money: coin sizes in the list, the key in copper; a size draws only its own loots
local sizes, sizeKey = 0, nil
for _, l in ipairs(mm.leathers or {}) do
  if type(l.key) == "string" and l.key:find("^coin%-") then sizes = sizes + 1; sizeKey = sizeKey or l.key end
end
moneySizesOk = ns.ShortMoney(21437, true) == "2g" and ns.ShortMoney(1450, true) == "15s"
  and ns.ShortMoney(35, true) == "35c"
if mm.skins > 0 then
  moneySizesOk = moneySizesOk and sizes > 0 and mm.peakMoney == true and mm.peak == math.floor(mm.peak)
  FieldnotesDB.settings.map.leather = sizeKey
  Open("heat", "account")
  moneySizesOk = moneySizesOk and ns.Map.model.leather == sizeKey and ns.Map.model.skins > 0
    and ns.Map.model.skins <= mm.skins
  FieldnotesDB.settings.map.leather = 0
else
  moneySizesNoData = true
end
Open("points", "account")
FieldnotesDB.settings.map.prof = "skinning"
FieldnotesDB.settings.map.leather = 0
Open("heat", "account")
WorldMapFrame.IsMaximized = function() return false end
function WorldMapFrame:GetLeft() return 300 end
function WorldMapFrame:GetRight() return 1300 end
function UIParent:GetRight() return 1920 end
Open("points", "account")
local dockLayout = ns.Map.ui.layout
-- the dashboard: every gather as a dot; hovering a row lights that profession (glows added),
-- another row lights its own instead; a profession tab goes to its page, the Fieldnotes tab back
FieldnotesDB.settings.map.prof = "all"
local dash = Open("points", "account")
ns.Map.SetLit("skinning")
local dashLit = ShownOnMap()
ns.Map.SetLit("mining")
local dashOther = ShownOnMap()
ns.Map.SetLit(nil)
local dashModel = ns.Map.model.kind
local tabs = ns.MapUI.tabs
local skinTab
for _, t in ipairs(tabs) do if t.p.key == "skinning" then skinTab = t end end
skinTab.scripts.OnClick(skinTab)
skinTab.scripts.OnClick(skinTab) -- a tab never folds the dock
local toSkinning = FieldnotesDB.settings.map.prof == "skinning" and FieldnotesDB.settings.dockOpen ~= false
ns.MapUI.home.scripts.OnClick(ns.MapUI.home)
local toDash = FieldnotesDB.settings.map.prof == "all"
-- a dashboard row opens its page even for a profession with nothing yet
local miningRow = ns.MapUI.dock.dash.rows[2]
miningRow.scripts.OnClick(miningRow)
rowOpens = FieldnotesDB.settings.map.prof == "mining"
ns.MapUI.home.scripts.OnClick(ns.MapUI.home)
skinTab.scripts.OnClick(skinTab)
ns.MapUI.tab.scripts.OnClick(ns.MapUI.tab) -- the Fieldnotes tab only folds and opens
local folded = FieldnotesDB.settings.dockOpen == false and FieldnotesDB.settings.map.prof == "skinning"
ns.MapUI.tab.scripts.OnClick(ns.MapUI.tab) -- and opening lands on Home
folded = folded and FieldnotesDB.settings.dockOpen ~= false and FieldnotesDB.settings.map.prof == "all"
FieldnotesDB.settings.map.prof = "skinning"
Open("heat", "account")
dashResult = (dash > 20 and "d" or "-") .. (dashLit > dash and "l" or "-") .. ((dashOther > dash and dashOther ~= dashLit) and "o" or "-")
  .. (dashModel == "dash" and "m" or "-") .. ((toSkinning and toDash and folded) and "t" or "-")
-- sessions by hand only (Settings): a gather starts nothing, a started session still counts
FieldnotesDB.settings.autoSession = false
ns.SessionEnd()
ns.SessionGather("mining", 1731, { [2770] = 1 })
local stayedOff = not ns.SessionRunning()
ns.SessionStart()
ns.SessionGather("mining", 1731, { [2770] = 1 })
local counted = ns.session.total == 1
ns.SessionEnd()
FieldnotesDB.settings.autoSession = nil
dashResult = dashResult .. ((stayedOff and counted) and "a" or "-")
-- the session window: stays up when idle unless Settings hides it, a click brings it back, and a
-- saved size is held inside its limits
do
  local t0 = now
  ns.SessionStart()
  local tf = ns.TrackerFrame()
  now = now + 200
  tf.scripts.OnUpdate(tf, 2)
  local stayed = tf:IsShown()
  FieldnotesDB.settings.trackerAutoHide = true
  tf.scripts.OnUpdate(tf, 2)
  local hid = not tf:IsShown()
  ns.ShowTracker(true)
  tf.scripts.OnUpdate(tf, 2)
  local reopenedStays = ns.TrackerShown()
  FieldnotesDB.settings.trackerAutoHide = nil
  FieldnotesDB.settings.tracker = false
  tf:Hide()
  ns.ShowTracker()
  local autoRespected = not tf:IsShown()
  ns.ShowTracker(true)
  local clickOverrides = tf:IsShown()
  FieldnotesDB.settings.tracker = nil
  FieldnotesDB.settings.trackerSize = { w = 999, h = 400 }
  ns.UpdateTracker()
  local biggest = tf:GetWidth() == 420 and tf:GetHeight() == 400
  FieldnotesDB.settings.trackerSize = { w = 100 }
  ns.UpdateTracker()
  local smallest = tf:GetWidth() == 232 and tf:GetHeight() > 0 and tf:GetHeight() < 400
  FieldnotesDB.settings.trackerSize = nil
  -- the X: a gather does not reopen it or end the session; a click does reopen it; a new session shows it
  ns.CloseTracker()
  local before = ns.session.total
  ns.SessionGather("mining", 1731, { [2770] = 1 })
  local closedStays = not tf:IsShown() and ns.SessionRunning() and ns.session.total == before + 1
  ns.ShowTracker(true)
  local closedReopens = tf:IsShown()
  ns.CloseTracker()
  ns.SessionEnd()
  ns.SessionStart()
  local newSessionShows = tf:IsShown()
  -- a long quiet spell does not start a new session: the count carries on until End
  ns.SessionGather("mining", 1731, { [2770] = 1 })
  now = now + 3600
  ns.SessionGather("mining", 1731, { [2770] = 1 })
  local carriesOn = ns.session.total == 2
  ns.SessionEnd()
  -- opacity: only the background fades (the window's own alpha, which would fade its text, is left
  -- alone), held to 0-100%, and full is the default
  local fullByDefault = ns.TrackerOpacity() == 1
  local edgeAlpha, windowFaded
  tf.SetBackdropBorderColor = function(_, _, _, _, a) edgeAlpha = a end
  tf.SetAlpha = function() windowFaded = true end
  local edge = ns.Style.STYLE.panel.edge
  ns.SetTrackerOpacity(0.6)
  local opacitySet = math.abs(edgeAlpha - (edge[4] or 1) * 0.6) < 0.001 and FieldnotesDB.settings.trackerAlpha == 0.6
  ns.SetTrackerOpacity(-1)
  local opacityFloor = edgeAlpha == 0 and not windowFaded
  ns.SetTrackerOpacity(nil)
  tf.SetBackdropBorderColor, tf.SetAlpha = nil, nil
  -- the gear's panel opens and closes, and goes when the window does
  ns.ToggleTrackerSettings()
  local sp = ns.TrackerSettings()
  local panelOpens = sp:IsShown()
  ns.ToggleTrackerSettings()
  local panelCloses = not sp:IsShown()
  ns.ToggleTrackerSettings()
  tf.scripts.OnHide(tf)
  local panelGoes = not sp:IsShown()
  trackerPanelOk = panelOpens and panelCloses and panelGoes
  -- Expand up: the header keeps its spot on screen, the window hangs from its bottom edge, and the
  -- sections keep their reading order above it (rows, loot, then the buttons just over the header)
  do
    local pos = { "TOPLEFT", "BOTTOMLEFT", 500, 700 }
    tf.GetLeft, tf.GetTop, tf.GetBottom = function() return 500 end, function() return 700 end, function() return 500 end
    tf.GetPoint = function() return pos[1], nil, pos[2], pos[3], pos[4] end
    tf.SetPoint = function(_, p, _, rp, x, y) pos = { p, rp, x, y } end
    ns.SessionStart()
    ns.SessionGather("skinning", 1, { [2318] = 3 })
    ns.SessionGather("mining", 1731, { [2770] = 1 })
    ns.UpdateTracker()
    local downH = tf:GetHeight()
    ns.SetTrackerExpand("up")
    local s = FieldnotesDB.settings
    local turned = pos[1] == "BOTTOMLEFT" and pos[4] == 660 and s.trackerExpand == "up"
      and s.trackerPos[1] == "BOTTOMLEFT" and s.trackerPos[4] == 660
    local p, h = ns.TrackerParts(), tf:GetHeight()
    local ic1, ic2, r1, r2 = p.loot[1].icon.py, p.loot[2].icon.py, p.rows[1].chip.py, p.rows[2].chip.py
    local stacked = h == downH and p.dot.pn == "BOTTOMLEFT" and p.grip.pn == "TOPRIGHT" and r1 == -16 and r2 == r1 - 34
      and p.rule.py < r2 - 20 and ic1 < p.rule.py and ic2 == ic1 - 20 and p.pause.py < ic2 - 16 and p.pause.py - 22 == 36 - h
    s.trackerCompact = true
    ns.UpdateTracker()
    local folds = p.summary.pn == "BOTTOMLEFT" and p.summary.py == 36 and tf:GetHeight() == 58
    s.trackerCompact = false
    tf.GetTop = function() return 900 end
    ns.SetTrackerExpand("down")
    local back = pos[1] == "TOPLEFT" and pos[4] == 540 and s.trackerExpand == nil and p.dot.pn == "TOPLEFT"
      and p.pause.py == 36 - tf:GetHeight()
    ns.SessionEnd()
    s.trackerPos = nil
    tf.GetLeft, tf.GetTop, tf.GetBottom, tf.GetPoint, tf.SetPoint = nil, nil, nil, nil, nil
    trackerExpandOk = turned and stacked and folds and back
  end
  -- a /reload carries the session over (the clock without the reload's own moments); a real log in
  -- drops it; moving between zones touches nothing
  do
    ns.SessionStart()
    ns.SessionGather("mining", 1731, { [2770] = 2 })
    now = now + 90
    local secs = ns.SessionSeconds()
    Fire("PLAYER_LOGOUT")
    local wasSaved = FieldnotesDB.liveSession ~= nil
    ns.SessionEnd() -- a reload empties memory
    now = now + 30
    Fire("PLAYER_ENTERING_WORLD", false, true)
    local s = ns.session
    local cameBack = wasSaved and ns.SessionRunning() and s.total == 1 and s.profs.mining.count == 1
      and s.allLoot[2770] == 2 and s.order[1] == "mining" and ns.SessionSeconds() == secs
      and FieldnotesDB.liveSession == nil and tf:IsShown()
    Fire("PLAYER_LOGOUT")
    ns.SessionEnd()
    Fire("PLAYER_ENTERING_WORLD", true, false)
    local dropped = not ns.SessionRunning() and FieldnotesDB.liveSession == nil
    ns.SessionStart()
    Fire("PLAYER_ENTERING_WORLD", false, false)
    local zoned = ns.SessionRunning()
    ns.SessionEnd()
    Fire("PLAYER_LOGOUT")
    local nothingSaved = FieldnotesDB.liveSession == nil
    trackerReloadOk = cameBack and dropped and zoned and nothingSaved
  end
  -- AFK pauses a running session and coming back resumes it; a pause by hand stays paused
  do
    local away = false
    UnitIsAFK = function(u) return u == "player" and away end
    ns.SessionStart()
    now = now + 60
    away = true
    Fire("PLAYER_FLAGS_CHANGED", "target")
    local otherUnit = not ns.SessionPaused()
    Fire("PLAYER_FLAGS_CHANGED", "player")
    local paused = ns.SessionPaused()
    now = now + 600
    away = false
    Fire("PLAYER_FLAGS_CHANGED", "player")
    local resumed = not ns.SessionPaused() and ns.SessionSeconds() == 60
    ns.SessionTogglePause()
    away = true
    Fire("PLAYER_FLAGS_CHANGED", "player")
    away = false
    Fire("PLAYER_FLAGS_CHANGED", "player")
    local handStays = ns.SessionPaused()
    ns.SessionTogglePause()
    away = true
    Fire("PLAYER_FLAGS_CHANGED", "player")
    ns.SessionTogglePause() -- resumed by hand while still away
    away = false
    Fire("PLAYER_FLAGS_CHANGED", "player")
    local clickWins = not ns.SessionPaused()
    ns.SessionEnd()
    UnitIsAFK = nil
    trackerAfkOk = otherUnit and paused and resumed and handStays and clickWins
  end
  -- Money starts a session (unless sessions start by hand), resumes a paused one, is not a gather, and
  -- the window shows it formatted
  do
    local p = ns.TrackerParts()
    FieldnotesDB.settings.autoSession = false
    ns.SessionGather("money", 116, { [0] = 500 })
    local byHand = not ns.SessionRunning()
    FieldnotesDB.settings.autoSession = nil
    ns.SessionGather("money", 116, { [0] = 500 })
    local starts = ns.SessionRunning() and ns.session.total == 0 and ns.session.profs.money ~= nil
      and ns.session.profs.money.copper == 500
    ns.SessionEnd()
    ns.SessionDone()
    local noStart = byHand and starts
    ns.SessionStart()
    ns.SessionGather("skinning", 1, { [2318] = 1 })
    ns.SessionGather("money", 116, { [0] = 21436 })
    local e = ns.session.profs.money
    local joins = e ~= nil and e.copper == 21436 and e.count == 1 and ns.session.total == 1
      and ns.SessionLabel() == "1 skin" and ns.session.allLoot[0] == nil
    ns.SessionTogglePause()
    ns.SessionGather("money", 116, { [0] = 100 })
    local held = e ~= nil and e.copper == 21536 and not ns.SessionPaused()
    ns.UpdateTracker()
    local shown = p.rows[2].count.text
    local shows = shown:find("^2") ~= nil and shown:find("36") ~= nil and p.rows[2].sub.text:find("per hour") ~= nil
    ns.SessionEnd()
    p.finish:Click()
    trackerMoneyOk = noStart and joins and held and shows and ns.FormatMoney(21436, true) == "2g 14s 36c"
      and ns.FormatMoney(0, true) == "0c" and ns.FormatMoney(10005, true) == "1g 5c"
  end
  -- End session opens the recap; Undo puts the session back with the same clock; Done closes it; an
  -- empty session opens nothing; the next session replaces it; a /reload keeps it
  do
    local p = ns.TrackerParts()
    ns.SessionStart()
    ns.SessionGather("mining", 1731, { [2770] = 2 })
    ns.SessionGather("skinning", 1, { [2318] = 1 })
    now = now + 60
    local secs = ns.SessionSeconds()
    ns.SessionEnd()
    local opens = not ns.SessionRunning() and tf:IsShown() and p.title.text == "Session ended"
      and p.pause.text.text == "Undo" and p.finish.text.text == "Done" and p.rows[1].name.text ~= ""
      and p.rows[1].sub.text:find("/hr") ~= nil and p.rows[1].rate.text == ""
    now = now + 45
    ns.SessionUndo()
    local undone = ns.SessionRunning() and ns.session.total == 2 and ns.SessionSeconds() == secs and ns.session.allLoot[2770] == 2
      and p.title.text == "Session" and p.pause.text.text == "Pause" and p.finish.text.text == "End session" and ns.SessionRecap() == nil
    ns.SessionEnd()
    p.finish:Click()
    local done = not tf:IsShown() and ns.SessionRecap() == nil and not ns.SessionRunning()
    ns.SessionStart()
    ns.SessionEnd()
    local emptyCloses = not tf:IsShown() and ns.SessionRecap() == nil
    ns.SessionStart()
    ns.SessionGather("mining", 1731, { [2770] = 1 })
    ns.SessionEnd()
    ns.SessionGather("mining", 1731, { [2770] = 1 })
    local replaced = ns.SessionRunning() and ns.session.total == 1 and p.title.text == "Session" and ns.SessionRecap() == nil
    ns.SessionEnd()
    Fire("PLAYER_LOGOUT")
    ns.SessionDone() -- a reload empties memory
    Fire("PLAYER_ENTERING_WORLD", false, true)
    local reloaded = ns.SessionRecap() ~= nil and tf:IsShown() and not ns.SessionRunning() and FieldnotesDB.liveSession == nil
    ns.CloseTracker()
    local xCloses = not tf:IsShown() and ns.SessionRecap() == nil
    trackerRecapOk = opens and undone and done and emptyCloses and replaced and reloaded and xCloses
  end
  now = t0
  trackerWindowOk = stayed and hid and reopenedStays and autoRespected and clickOverrides and biggest and smallest
    and closedStays and closedReopens and newSessionShows and carriesOn and fullByDefault and opacitySet and opacityFloor
end
ns.SessionStart()
local sessionOn = ns.SessionRunning()
ns.SessionEnd()
print("map        layouts: maximized " .. tostring(toolbarLayout) .. ", small " .. tostring(dockLayout))
local layouts = (toolbarLayout == "toolbar" and dockLayout == "dock" and sessionOn and not ns.SessionRunning()) and 1 or 0
neutralOk = ns.Style.C.TITLE[3] > 0.7 and ns.Style.STYLE.rowSel.edge[3] > 0.7 and ns.Style.C.MONEY[3] < 0.4
local mapResult = layouts .. "," .. continentBadges .. "," .. spot .. "," .. hides .. "," .. settingsOpen .. "," .. recent .. "," .. heat .. "," .. pointsMe .. "," .. pointsAll .. "," .. (oldShowOk and 1 or 0) .. "," .. empty .. "," .. off .. "," .. spotsListed .. "," .. heatDots

-- 7. the Stats page in the dock, on the demo: /fn opens it, the Stats tab closes it again
WorldMapFrame:Show()
SlashCmdList.FIELDNOTES("")
local page = ns.MapUI.dock.statsPage
local opened = ns.StatsShown() and page:IsShown()
local mapS = FieldnotesDB.settings.map
mapS.statsProf, mapS.show, mapS.when = "skinning", "account", 0
page:Update()
local u = page
local stats = u.tiles[1].value.text .. "|" .. u.tiles[2].value.text .. "|" .. u.tiles[3].value.text .. "|" .. u.tiles[4].value.text
mapS.show = "me"
page:Update()
local meSkins = u.tiles[1].value.text
mapS.show = "account"
-- All: every profession counted, the donut drawn, a profession's own card only for a profession
mapS.statsProf = "all"
page:Update()
local allCount = #page.data.recs
local skinOnly = 0
for _ in pairs(page.data.byProf) do skinOnly = skinOnly + 1 end
local noCoinItem = page.data.items[0] == nil
mapS.statsProf = "cloth"
page:Update()
local clothCard = next(page.data.cloth) ~= nil
mapS.statsProf = "money"
page:Update()
statsMoneyOk = noCoinItem and page.data.copper > 0 and u.tiles[1].label.text == "Money" and page.data.items[0] == nil
mapS.statsProf = "all"
ns.MapUI.dock.stats.scripts.OnClick(ns.MapUI.dock.stats)
statsPageOk = opened and not ns.StatsShown() and skinOnly >= 5 and allCount > 3000 and clothCard

-- every command, in demo mode
commandErrors = {}
for _, cmd in ipairs({ "", "", "stats", "time", "summary", "tracker", "tracker", "chat", "chat", "debug", "fake", "help" }) do
  local ok, err = pcall(SlashCmdList.FIELDNOTES, cmd)
  if not ok then commandErrors[#commandErrors + 1] = "/fn " .. cmd .. " (demo): " .. tostring(err) end
end
SlashCmdList.FIELDNOTES("demo off")
local cleared = FieldnotesDB.demo == nil and not FieldnotesDB.settings.demo

-- 8. Time: an hour at the keys and a half hour AFK on one character, /played asked quietly
do
  local P, TP = ns.Playtime, ns.TimePage
  UnitIsAFK = function() return false end
  Fire("PLAYER_FLAGS_CHANGED", "player")
  P.Count()
  local before, beforeAll = TP.Collect("14", nil, false).secs, TP.Collect("14", nil, true).secs
  for _ = 1, 240 do now = now + 15; P.Count() end -- (the game counts every 15 seconds)
  UnitIsAFK = function(u) return u == "player" end
  Fire("PLAYER_FLAGS_CHANGED", "player")
  for _ = 1, 120 do now = now + 15; P.Count() end
  UnitIsAFK = function() return false end
  Fire("PLAYER_FLAGS_CHANGED", "player")
  local linesBefore = playedLines
  Fire("TIME_PLAYED_MSG", 90000, 5000)
  ChatFrame_DisplayTimePlayed() -- (the game's own /played afterwards still prints)
  local quiet = playedAsked > 0 and playedLines == linesBefore + 1
  local r = FieldnotesDB.playtime.roster[ns.CharIndex()]
  local rosterOk = r.class == "HUNTER" and r.copper == 123456 and r.played == 90000 and r.pre and r.pre < 90000
  WorldMapFrame:Show()
  if ns.TimeShown() then ns.ToggleTime() end
  SlashCmdList.FIELDNOTES("time")
  local tp = ns.MapUI.dock.timePage
  local opened = ns.TimeShown() and tp:IsShown() and not ns.StatsShown()
  local played = tp.data.secs - before
  FieldnotesDB.settings.timeAfk = true
  tp:Update()
  local withAfk = tp.data.secs - beforeAll
  FieldnotesDB.settings.timeAfk = false
  local ranges = true
  for _, k in ipairs({ "7", "30", "year", "all" }) do
    FieldnotesDB.settings.timeRange = k
    ranges = ranges and pcall(tp.Update, tp)
  end
  FieldnotesDB.settings.timeAfk = true -- (All with AFK counted is /played)
  tp:Update()
  local allSecs = tp.data.secs + tp.data.pre
  FieldnotesDB.settings.timeAfk = false
  FieldnotesDB.settings.timeRange = "14"
  tp:Update()
  -- hovering the class key picks out that class, and leaving puts every class back
  local key = tp.chart.keys[1]
  local keyOk = key.class ~= nil and #tp.chart.segs > 0
    and pcall(key.btn.scripts.OnEnter, key.btn) and pcall(key.btn.scripts.OnLeave, key.btn)
  timePageOk = keyOk and opened and quiet and rosterOk and math.abs(played - 3600) < 30 and math.abs(withAfk - 5400) < 30
    and ranges and math.abs(allSecs - 90000) < 30 and tp.data.sessions == 1
  timeDetail = "opened " .. tostring(opened) .. " quiet " .. tostring(quiet) .. " roster " .. tostring(rosterOk)
    .. " played " .. tostring(played) .. " withAfk " .. tostring(withAfk) .. " ranges " .. tostring(ranges)
    .. " all " .. tostring(allSecs) .. " sessions " .. tostring(tp.data.sessions) .. " key " .. tostring(keyOk)
  SlashCmdList.FIELDNOTES("time")
  timePageOk = timePageOk and not ns.TimeShown()
end

-- 11. one character, one slot: a realm-less "Name-" copy folds into "Name-Realm"; forgetting
-- a character takes their time off the page but leaves what they gathered
do
  local db, P = FieldnotesDB, ns.Playtime
  local store = P.Store()
  local chars = db.chars
  chars[#chars + 1] = "Old-Realm"; local real = #chars
  chars[#chars + 1] = "Old-"; local copy = #chars
  store.roster[real] = { class = "MAGE", level = 10, played = 5000, pre = 4000 }
  store.roster[copy] = { class = "MAGE", level = 14, played = 9000, pre = 8800 }
  store.days[20231101] = { [copy] = { p = { [10] = 600 }, a = {} } }
  store.sessions[#store.sessions + 1] = copy .. ":1698800000:600:0:1698800600"
  ns.Add("skinning", 1, { x = 100, y = 100, time = 1698800000, npc = 1, char = copy, skill = 1, items = { [2318] = 1 } })
  ns.MergeRealmless()
  local r = store.roster[real]
  local moved = 0
  for _, l in pairs(db.events.skinning) do
    for _, s in ipairs(l) do if ns.Decode(s).char == real then moved = moved + 1 end end
  end
  mergeOk = chars[copy] == "" and store.roster[copy] == nil and r.level == 14 and r.played == 9000 and r.pre == 4000
    and store.days[20231101][real].p[10] == 600 and store.days[20231101][copy] == nil and moved == 1
    and store.sessions[#store.sessions]:match("^(%d+):") == tostring(real)
  P.Forget(ns.CharIndex()) -- (never the one you're playing)
  local mine = store.roster[ns.CharIndex()] ~= nil
  P.Forget(real)
  local tp = ns.MapUI.dock.timePage
  local drew = pcall(tp.Update, tp)
  forgetOk = mine and store.roster[real] == nil and store.days[20231101][real] == nil and store.forgotten[real] == true
    and drew and moved == 1 and not store.sessions[#store.sessions]:match("^" .. real .. ":")
  store.days[20231101] = nil
end

-- 9. Next stop: one suggestion on Home, on a made-up store (your records are not touched)
do
  local keep = { ns.View, ns.ViewChar, ns.ProfessionSkill, C_Map.GetMapInfo, WorldMapFrame.SetMapID, TomTom }
  local NAMES = { [1426] = "Dun Morogh", [1432] = "Loch Modan", [1434] = "Stranglethorn Vale", [1437] = "Wetlands", [1411] = "Durotar" }
  C_Map.GetMapInfo = function(id) return NAMES[id] and { name = NAMES[id], mapType = 3 } end
  function WorldMapFrame:SetMapID(id) self.mapID = id end
  function UnitFactionGroup() return "Alliance" end
  local store, skill
  ns.View = function() return store end
  ns.ViewChar = function() return 1 end
  ns.ProfessionSkill = function(prof) local k = skill[prof]; if k then return k[1], k[2], k[3] or 0 end return 0 end
  local function Fresh(mining, cap)
    store = { chars = { "a", "b" }, creatures = {}, events = {},
      nodes = { [1] = { name = "Copper Vein" }, [2] = { name = "Tin Vein" }, [3] = { name = "Iron Deposit" } } }
    skill = { mining = { mining, cap } }
  end
  local function Put(prof, map, x, y, n, npc, item, char)
    for i = 1, n do
      ns.Add(prof, map, { x = x + i % 5, y = y + i % 4, time = clock, npc = npc, char = char or 1, skill = 0, items = { [item] = 1 } }, store)
    end
  end
  local function Say() ns.NotifyData(); return ns.NextStop.Resolve(ns.NextStop.All().by.mining) end
  local ok = {}
  -- skill 68: tin beats more copper (green now) and far more iron (out of reach), even an alt's
  Fresh(68, 150)
  Put("mining", 1426, 300, 300, 40, 1, 2770)
  Put("mining", 1432, 600, 400, 20, 2, 2771, 2)
  Put("mining", 1434, 500, 500, 100, 3, 2772)
  local e = Say()
  ok.fit = e and e.kind == "spot" and e.spot.map == 1432 and e.title == "Loch Modan" and e.sub == "20 veins  ·  Tin Vein"
    and math.abs(e.spot.x - 0.6) < 0.03 and math.abs(e.spot.y - 0.4) < 0.03
  -- the card shows it, and a click opens that map and page, sets the waypoint and pings the pin
  local way
  TomTom = { AddWaypoint = function(_, m) way = m end }
  local ms = FieldnotesDB.settings.map
  ms.prof, ms.show, ms.when = "all", "me", 7
  local card = ns.MapUI.dock.dash.next
  card:Update()
  ok.card = card.shown and card.go.title.text == "Loch Modan" and card.go.skill.text == "Mining 68 / 150"
  local pinged
  local ping = ns.Map.PingPin
  ns.Map.PingPin = function(rank) pinged = rank; ping(rank) end
  card.go.scripts.OnEnter(card.go)
  card.go.scripts.OnClick(card.go)
  ns.Map.PingPin = ping
  ok.go = WorldMapFrame.mapID == 1432 and ms.prof == "mining" and ms.show == "account" and ms.when == 0 and way == 1432 and pinged == 1
  -- at the cap: a trainer; a click opens the nearest one's map
  skill.mining = { 75, 75 }
  e = Say()
  WorldMapFrame.mapID = 1426
  ns.NextStop.Go(e)
  ok.cap = e.kind == "cap" and e.title == "Learn Journeyman" and WorldMapFrame.mapID == e.train.map and e.train.map ~= 1434
  -- at 300 the most gathers win, whatever they were
  skill.mining = { 300, 300 }
  e = Say()
  ok.top = e.kind == "spot" and e.spot.map == 1434
  -- only grey copper left: a zone you have been to for something else
  Fresh(138, 150)
  Put("mining", 1426, 300, 300, 40, 1, 2770)
  Put("cloth", 1437, 500, 500, 3, 1, 2589)
  e = Say()
  ok.try = e and e.kind == "try" and e.map == 1437 and e.title == "Try Wetlands" and e.sub == "You haven't mined there yet"
  -- an alt's spot in the other faction's home is left out; your own there is not
  Fresh(10, 75)
  Put("mining", 1411, 300, 300, 40, 1, 2770, 2)
  local theirs = Say()
  Put("mining", 1411, 300, 300, 1, 1, 2770, 1)
  local mine = Say()
  ok.faction = theirs == nil and mine and mine.spot.map == 1411
  -- a second profession gives a choice, which holds until you gather with another
  skill.herbalism = { 5, 75 }
  clock = clock + 10
  Put("herbalism", 1426, 700, 700, 5, 1, 2447)
  clock = clock - 10
  Say()
  card:Update()
  local opens = card.go.e.prof
  card.picks[2].scripts.OnClick(card.picks[2])
  ok.pick = opens == "herbalism" and card.go.e.prof == "mining" and card.picks[2].shown and card.picks[3].shown and not card.picks[1].shown
  -- trainers: a flat world where each continent's zones sit in a row
  do
    local POS = { [1426] = { 0, 0 }, [1453] = { 0, 10 }, [1455] = { 0, 2 }, [1432] = { 0, 4 }, [1431] = { 0, 14 }, [1434] = { 0, 20 },
      [1439] = { 1, 4 }, [1454] = { 1, 0 }, [1411] = { 1, 1 }, [1445] = { 1, 9 }, [1446] = { 1, 12 } }
    for id in pairs(POS) do NAMES[id] = NAMES[id] or ("Zone " .. id) end
    local V = function(x, y) return { GetXY = function() return x, y end } end
    CreateVector2D = V
    C_Map.GetWorldPosFromMapPos = function(id, v)
      local z = POS[id]
      if not z then return nil end
      local x, y = v:GetXY()
      return z[1], V(z[2] + x, y)
    end
    local bestMap, level, oldLevel, side, oldErr = C_Map.GetBestMapForUnit, 12, UnitLevel, "Alliance", UIErrorsFrame
    local at = 1426
    C_Map.GetBestMapForUnit = function() return at end
    UnitLevel = function(u) return u == "player" and level or oldLevel(u) end
    UnitFactionGroup = function() return side end
    local N = function(prof, cap) local t = ns.Trainers.Nearest(prof, cap); return t and t.map end
    local R = ns.Trainers.Ready
    ok.ready = R("mining", 50, 75) and not R("mining", 49, 75) and R("mining", 125, 150) and R("fishing", 125, 150)
      and not R("fishing", 224, 225) and R("fishing", 225, 225) and not R("mining", 300, 300) and not R("mining", 0, 75)
    ok.near = N("mining", 75) == 1426
    at = 1431 -- Duskwood's own trainer, unless you are far too low for it: then back to the city
    level = 20
    local dusk = N("mining", 150)
    level = 5
    ok.level = dusk == 1431 and N("mining", 75) == 1453
    level, at = 40, 1439 -- over the sea
    ok.land = N("mining", 150) == 1439 and N("skinning", 150) == 1453
    side, at = "Horde", 1411
    ok.side = N("mining", 75) == 1411 and N("herbalism", 75) == 1411
    ok.fish = N("fishing", 150) == 1434 and N("fishing", 225) == 1445 and N("fishing", 75) == 1411
      and ns.Trainers.Line("fishing", 150):find("buy the book", 1, true) ~= nil
    -- the line under a spot, its click, and the marker on the map
    side, at = "Alliance", 1426
    Fresh(68, 75)
    Put("mining", 1426, 300, 300, 20, 1, 2770)
    Say()
    ms.prof = "all"
    WorldMapFrame.mapID = 1434
    local room = card:Update()
    ok.line = card.line.shown and card.go.e.kind == "spot" and card.line.text.text:find("Learn Journeyman", 1, true) ~= nil and room == 120
    card.line.scripts.OnEnter(card.line)
    card.line.scripts.OnClick(card.line)
    ok.mark = WorldMapFrame.mapID == 1426 and ms.prof == "all" and #ns.Map.teachers > 0 and ns.Map.teachers[1].shown and way == 1426
    skill.mining = { 40, 75 }
    Say()
    ok.unmark = card:Update() == 92 and not card.line.shown and not ns.Map.teachers[1].shown
    -- chat: once when it can be learned, once at the cap, and again for another character
    local function Said(text) local n, from = 0, #chat; Fire("SKILL_LINES_CHANGED"); Fire("SKILL_LINES_CHANGED")
      for i = from + 1, #chat do if chat[i]:find(text, 1, true) then n = n + 1 end end return n end
    local me, alerted = ns.charIndex, ns.db.settings.capAlerted
    ns.db.settings.capAlerted = {}
    skill.mining = { 50, 75 }
    local a = Said("you can train the next rank now. Nearest trainer to learn Journeyman: ")
    skill.mining = { 75, 75 }
    local b = Said("at your rank's cap. Nearest trainer")
    ns.charIndex = 99
    local c = Said("at your rank's cap. Nearest trainer")
    ns.charIndex, ns.db.settings.capAlerted = me, alerted
    ok.said = a == 1 and b == 1 and c == 1
    C_Map.GetBestMapForUnit, UnitLevel = bestMap, oldLevel
    C_Map.GetWorldPosFromMapPos, CreateVector2D = nil, nil
  end
  -- no notes, or no profession: hidden, and Home still draws
  Fresh(1, 75)
  Say()
  ms.prof = "all"
  ns.Map.Refresh()
  ok.hidden = not card.shown
  local bad = {}
  for _, k in ipairs({ "fit", "card", "go", "cap", "top", "try", "faction", "pick", "hidden",
    "ready", "near", "level", "land", "side", "fish", "line", "mark", "unmark", "said" }) do if not ok[k] then bad[#bad + 1] = k end end
  nextStop = #bad == 0 and "ok" or table.concat(bad, ", ")
  ns.View, ns.ViewChar, ns.ProfessionSkill, C_Map.GetMapInfo, WorldMapFrame.SetMapID, TomTom = unpack(keep, 1, 6)
  UnitFactionGroup = nil
  ms.prof = "skinning"
  WorldMapFrame.mapID = 1426
  ns.NotifyData()
end

-- every command again, with your own records
for _, cmd in ipairs({ "", "", "stats", "time", "summary", "tracker", "tracker", "chat", "chat", "debug", "fake", "help" }) do
  local ok, err = pcall(SlashCmdList.FIELDNOTES, cmd)
  if not ok then commandErrors[#commandErrors + 1] = "/fn " .. cmd .. " (real): " .. tostring(err) end
end
mapError = ns.Map.lastError -- a draw error is caught (and said in chat), so check it here

local list = FieldnotesDB.events.skinning[1434]
return #list, list[1], FieldnotesDB.creatures[682].name, FieldnotesDB.creatures[682].minLevel, table.concat(chat, "\n"),
  refused, demoCount, faked, realAfter == realBefore, cleared, mapResult, stats, meSkins, trackerShown, capAlert
"""

ok = True
rt = lua51.LuaRuntime()
sources = {}
for name in FILES:
    src = open(os.path.join(root, name), encoding="utf-8").read()
    sources[name] = src
    err = rt.eval("function(s, n) local f, e = loadstring(s, '@' .. n) return e end")(src, name)
    if err:
        ok = False
        print("COMPILE    " + err)
print(("compile    " if ok else "COMPILE    ") + ", ".join(FILES))

def play(flavor, stubs, verbose):
    rt = lua51.LuaRuntime()
    for stub in stubs:
        rt.execute(stub)
    if not verbose:
        rt.execute("print = function() end")  # the Lua side's own info lines: the first pass says them
    g = rt.globals()
    g.FILES = rt.table_from(FILES)
    g.SOURCES = rt.table_from(sources)
    count, first, cname, clevel, chat, refused, demo_count, faked, real_kept, cleared, map_result, stats, me_skins, tracker, cap_alert = rt.execute(PLAY)
    say = print if verbose else (lambda *_: None)
    say("stats      tiles %s, Me %s" % (stats, me_skins))
    layouts, continent, spot, hides, settings_open, recent, heat, p_me, p_all, old_show, empty, off, spots_listed, heat_dots = [int(v) for v in map_result.split(",")]
    say("map        continent badges %d" % continent)
    say("map        spotlight %d, hides %d, last 7 days %d, settings panel %s" % (spot, hides, recent, "open" if settings_open else "closed"))
    say("map        heat %d, points me %d / account %d, empty map %d, off %d" % (heat, p_me, p_all, empty, off))
    say("demo       %d sample skins" % demo_count)
    checks = [
        ("one skin recorded, not four", count == 1),
        ("record holds place, time, creature, character, skill and loot",
         first == "471:220:1700000000:682:1:225:2319=2,2934=1"),
        ("creature remembered from mouseover", cname == "Stranglethorn Tiger" and clevel == 33),
        ("mining: a vein's ore recorded with its node", rt.globals().gatherResult[0] == "m"),
        ("fishing: a catch recorded where you stood", rt.globals().gatherResult[1] == "f"),
        ("cloth: humanoid loots counted once each, with or without cloth; Pick Pocket left out",
         rt.globals().gatherResult[2] == "c"),
        ("other professions leave skinning alone", rt.globals().gatherResult[3] == "s"),
        ("treasure: a chest recorded once with its object, a picked footlocker too; a quest crate or quest box is not", rt.globals().treasureOk is True),
        ("tracker: one session, a row per profession in the order gathered",
         rt.globals().sessionOrder == "skinning,cloth,mining,fishing"),
        ("dashboard: every gather a dot, no heat", rt.globals().dashResult[0] == "d" and rt.globals().dashResult[3] == "m"),
        ("dashboard: hovering a row lights its dots", rt.globals().dashResult[1] == "l"),
        ("dashboard: another row lights its own dots instead", rt.globals().dashResult[2] == "o"),
        ("tabs: a tab opens its page, Home the dashboard; Fieldnotes only folds and opens (on Home)", rt.globals().dashResult[4] == "t"),
        ("dashboard: every row opens its page, even a profession with nothing yet", rt.globals().rowOpens == True),
        ("session: with auto start off, only Start begins one", rt.globals().dashResult[5] == "a"),
        ("/fn summary runs", "1 skins on this account" in chat),
        ("/fn fake refused outside demo mode", bool(refused)),
        ("/fn demo loads sample skins", demo_count > 1000),
        ("/fn fake adds one skin to the demo", bool(faked)),
        ("real records untouched by demo mode", bool(real_kept)),
        ("/fn demo off removes the sample data", bool(cleared)),
        ("map: heat squares drawn", heat > 20),
        ("map: hot spots are listed for the dock (1 to 3)", 1 <= spots_listed <= 3),
        ("map: Every skin lays dots over the heat", heat_dots > heat),
        ("map: points grow from Me to Account", 0 < p_me < p_all),
        ("map: a saved Community choice reads as Account", old_show == 1),
        ("map: a map without notes draws nothing but the dimming", empty <= 1),
        ("map: switched off draws nothing", off == 0),
        ("map: the continent shows a badge for each zone with notes", continent == 6),
        ("map: toolbar on the full-screen map, dock beside the small one; sessions start and end", layouts == 1),
        ("full-screen Home key: a profession row opens its page and starts on all of its material", rt.globals().keyOpens == True),
        ("map: Spotlight dims the map", spot > heat),
        ("map: the Hides leather filter draws fewer areas than all skins", 0 < hides < heat),
        ("map: the settings panel opens", settings_open == 1),
        ("map: Darken map holds a saved value to its most", rt.globals().dimHeld == True),
        ("map: a saved Snowfall choice carries over to Frost", rt.globals().frostKept == True),
        ("map: Last 7 days draws less than All time", recent < heat),
        ("map: drew without an error", rt.globals().mapError is None),
        ("every /fn command runs, in demo mode and with real records", len(list(rt.globals().commandErrors.values())) == 0),
        ("session tracker counts the real skin", bool(tracker)),
        ("session window: stays when idle unless set to hide, a click reopens it, size held in limits",
         rt.globals().trackerWindowOk is True),
        ("session window: the gear's settings panel opens, closes and goes with the window",
         rt.globals().trackerPanelOk is True),
        ("session window expands up: header holds still, sections in reading order", rt.globals().trackerExpandOk is True),
        ("session: a /reload carries it over, a real log in does not", rt.globals().trackerReloadOk is True),
        ("session recap: End opens it, Undo restores, Done closes, a reload keeps it", rt.globals().trackerRecapOk is True),
        ("money: looted coin recorded once from the loot line; a quest reward is not", rt.globals().moneyOk is True),
        ("money in a session: joins as an amount, starts one unless by hand, resumes a pause", rt.globals().trackerMoneyOk is True),
        ("money on the map: its page draws with an amount; the dashboard sums it", rt.globals().moneyMapOk is True),
        ("money on the map: coin sizes filter it, the key reads in coin", rt.globals().moneySizesOk is True),
        ("money on the stats page: amount tiles; coin never listed as an item", rt.globals().statsMoneyOk is True),
        ("neutral look: chosen and headings are ivory, gold is money's", rt.globals().neutralOk is True),
        ("session: AFK pauses it, coming back resumes it, a pause by hand stays", rt.globals().trackerAfkOk is True),
        ("skill cap: one trainer alert, the tracker folds and opens", bool(cap_alert)),
        ("stats page: /fn opens it in the dock, the Stats tab closes it; All counts every profession",
         rt.globals().statsPageOk is True),
        ("time: counts play, leaves AFK out unless asked, /played asked quietly, every range draws, the class key picks out a class",
         rt.globals().timePageOk is True),
        ("characters: a realm-less copy folds into the real one, records, hours and sessions with it",
         rt.globals().mergeOk is True),
        ("characters: forgetting one takes their time off the page, never yours, records stay",
         rt.globals().forgetOk is True),
        ("next stop: fits your skill, caps, other faction, choice, click, hiding and trainers (failed: %s)" % rt.globals().nextStop
         if rt.globals().nextStop != "ok" else "next stop: fits your skill, caps, other faction, choice, click, hiding and trainers",
         rt.globals().nextStop == "ok"),
        ("stats page fills its numbers", stats.split("|")[0].replace(",", "").isdigit() and stats.split("|")[1] != "-"),
        ("stats page: Me counts fewer skins than Account",
         0 < int(me_skins.replace(",", "")) < int(stats.split("|")[0].replace(",", ""))),
    ]
    good = True
    for label, passed in checks:
        good = good and passed
        if verbose or not passed:
            print(("ok         " if passed else "FAIL       ") + ("" if verbose else "[" + flavor + "] ") + label)
    for e in rt.globals().commandErrors.values():
        print("COMMAND    [" + flavor + "] " + e)
    if not good:
        print("time: " + str(rt.globals().timeDetail) )
        print("record: " + str(first))
        print(chat)
    if not verbose:
        n = sum(1 for _, passed in checks if passed)
        print("%-10s %d of %d checks pass" % (flavor, n, len(checks)))
    return good


if ok:
    ok = play("era", [STUB], True)
    ok = play("forever", [STUB, FOREVER], False) and ok

sys.exit(0 if ok else 1)
