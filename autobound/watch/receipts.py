"""Audit the event stream from a private, screen-driven session."""
from __future__ import annotations

from collections import Counter
from time import time

from autobound.core.records import digest, load, read_lines, require
from autobound.watch import lineup
from autobound.watch.assemble import BUILD, MOD
from autobound.watch.controls import Screens
from autobound.watch.hold_checks import BulkIntake
from autobound.watch.input_checks import ManualCores, Replacement, confirm, number, settlement


def verify(events, result, options, waves=None, formation=None, *, progress=False):
    """Validate all complete events. An open journal can only return a progress report."""
    counts = Counter()
    actions_this_wave = Counter()
    deployed = {}
    screens = Screens()
    replacement = Replacement()
    manual = ManualCores()
    started = guarded = done = False
    closed = actions = num = frame = at = 0
    pending = battle = last_door = None
    minimum = None
    speeds, observed = [], set()
    spin = merge = stone = hp = fighters = None
    grouped = grouped_wave = 0
    hold_seconds = single_seconds = lock_seconds = 0.0
    locks = unlocks = 0
    owned = set()
    skipped = Counter()
    preview_time = None
    total_spent = shop_spent = damage = 0
    opening = previous_close = None
    battle_seconds = 0.0
    wins = losses = 0
    terminal = dropped = False
    for num, ev in enumerate(events, 1):
        require(not done and ev["n"] == num and number(ev["frame"]) and ev["frame"] >= frame
                and type(ev["t"]) in (int, float) and ev["t"] >= at, "Journal order")
        frame, at = ev["frame"], ev["t"]
        kind, x = ev["kind"], ev["data"]
        if num == 1:
            require(kind == "boot" and options == x and x["build"] == BUILD and ev["wave"] == 0,
                    "Unknown startup settings")
            continue
        require(kind == "end" or not terminal, "Play after defeat")
        if started and kind != "end":
            require(ev["wave"] == closed+1, "Action assigned to wrong wave")
        if kind == "guard":
            require(not guarded and not pending and x["identity"] == "AutoBoundWatch", "Unexpected isolation")
            guarded = True
        elif kind == "request":
            require(guarded and not pending and not options["inspect"] and x["action"] == actions + 1,
                    "Unprotected or overlapping action")
            require(started != x["name"].startswith("menu_"), "Action outside the expected screen")
            require(battle is None and x["name"] != "speed", "Combat or speed input is disabled")
            steps = screens.request(x)
            pending = dict(name=x["name"], expected=steps, control=x["control"], last=frame, info=x["info"], at=at)
            if merge:
                require(x["name"] in ("intake", "bulk_intake", "imprint_select"), "Outstanding absorption preview")
            if x["name"] == "absorb_lock":
                info = x["info"]
                require(options.get("bulk") is True and info["enabled"] is (info["id"] not in owned),
                        "Unexpected lock ownership")
            if x["name"] == "absorb_drag":
                require(x["info"]["victim"] not in owned, "Selected donor still locked")
            if x["name"] == "bulk_intake":
                require(options.get("bulk") is True and merge and merge == x["info"]["preview"],
                        "Unrequested bulk absorption")
                pending["hold"] = BulkIntake(x["info"])
                require(not owned.intersection(pending["hold"].remaining), "Locked bulk donor")
        elif kind == "delivery":
            require(pending and pending["expected"] and x["action"] == actions + 1 and frame > pending["last"],
                    "Unexpected delivery or same-frame action")
            if pending["name"] == "absorb_lock" and x["step"] == "dismiss":
                require(pending["expected"] == ["activate"], "Lock dismissed without preview")
                pending["expected"] = ["dismiss"]
                pending["dismissed"] = True
            require(x["control"] == pending["control"] and x["step"] == pending["expected"].pop(0),
                    "Delivery differs from visible intent")
            pending["last"] = frame
        elif kind == "accepted":
            require(pending and not pending["expected"]
                    and frame > pending["last"] and x["action"] == actions+1 and pending["name"] == x["name"],
                    "Unconfirmed or reordered receipt")
            name, receipt = x["name"], x["receipt"]
            info = pending["info"]
            confirm(name, info, receipt)
            screens.accept(name, info, receipt)
            replacement.accept(name, info, receipt)
            manual.accept(name, info, receipt)
            if name == "battle":
                require(started and battle is None and receipt["wave"] == closed+1 and not spin
                        and not merge and not stone, "Unexpected battle")
                battle = receipt["wave"]
                fighters = receipt["fighters"]
                deployed = lineup.inspect(info, receipt)
                rows = lineup.positions(info, receipt)
                if formation is not None:
                    formation.extend(rows)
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
            elif name == "absorb_lock":
                lock_seconds += at - pending["at"]
                require(receipt.get("skipped", False) is pending.get("dismissed", False),
                        "Lock receipt differs from delivery")
                if receipt.get("skipped"):
                    skipped["lock"] += 1
                elif receipt["locked"]:
                    owned.add(receipt["id"])
                    locks += 1
                else:
                    owned.remove(receipt["id"])
                    unlocks += 1
            elif name == "absorb_drag":
                require(not merge, "Overlapping intake")
                merge = info
                preview_time = pending["at"]
            elif name == "imprint_select":
                require(merge and merge["index"] == info["slot"], "No requested imprint replacement")
            elif name == "intake":
                require(merge == info, "Intake differs from preview")
                single_seconds += at - preview_time
                merge = None
            elif name == "bulk_intake":
                taken = pending["hold"].close(receipt)
                grouped += taken
                grouped_wave += taken
                hold_seconds += at - preview_time
                merge = None
            counts[name] += 1
            if started:
                actions_this_wave[name] += 1
            actions += 1
            pending = None
        elif kind == "start":
            require(guarded and not started and not pending and not options["inspect"] and x["wave"] == 0 and x["empty"]
                    and x["stage"] == 1 and x["endless"] and x["machine"] == "nudge", "Wrong stage or profile")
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
            result_packet = x.get("notice")
            lost = False
            if result_packet is not None:
                require(result_packet["wave"] == battle and type(result_packet["victory"]) is bool
                        and not (x["terminal"] and result_packet["victory"]), "Inconsistent wave result")
                lost = not result_packet["victory"]
                wins += int(not lost)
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
                waves.append(lineup.close(deployed, x, speeds, actions_this_wave, interval, grouped=grouped_wave))
            grouped_wave = 0
            speeds.clear()
            actions_this_wave.clear()
            dropped = False
            minimum = min(minimum, x["hp"])
            closed = battle
            battle = None
        elif kind == "end":
            require((x == result or progress and result is None) and guarded == x["isolated"] and closed == x["closed"]
                    and x["accepted"] == actions and x.get("pending") == (pending and pending["name"]),
                    "End envelope mismatch")
            require(not pending or x["reason"] in ("operator", "blocked"), "Pending command at shutdown")
            require(not merge or x["reason"] in ("operator", "blocked"), "Unfinished absorption")
            require(not replacement.expect or x["reason"] in ("operator", "blocked"),
                    "Incomplete core replacement")
            require(not (manual.picker or manual.armed) or x["reason"] in ("operator", "blocked"),
                    "Incomplete manual spin")
            require(x["reason"] in ("operator", "horizon", "defeat", "inspected", "blocked"), "Unknown stop")
            require(terminal == (x["reason"] == "defeat"), "Defeat mismatch")
            if x["reason"] == "horizon":
                require(started and closed == options["waves"] > 0 and not battle, "Unreached goal")
            if x["reason"] == "inspected":
                require(options["inspect"] and guarded and not actions, "Inspection sent input")
            done = True
        elif kind == "state" and "holdSkipped" in x:
            require(options.get("bulk") is True and not pending and merge and merge["victim"] == x["victim"]
                    and x["holdSkipped"] in ("eligibility", "button"), "Unexpected hold fallback")
            skipped[x["holdSkipped"]] += 1
        elif kind == "state" and "absorbed" in x:
            require(pending and "hold" in pending and not pending["expected"]
                    and frame > pending["last"] and x["action"] == actions + 1, "Unexpected hold step")
            pending["hold"].step(x["absorbed"], frame)
        elif kind == "state" and "armed" in x:
            require(started and not pending and not spin and not battle, "Unexpected armed state")
            manual.arm(x["armed"], x["target"])
        elif kind == "state" and x.get("settled") == "spin":
            settlement(spin, x)
            spin = None
        else:
            require(kind in ("plan", "state", "transition"), "Unknown journal event")
    # Count only closed waves. A long battle or an interrupted shop visit
    # belongs to the current attempt until the matching settlement arrives.
    completed = previous_close - opening if started else 0.0
    timing = dict(opening_s=round(opening, 3) if started else None, closed_s=round(completed, 3),
                  preparation_s=round(completed-battle_seconds, 3), combat_s=round(battle_seconds, 3))
    absorption = dict(mode="hold" if options.get("bulk") else "individual",
                      individual=counts["intake"], groups=counts["bulk_intake"], grouped=grouped,
                      individual_s=round(single_seconds, 3), grouped_s=round(hold_seconds, 3),
                      locks=locks, unlocks=unlocks, lock_s=round(lock_seconds, 3),
                      grouped_with_locks_s=round(hold_seconds + lock_seconds, 3), skipped=dict(skipped))
    if pending and "hold" in pending:
        proof = pending["hold"]
        absorption["unfinished"] = dict(observed=proof.taken, remaining=len(proof.remaining))
    if progress and result is None:
        require(num > 0, "No complete startup event yet")
        return dict(reason="unsealed", waves=closed, observed_wins=wins, observed_losses=losses,
                    actions=actions, events=num, last_frame=frame, last_event_s=round(at, 3),
                    minimum_hp=minimum, hp=hp, damage_waves=damage, battle=battle,
                    pending=pending and pending["name"],
                    next_step=pending and (pending["expected"][0] if pending["expected"] else "receipt"),
                    last_lineup=deployed, current_speed=speeds[-1] if speeds else None,
                    target=options["waves"], timing=timing, absorption=absorption)
    require(done and result is not None, "Session has no final receipt")
    report = dict(reason=result["reason"], waves=closed, actions=actions, transactions=dict(counts),
                  observed_wins=wins, observed_losses=losses, without_result=closed-wins-losses,
                  frames=frame, events=num, minimum_hp=minimum, native_speeds=sorted(observed), elapsed_s=round(at, 3),
                  damage_waves=damage, spin_gold=total_spent, shop_essence=shop_spent,
                  detail=result.get("detail"), timing=timing)
    if "bulk" in options and not options["inspect"]:
        report["absorption"] = absorption
    return report


