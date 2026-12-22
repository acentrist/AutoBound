"""Verify the isolated visible Stage 1 adapter, never as a campaign archive."""

import argparse
from collections import Counter
from pathlib import Path

from autobound.campaign.expedition import admit_units, arr, horizon
from autobound.core.records import (
    digest,
    load,
    packed,
    parse_line,
    read_lines,
    require,
    write,
)
from autobound.policy.policy_replay import ENDURANCE, LONG_POLICY, PRIORITIES, VANGUARD
from autobound.studies import private_study as study
from autobound.workspace import logical_name, source_file

OUTPUTS = ("practice.json",)
PARTS = (
    "Lab/00_setup.lua",
    "Lab/85_session_helpers.lua",
    "Expedition/20_policy.lua",
    "Expedition/22_choices.lua",
    "Expedition/24_hammer.lua",
    "Pivot/10_route.lua",
)


def decisions(policy):
    require(policy in ("pivot", "vanguard", "vanguardpivot", "endurance"), "Unknown decision rules")
    parts = set(PARTS)
    if policy == "vanguard":
        parts.remove("Pivot/10_route.lua")
    if policy != "pivot":
        parts.update(VANGUARD)
        parts.add("roster.lua")
    if policy in ("vanguardpivot", "endurance"):
        parts.add(PRIORITIES)
    if policy == "endurance":
        parts.update(LONG_POLICY)
    return parts


def config(files, *, launch=True):
    require(
        files["study"] == "practice" and files["build"] == "27477013",
        "Unknown practice build",
    )
    require(
        not ({"clock", "spec"} & files.keys()),
        "Separate practice from simulations",
    )
    require(
        type(files["waves"]) is int and 0 <= files["waves"] <= horizon(files.get("policy")), "Invalid target"
    )
    require(
        type(files["steps"]) is int and 1 <= files["steps"] <= 120,
        "Invalid frame batch",
    )
    modules = {
        k
        for k in files
        if k.endswith(".lua") and k not in ("combined.lua", "observe.lua")
    }
    rules = decisions(files.get("policy", "pivot"))
    required = rules | {
        "Practice/00_before.lua",
        "Practice/00_session.lua",
        "Practice/99_boot.lua",
    }
    require(
        required <= modules
        and all(n in rules or n.startswith("Practice/") for n in modules),
        "Unexpected practice sources",
    )
    if launch:
        if files.get("policy") == "endurance":
            from autobound.policy.finite_choices import check_orders
            check_orders()
        require(
            modules
            == rules
            | {
                logical_name(p)
                for p in source_file("Practice").glob("*.lua")
            },
            "Inconsistent practice assembly",
        )
        if "roster.lua" in rules:
            from hashlib import sha256

            from autobound.policy.roster_index import load_book, lua_value

            expected = ("Expedition.book=" + lua_value(load_book()) + "\n").encode()
            require(files["roster.lua"] == sha256(expected).hexdigest(), "Roster book changed")
        for name in modules - {"roster.lua"}:
            require(files[name] == digest(source_file(name)), "Changed practice file " + name)
        if files["waves"]:
            require(
                {"Practice/20_lifecycle.lua", "Practice/60_turn.lua"} <= modules,
                "Missing practice adapter",
            )
    return 1


def follower_map(units):
    """Preserve the identities of actual hires even when all four slots turn over."""
    rows = arr(units)
    group = {x["id"]: x for x in rows}
    require(len(rows) == len(group) <= 4, "Duplicate or excess followers")
    for u in rows:
        require(u.get("follower") is True and u.get("kind"), "Invalid follower receipt")
        if u.get("boss"):
            require(u["tier"] == "boss" and u["leaves"] % 10 == 0, "Invalid boss tenure")
    return group


