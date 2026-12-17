local ADDON, FN = ...

-- Trainers: who teaches this character the next rank of a gathering profession, nearest first
-- (design/trainers-2026-12-17, option A, Karl 2026-12-17; positions and sources in its README).
--
--   A rank can be trained 25 points before the cap: at 50, 125 and 200.
--   Mining, herbalism and skinning trainers teach every rank. Forever's Junior trainers in the
--   starting areas only teach Apprentice, so they are not listed.
--   Fishing: trainers teach Journeyman; Expert is a book and Artisan a quest, which needs all 225.

local T = {}
FN.Trainers = T

local EARLY = 25
local TOP = 300
local FOREVER = (GetBuildInfo and tonumber((select(4, GetBuildInfo()))) or 0) >= 16000

-- map, x, y, side (A, H or AH), name. forever: only there. era: where they stand on Era, when it
-- differs. cap: teaches only the rank after this cap.
local LIST = {
    skinning = {
        { 1429, 46.2, 62.2, "A", "Helene Peltskinner" },
        { 1433, 83.7, 71.3, "A", "Wilma Ranthal", era = { 88.8, 71.3 } },
        { 1438, 42.1, 50, "A", "Radnaal Maneweaver" },
        { 1440, 50, 67.3, "A", "Jayla" },
        { 1453, 72.1, 62.2, "A", "Maris Granger", era = { 67.8, 48.8 } },
        { 1455, 39.9, 32.5, "A", "Balthus Stoneflayer" },
        { 1457, 64.1, 22.3, "A", "Eladriel" },
        { 2521, 59.6, 76.1, "AH", "Ishlee Breezewhisper", forever = true },
        { 2521, 43.3, 43.4, "AH", "Mendalass Tattermend", forever = true },
        { 1412, 45, 61.4, "H", "Yonn Deepcut", era = { 45.5, 57.8 } },
        { 1413, 45.1, 59.1, "H", "Dranh" },
        { 1420, 65.6, 60, "H", "Rand Rhobart" },
        { 1443, 23.2, 69.7, "H", "Malux" },
        { 1444, 74.5, 43, "H", "Kulleg Stonehorn" },
        { 1454, 63.4, 45.4, "H", "Thuwd" },
        { 1456, 44.4, 43.1, "H", "Mooranta" },
        { 1458, 70.2, 59.2, "H", "Killian Hagey" },
    },
    mining = {
        { 1426, 69.3, 55.5, "A", "Dank Drizzlecut" },
        { 1426, 50, 50.3, "A", "Yarr Hammerstone" },
        { 1431, 74, 49.6, "A", "Matt Johnson" },
        { 1432, 37, 47.8, "A", "Brock Stoneseeker" },
        { 1439, 38.2, 41, "A", "Kurdram Stonehammer" },
        { 1453, 59.2, 37.8, "A", "Gelman Stonehand", era = { 51.1, 17.3 } },
        { 1455, 50, 26.3, "A", "Geofram Bouldertoe" },
        { 1446, 51.1, 28.1, "AH", "Pikkle" },
        { 2521, 65.4, 80.5, "AH", "Halavuul Cragwind", forever = true },
        { 2521, 44.8, 44.6, "AH", "Messana Crestwind", forever = true },
        { 2548, 77.7, 51.9, "AH", "Grungle", forever = true },
        { 1411, 51.8, 40.9, "H", "Krunn" },
        { 1421, 43.4, 40.5, "H", "Johan Focht" },
        { 1454, 73.1, 26.1, "H", "Makaru" },
        { 1456, 34.4, 57.9, "H", "Brek Stonehoof" },
        { 1458, 56, 37.5, "H", "Brom Killian" },
    },
    herbalism = {
        { 1416, 18.4, 63.2, "A", "Edward Egan", forever = true },
        { 1429, 40, 48.4, "A", "Herbalist Pomeroy" },
        { 1432, 36.5, 48.5, "A", "Kali Healtouch" },
        { 1433, 16.6, 45.8, "A", "Alma Jainrose", era = { 21.7, 45.8 } },
        { 1437, 8, 55.8, "A", "Telurinon Moonshadow" },
        { 1438, 57.7, 60.6, "A", "Malorne Bladeleaf" },
        { 1440, 50.7, 67.2, "A", "Cylania Rootstalker" },
        { 1445, 64, 47.5, "A", "Brant Jasperbloom" },
        { 1453, 31.5, 62.6, "A", "Shylamiir", era = { 15.3, 49.3 } },
        { 1453, 54.3, 84.1, "A", "Tannysa", era = { 44.7, 77.1 } },
        { 1455, 55.9, 59.1, "A", "Reyna Stonebranch" },
        { 1457, 48, 68, "A", "Firodren Mooncaller" },
        { 1434, 27.7, 77.9, "AH", "Flora Silverwind" },
        { 1450, 45.4, 47, "AH", "Malvor" },
        { 2521, 57.9, 75.5, "AH", "Syriel Nightrain", forever = true },
        { 2521, 43, 43.5, "AH", "Halassa Fernbreeze", forever = true },
        { 1411, 55.4, 75.1, "H", "Mishiki" },
        { 1420, 59.8, 52.1, "H", "Faruza" },
        { 1424, 61.7, 19.5, "H", "Aranae Venomblood" },
        { 1434, 32.2, 27.4, "H", "Angrun" },
        { 1444, 76, 43.3, "H", "Ruw" },
        { 1454, 55.6, 39.5, "H", "Jandi" },
        { 1456, 50, 40.4, "H", "Komin Winterhoof" },
        { 1458, 54, 49.5, "H", "Martha Alliestar" },
    },
    fishing = {
        { 1424, 50.4, 64.2, "A", "Donald Rabonne", era = { 50.8, 61 }, cap = 75 },
        { 1424, 54.1, 80.3, "A", "Hunter Moore", forever = true, cap = 75 },
        { 1426, 35.5, 40.2, "A", "Paxton Ganter", cap = 75 },
        { 1429, 47.6, 62.3, "A", "Lee Brown", cap = 75 },
        { 1432, 40.5, 39.7, "A", "Warg Deepwater", cap = 75 },
        { 1433, 21.9, 51.1, "A", "Matthew Hooper", era = { 27, 51.1 }, cap = 75 },
        { 1437, 8.1, 58.6, "A", "Harold Riggs", cap = 75 },
        { 1438, 55.9, 93.5, "A", "Androl Oakhand", cap = 75 },
        { 1444, 32.2, 41.6, "A", "Brannock", cap = 75 },
        { 1453, 55, 69.7, "A", "Arnold Leland", era = { 45.6, 58.4 }, cap = 75 },
        { 1455, 48.1, 6.9, "A", "Grimnur Stonebrand", cap = 75 },
        { 1457, 47.9, 56.6, "A", "Astaia", cap = 75 },
        { 1434, 27.5, 77.1, "AH", "Myizz Luckycatch", cap = 75 },
        { 1434, 27.4, 77.2, "AH", "Old Man Heming", cap = 150 },
        { 1445, 58.6, 60.1, "AH", "Nat Pagle", cap = 225 },
        { 2521, 45, 48.4, "AH", "Fenn Fairweather", forever = true, cap = 75 },
        { 2521, 63.3, 75.7, "AH", "Baelann Swiftcurrent", forever = true, cap = 75 },
        { 2548, 79.3, 54.8, "AH", "Krix", forever = true, cap = 75 },
        { 1411, 53.2, 81.6, "H", "Lau'Tiki", cap = 75 },
        { 1412, 44.2, 63.8, "H", "Uthan Stillwater", era = { 44.5, 60.7 }, cap = 75 },
        { 1420, 67.2, 51, "H", "Clyde Kellen", cap = 75 },
        { 1425, 80.3, 81.5, "H", "Katoom the Angler", cap = 75 },
        { 1440, 10.8, 33.7, "H", "Kil'Hiwana", cap = 75 },
        { 1443, 22.7, 72.4, "H", "Lui'Mala", cap = 75 },
        { 1454, 69.8, 29.2, "H", "Lumak", cap = 75 },
        { 1456, 56.1, 46.4, "H", "Kah Mistrunner", cap = 75 },
        { 1458, 80.7, 31.3, "H", "Armand Cromwell", cap = 75 },
    },
}