def display_status(path):
    """Read the last complete console message. It is never used as a game receipt."""
    try:
        with path.open("rb") as stream:
            stat = path.stat()
            start = max(0, stat.st_size - 4096)
            stream.seek(start)
            complete = stream.read(stat.st_size - start).split(b"\n")[:-1]
    except OSError:
        return None
    if start:
        complete = complete[1:]  # The read may have started inside a line.
    if not complete:
        return None
    return dict(line=complete[-1].rstrip(b"\r").decode("utf-8", "replace"),
                updated_seconds_ago=round(max(0, time()-stat.st_mtime), 1))


def audit(folder, waves=None, formation=None, *, progress=False):
    mods = folder / "mods"
    manifest = load(folder / "manifest.json")
    require(manifest["mode"] == "watch" and manifest["schema"] == 1
            and manifest["program"] == digest(mods / MOD / "watch.lua")
            and manifest["patch"] == digest(mods / MOD / "lovely.toml"), "Watch source changed")
    result_file = mods / "result.json"
    result = None if progress and not result_file.exists() else load(result_file)
    events = read_lines(mods / "watch.jsonl", tail=progress and result is None)
    report = verify(events, result, manifest["options"], waves, formation, progress=progress)
    if progress and result is None:
        report["display"] = display_status(mods / "progress.txt")
    return report
