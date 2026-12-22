"""Audit the event stream from a private, screen-driven session."""
from __future__ import annotations

from collections import Counter
from time import time

from autobound.core.records import digest, load, read_lines, require
from autobound.watch import lineup
from autobound.watch.assemble import BUILD, MOD
from autobound.watch.checkpoints import check_reference, read_checkpoint
from autobound.watch.controls import Screens
from autobound.watch.hold_checks import Transfers, identities
from autobound.watch.input_checks import ManualCores, Replacement, confirm, number, settlement


def verify(events, result, options, waves=None, formation=None, *, progress=False):
    """Validate all complete events. An open journal can only return a progress report."""
    counts = Counter()
    actions_this_wave = Counter()
    deployed = {}
    screens = Screens(resume="resume" in options, legacy="controls" not in options)
    replacement = Replacement()
    manual = ManualCores()
    started = guarded = done = False
    closed = actions = num = frame = at = 0
    resumed_after = 0
    resume = options.get("resume")
    pending = battle = last_door = checkpoint = checkpoint_owned = None
    minimum = None
    speeds, observed = [], set()
    spin = stone = hp = fighters = None
    single = "absorption" in options
    if "controls" in options:
        require(options["controls"] == 2 and single, "Unknown controller version")
    if single:
        require(options["absorption"] == "individual" and "bulk" not in options, "Unknown absorption mode")
    transfers = Transfers(options.get("bulk") is True)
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
        if started and kind not in ("end", "checkpoint"):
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
            require(x["name"] != "nudge" or not actions_this_wave["nudge_unused"],
                    "Repeated unused Nudge")
            pending = dict(name=x["name"], expected=steps, control=x["control"], last=frame, info=x["info"], at=at)
            transfers.request(pending)
        elif kind == "delivery":
            require(pending and pending["expected"] and x["action"] == actions + 1 and frame > pending["last"],
                    "Unexpected delivery or same-frame action")
            if pending["name"] == "absorb_lock" and x["step"] == "dismiss":
                require(pending["expected"] == ["activate"], "Lock dismissed without preview")
                pending["expected"] = ["dismiss"]
                pending["dismissed"] = True
            if pending["name"] == "absorb_drag" and x["step"] == "return":
                require(single and pending["expected"] in (["move", "drop"], ["drop"]),
                        "Return requires a lifted, undropped donor")
                pending["expected"] = ["return"]
                pending["returned"] = True
            require(x["control"] == pending["control"] and x["step"] == pending["expected"].pop(0),
                    "Delivery differs from visible intent")
            pending["last"] = frame
            pending["delivered_at"] = at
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
            transfers.accept(pending, receipt, at)
            if name == "battle":
                require(started and battle is None and receipt["wave"] == closed+1 and not spin
                        and not transfers.preview and not stone, "Unexpected battle")
                require(not transfers.removed.intersection(receipt["ids"]), "Removed unit entered battle")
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
                if "unused" in receipt:
                    proof = receipt["unused"]
                    require(options.get("controls") == 2 and pending["control"]["via"] == "target"
                            and frame - pending["last"] == proof["frames"]
                            and abs(at - pending["delivered_at"] - proof["elapsed"]) < .1,
                            "Unused Nudge interval mismatch")
                    name = "nudge_unused"
            counts[name] += 1
            if started:
                actions_this_wave[name] += 1
            actions += 1
            pending = None
        elif kind == "start":
            require(guarded and not started and not pending and not options["inspect"]
                    and x["stage"] == 1 and x["endless"] and x["machine"] == "nudge", "Wrong stage or profile")
            if resume is None:
                require(x["wave"] == 0 and x["empty"] and "resume" not in x, "Expected a fresh field")
            else:
                check_reference(resume, x["wave"], x["hp"])
                require(x.get("resume") == resume and x["empty"] is False and x["slots"] == 8
                        and (not options["waves"] or options["waves"] > x["wave"]),
                        "Expected a restored private field")
                transfers.owned = identities(x["owned"])
                require(transfers.owned <= identities(x["rosterIds"]), "Missing restored lock owner")
                closed = resumed_after = x["wave"]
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
            intakes = transfers.close_wave()
            if waves is not None:
                row = lineup.close(deployed, x, speeds, actions_this_wave, interval, grouped=intakes["grouped"])
                if single or "bulk" in options:
                    if single:
                        intakes = {k: intakes[k] for k in ("individual", "individual_s", "unlocks", "lock_s")}
                    row.update({"absorb_" + key: value for key, value in intakes.items()})
                waves.append(row)
            speeds.clear()
            actions_this_wave.clear()
            dropped = False
            minimum = min(minimum, x["hp"])
            closed = battle
            battle = None
        elif kind == "checkpoint":
            require(started and closed > resumed_after
                    and not (pending or battle or spin or transfers.preview or actions_this_wave)
                    and ev["wave"] in (closed, closed + 1) and (not checkpoint or checkpoint["after"] < closed),
                    "Private checkpoint outside a completed wave")
            check_reference(x, closed, hp)
            checkpoint = x
            checkpoint_owned = sorted(transfers.owned)
        elif kind == "end":
            require((x == result or progress and result is None) and guarded == x["isolated"] and closed == x["closed"]
                    and x["accepted"] == actions and x.get("pending") == (pending and pending["name"]),
                    "End envelope mismatch")
            require(not pending or x["reason"] in ("operator", "blocked"), "Pending command at shutdown")
            require(not (transfers.preview or transfers.recovery) or x["reason"] in ("operator", "blocked"),
                    "Unfinished absorption")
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
        elif kind == "state" and "holdSkipped" in x:
            require(not pending, "Unexpected hold fallback")
            transfers.skip(x)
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
    absorption = transfers.report(pending)
    if single:
        absorption = {k: absorption[k] for k in ("mode", "individual", "individual_s", "unlocks", "lock_s")}
    extra = {"checkpoint": checkpoint, "checkpoint_owned": checkpoint_owned} if checkpoint else {}
    if resumed_after:
        extra.update(resumed_after=resumed_after, completed_here=closed-resumed_after)
    if progress and result is None:
        require(num > 0, "No complete startup event yet")
        return dict(reason="unsealed", waves=closed, terminal=terminal, observed_wins=wins, observed_losses=losses,
                    actions=actions, events=num, last_frame=frame, last_event_s=round(at, 3),
                    minimum_hp=minimum, hp=hp, damage_waves=damage, battle=battle,
                    pending=pending and pending["name"],
                    next_step=pending and (pending["expected"][0] if pending["expected"] else "receipt"),
                    last_lineup=deployed, current_speed=speeds[-1] if speeds else None,
                    target=options["waves"], timing=timing, absorption=absorption, **extra)
    require(done and result is not None, "Session has no final receipt")
    report = dict(reason=result["reason"], waves=closed, actions=actions, transactions=dict(counts),
                  observed_wins=wins, observed_losses=losses, without_result=closed-resumed_after-wins-losses,
                  frames=frame, events=num, minimum_hp=minimum, native_speeds=sorted(observed), elapsed_s=round(at, 3),
                  damage_waves=damage, spin_gold=total_spent, shop_essence=shop_spent,
                  detail=result.get("detail"), timing=timing, **extra)
    if (single or "bulk" in options) and not options["inspect"]:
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


def audit(folder, waves=None, formation=None, *, progress=False, performance=None):
    mods = folder / "mods"
    manifest = load(folder / "manifest.json")
    require(manifest["mode"] == "watch" and manifest["schema"] == 1
            and manifest["program"] == digest(mods / MOD / "watch.lua")
            and manifest["patch"] == digest(mods / MOD / "lovely.toml"), "Watch source changed")
    result_file = mods / "result.json"
    result = None if progress and not result_file.exists() else load(result_file)
    events = read_lines(mods / "watch.jsonl", tail=progress and result is None)
    if performance is not None:
        events = performance.track(events)
    report = verify(events, result, manifest["options"], waves, formation, progress=progress)
    if not progress and "checkpoint" in report:
        saved = read_checkpoint(folder, report["checkpoint"], BUILD)
        require(sorted(saved["state"]["owned"]) == report["checkpoint_owned"], "Private lock journal mismatch")
    if progress and result is None:
        report["display"] = display_status(mods / "progress.txt")
    return report
