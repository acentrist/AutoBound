"""Shared controller routes and independent checks for visible targets and transitions."""
from __future__ import annotations

import re

from autobound.core.records import require
from autobound.policy.stage1 import CORE_SLOTS

SCREENS = {
    "menu": "menu_title",
    "mode": "menu_endless",
    "stage": ("menu_stage menu_difficulty menu_resume menu_nudge menu_favorite_open menu_favorite_on "
              "menu_favorite_pick menu_favorite_page menu_stand"),
    "confirm": "menu_confirm",
    "core": "core_select core_skip core_park core_defer core_reroll core_confirm core_discard",
    "modal": "hire_pick omen promote awaken intake door",
    "field": ("inventory_open core_resume arm core_symbol shop_open stone_open hire_open spin stone_spin "
              "nudge hammer_stop absorb_mode absorb_lock absorb_drag place battle"),
    "shop": "shop_buy shop_reroll shop_close",
    "stones": "stone",
}
SHORTCUTS = dict(absorb_mode="absorb", battle="battle", shop_open="shop", stone_open="stone",
                 spin="spin", stone_spin="spin")
METHODS = dict(menu_favorite_open="favorite", arm="inventory", hire_open="inventory", hammer_stop="hammer",
               absorb_lock="lock", absorb_drag="roster", place="roster", core_symbol="symbol")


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
TARGET = dict(menu_title="menu1", menu_endless="mode2", menu_stage="stage1", menu_confirm="yes",
              menu_difficulty="diff2", menu_resume="save", menu_nudge="machine1", shop_open="section_shop",
              shop_reroll="shop_reroll1", shop_close="section_battlefield", stone_open="section_stone",
              spin="spin", stone_spin="spin", battle="ready", absorb_mode="absorb", absorb_drag="roster",
              absorb_lock="panel_lock", place="roster", core_resume="corescroll", core_defer="core_back", core_park="core_back",
              core_discard="core_right",
              core_confirm="core_right", core_reroll="core_right")
DESTINATIONS = {
    "title": {"endless", "confirm"},
    "confirm": {"endless", "stage"},
    "endless": {"stage", "confirm"},
    "stage": {"difficulty"},
    "difficulty": {"nudge"},
    "nudge": {"field"},
}


def target(name, info, actual):
    if name == "core_skip":
        require(actual in ("core_right", "core_skip") and info["input"]["canSkip"], "Missing skip control")
        return actual
    if name in TARGET:
        return TARGET[name]
    if name in ("hire_open", "inventory_open", "arm"):
        slot = re.fullmatch(r"core([1-9][0-9]*)", actual)
        require(slot and int(slot[1]) <= CORE_SLOTS, "Invalid equipped core ID")
        return actual
    if name in ("menu_favorite_open", "menu_favorite_on"):
        return f"fav{info['slot']}"
    if name == "menu_favorite_pick":
        return f"favcell{info['cell']}"
    if name == "menu_favorite_page":
        return "favpage1" if info["next"] < info["page"] else "favpage2"
    if name == "menu_stand":
        return "stone" + str(info["stock"][info["pos"]-1]["pos"])
    if name == "stone":
        return f"stonequest{info['pos']}"
    if name == "core_select":
        return f"core_card{info['choice']['pos']}"
    if name == "core_symbol":
        return f"symbol_{info['target']}"
    if name == "shop_buy":
        return f"shop_sell{info['pos']}"
    if name in ("hire_pick", "omen", "promote"):
        return f"class{info['pos']}"
    if name in ("awaken", "door"):
        return f"awakening{info['pos']}"
    if name == "bulk_intake":
        require(re.fullmatch(r"imprint_absorbAll_[1-7]", actual), "Unexpected hold control")
        return actual
    if name == "intake":
        suffix = r"_[1-6]" if info["effect"] == "convert" else r"_[1-5]"
        require(info["effect"] in ("insert", "replace", "upgrade", "convert")
                and re.fullmatch("imprint_" + re.escape(info["effect"]) + suffix, actual),
                "Unexpected imprint control")
        require(not info.get("index") or actual.endswith("_" + str(info["index"])), "Wrong imprint slot")
        return actual
    if name == "nudge":
        choice = info["choice"]
        return ("nudge" if choice["direction"] == 1 else "reverse_nudge") + str(choice["col"])
    if name == "hammer_stop":
        return f"reel{info['col']}"
    raise ValueError(f"Unknown visible action {name}")