def receipt(kind, p, r, stops, wave):
    """Check only effects a positive acknowledgement can establish."""
    if kind == "battle":
        v = p["input"]
        ids = [x["id"] for x in v["units"]]
        entrants = (admit_units(v["units"], wave, r["entryIds"])
                    if "entryIds" in r else v["units"])
        require(
            r["wave"] == wave
            and r["actors"] >= len(entrants)
            and len(set(ids)) == len(ids)
            and ids == [x["id"] for x in p["roles"]]
            and v["used"] <= v["limit"],
            "Invalid field",
        )
    elif kind == "intake":
        a, b, d = p["before"], r["member"], p["victim"]
        current = {u["id"]: u for u in p["input"]["units"]}
        require(
            a == current[a["id"]]
            and d == current[d["id"]]
            and len(current) == p["count"]
            and b["id"] == a["id"] != d["id"]
            and b["level"] > a["level"]
            and r["count"] == p["count"] - 1
            and r["tag"] == d["signature"]
            and not (a.get("follower") or d.get("follower")),
            "Intake did not consume the intended donor",
        )
    elif kind in {"spin", "stone_spin"}:
        x = p["input"]
        credit = x["credit"]
        require(
            credit == (x["credits"] > 0)
            and r["cost"] == (0 if credit else x["price"])
            and r["extra"] == (200 if r["armed"].get("double") else 0)
            and r["gold"] == x["gold"] - r["cost"] - r["extra"] >= 0
            and r["credits"] == x["credits"] - int(credit),
            "Spin charge changed",
        )
        if "paid" in r:
            require(r["paid"] == x["paid"] + int(r["cost"] > 0), "Paid spin counter changed")
        if kind == "stone_spin":
            require(
                credit and p["stone"] and r["total"] == x["total"],
                "Unfunded stone spin",
            )
        elif not credit:
            require(
                r["index"] == x["n"]
                and r["total"] == x["total"] + 1
                and r["left"] == x["left"] - 1,
                "Spin count changed",
            )
        require(
            bool(r.get("hammer")) == bool(r["armed"].get("hammer")),
            "Hammer receipt changed",
        )
        if "hammer" in r:
            h = r["hammer"]
            require(
                len(stops) == len(h["actual"]) == len(h["stops"]) == 3,
                "Missing Hammer stop",
            )
            for i, s in enumerate(h["actual"], 1):
                hit = stops[i]
                require(
                    s["stop"] == hit["index"] == h["stops"][i - 1]
                    and s["age"] == hit["age"]
                    and 0 < s["stop"] <= len(h["strips"][i - 1]),
                    "Reel stop changed",
                )
        else:
            require(not stops, "Stop without Hammer")
    elif kind == "hire_open":
        require(
            r["gold"] == p["gold"] - p["cost"] >= 0
            and p["cost"] >= 0
            and r["offers"] > 0,
            "Hire charge changed",
        )
    elif kind in {"hire_pick", "omen"}:
        require(
            r["count"] == p["count"] + 1
            and r["member"]["symbol"] == p["cards"][p["pos"] - 1]["sym"],
            "Grant changed",
        )
    elif kind in {"promote", "awaken"}:
        require(
            r["member"]["id"] == p["before"]["id"] and 1 <= p["pos"] <= len(p["cards"]),
            "Actor changed",
        )
        card = p["cards"][p["pos"] - 1]
        if kind == "promote":
            require(
                not card["locked"]
                and r["member"]["rank"] == p["rank"] > p["before"]["rank"],
                "Invalid promotion",
            )
        else:
            require(
                r["member"]["awakened"] > p["before"]["awakened"]
                and card == r["chosen"],
                "Invalid awakening",
            )
    elif kind == "door":
        require(r["reward"] == p["cards"][p["pos"] - 1]["reward"], "Door changed")
    elif kind == "stone":
        require(r["credits"] == p["credits"] + 1, "Missing stone credit")
    elif kind in {"shop_open", "shop_close"}:
        require(r["open"] == p["open"] == (kind == "shop_open"), "Wrong shop state")
    elif kind in {"shop_buy", "shop_reroll"}:
        v, a = p["input"], p["action"]
        require(
            p["cost"] >= 0 and v["essence"] - p["cost"] == r["essence"] >= 0,
            "Shop balance changed",
        )
        if kind == "shop_buy":
            card = v["cards"][a["pos"] - 1]
            require(
                card["available"]
                and card["id"] == a["id"] == r["id"]
                and p["cost"] == card["cost"]
                and r["level"] == card["level"] + 1,
                "Wrong item or level",
            )
        else:
            require(
                p["cost"] == (0 if v["free"] else v["price"]), "Reroll price changed"
            )
    elif kind in {"core_defer", "core_select", "core_skip", "core_reroll"}:
        v, a = p["input"], p["action"]
        require(
            r["order"] == v["order"] - int(kind in {"core_defer", "core_reroll"}),
            "Hand count changed",
        )
        if kind == "core_select":
            require(
                a["id"] == v["cards"][a["pos"] - 1]
                and a["id"] in r["held"]
                and a["id"] not in v["held"],
                "Core missing",
            )
        elif kind == "core_reroll":
            require(
                v["essence"] - v["price"] == r["essence"] >= 0
                and v["free"] - int(v["price"] == 0) == r["free"],
                "Core reroll price changed",
            )
        else:
            require(v["held"] == r["held"], "Unexpected core replacement")
    elif kind == "core_confirm":
        require(
            r["discard"] == p["discard"] and p["discard"] in p["held"],
            "Conflicting confirmation",
        )
    elif kind == "core_discard":
        require(
            len(p["held"]) == 8
            and len(r["held"]) == 7
            and set(p["held"]) - set(r["held"]) == {p["discard"]},
            "Wrong core discarded",
        )
    elif kind == "core_resume":
        require(r["cards"] == p["cards"], "Changed deferred hand")
    elif kind in {"blast", "nudge"}:
        require(r["wave"] == wave and len(r["grid"]) == 9, "Assist did not settle")
    else:
        raise ValueError("Unrecognized action " + str(kind))


