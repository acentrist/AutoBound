"""Translate one intent plus one observed outcome into independently checked facts."""
from __future__ import annotations

from autobound.core.records import require
from autobound.mechanics.rules import depth
from autobound.policy.menus import MANUAL, STAND_ORDER, TARGETS, Core
from autobound.policy.stage1 import CONTRACT_COST, CORE_SLOTS, FIELD, FIRST_STABLE_STOP, STRIP_LENGTH, X2_SURCHARGE
from autobound.watch.profile import FAVORITES_PER_PAGE, NUDGE_MIN_FRAMES, NUDGE_MIN_SECONDS


def number(value):
    return type(value) is int and value >= 0


def transaction_name(name, receipt):
    """Use the same outcome label for wave counts and timing reports."""
    return "nudge_unused" if name == "nudge" and "unused" in receipt else name


def grid(value):
    return type(value) is str and len(value) == 9 and set(value) <= set("WASMDHJ")


def card(intent):
    pos = intent["pos"]
    require(number(pos) and 1 <= pos <= len(intent["cards"]), "Invalid card index")
    choice = intent["cards"][pos-1]
    require(not choice.get("locked"), "Locked card")
    return choice


def door(info, receipt):
    selected = card(info)
    key = selected["reward"]
    require(key == receipt["reward"] and key in ("gold", "essence", "core"), "Unexpected door")
    require(number(info["depth"]) and info["depth"] > 0, "Invalid door depth")
    award = depth(info["depth"])
    held = info["held"]
    complete = set(held) == set(TARGETS)
    require(len(held) == len(set(held)) <= CORE_SLOTS and complete is info["complete"], "Door inventory changed")
    require(type(info["late"]) is bool and (not info["late"] or info["depth"] >= 12), "Early late door")
    if not info["late"]:
        priority = ("gold", "essence", "core") if complete else ("core", "gold", "essence")
        eligible = {x["reward"] for x in info["cards"] if not x.get("locked")}
        require(key == next(k for k in priority if k in eligible), "Door reward priority")
    for currency in ("gold", "essence"):
        require(number(info[currency]) and receipt[currency] == info[currency] + (award[key] if key == currency else 0),
                "Wrong door payment")
    require(receipt["hand"] is (key == "core"), "Unobserved bonus hand")


def core(name, info, receipt):
    view = info["input"]
    choice = info["choice"]
    before, after = view["held"], receipt["held"]
    held = set(before)
    require(len(held) == len(before) <= CORE_SLOTS and len(set(after)) == len(after) <= CORE_SLOTS, "Core cardinality")
    deferred = bool(choice.get("discard"))
    kind = "defer" if deferred else choice["kind"]
    require(name == "core_" + kind, "Core action mismatch")
    if kind == "park":
        require(len(held) == CORE_SLOTS and view.get("canSkip") is False, "Unexpected deferred hand")
    if kind == "skip":
        require(view.get("canSkip", True) is True, "Skip was not displayed")
    if choice.get("temporary"):
        require(kind == "select" and len(held) < CORE_SLOTS and view.get("canSkip") is False,
                "Invalid temporary core")
    if choice["kind"] == "select":
        pos = choice["pos"]
        require(number(pos) and 1 <= pos <= 3 and view["cards"][pos-1] == choice["id"]
                and choice["id"] not in held, "Wrong core card")
        if deferred:
            require(len(held) == CORE_SLOTS and choice["discard"] in held, "Unfounded replacement")
        else:
            held.add(choice["id"])
    charge = view["price"] if kind == "reroll" else 0
    require(number(charge) and view["essence"] >= charge
            and receipt["essence"] == view["essence"] - charge
            and receipt["free"] == view["free"] - int(kind == "reroll" and charge == 0)
            and receipt["free"] >= 0, "Core payment mismatch")
    require(set(after) == held and receipt["order"] == view["order"] - int(kind in ("reroll", "defer", "park")),
            "Core delivery or countdown mismatch")


