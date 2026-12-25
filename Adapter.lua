local _, NS = ...

local function isTable(value)
    return NS.Readable(value) and type(value) == "table"
end

local function lookup()
    if not NS.Readable(LibStub) or not LibStub then return end
    local ace = LibStub("AceAddon-3.0", true)
    if not isTable(ace) or not NS.Readable(ace.GetAddon) or type(ace.GetAddon) ~= "function" then return end
    local rxp = ace:GetAddon("RXPGuides", true)
    if isTable(rxp) and isTable(rxp.RXPFrame) and isTable(rxp.RXPFrame.activeSteps)
        and NS.Readable(rxp.GetCreatureName) and type(rxp.GetCreatureName) == "function" then
        return rxp
    end
end

local function host()
    local ok, rxp = pcall(lookup)
    if ok then return rxp end
end

function NS.Available()
    return host() ~= nil
end

local function dense(list)
    if not isTable(list) then return false end
    local count, last = 0, 0
    for i in next, list do
        if not NS.Integer(i) then return false end
        count = count + 1
        if i > last then last = i end
    end
    return count == last
end

local function localized(resolve, key)
    if not NS.Readable(key) or (type(key) ~= "string" and not NS.Integer(key)) then return end
    local ok, raw = pcall(resolve, key)
    if ok and NS.Readable(raw) and type(raw) == "string" then
        return NS.SafeName(raw:gsub("^%*", ""))
    end
end

local categories = {"unitscan", "mobs", "targets"}

function NS.Read(context)
    local rxp = host()
    if not rxp then return nil end
    local rows, byName = {}, {}
    local function addList(list, friendly, resolve)
        if not dense(list) then return false end
        for _, raw in ipairs(list) do
            local name
            if resolve then name = localized(resolve, raw) else name = NS.SafeName(raw) end
            if name then
                local row = byName[name]
                if not row then
                    row = {targetName=name, scope="guide", entityKind="mob", intent="kill"}
                    rows[#rows + 1] = row
                    byName[name] = row
                end
                if friendly then row.entityKind, row.intent = "npc", "interact" end
            end
        end
        return true
    end

    -- These lists are already filtered and localized. Even an empty triple
    -- supersedes activeSteps. The fourth list contains unrelated rares.
    local targeting = rxp.targeting
    if not NS.Readable(targeting) then return nil end
    local getTargets = isTable(targeting) and targeting.GetCurrentTargets
    if not NS.Readable(getTargets) then return nil end
    if type(getTargets) == "function" then
        local ok, targets, mobs, scans = pcall(getTargets)
        if ok then
            if not NS.Readable(targets) or not NS.Readable(mobs) or not NS.Readable(scans) then return nil end
            if type(targets) == "table" and type(mobs) == "table" and type(scans) == "table" then
                if not addList(scans) or not addList(mobs) or not addList(targets, true) then return nil end
                return rows
            end
        end
    end

    -- Older builds and failed accessors fall back in step and element order.
    local steps = rxp.RXPFrame.activeSteps
    if not dense(steps) then return nil end
    for _, step in ipairs(steps) do
        if not isTable(step) or not NS.Readable(step.active) then return nil end
        if step.active == true then
            local elements = step.elements
            if not NS.Readable(elements) or (elements ~= nil and not dense(elements)) then return nil end
            for _, element in ipairs(elements or {}) do
                if not isTable(element) then return nil end
                for _, key in ipairs(categories) do
                    local list = element[key]
                    if not NS.Readable(list) then return nil end
                    if list ~= nil and not addList(list, key == "targets", rxp.GetCreatureName) then return nil end
                end
            end
        end
    end
    return rows
end
