"""RestedXP host reads with the plugin's real Lua 5.1 name and value guards."""
from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def lua():
    runtime = LuaRuntime(unpack_returned_tuples=True)
    runtime.execute("""
        NS = {}
        setmetatable(_G, {__index=function(_, key)
            if key == "LibStub" then error("early AceAddon lookup") end
        end})
    """)
    for path in ("Guide.lua", "Adapter.lua"):
        runtime.execute('assert(loadstring(...))("NextRestedXP", NS)', (ROOT / path).read_text())
    runtime.execute("""
        setmetatable(_G, nil)
        secret = setmetatable({}, {__index=function() error("read secret table") end})
        function issecretvalue(v)
            return rawequal(v, secret) or v == "*Hidden" or v == 999
        end
        steps = {}
        rxp = {RXPFrame={activeSteps=steps}, GetCreatureName=function(id) return id end}
        local ace = {}
        function ace:GetAddon(name, silent)
            assert(self == ace and name == "RXPGuides" and silent == true)
            return rxp
        end
        LibStub = setmetatable({}, {__call=function(_, library, silent)
            assert(library == "AceAddon-3.0" and silent == true)
            return ace
        end})
    """)
    return runtime


def test_probe_is_lazy_and_rechecks_the_host(lua):
    lua.execute("""
        local reads = 0
        rxp.targeting = {GetCurrentTargets=function()
            reads = reads + 1
            return {}, {}, {}
        end}
        assert(NS.Available() == true and reads == 0)
        assert(#NS.Read({}) == 0 and reads == 1)
        rxp = nil
        assert(NS.Available() == false and NS.Read({}) == nil)
    """)


@pytest.mark.parametrize("broken", [
    "LibStub = nil",
    "LibStub = function() error('library unloaded') end",
    "LibStub = function() return {} end",
    "LibStub = function() return {GetAddon=error} end",
    "rxp = secret",
    "rxp.RXPFrame = secret",
    "rxp.RXPFrame.activeSteps = false",
    "rxp.GetCreatureName = nil",
])
def test_missing_or_unreadable_host_is_unavailable(lua, broken):
    lua.execute(broken)
    lua.execute("assert(NS.Available() == false and NS.Read({}) == nil)")


def test_effective_lists_win_even_when_empty_and_promote_in_place(lua):
    lua.execute("""
        steps[1] = {active=true, elements={{mobs={"Stale"}}}}
        local scans = {" |cff00ff00Râre|r ", "Wolf"}
        local mobs = {"Wolf", "Alter Klippeneber", "Bad/quit", "*Hidden", secret}
        local targets = {"Gryth Thurden", " Râre ", "Râre"}
        rxp.targeting = {GetCurrentTargets=function(...)
            assert(select("#", ...) == 0)
            return targets, mobs, scans, {"Excluded Rare"}
        end}
        local rows = NS.Read({})
        assert(#rows == 4 and rows[1].targetName == "Râre")
        assert(rows[1].entityKind == "npc" and rows[1].intent == "interact")
        assert(rows[2].targetName == "Wolf" and rows[2].entityKind == "mob")
        assert(rows[2].intent == "kill" and rows[3].targetName == "Alter Klippeneber")
        assert(rows[4].targetName == "Gryth Thurden" and rows[4].intent == "interact")
        for _, row in ipairs(rows) do
            assert(row.scope == "guide" and row.priorityHint == nil)
            assert(row.explicitFriendly == nil and row.npcID == nil)
        end
        rows[1].targetName = "Changed"
        assert(NS.Read({})[1].targetName == "Râre" and scans[1] == " |cff00ff00Râre|r ")
        targets, mobs, scans = {}, {}, {}
        assert(#NS.Read({}) == 0)
    """)


@pytest.mark.parametrize("accessor", [
    "nil",
    "function() error('host failure') end",
    "function() return {'Partial'}, {}, false end",
])
def test_active_step_fallback_localizes_per_element_and_skips_failed_lookups(lua, accessor):
    lua.execute("rxp.targeting = {GetCurrentTargets=" + accessor + "}")
    lua.execute("""
        steps[1] = {active=false, elements={{targets={"Inactive"}}}}
        steps[2] = {active=true, elements={
            {unitscan={3, 999, 4}, mobs={"Wolf", 5, "Bad/quit"}, targets={7}},
            {mobs={6}, targets={"Wolf"}},
        }}
        steps[3] = {active=true, elements={{mobs={"Monty", "Eber"}}}}
        steps[4] = {active=1, elements={{targets={"Inactive"}}}}
        local calls = {}
        rxp.GetCreatureName = function(id)
            calls[id] = true
            if id == 4 then error("missing translation") end
            return ({[3]="*Rar", Wolf="Waldwolf", [5]="*Hidden", [6]="*Eber", [7]="Monty"})[id] or id
        end
        local rows = NS.Read({})
        assert(#rows == 4 and rows[1].targetName == "Rar" and rows[1].intent == "kill")
        assert(rows[2].targetName == "Waldwolf" and rows[2].intent == "interact")
        assert(rows[3].targetName == "Monty" and rows[3].entityKind == "npc")
        assert(rows[4].targetName == "Eber" and rows[4].entityKind == "mob")
        assert(not calls[999] and not calls.Inactive)
        for _, row in ipairs(rows) do
            assert(row.scope == "guide" and row.npcID == nil)
            assert(row.priorityHint == nil and row.explicitFriendly == nil)
        end
        steps[2].active, steps[3].active = false, false
        assert(#NS.Read({}) == 0)
    """)


def test_corrupt_effective_lists_do_not_publish_partial_or_stale_rows(lua):
    lua.execute("""
        steps[1] = {active=true, elements={{targets={"Old"}}}}
        rxp.targeting = {GetCurrentTargets=function() return {}, secret, {} end}
        assert(NS.Read({}) == nil)
        rxp.targeting.GetCurrentTargets = function() return {}, {[2]="Wolf"}, {"Partial"} end
        assert(NS.Read({}) == nil)
        rxp.targeting.GetCurrentTargets = secret
        assert(NS.Read({}) == nil)
    """)


def test_unreadable_active_step_discards_partial_output(lua):
    lua.execute("""
        steps[1] = {active=true, elements={{mobs={"Wolf"}}}}
        steps[2] = {active=true, elements={{targets=secret}}}
        assert(NS.Read({}) == nil)
        steps[2].active = false
        assert(NS.Read({})[1].targetName == "Wolf")
    """)
