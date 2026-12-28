"""Replay a test trace and check screen, delivery, transaction and wave boundaries."""
from __future__ import annotations

from collections import Counter

from autobound.core.records import require
from autobound.watch.profile import BUILD
from tests.watch.validation import lineup
from tests.watch.validation.dispatch import PendingAction
from tests.watch.validation.input_checks import (
    ManualCores,
    Replacement,
    confirm,
    number,
    settlement,
    transaction_name,
)
from tests.watch.validation.screens import Screens
from tests.watch.validation.transfers import Transfers


def verify(events, result, options, waves=None, *, progress=False):
    """Validate all complete events. A partial trace can only return a progress report."""
    counts = Counter()
    actions_this_wave = Counter()
    deployed = {}
    screens = Screens()
    replacement = Replacement()
    manual = ManualCores()
    started = done = False
    closed = actions = num = frame = at = 0
    pending = battle = last_door = None
    minimum = None
    speeds, observed = [], set()
    spin = stone = hp = fighters = None
    transfers = Transfers()
    total_spent = shop_spent = damage = 0
    opening = previous_close = None
    battle_seconds = 0.0
    wins = losses = 0
    terminal = dropped = False
    for num, ev in enumerate(events, 1):
        require(not done and ev["n"] == num and number(ev["frame"]) and ev["frame"] >= frame
                and type(ev["t"]) in (int, float) and ev["t"] >= at, "Trace order")
        frame, at = ev["frame"], ev["t"]
        kind, x = ev["kind"], ev["data"]
        if num == 1:
            require(kind == "boot" and options == x and x["build"] == BUILD and ev["wave"] == 0,
                    "Unknown startup settings")
            continue
        require(kind == "end" or not terminal, "Play after defeat")
        if started and kind != "end":
            require(ev["wave"] == closed+1, "Action assigned to wrong wave")
        if kind == "request":
            require(not pending and x["action"] == actions + 1, "Overlapping or out-of-order action")
            require(started != x["name"].startswith("menu_"), "Action outside the expected screen")
            require(battle is None and x["name"] != "speed", "Combat or speed input is disabled")
            steps = screens.request(x)
            require(x["name"] != "nudge" or not actions_this_wave["nudge_unused"],
                    "Repeated unused Nudge")
            pending = PendingAction.from_request(x, steps, frame, at)
            transfers.request(pending)
        elif kind == "delivery":
            require(pending, "Unexpected delivery or same-frame action")
            pending.deliver(x, frame, at)
        elif kind == "manual":
            require(x.get("action") == (pending and pending.action) and x.get("name") == (pending and pending.name),
                    "Unexpected manual handoff")
            pending = None
        elif kind == "accepted":
            require(pending, "Unconfirmed or reordered receipt")
            pending.check_receipt(x, frame)
            name, receipt, info = pending.name, x["receipt"], pending.info
            confirm(name, info, receipt)
            screens.accept(name, info, receipt)
            replacement.accept(name, info, receipt)
            manual.accept(name, info, receipt)
            transfers.accept(pending, receipt, at)
            if name == "battle":
                require(started and battle is None and receipt["wave"] == closed+1 and not spin
                        and not transfers.preview and not stone, "Unexpected battle")
                require(not transfers.removed.intersection(receipt["ids"]), "Removed unit entered battle")
                battle = receipt["wave"]
                fighters = receipt["fighters"]
                deployed = lineup.inspect(info, receipt)
                lineup.positions(info, receipt)
            elif name == "door":
                require(closed == 30 + 10 * info["depth"] and last_door != closed, "Unexpected door wave")
                last_door = closed
            elif name in ("shop_buy", "shop_reroll"):
                shop_spent += info["cost"]
            elif name == "stone":
                require(not stone and not spin, "Overlapping Stone credit")
                stone = info["id"]
            elif name in ("spin", "stone_spin"):
                require(not spin and stone == info.get("stone"), "Unsettled or mismatched spin")
                spin = (info, receipt, set())
                stone = None
                total_spent += receipt["cost"] + receipt["extra"]
            elif name == "hammer_stop":
                require(spin and receipt["col"] not in spin[2], "Duplicate Hammer stop")
                spin[2].add(receipt["col"])
            elif name == "nudge":
                require(not spin and receipt["wave"] == closed+1, "Unsettled Nudge")
                if "unused" in receipt:
                    proof = receipt["unused"]
                    require(pending.control["via"] == "target"
                            and frame - pending.last_frame == proof["frames"]
                            and abs(at - pending.delivered_at - proof["elapsed"]) < .1,
                            "Unused Nudge interval mismatch")
            name = transaction_name(name, receipt)
            counts[name] += 1
            if started:
                actions_this_wave[name] += 1
            actions += 1
            pending = None
        elif kind == "start":
            require(not started and not pending and x["stage"] == 1 and x["endless"] and x["machine"] == "nudge",
                    "Wrong stage or profile")
            require(x["wave"] == 0 and x["empty"], "Expected a fresh field")
            screens.start(x)
            started = True
            minimum = hp = x["hp"]
            opening = previous_close = at
        elif kind == "speed":
            n = x["native"]
            require(started and x.get("observed") is True and battle == closed+1 and not pending
                    and (n == "unknown" or number(n) and n in (1, 2, 3))
                    and (not speeds or n != speeds[-1]), "Invalid speed observation")
            speeds.append(n)
            if n != "unknown":
                observed.add(n)
        elif kind == "hp":
            require(started and x["before"] == hp and hp != x["hp"], "Invalid HP")
            dropped = dropped or x["hp"] < hp
            hp = x["hp"]
            minimum = min(minimum, hp)
        elif kind == "closed":
            require(started and not pending and x["wave"] == closed+1 == battle, "Non-contiguous settlement")
            require(x["hp"] == hp and x["hpDrop"] is dropped and fighters == x["fighters"]
                    and 0 <= x["lost"] <= fighters, "Inconsistent outcome")
            resolved = x.get("resolved")
            require(resolved is None or type(resolved) is bool, "Invalid resolution")
            lost = resolved is False
            wins += int(resolved is True)
            losses += int(lost)
            require(x["pressure"] is (dropped or x["shield"] or lost or (fighters > 0 and 2*x["lost"] >= fighters)),
                    "Pressure mismatch")
            terminal = x["terminal"]
            expected = "defeat" if terminal else "damage" if dropped or x["shield"] else "no base loss"
            require(x["outcome"] == expected, "Unexpected outcome")
            damage += int(dropped or x["shield"])
            interval = at - previous_close
            require(type(x["elapsed"]) in (int, float) and 0 <= x["elapsed"] <= interval,
                    "Battle duration outside the wave")
            battle_seconds += x["elapsed"]
            previous_close = at
            if waves is not None:
                waves.append(lineup.close(deployed, x, speeds, actions_this_wave, interval))
            speeds.clear()
            actions_this_wave.clear()
            dropped = False
            minimum = min(minimum, x["hp"])
            closed = battle
            battle = None
        elif kind == "end":
            require((x == result or progress and result is None) and closed == x["closed"]
                    and x["accepted"] == actions and x.get("pending") == (pending and pending.name),
                    "End envelope mismatch")
            require(not pending or x["reason"] in ("operator", "blocked"), "Pending command at shutdown")
            require(not (transfers.preview or transfers.recovery) or x["reason"] in ("operator", "blocked"),
                    "Unfinished absorption")
            require(not replacement.expect or x["reason"] in ("operator", "blocked"),
                    "Incomplete core replacement")
            require(not (manual.picker or manual.armed) or x["reason"] in ("operator", "blocked"),
                    "Incomplete manual spin")
            require(x["reason"] in ("operator", "horizon", "defeat", "blocked"), "Unknown stop")
            require(terminal == (x["reason"] == "defeat"), "Defeat mismatch")
            if x["reason"] == "horizon":
                require(started and closed == options["waves"] > 0 and not battle, "Unreached goal")
            done = True
        elif kind == "state" and "shopSkipped" in x:
            skipped = x["shopSkipped"]
            v = skipped["offer"]
            require(started and not pending and not battle and not spin and screens.active == "field"
                    and number(skipped["cycle"]) and skipped["cycle"] == closed//2
                    and v["step"] == 1 and len(v["cards"]) == 3
                    and number(v["essence"]) and number(v["price"]) and type(v["free"]) is bool
                    and all(isinstance(c["id"], str) and number(c["level"])
                            and type(c["available"]) is bool and (not c["available"] or number(c["cost"]))
                            for c in v["cards"]), "Invalid shop preview")
        elif kind == "state" and "armed" in x:
            require(started and not pending and not spin and not battle, "Unexpected armed state")
            manual.arm(x["armed"], x["target"])
        elif kind == "state" and x.get("settled") == "spin":
            settlement(spin, x)
            spin = None
        else:
            require(kind in ("plan", "state", "transition"), "Unknown trace event")
    # Count only closed waves. A long battle or an interrupted shop visit
    # belongs to the current attempt until the matching settlement arrives.
    completed = previous_close - opening if started else 0.0
    timing = dict(opening_s=round(opening, 3) if started else None, closed_s=round(completed, 3),
                  preparation_s=round(completed-battle_seconds, 3), combat_s=round(battle_seconds, 3))
    absorption = transfers.summary()
    if progress and result is None:
        require(num > 0, "No complete startup event yet")
        return dict(reason="unsealed", waves=closed, terminal=terminal, observed_wins=wins, observed_losses=losses,
                    actions=actions, events=num, last_frame=frame, last_event_s=round(at, 3),
                    minimum_hp=minimum, hp=hp, damage_waves=damage, battle=battle,
                    pending=pending and pending.name,
                    next_step=pending and pending.next_step,
                    last_lineup=deployed, current_speed=speeds[-1] if speeds else None,
                    target=options["waves"], timing=timing, absorption=absorption)
    require(done and result is not None, "Session has no final receipt")
    return dict(reason=result["reason"], waves=closed, actions=actions, transactions=dict(counts),
                observed_wins=wins, observed_losses=losses, without_result=closed-wins-losses,
                frames=frame, events=num, minimum_hp=minimum, native_speeds=sorted(observed), elapsed_s=round(at, 3),
                damage_waves=damage, spin_gold=total_spent, shop_essence=shop_spent,
                detail=result.get("detail"), timing=timing, absorption=absorption)