def audit(data, events, vm=None):
    reason = data["reason"]
    require(
        reason in {"inspected", "operator", "paused", "horizon", "defeat"},
        "Unexpected stop reason",
    )
    wave = 1
    pending = settled = None
    active = started = planning = opened = halted = terminal = False
    accepted = Counter()
    stale = rejected = count = steps = frames = loss = won = shield = attempts = 0
    summary = []
    hp = data.get("profile", {}).get("hp")
    policy = data.get("policy", "pivot")
    adaptive = "roster.lua" in decisions(policy)
    admission = data.get("admission")
    require(admission in (None, 1), "Unknown admission receipt")
    followers = {}
    retired = set()
    dropped = pressure = False
    paid = []

    def field(v):
        require(v.get("wave") == wave and v.get("pressure") is pressure and "gear" in v,
                "Wrong decision context")
        for u in v["units"]:
            if not u.get("follower") and u["rank"] == 2:
                require(u.get("form"), "Missing class branch")

    def replay(kind, p, r=None):
        if vm is not None:
            vm.call("practiceCheck", {"kind": kind, "proposal": p, "receipt": r})

    for e in events:
        count += 1
        kind, x = e["kind"], e["data"]
        require(
            steps <= e["step"] <= data["updates"]
            and frames <= e["frame"] <= data["frames"],
            "Clock moved backwards",
        )
        steps, frames = e["step"], e["frame"]
        require(not halted or kind == "paused", "Work after a failed transaction")
        require(not terminal, "Work after a terminal loss")
        if count == 1:
            require(
                kind == "inspect" and x["phase"] == "menu" and not x["active"],
                "Missing fresh title",
            )
            continue
        if kind == "launch":
            require(
                not started and not opened and x["stage"] == 1 and data["isolated"],
                "Invalid launch",
            )
        elif kind == "start":
            s = x["state"]
            require(
                not started
                and s["wave"] == 0
                and s["count"] == 0
                and s["mode"] == "spin"
                and data["profile"]["stage"] == 1
                and data["isolated"],
                "Not an empty Stage 1 field",
            )
            started = True
            require(x.get("policy", "pivot") == policy, "Practice policy mismatch")
            replay(kind, x)
        elif kind == "open":
            require(
                started
                and not opened
                and not active
                and not settled
                and x["wave"] == wave
                and wave <= data["waves"],
                "Out of order preparation",
            )
            opened = True
        elif kind == "plan":
            require(
                opened and not pending and not planning and x["wave"] == wave,
                "Invalid plan",
            )
            if adaptive:
                field(x["input"])
            replay(kind, x)
            planning = True
        elif kind == "request":
            attempts += 1
            require(
                opened
                and not active
                and not pending
                and x["id"] == attempts
                and x["wave"] == wave,
                "Unsettled previous action",
            )
            pending = x
            stops = {}
        elif kind == "hammer_stop":
            require(
                pending
                and pending["kind"] == "spin"
                and x["id"] == pending["id"]
                and x["reel"] in (1, 2, 3)
                and x["reel"] not in stops,
                "Duplicate or orphaned stop",
            )
            stops[x["reel"]] = x
        elif kind in {"accepted", "stale", "unresolved"}:
            require(
                pending
                and x["id"] == pending["id"]
                and x["kind"] == pending["kind"]
                and x.get("wave", wave) == wave,
                "Missing request or mismatched receipt",
            )
            if kind == "accepted":
                name, p, r = x["kind"], pending["proposal"], x["receipt"]
                if adaptive:
                    if name in ("battle", "intake"):
                        field(p["input"])
                    if name in ("hire_pick", "omen", "promote", "shop_buy", "shop_reroll"):
                        field(p["field"])
                    if name == "battle":
                        require(p["items"] == p["input"]["gear"], "Unreconciled equipment")
                        paid = [u["id"] for u in p["input"]["units"] if not u.get("follower")]
                receipt(name, p, r, stops, wave)
                replay(name, p, r)
                accepted[name] += 1
                if name == "battle":
                    require(planning, "Battle with no plan")
                    require(("entryIds" in r) == bool(admission), "Missing or unexpected entry roster")
                    if admission:
                        units = p["input"]["units"]
                        prepared = follower_map([u for u in units if u.get("follower")])
                        require(prepared == followers, "Follower changed during preparation")
                        retired.update(set(prepared) - set(arr(r["entryIds"])))
                    active = True
            elif kind == "stale":
                stale += 1
            else:
                rejected += 1
                halted = True
            pending = None
        elif kind == "settlement":
            require(
                active and not pending and settled is None and x["waveId"] == wave,
                "Unexpected settlement",
            )
            settled = x
            if adaptive:
                fighters = x["paid"]
                require(paid == [f["id"] for f in fighters], "Incomplete paid fighter list")
                alive = [f["result"]["alive"] for f in fighters]
                require(all(type(a) is bool for a in alive), "Invalid survival receipt")
                pressure = dropped or not x["victory"] or bool(paid) and 2 * sum(alive) <= len(paid)
                require(x["pressure"] is pressure, "Inconsistent combat pressure")
                dropped = False
            if hp is not None:
                require(x["hp"] == hp, "Unobserved loss at settlement")
            shield = max(shield, int(x["shield"]))
        elif kind == "closed":
            require(
                active
                and settled
                and x["wave"] == wave
                and x["victory"] == settled["victory"],
                "Unverified wave",
            )
            terminal = x["terminal"]
            if admission:
                closing = follower_map(x["followers"])
                retired.update(followers.keys() - closing.keys())
                require(retired.isdisjoint(closing), "Retired follower returned")
                for uid in closing.keys() & followers.keys():
                    require(closing[uid] == followers[uid], "Changed follower identity")
                followers = closing
            if hp is not None:
                require(x["hp"] == hp, "Unobserved HP change before close")
            won += int(x["victory"])
            summary.append(
                dict(
                    x, duration=settled["duration"], deaths=settled.get("allyDeaths", 0)
                )
            )
            wave += 1
            active = opened = planning = False
            settled = None
        elif kind == "hp":
            require(started and x["wave"] == wave, "HP change outside admission")
            require(hp is None or hp == x["before"], "Broken HP history")
            hp = x["after"]
            dropped = dropped or x["before"] > hp
            loss += max(0, x["before"] - x["after"])
        elif kind == "paused":
            halted = True
        else:
            require(kind == "state", "Unknown observation " + kind)
    require(
        count == data["entries"] and count > 0 and attempts == data["actions"],
        "Incomplete journal",
    )
    if reason == "inspected":
        require(
            count == 1 and not data["waves"] and steps == attempts == 0,
            "Unexpected action during inspection",
        )
    if reason in {"horizon", "defeat"}:
        require(
            started
            and not halted
            and not pending
            and not active
            and not opened
            and terminal == (reason == "defeat"),
            "Incomplete game result",
        )
        require(terminal or wave == data["waves"] + 1, "Premature horizon")
    require(
        not halted or reason == "paused", "Unresolved session cannot finish normally"
    )
    return {
        "accepted": dict(accepted),
        "stale": stale,
        "unresolved": rejected + int(bool(pending)),
        "completed": wave - 1,
        "wins": won,
        "hp_lost": loss,
        "shield_used": bool(shield),
        "waves": summary,
    }


