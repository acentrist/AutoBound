"""Ordered Lua sources shared by the player and historical decision replay."""

BASE_POLICY = ("Expedition/20_policy.lua", "Expedition/22_choices.lua")
POLICY = (*BASE_POLICY, "Expedition/24_hammer.lua")
PRIORITIES = "Pivot/25_priorities.lua"
ENDURANCE = "Endurance/10_policy.lua"
LONG_POLICY = ("Endurance/05_orders.lua", ENDURANCE, "Endurance/15_prompts.lua")
VANGUARD = ("Roster/10_transfer.lua", "Roster/20_field.lua", "Roster/30_plan.lua", "Roster/35_choices.lua")