-- the lowest level of each zone with a trainer (cities and starting zones are left out)
local ZONE_LEVEL = {
    [1432] = 10, [1421] = 10, [1439] = 10, [1413] = 10, [1433] = 15, [1431] = 18, [1440] = 18, [1437] = 20,
    [1424] = 20, [1416] = 30, [1434] = 30, [1443] = 30, [1445] = 35, [2548] = 35, [1425] = 40, [1444] = 40,
    [1446] = 40, [1450] = 50,
}
local CAPITAL = { [1453] = true, [1454] = true } -- the two with a trainer for everything
-- the level each rank asks of you, by the cap you are at (Forever; guides, not yet seen in game)
local LEVEL = { [75] = 10, [150] = 20, [225] = 35 }

-- can the next rank be learned yet?
function T.Ready(prof, rank, cap)
    if not (rank and cap) or rank <= 0 or cap <= 0 or cap >= TOP then return false end
    if prof == "fishing" and cap == 225 then return rank >= cap end
    return rank >= cap - EARLY
end

local function WorldPos(mapID, x, y)
    if not (C_Map and C_Map.GetWorldPosFromMapPos and CreateVector2D) then return nil end
    local ok, land, pos = pcall(C_Map.GetWorldPosFromMapPos, mapID, CreateVector2D(x, y))
    if not (ok and land and pos) then return nil end
    local wx, wy = pos:GetXY()
    return land, wx, wy