def analyze(folder):
    files, info, data = study.load_capture(folder, "practice")
    config(files, launch=False)
    require(files.get("policy", "pivot") == data.get("policy", "pivot"), "Wrong practice policy")
    require(
        (files["waves"], files["steps"]) == (data["waves"], data["steps"]),
        "Adapter settings changed",
    )
    raw = folder / "capture/mods/practice.jsonl"
    require(digest(raw) == data["journal"], "Journal changed")
    result = audit(data, read_lines(raw))
    info.update(eligible_for_clear=False, record=data, verification=result)
    write(folder / OUTPUTS[0], info)
    return info


def replay_archive(folder, library):
    from gzip import open as unzip

    from autobound.policy.policy_replay import Lua

    info = load(folder / OUTPUTS[0])
    with (
        Lua(library) as vm,
        unzip(folder / packed("mods/practice.jsonl"), "rt", encoding="utf8") as stream,
    ):
        vm.prepare()
        rules = decisions(info["record"].get("policy", "pivot"))
        if "Pivot/10_route.lua" in rules:
            vm.pivot()
        if "roster.lua" in rules:
            vm.vanguard()
        if PRIORITIES in rules:
            vm.priorities()
        if ENDURANCE in rules:
            vm.endurance()
        vm.execute(source_file("Replay/practice.lua").read_text(encoding="utf8"))
        result = audit(info["record"], map(parse_line, stream), vm)
        require(result == info["verification"], "Practice decisions changed")
        return result["completed"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    result = analyze(args.folder)["record"]
    print(
        result["reason"],
        result.get("detail", ""),
        result["updates"],
        "updates,",
        result["actions"],
        "actions",
    )
    if args.archive:
        print(study.archive(args.folder, analyze, OUTPUTS))
    if result["reason"] in ("operator", "paused"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