class ManualCores:
    """Track activation, symbol selection and consumption across consecutive spins."""

    ORDER = MANUAL

    def __init__(self):
        self.picker = None
        self.armed = {}
        self.used = set()

    def arm(self, key, target, *, opens=False, selects=False):
        require(key in self.ORDER and key not in self.armed and key not in self.used,
                "Duplicate or unknown manual core")
        if self.armed:
            require(self.ORDER.index(key) > self.ORDER.index(next(reversed(self.armed))), "Manual core order")
        if key in (Core.OldCrown, Core.BanStamp):
            require(target in tuple("WASMDH"), "Invalid manual symbol")
        else:
            require(target is True and not opens and not selects, "Invalid manual toggle")
        if selects:
            require(self.picker == (key, target) and not opens, "Wrong manual symbol")
            self.picker = None
        else:
            require(not self.picker, "Unfinished symbol selection")
        if opens:
            self.picker = (key, target)
        else:
            self.armed[key] = target

    def accept(self, name, info, receipt):
        if name in ("arm", "core_symbol"):
            self.arm(info["id"], info["target"], opens=receipt.get("selecting") is True,
                     selects=name == "core_symbol")
            return
        require(not self.picker and (not self.armed or name == "spin"), "Interrupted manual spin")
        if name == "spin":
            require(self.armed == info["armed"] and grid(info["grid"]), "Unconfirmed manual core")
            for key in (Core.OldCrown, Core.BanStamp):
                if key in self.armed:
                    require(self.armed[key] in info["grid"], "Missing manual symbol")
            require(Core.BanStamp not in self.armed or self.armed.get(Core.OldCrown) != self.armed[Core.BanStamp],
                    "Banned Crown symbol")
            self.used.update(self.armed.keys() & {Core.BanStamp, Core.HammerOfFate})
            self.armed = {}
        elif name == "stone_spin":
            require(not info["armed"], "Manual core on a Stone spin")
        elif name == "battle":
            self.used.clear()


class Replacement:
    """Follow the same item and the same hand from deferral through selection."""
    def __init__(self):
        self.expect = None

    def accept(self, name, info, receipt):
        if not self.expect:
            require(name not in {"inventory_open", "core_confirm", "core_discard", "core_resume"},
                    "Core replacement without a deferral")
            if name == "core_defer":
                before, choice = info["input"], info["choice"]
                self.old, self.new = choice["discard"], choice["id"]
                self.remaining = set(before["held"])-{self.old}
                self.cards, self.order = before["cards"], before["order"]
                self.expect = "inventory_open"
            return
        # The released hand can reopen on its own or require the scroll.
        require(name == self.expect or self.expect == "core_resume" and name == "core_select",
                "Interrupted core replacement")
        if name in ("inventory_open", "core_confirm", "core_discard"):
            require(info["id"] == self.old, "Wrong discarded core")
            if name == "core_discard":
                require(set(receipt["remaining"]) == self.remaining and len(receipt["remaining"]) == CORE_SLOTS - 1,
                        "Wrong remaining inventory")
            self.expect = {"inventory_open": "core_confirm", "core_confirm": "core_discard",
                           "core_discard": "core_resume"}[name]
        elif name == "core_resume":
            require(info["cards"] == self.cards, "Different deferred hand")
            self.expect = "core_select"
        else:
            after = info["input"]
            require(after["cards"] == self.cards and after["order"] == self.order
                    and set(after["held"]) == self.remaining and info["choice"]["id"] == self.new,
                    "Wrong replacement card")
            self.expect = None


def placement(info, receipt):
    if info.get("role") == "separate":
        require(FIELD.contains(info["x"], info["y"], interior=True), "Unsafe receiver placement")
    if "nominal" in info:
        orig = info["nominal"]
        require(info["id"] == orig["id"] and info["role"] == orig["role"]
                and FIELD.contains(info["x"], info["y"]) and FIELD.near(info, orig),
                "Placement outside formation")
    require(receipt["id"] == info["id"] and FIELD.near(receipt, info),
            "Placement mismatch")


def nudge(info, receipt):
    choice = info["choice"]
    layout, after = info["view"]["grid"], receipt["grid"]
    col, direction = choice["col"], choice["direction"]
    require(choice["kind"] == "nudge" and grid(after) and grid(layout) and col in (1, 2, 3)
            and direction in (1, -1), "Missing Nudge reveal")
    if "index" in info:
        require(all(number(info[k]) and info[k] == receipt[k] for k in ("index", "total", "paid")),
                "Nudge spin changed")
    if "unused" in receipt:
        proof = receipt["unused"]
        require(isinstance(proof, dict) and "torch" not in receipt and after == layout
                and number(proof.get("frames")) and proof["frames"] >= NUDGE_MIN_FRAMES
                and type(proof.get("elapsed")) in (int, float) and proof["elapsed"] >= NUDGE_MIN_SECONDS,
                "Incomplete unused Nudge observation")
        before = proof.get("before")
        require(isinstance(before, dict) and proof.get("after") == before
                and before.get("enabled") is True and before.get("used") is False
                and before.get("active") is False and before.get("col") == col
                and all(before.get(k) == receipt[k] for k in ("index", "total", "paid", "grid", "wave"))
                and all(number(before.get(k)) for k in ("gold", "essence", "credits", "left", "roster")),
                "Changed state after unused Nudge")
        return
    if "torch" in receipt:
        torch = receipt["torch"]
        mask, shift = torch["mask"], torch["shift"]
        require(info["view"].get("torch") is True and grid(shift) and type(mask) is str
                and len(mask) == 9 and set(mask) <= {"0", "1"} and mask.count("1") >= 3,
                "Unexpected Torch reroll")
        require(all(after[i] == shift[i] for i in range(9) if mask[i] == "1"), "Protected Torch cell changed")
        after = shift
    start = col-1 if direction == 1 else col+5
    step = 3*direction
    require(all(layout[start+i*step] == after[start+(i+1)*step] for i in range(2))
            and all(layout[i] == after[i] for i in range(9) if i % 3 != col-1), "Unsettled Nudge")