end

-- where this character stands; inside a dungeon, where it last stood outside
local lastLand, lastX, lastY
local function Here()
    local mapID = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
    local pos = mapID and C_Map.GetPlayerMapPosition and C_Map.GetPlayerMapPosition(mapID, "player")
    if pos then
        local x, y = pos:GetXY()
        if x and y and (x > 0 or y > 0) then
            local land, wx, wy = WorldPos(mapID, x, y)
            if land then lastLand, lastX, lastY = land, wx, wy end
        end
    end
    return lastLand, lastX, lastY
end

-- what each trainer on this side offers at this cap: fn(entry) for every one this client has
local made = {}
local function Each(prof, cap, fn)
    local faction = UnitFactionGroup and UnitFactionGroup("player")
    local side = faction == "Alliance" and "A" or faction == "Horde" and "H"
    if not side then return end
    for _, t in ipairs(LIST[prof] or {}) do
        if t[4]:find(side, 1, true) and (FOREVER or not t.forever) and (not t.cap or t.cap == cap) then
            local e = made[t]
            if not e then
                local info = C_Map.GetMapInfo(t[1])
                if info and info.name then
                    local x, y = t[2], t[3]
                    if t.era and not FOREVER then x, y = t.era[1], t.era[2] end
                    e = { map = t[1], x = x / 100, y = y / 100, name = t[5], place = info.name,
                        how = t.cap == 150 and "book" or t.cap == 225 and "quest" or nil,
                        coords = string.format("%d, %d", math.floor(x + 0.5), math.floor(y + 0.5)) }
                    made[t] = e
                end
            end
            if e then
                -- (asked again until the game answers: it may not be ready at log in)
                if not e.land then e.land, e.wx, e.wy = WorldPos(e.map, e.x, e.y) end
                fn(e)
            end
        end
    end
end

-- the one to visit: on your continent before across the sea, nearest first, and zones well above
-- your level last
function T.Nearest(prof, cap)
    local land, px, py = Here()
    local level = UnitLevel and UnitLevel("player") or 0
    local best, bestTier, bestD
    Each(prof, cap, function(e)
        local near = land ~= nil and e.land == land
        local tier = near and 0 or CAPITAL[e.map] and 1 or 2
        if level > 0 and (ZONE_LEVEL[e.map] or 1) > level + 3 then tier = tier + 10 end
        local d = near and ((e.wx - px) ^ 2 + (e.wy - py) ^ 2) or 0
        if not best or tier < bestTier or (tier == bestTier and d < bestD) then
            best, bestTier, bestD = e, tier, d
        end
    end)
    return best
end

-- the ones on a map, for its markers: only for a profession whose next rank is ready
function T.OnMap(mapID, prof)
    local out = {}
    for _, key in ipairs({ "skinning", "mining", "herbalism", "fishing" }) do
        if prof == "all" or prof == key then
            local rank, cap = FN.ProfessionSkill(key)
            if T.Ready(key, rank, cap) then
                Each(key, cap, function(e)
                    if e.map == mapID then out[#out + 1] = { prof = key, at = e } end
                end)
            end
        end
    end
    return out
end

-- a level you may still need, as a line; nil when you have it
function T.LevelNote(prof, cap)
    local need, level = LEVEL[cap], UnitLevel and UnitLevel("player") or 0
    if not need or level <= 0 or level >= need then return nil end
    if prof == "fishing" and cap == 225 then return "Needs level " .. need .. "." end
    return FOREVER and ("You may need level " .. need .. " first.") or nil
end

-- "Nearest trainer to learn Expert: Matt Johnson, Duskwood (74, 50)."
function T.Line(prof, cap)
    local e = T.Nearest(prof, cap)
    if not e then return nil end
    local nextRank = FN.NEXT_RANK[cap] or "the next rank"
    local at = e.name .. ", " .. e.place .. " (" .. e.coords .. ")."
    local line = e.how == "book" and ("For " .. nextRank .. ", buy the book Expert Fishing from " .. at)
        or e.how == "quest" and ("For " .. nextRank .. ", do the quest from " .. at)
        or ("Nearest trainer to learn " .. nextRank .. ": " .. at)
    local note = T.LevelNote(prof, cap)
    return note and (line .. " " .. note) or line, e
end
