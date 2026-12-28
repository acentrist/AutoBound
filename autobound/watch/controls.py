"""Controller routes exported to the player. Each action belongs to one screen."""
from __future__ import annotations

from autobound.core.records import require

SCREENS = {
    "menu": "menu_title",
    "mode": "menu_endless",
    "confirm": "menu_overwrite",
    "stage": ("menu_stage menu_difficulty menu_resume menu_nudge menu_favorite_open menu_favorite_on "
              "menu_favorite_pick menu_favorite_page menu_stand"),
    "core": "core_select core_skip core_park core_defer core_reroll core_confirm core_discard",
    "modal": "hire_pick omen promote awaken intake door",
    "field": ("inventory_open core_resume arm core_symbol shop_open stone_open hire_open spin stone_spin "
              "nudge hammer_stop absorb_mode absorb_drag place battle"),
    "shop": "shop_buy shop_reroll shop_close",
    "stones": "stone",
}
SHORTCUTS = dict(absorb_mode="absorb", battle="battle", shop_open="shop", stone_open="stone",
                 spin="spin", stone_spin="spin")
METHODS = dict(menu_favorite_open="favorite", arm="inventory", hire_open="inventory", hammer_stop="hammer",
               absorb_drag="roster", place="roster", core_symbol="symbol")


def controller_routes(screens, shortcuts, methods):
    """Only declared controls can dispatch. Ignore incidental gamepad hints on icons."""
    routes = {}
    for screen, names in screens.items():
        for name in names.split():
            require(name not in routes, "Duplicate screen assignment for " + name)
            if name in shortcuts:
                routes[name] = dict(screen=screen, via="action", command=shortcuts[name])
            else:
                routes[name] = dict(screen=screen, via=methods.get(name, "target"))
    require(shortcuts.keys().isdisjoint(methods), "Ambiguous controller dispatch")
    require(shortcuts.keys() | methods.keys() <= routes.keys(), "Unassigned controller dispatch")
    return routes


ROUTES = controller_routes(SCREENS, SHORTCUTS, METHODS)