def stone_reservation(info, receipt):
    stock = info["stock"]
    available = [x for x in stock if 0 < x["cost"] <= info["balance"]]
    require(1 <= info["pos"] <= len(stock) and available, "Unaffordable Stone")
    choice = stock[info["pos"]-1]
    require(choice == min(available, key=lambda x: STAND_ORDER.index(x["id"]))
            and all(receipt[k] == choice[k] for k in ("pos", "id", "key"))
            and receipt["reserved"] == choice["cost"]
            and receipt["balance"] in (info["balance"], info["balance"] - choice["cost"]),
            "Wrong Stone reservation")


def confirm(name, info, receipt):
    require(isinstance(receipt, dict) and receipt, "Empty receipt")
    if name.startswith("menu_favorite_"):
        require(info["slot"] == receipt["slot"] in (1, 2), "Different favorite slot")
        if name == "menu_favorite_page":
            require(receipt["page"] == info["next"] and abs(info["next"]-info["page"]) == 1,
                    "Wrong favorite page")
        else:
            require(receipt["key"] == info["key"], "Wrong favorite chosen")
            if name == "menu_favorite_pick":
                require(1 <= info["cell"] <= FAVORITES_PER_PAGE, "Unknown favorite cell")
    elif name == "menu_stand":
        stone_reservation(info, receipt)
    elif name.startswith("menu_"):
        require(info["screen"] != receipt["screen"], "Unchanged title selection")
    elif name in ("core_select", "core_defer", "core_skip", "core_park", "core_reroll"):
        core(name, info, receipt)
    elif name in ("inventory_open", "core_confirm", "core_discard"):
        require(receipt["id"] == info["id"], "Unexpected inventory item")
        if name == "core_confirm":
            require(receipt["confirm"] is True, "Unconfirmed replacement")
        if name == "core_discard":
            require(receipt["held"] == CORE_SLOTS - 1, "Core not discarded")
    elif name == "core_resume":
        require(receipt["cards"] == info["cards"], "Replaced deferred hand")
    elif name in ("shop_open", "shop_close", "stone_open"):
        require(receipt["open"] is info["open"] is name.endswith("_open"), "Unexpected section")
    elif name in ("shop_buy", "shop_reroll"):
        require(number(info["cost"]) and info["essence"] >= info["cost"]
                and receipt["essence"] == info["essence"]-info["cost"], "Unconfirmed purchase cost")
        if name == "shop_buy":
            require(receipt["id"] == info["id"] and receipt["level"] == info["level"]+1, "Wrong purchase")
    elif name == "door":
        door(info, receipt)
    elif name == "stone":
        require(receipt["id"] == info["id"] and receipt["credits"] == info["credits"]+1, "Missing Stone credit")
    elif name == "hire_open":
        require(receipt["gold"] == info["gold"] - CONTRACT_COST and receipt["cost"] == CONTRACT_COST,
                "Unexpected Merc Contract cost")
    elif name in ("hire_pick", "omen"):
        chosen = card(info)
        require(receipt["grade"] == chosen["grade"] and receipt["symbol"] == chosen["sym"], "Wrong recruit")
        require(not chosen.get("trait") or receipt.get("trait") == chosen["trait"], "Wrong recruit trait")
    elif name == "promote":
        chosen = card(info)
        require(receipt["id"] == info["id"] and receipt["rank"] == info["rank"] in (2, 3)
                and receipt["form"] == info["form"] and receipt["trait"] == chosen["trait"]
                and receipt["traits"] == info["traits"] + 1, "Wrong promotion")
    elif name == "awaken":
        require(number(info["pos"]) and 1 <= info["pos"] <= len(info["cards"])
                and receipt["id"] == info["id"] and receipt["choice"] == info["cards"][info["pos"]-1]
                and number(info["stage"]) and receipt["stage"] == info["stage"] + 1,
                "Wrong awakening")
    elif name == "absorb_mode":
        require(receipt["enabled"] is info["enabled"], "Wrong merge mode")
    elif name == "absorb_lock":
        skipped = receipt.get("skipped", False)
        require(number(info["id"]) and number(receipt["id"]) and info["id"] == receipt["id"] > 0
                and number(info["count"]) and number(receipt["count"]) and info["count"] == receipt["count"] >= 2
                and type(info["enabled"]) is bool and info["before"] is (not info["enabled"])
                and type(skipped) is bool and receipt["locked"] is info["before" if skipped else "enabled"],
                "Wrong lock receipt")
    elif name == "absorb_drag":
        require(info["victim"] != info["receiver"]
                and all(info[k] == receipt[k] for k in ("victim", "receiver", "signature")), "Wrong intake preview")
    elif name == "intake":
        require(receipt["id"] == info["receiver"] != info["victim"] and receipt["level"] == info["expected"]
                and receipt["marks"] == info["marks"] and receipt["count"] == info["count"]-1, "Intake mismatch")
    elif name == "bulk_intake":
        require(receipt["id"] == info["preview"]["receiver"]
                and receipt["count"] + receipt["taken"] == info["preview"]["count"], "Bulk intake mismatch")
    elif name == "place":
        placement(info, receipt)
    elif name in ("arm", "core_symbol"):
        require(receipt["id"] == info["id"]
                and (receipt.get("selecting") is True or receipt["target"] == info["target"]), "Core not armed")
    elif name in ("spin", "stone_spin"):
        c, extra = receipt["cost"], receipt["extra"]
        require(number(c) and c <= info["price"] and extra == (X2_SURCHARGE if info["armed"].get(Core.X2) else 0)
                and receipt["active"] is True and receipt["gold"] == info["gold"] - c - extra >= 0,
                "Spin charge mismatch")
        credit = info["credits"] > 0
        discounted = receipt.get("zeroPaid", False)
        require(type(discounted) is bool and (not discounted or not credit and c == 0)
                and receipt["credits"] == info["credits"] - int(credit) and (not credit or c == 0)
                and receipt["paid"] == info["paid"] + int(c > 0 or discounted)
                and (bool(info.get("stone")) == (name == "stone_spin"))
                and (name != "stone_spin" or credit and not extra), "Spin counter mismatch")
    elif name == "hammer_stop":
        travel = receipt.get("travel")
        at, actual, goal = receipt["at"], receipt["actual"], info["requested"]
        require(number(goal) and number(at) and number(actual), "Wrong Hammer stop")
        # Older journals only support stops in the first stable window.
        if travel is None:
            valid = FIRST_STABLE_STOP <= at <= goal and FIRST_STABLE_STOP <= actual <= STRIP_LENGTH
        else:
            valid = (number(travel) and at == STRIP_LENGTH - travel % STRIP_LENGTH
                     and (at <= goal or travel >= STRIP_LENGTH) and 1 <= actual <= STRIP_LENGTH)
        require(receipt["col"] == info["col"] in (1, 2, 3) and receipt["requested"] == info["requested"]
                and FIRST_STABLE_STOP <= goal <= STRIP_LENGTH and valid,
                "Wrong Hammer stop")
    elif name == "nudge":
        nudge(info, receipt)
    elif name == "battle":
        require(receipt["wave"] == info["wave"] and len(set(receipt["ids"])) == len(receipt["ids"])
                and 0 < len(receipt["ids"]) <= info["units"] and 0 <= receipt["fighters"] <= len(receipt["ids"]),
                "Invalid battlefield entry")
    else:
        raise ValueError("Unknown transaction " + name)


def settlement(spin, x):
    require(spin is not None, "Reveal without a spin")
    info, receipt, stopped = spin
    delta = int(not info.get("stone"))
    require(x.get("stone") == info.get("stone") and x["total"] == info["total"] + delta
            and x["index"] == info["number"] - 1 + delta and x["left"] == info["left"] - delta
            and x["paid"] == receipt["paid"] and grid(x["grid"]), "Spin reveal mismatch")
    expected = {1, 2, 3} if info["armed"].get(Core.HammerOfFate) else set()
    require(stopped == expected, "Missing or extra Hammer stops")