class Screens:
    def __init__(self, *, resume=False, legacy=False):
        self.legacy = legacy
        self.resume = resume
        self.active = "field"
        self.title = None
        self.pending = self.stand = None
        self.favorites = {}

    def request(self, data):
        name, c, info = data["name"], data["control"], data["info"]
        route = ROUTES.get(name)
        if self.legacy and name == "bulk_intake":
            route = dict(screen="modal", via="hold")
        require(route and route["screen"] == c["screen"], "Wrong screen for command")
        scope = route["screen"]
        if name.startswith("menu_"):
            origin = name.removeprefix("menu_")
            if origin in ("resume", "difficulty"):
                require(self.resume == (origin == "resume"), "Wrong new game or resume control")
                origin = "difficulty"
            if origin not in DESTINATIONS:
                origin = "nudge"
            require(origin == (self.title or "title"), "Unexpected title sequence")
            require(not self.pending or name in ("menu_favorite_page", "menu_favorite_pick"),
                    "Rate-up picker still open")
        if scope in ("field", "shop", "stones"):
            require(scope == self.active, "Section not opened")
        key = c["id"]
        require(key == target(name, info, key), "Wrong displayed target")
        command, via = route.get("command"), route["via"]
        if self.legacy and name == "nudge" and key.startswith("nudge") and c["via"] == "action":
            command, via = key, "action"
        require(c["via"] == via and c.get("command") == command, "Wrong controller method")
        if via == "lock":
            return ["preview", "activate"]
        return ["lift", "move", "drop"] if via == "roster" else ["activate"]

    def accept(self, name, info, receipt):
        if name == "menu_resume":
            require(self.resume and info["screen"] == "difficulty" and receipt["screen"] == "field",
                    "Resume did not enter the field")
            self.title = "field"
        elif name.removeprefix("menu_") in DESTINATIONS and name.startswith("menu_"):
            origin = name.removeprefix("menu_")
            require(info["screen"] == origin and receipt["screen"] in DESTINATIONS[origin],
                    "Unexpected title destination")
            self.title = receipt["screen"]
        elif name == "shop_open":
            self.active = "shop"
        elif name == "stone_open":
            self.active = "stones"
        elif name in ("shop_close", "stone"):
            self.active = "field"
        elif name == "menu_favorite_open":
            require(not self.pending, "Picker already open")
            self.pending = (info["slot"], info["key"], receipt["page"])
        elif name in ("menu_favorite_pick", "menu_favorite_page"):
            require(self.pending == (info["slot"], info["key"], info["page"]), "Wrong rate-up picker")
            if name == "menu_favorite_page":
                self.pending = (*self.pending[:2], receipt["page"])
            else:
                self.favorites[info["slot"]] = info["key"]
                self.pending = None
        elif name == "menu_favorite_on":
            self.favorites[info["slot"]] = info["key"]
        elif name == "menu_stand":
            require(not self.stand, "Duplicate Stone reservation")
            self.stand = receipt["key"], info["balance"] - receipt["reserved"]

    def start(self, data):
        require(self.title in (None, "field"), "Stage entry was not confirmed")
        require(not self.resume or self.title == "field", "Missing private Resume action")
        require(self.pending is None, "Unfinished rate-up picker")
        require(set(self.favorites.values()) <= set(data.get("favorites", [])), "Missing chosen favorites")
        if self.stand:
            require(self.stand == (data.get("stone"), data.get("balance")), "Unconfirmed Stone payment")
