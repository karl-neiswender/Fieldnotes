local ADDON, FN = ...

-- Next stop (design/next-stop-2026-12-17, option A, Karl 2026-12-17): one suggestion at the top of
-- Home, from your own notes: the spot that suits this character's skill right now.
--
--   Spots come from every character on the account, all time (Home's Show and When don't change it).
--   Each gather counts by how likely it is to raise your skill today: 1 while orange, 0.75 yellow,
--   0.25 green, nothing once grey or out of reach. The spot with the most wins. At 300, every
--   gather you can reach counts 1, so it is simply your busiest spot.
--   From 25 points before a rank's cap, a line under the spot names the nearest trainer for this
--   character (Trainers.lua); at the cap the card is the trainer. Nothing suits you: a zone that does, if you have notes of any
--   kind there. Never the other faction's home zones, unless this character has gathered there.
--   Nothing to say: the card stays hidden.

local St = FN.Style
local C = St.C
local M = FN.Map

local NS = {}
FN.NextStop = NS

local SKILLED = { "skinning", "mining", "herbalism", "fishing" }
local TOP = 300
local ZONES_WEIGHED = 4 -- the heat is worked out for this many of the best zones, no more

-- the skill each vein or herb needs, by what it gives (a Classic record keeps no skill for nodes)
local NEED = {
    -- copper, tin, incendicite, silver, iron, gold, mithril, truesilver, dark iron, thorium
    [2770] = 1, [2771] = 65, [3340] = 65, [2775] = 75, [2772] = 125, [2776] = 155, [3858] = 175,
    [7911] = 230, [11370] = 230, [10620] = 245,
    -- Peacebloom, Silverleaf, Earthroot, Mageroyal, Briarthorn, Stranglekelp, Bruiseweed
    [2447] = 1, [765] = 1, [2449] = 15, [785] = 50, [2450] = 70, [3820] = 85, [2453] = 100,
    -- Wild Steelbloom, Grave Moss, Kingsblood, Liferoot, Fadeleaf, Goldthorn, Khadgar's Whisker
    [3355] = 115, [3369] = 120, [3356] = 125, [3357] = 150, [3818] = 160, [3821] = 170, [3358] = 185,
    -- Wintersbite, Firebloom, Purple Lotus, Arthas' Tears, Sungrass, Blindweed, Ghost Mushroom
    [3819] = 195, [4625] = 205, [8831] = 210, [8836] = 220, [8838] = 230, [8839] = 235, [8845] = 245,
    -- Gromsblood, Golden Sansam, Dreamfoil, Mountain Silversage, Plaguebloom, Icecap, Black Lotus
    [8846] = 250, [13464] = 260, [13463] = 270, [13465] = 280, [13466] = 285, [13467] = 290, [13468] = 300,
}

-- each faction's home zones and cities
local HOME = {}
for _, id in ipairs({ 1426, 1429, 1438, 1432, 1439, 1436, 1453, 1455, 1457 }) do HOME[id] = "Alliance" end
for _, id in ipairs({ 1411, 1412, 1420, 1413, 1421, 1454, 1456, 1458 }) do HOME[id] = "Horde" end

-- the skill one gather needs
local function Need(prof, mapID, r)
    local need
    if prof == "skinning" then
        local c = FN.View().creatures[r.npc]
        local lo = c and c.minLevel
        if lo and lo > 0 then need = FN.SkinSkill(math.floor((lo + (c.maxLevel or lo)) / 2)) end
    elseif prof ~= "fishing" then
        for id in pairs(r.items) do
            if NEED[id] and NEED[id] > (need or 0) then need = NEED[id] end
        end
    end
    return need or (FN.ZoneSkill(prof, mapID)) or 1
end

-- what one gather is worth to this skill
local function Worth(prof, have, rank, need)
    if prof == "fishing" then -- any water raises fishing alike; new anglers start in the 25s
        return need <= math.max(have, 25) and 1 or 0
    end
    if need > have then return 0 end
    if rank >= TOP then return 1 end
    local over = have - need
    return over < 25 and 1 or over < 50 and 0.75 or over < 100 and 0.25 or 0
end
NS.Worth = Worth

local function ZoneName(mapID)
    local info = mapID ~= 0 and C_Map.GetMapInfo(mapID)
    return info and info.name
end

-- where the account has notes of any kind: mapID -> { n, mine }
local function Been()
    local out, me = {}, tostring(FN.ViewChar())
    for _, byMap in pairs(FN.View().events) do
        for mapID, list in pairs(byMap) do
            local z = out[mapID] or { n = 0, mine = false }
            out[mapID] = z
            z.n = z.n + #list
            for _, str in ipairs(list) do
                if z.mine then break end
                z.mine = str:match("^%d*:%d*:%d+:%d+:(%d+):") == me
            end
        end
    end
    return out
