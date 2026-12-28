"""Ordered Lua sources shared by the player and historical decision replay."""

BASE_POLICY = ("Expedition/20_policy.lua", "Expedition/22_choices.lua")
POLICY = (*BASE_POLICY, "Expedition/24_hammer.lua")
ROUTE = "Pivot/10_route.lua"
PRIORITIES = "Pivot/25_priorities.lua"
ENDURANCE = "Endurance/10_policy.lua"
LONG_POLICY = ("Endurance/05_orders.lua", ENDURANCE, "Endurance/15_prompts.lua")
VANGUARD = ("Roster/10_transfer.lua", "Roster/20_field.lua", "Roster/30_plan.lua", "Roster/35_choices.lua")

COMBINED = ("vanguardpivot", "endurance")
FIXED_POLICIES = ("pivot", "vanguard", *COMBINED)


def policy_layers(policy, *, simulation):
    """Yield modules in dependency order. Only detached battles use simulator adapters."""
    if policy not in FIXED_POLICIES:
        raise ValueError(f"Unknown decision rules {policy}")
    if policy != "vanguard":
        yield ROUTE
    if policy == "pivot":
        if simulation:
            yield "Pivot/20_adapter.lua"
        return
    yield "roster.lua"
    yield from VANGUARD
    if simulation:
        yield "Roster/40_adapter.lua"
    if policy in COMBINED:
        yield PRIORITIES
        if simulation:
            yield "Pivot/30_vanguard.lua"
            yield "Clock/10_receipts.lua"
    if policy == "endurance":
        yield from LONG_POLICY
        if simulation:
            yield "Endurance/20_adapter.lua"
            yield "Endurance/30_credits.lua"
