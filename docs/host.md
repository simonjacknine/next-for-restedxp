# RestedXP guide contract

NextRestedXP registers `guide:restedxp` with NextConnectAPI 1.0. Connect handles login and enablement. The adapter looks up the host on demand and keeps no host references, timers or subscriptions.

**Client preview** · WoW Forever, Classic Era, TBC Anniversary, Mists Classic, Retail. The [manifest](../tools/product.json) pins the tested interface numbers. Verify the host in game before release.

[RXPGuides.toc](https://github.com/RestedXP/RXPGuides/blob/v4.11.48/RXPGuides.toc) loads Targeting.lua and includes Mainline guides. Retail is provisional. The host declares 120105, while the plugin tests 120107. Check that the host loads and returns targets in the actual game.

## Host versions

| Host | Evidence | Expected behavior |
| --- | --- | --- |
| [RestedXP/RXPGuides v4.11.46](https://github.com/RestedXP/RXPGuides/tree/dd0453ae658572120c18a0a8a8f771dc6093664d) | Tagged source reviewed at `dd0453ae658572120c18a0a8a8f771dc6093664d`. [The TOC](https://github.com/RestedXP/RXPGuides/blob/dd0453ae658572120c18a0a8a8f771dc6093664d/RXPGuides.toc#L1-L9) includes 16001. | Prefer the effective target lists. |
| Older builds without a working list accessor | Legacy Next! fixtures. No specific older release verified. | Resolve the active elements individually. |
| Missing or initializing host | Lua fixtures | Report unavailable until the required members exist. |

The host registers its addon name with [AceAddon-3.0](https://github.com/RestedXP/RXPGuides/blob/dd0453ae658572120c18a0a8a8f771dc6093664d/Locale.lua#L1-L6). The adapter requests `RXPGuides` silently through LibStub. It requires the [active step list](https://github.com/RestedXP/RXPGuides/blob/dd0453ae658572120c18a0a8a8f771dc6093664d/GuideWindow.lua#L671-L672) and [GetCreatureName](https://github.com/RestedXP/RXPGuides/blob/dd0453ae658572120c18a0a8a8f771dc6093664d/locale/NPCnames.lua#L1-L9). These checks are capability probes. The plugin imposes no minimum version.

## Reading a step

1. Call [targeting.GetCurrentTargets()](https://github.com/RestedXP/RXPGuides/blob/dd0453ae658572120c18a0a8a8f771dc6093664d/Targeting.lua#L178) without a receiver. It returns targets, mobs, unitscan and rares. Read the first three localized lists in **unitscan, mobs, targets** order and ignore rares. Three empty lists clear the guide even when old steps remain in memory.
2. If the accessor is absent, throws or fails to return three tables, visit `RXPFrame.activeSteps` in order. Only `active == true` contributes. For each element, use the same category order, call `GetCreatureName(key)` and remove one leading `*` from the localized result. Skip failed translations. An unreadable or sparse list invalidates the read.
3. Keep the first position of each safe, case-sensitive name. Scans and mobs yield `mob/kill`. A target promotes that name to `npc/interact`, even across elements. Friendly status is implicit. Core handles native name collisions. Lookup keys can be text and supply no reliable NPC ID. RestedXP supplies no preferred candidate.

Every successful read produces a fresh array. The shared wrapper rejects more than 64 candidates and handles errors and revisions. Core owns the master action and the separate RestedXP binding.

## Verification

Run `python -m pytest -q tests/test_adapter.py` with pytest and Lupa's Lua 5.1 runtime. The fixtures cover both read paths, host loss, secret values, localization and promotion. Source review and fixtures cannot establish live client behavior or taint safety. In Forever, compare the master and dedicated binding during a step change, an empty guide, a native name collision, combat exit and a disable or reload.