end

local function Hostile(mapID, been)
    local mine = UnitFactionGroup and UnitFactionGroup("player")
    return (HOME[mapID] and (mine == "Alliance" or mine == "Horde") and HOME[mapID] ~= mine
        and not (been[mapID] and been[mapID].mine)) and true or false
end

-- one profession's suggestion, or nil; and when this character last gathered it
local function Suggest(prof, been)
    local rank, cap, bonus = FN.ProfessionSkill(prof)
    rank = rank or 0
    if rank <= 0 then return nil, 0 end
    local have = rank + (bonus or 0)
    local e = { prof = prof, rank = rank, cap = cap, due = FN.Trainers.Ready(prof, rank, cap) }
    -- the card as a trainer (Resolve says who and where, from where you stand)
    local function Train()
        e.kind = "cap"
        e.title = "Learn " .. (FN.NEXT_RANK[cap] or "the next rank")
        e.sub = "Visit a trainer to keep climbing"
        return e
    end
    local me, last = FN.ViewChar(), 0
    local zones, noted = {}, {}
    for mapID, list in pairs(FN.View().events[prof] or {}) do
        local skip = mapID == 0 or Hostile(mapID, been)
        local recs, sum = {}, 0
        for _, str in ipairs(list) do
            local r = FN.Decode(str)
            if r then
                if r.char == me and r.time > last then last = r.time end
                if not skip and r.x and r.y then
                    r.worth = Worth(prof, have, rank, Need(prof, mapID, r))
                    if r.worth > 0 then
                        recs[#recs + 1] = r
                        sum = sum + r.worth
                    end
                end
            end
        end
        noted[mapID] = #list > 0
        if sum > 0 and ZoneName(mapID) then zones[#zones + 1] = { map = mapID, recs = recs, sum = sum } end
    end

    if cap and cap > 0 and cap < TOP and rank >= cap then
        return Train(), last
    end

    table.sort(zones, function(a, b)
        if a.sum ~= b.sum then return a.sum > b.sum end
        return a.map < b.map
    end)
    if zones[1] then
        e.kind, e.zones = "spot", zones -- (Resolve finds the spot, when the card shows it)
        return e, last
    end

    -- nothing of yours suits this skill: somewhere you have been that does
    local try
    for mapID, z in pairs(been) do
        local lo, hi = FN.ZoneSkill(prof, mapID)
        local ok, off
        if lo and prof == "fishing" then
            ok = lo <= math.max(have, 25)
            off = have - lo -- the hardest water you can fish clean
        elseif lo then
            ok = lo <= have and (hi > have - 50 or rank >= TOP)
            off = math.abs(hi - have)
        end
        if ok and not Hostile(mapID, been) and ZoneName(mapID)
            and (not try or off < try.off or (off == try.off and (z.n > try.n or (z.n == try.n and mapID < try.map)))) then
            try = { map = mapID, off = off, n = z.n, lo = lo, hi = hi }
        end
    end
    if not try then return e.due and Train() or nil, last end
    e.kind, e.map, e.title = "try", try.map, "Try " .. ZoneName(try.map)
    e.sub = not noted[try.map] and ("You haven't " .. M.PROF[prof].verb .. " there yet")
        or (try.lo == try.hi and ("Skill " .. try.hi .. " there") or ("Skill " .. try.lo .. " to " .. try.hi .. " there"))
    return e, last
end

-- the spot itself: the heat of the best few zones. Costly, so only for the profession on the card.
-- The trainer is looked up every time: the nearest changes as you travel.
local function Resolve(e)
    if e and e.due then
        e.train = FN.Trainers.Nearest(e.prof, e.cap)
        if e.kind == "cap" and e.train then e.sub = e.train.place .. "  ·  " .. e.train.name end
    end
    local zones = e and e.zones
    if not zones then return e end
    e.zones = nil
    e.map, e.title, e.sub = zones[1].map, ZoneName(zones[1].map), "" -- (should no one spot stand out)
    local prof, best = e.prof, nil
    for i = 1, math.min(ZONES_WEIGHED, #zones) do
        local z = zones[i]
        if best and z.sum <= best.worth then break end -- a whole zone worth less can't hold a better spot
        local sp = M.BestSpot(z.recs, function(r) return r.worth end, prof, z.map)
        if sp and (not best or sp.worth > best.worth) then best = sp end
    end
    if best then
        local p = M.PROF[prof]
        e.spot, e.title = best, best.place
        e.sub = best.count .. " " .. (best.count == 1 and p.unit or p.units)
        if best.who then e.sub = e.sub .. (best.whoAll and "  ·  " or ", mostly ") .. best.who end
    end
    return e
end
NS.Resolve = Resolve

-- every suggestion, in tab order, and the profession this character gathered last. Kept until your
-- notes or your skill change.
local kept, keptKey
FN.OnData(function() kept = nil end)
function NS.All()
    local key = { tostring(FN.View() ~= FN.db) }
    for _, prof in ipairs(SKILLED) do
        local rank, cap, bonus = FN.ProfessionSkill(prof)
        key[#key + 1] = (rank or 0) .. "/" .. (cap or 0) .. "/" .. (bonus or 0)
    end
    key = table.concat(key, ":")
    if kept and keptKey == key then return kept end
    local out, been, lastAt = { list = {}, by = {} }, Been(), -1
    for _, prof in ipairs(SKILLED) do
        local e, last = Suggest(prof, been)
        if e then
            out.list[#out.list + 1] = e
            out.by[prof] = e
            if last > lastAt then out.last, lastAt = prof, last end
        end
    end
    kept, keptKey = out, key
    return out
end

local function SayWaypoint(sp)
    local by, title = M.Waypoint(sp)
    if by then FN.Print("Waypoint set: " .. title .. (by == "TomTom" and " (TomTom)" or "")) end
end

-- a click on the trainer: their map, where they are marked (Map.lua), and a waypoint. Home stays
-- open, so the card is still there.
function NS.GoTrainer(e)
    local at = e and e.train
    if not at then return end
    FN.MapUI.SetOn(true)
    WorldMapFrame:SetMapID(at.map)
    M.Refresh()
    SayWaypoint({ map = at.map, x = at.x, y = at.y, coords = at.coords, place = at.name .. ", " .. at.place })
end

-- a click: the zone's map on that profession's page, the hot spot pulsing, and a waypoint where one
-- can be set
function NS.Go(e)
    if not e then return end
    if e.kind == "cap" then return NS.GoTrainer(e) end
    local s = M.S()
    s.show, s.when = "account", 0 -- what the suggestion was made from, so its spot is on the map
    FN.MapUI.SetOn(true)
    WorldMapFrame:SetMapID(e.spot and e.spot.map or e.map)
    FN.MapUI.GoTo(e.prof)
    M.Refresh()
    if not e.spot then return end
    SayWaypoint(e.spot)
    -- once the map has drawn: the pin on (or right beside) the spot
    C_Timer.After(0.35, function()
        local m = M.model
        if not (m and m.mapID == e.spot.map and m.prof == e.prof) then return end
        local near, nearD
        for _, sp in ipairs(m.spots or {}) do
            local d = math.max(math.abs(sp.x - e.spot.x), math.abs(sp.y - e.spot.y))
            if d < 0.08 and (not near or d < nearD) then near, nearD = sp, d end
        end
        if near then M.PingPin(near.rank) end
    end)
end

-- ------------------------------------------------------------
-- The card
-- ------------------------------------------------------------
local HEAD, BODY, GAP = 22, 58, 12
local LINE = 24 -- the trainer's line under the card
local ORANGE = { 0.95, 0.60, 0.22 } -- the dashboard's capped orange

local function Step(c, k, floor) return { floor + c[1] * k, floor + c[2] * k, floor + c[3] * k } end

local function TrainerTip(owner, e)
    local at = e.train
    if not at then return end
    local label = M.PROF[e.prof].label
    GameTooltip:SetOwner(owner, "ANCHOR_BOTTOM")
    GameTooltip:SetText(at.name, C.TITLE[1], C.TITLE[2], C.TITLE[3])
    GameTooltip:AddLine(at.how == "book" and "Sells the book Expert Fishing."
        or at.how == "quest" and "Gives the quest for Artisan Fishing."
        or ("The nearest " .. label .. " trainer for this character."), 1, 1, 1, true)
    local note = FN.Trainers.LevelNote(e.prof, e.cap)
    if note then GameTooltip:AddLine(note, ORANGE[1], ORANGE[2], ORANGE[3], true) end
    GameTooltip:AddLine(at.place .. " " .. at.coords .. "  ·  " .. (M.CanWaypoint(at.map) and "click to set a waypoint"
        or "click to see it on the map"), C.SUBTEXT[1], C.SUBTEXT[2], C.SUBTEXT[3])
    GameTooltip:Show()
end

function NS.Card(parent, width)
    local f = CreateFrame("Frame", nil, parent)
    f:SetSize(width, HEAD + BODY)
    local label = St.Text(f, 9, C.SUBTEXT)
    label:SetPoint("LEFT", f, "TOPLEFT", 2, -HEAD / 2)
    label:SetText("NEXT STOP")

    f.picks = {}
    for _, prof in ipairs(SKILLED) do
        local p = M.PROF[prof]
        local b = CreateFrame("Button", nil, f)
        b:SetSize(24, HEAD)
        b.prof = prof
        b.icon = b:CreateTexture(nil, "ARTWORK")
        b.icon:SetTexture(St.Icon(prof .. "-white"))
        b.icon:SetSize(14, 14)
        b.icon:SetPoint("CENTER")
        b.line = b:CreateTexture(nil, "ARTWORK")
        b.line:SetColorTexture(p.color[1], p.color[2], p.color[3], 1)
        b.line:SetHeight(2)
        b.line:SetPoint("BOTTOMLEFT", 3, 1)
        b.line:SetPoint("BOTTOMRIGHT", -3, 1)
        function b:Paint(hover)
            local c = self.on and p.color or (hover and C.TEXT or C.SUBTEXT)
            self.icon:SetVertexColor(c[1], c[2], c[3])
            self.line:SetShown(self.on and true or false)
        end
        b:SetScript("OnClick", function()
            f.pick, f.pickOver = prof, NS.All().last
            f:Update()
        end)
        b:SetScript("OnEnter", function(self)
            self:Paint(true)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            GameTooltip:SetText(p.label, 1, 1, 1)
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function(self)
            self:Paint()
            GameTooltip:Hide()
        end)
        f.picks[#f.picks + 1] = b
    end

    local go = St.Frame("Button", f)
    f.go = go
    go:SetPoint("TOPLEFT", 0, -HEAD)
    go:SetSize(width, BODY)
    St.Etch(go, St.STYLE.row, 8)
    go.wash = go:CreateTexture(nil, "BACKGROUND", nil, 1)
    go.wash:SetTexture(St.Media("fade"))
    go.wash:SetPoint("TOPLEFT", 2, -2)
    go.wash:SetPoint("BOTTOMLEFT", 2, 2)
    go.wash:SetWidth(width * 0.6)
    go.icon = go:CreateTexture(nil, "ARTWORK")
    go.icon:SetSize(22, 22)
    go.icon:SetPoint("LEFT", 12, 0)
    local textW = width - 44 - 26
    go.title = St.Text(go, 14, C.TEXT)
    go.sub = St.Text(go, 10, C.INK2)
    go.skill = St.Text(go, 10, C.SUBTEXT)
    for i, t in ipairs({ go.title, go.sub, go.skill }) do
        t:SetPoint("TOPLEFT", 44, ({ -9, -26, -39 })[i])
        t:SetWidth(textW)
        t:SetWordWrap(false)
    end
    go.chev = go:CreateTexture(nil, "OVERLAY")
    go.chev:SetTexture(St.Icon("chevron-white"))
    go.chev:SetSize(10, 10)
    go.chev:SetRotation(math.pi / 2)
    go.chev:SetPoint("RIGHT", -10, 0)

    function go:Paint()
        local e = self.e
        if not e then return end
        local cap = e.kind == "cap"
        local c = cap and ORANGE or M.PROF[e.prof].color
        local goes = not cap or e.train ~= nil
        local lit = self.hover and goes
        self:SetEtch({ top = St.STYLE.row.top, bottom = St.STYLE.row.bottom,
            edge = lit and { c[1], c[2], c[3], 1 } or Step(c, 0.45, 0.14) })
        self.wash:SetVertexColor(c[1], c[2], c[3], lit and 0.30 or 0.20)
        self.icon:SetTexture(St.Icon(cap and "warning-white" or (e.prof .. "-white")))
        self.icon:SetVertexColor(c[1], c[2], c[3])
        self.chev:SetShown(goes)
        local cc = lit and c or C.INK2
        self.chev:SetVertexColor(cc[1], cc[2], cc[3])
    end
    go:SetScript("OnClick", function(self)
        GameTooltip:Hide()
        NS.Go(self.e)
    end)
    go:SetScript("OnEnter", function(self)
        self.hover = true
        self:Paint()
        local e = self.e
        if not e then return end
        if e.kind == "cap" then return TrainerTip(self, e) end
        local label = M.PROF[e.prof].label
        GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
        GameTooltip:SetText(e.title, C.TITLE[1], C.TITLE[2], C.TITLE[3])
        if e.spot then
            GameTooltip:AddLine(e.rank >= TOP and ("Your busiest " .. label .. " spot.")
                or ("Your best spot for " .. label .. " " .. e.rank .. ", from all your characters' notes."), 1, 1, 1, true)
            GameTooltip:AddLine(e.sub, C.INK2[1], C.INK2[2], C.INK2[3], true)
            GameTooltip:AddLine(M.CanWaypoint(e.spot.map) and (e.spot.coords .. "  ·  click to set a waypoint")
                or "Click to see it on the map", C.SUBTEXT[1], C.SUBTEXT[2], C.SUBTEXT[3])
        else
            GameTooltip:AddLine("None of your spots suit " .. label .. " " .. e.rank .. ". This zone does.", 1, 1, 1, true)
            GameTooltip:AddLine("Click to open its map", C.SUBTEXT[1], C.SUBTEXT[2], C.SUBTEXT[3])
        end
        GameTooltip:Show()
    end)
    go:SetScript("OnLeave", function(self)
        self.hover = false
        self:Paint()
        GameTooltip:Hide()
    end)

    -- near the cap: the trainer, in one line under your spot
    local line = St.Frame("Button", f)
    f.line = line
    line:SetPoint("TOPLEFT", go, "BOTTOMLEFT", 0, -4)
    line:SetSize(width, LINE)
    St.Etch(line, St.STYLE.row, 8)
    line.icon = line:CreateTexture(nil, "ARTWORK")
    line.icon:SetTexture(St.Icon("warning-white"))
    line.icon:SetSize(12, 12)
    line.icon:SetPoint("LEFT", 10, 0)
    line.icon:SetVertexColor(ORANGE[1], ORANGE[2], ORANGE[3])
    line.text = St.Text(line, 10, ORANGE)
    line.text:SetPoint("LEFT", 29, 0)
    line.text:SetWidth(width - 29 - 26)
    line.text:SetWordWrap(false)
    line.chev = line:CreateTexture(nil, "OVERLAY")
    line.chev:SetTexture(St.Icon("chevron-white"))
    line.chev:SetSize(10, 10)
    line.chev:SetRotation(math.pi / 2)
    line.chev:SetPoint("RIGHT", -10, 0)
    function line:Paint(hover)
        self:SetEtch({ top = St.STYLE.row.top, bottom = St.STYLE.row.bottom,
            edge = hover and { ORANGE[1], ORANGE[2], ORANGE[3], 1 } or Step(ORANGE, 0.35, 0.10) })
        local c = hover and ORANGE or C.INK2
        self.chev:SetVertexColor(c[1], c[2], c[3])
    end
    line:SetScript("OnClick", function()
        GameTooltip:Hide()
        NS.GoTrainer(go.e)
    end)
    line:SetScript("OnEnter", function(self)
        self:Paint(true)
        TrainerTip(self, go.e)
    end)
    line:SetScript("OnLeave", function(self)
        self:Paint()
        GameTooltip:Hide()
    end)
    line:Paint()

    -- returns the room it takes on Home, with the gap under it; nil with nothing to show. It opens on the profession you gathered last; a
    -- choice of yours holds until you gather with another one.
    function f:Update()
        local all = NS.All()
        local pick = self.pickOver == all.last and self.pick or nil
        local e = Resolve((pick and all.by[pick]) or all.by[all.last or ""] or all.list[1])
        self:SetShown(e ~= nil)
        go.e = e
        if not e then return nil end
        -- the icons sit at the right, in tab order; one profession alone needs no choice
        local x = 0
        for i = #self.picks, 1, -1 do
            local b = self.picks[i]
            local show = all.by[b.prof] ~= nil and #all.list > 1
            b:SetShown(show)
            b.on = b.prof == e.prof
            if show then
                b:ClearAllPoints()
                b:SetPoint("TOPRIGHT", f, "TOPRIGHT", -x, 0)
                x = x + 26
                b:Paint()
            end
        end
        go.title:SetText(e.title)
        go.sub:SetText(e.sub)
        go.skill:SetText(M.PROF[e.prof].label .. " " .. e.rank .. (e.cap and e.cap > 0 and (" / " .. e.cap) or ""))
        go:Paint()
        local near = e.kind ~= "cap" and e.train ~= nil
        line:SetShown(near)
        if near then
            line.text:SetText("Learn " .. (FN.NEXT_RANK[e.cap] or "the next rank") .. "  |cffbdbdbd·  " .. e.train.place .. "|r")
        end
        local h = HEAD + BODY + (near and (4 + LINE) or 0)
        self:SetHeight(h)
        return h + GAP
    end
    return f
end
