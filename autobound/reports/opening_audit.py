"""Measure the first 25 waves of each private expedition from accepted receipts."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from autobound.core.records import require
from autobound.mechanics import rules
from autobound.policy.policy_replay import observations

LIMIT = 25
GEAR = {"31": "W", "32": "A", "33": "S", "34": "M", "35": "H", "36": "D", "37": "W", "38": "A"}
SYMBOLS = "WASMDH"
COLUMNS = ("spins", "empty", "members", "blast", "nudge", "assisted_blanks", "nudge_geometry",
           "seal_open", "seal_first", "seal_any", "alternative", "unbacked", "unbacked_empty",
           "unmatched_spend", "rare_reserve", "overlap")


def covers(item, user):
    if user.get("follower"):
        return False
    return user["symbol"] == GEAR[item] or (
        item <= "36" and any(x["id"] == "26" for x in user["traits"]))


def fixed(spin):
    """A recorded Bloodline application. Joker-only placements do not qualify."""
    symbol = spin.get("sealBefore", {}).get("symbol")
    return (spin.get("bloodline", False) and symbol in tuple(SYMBOLS)
            and sum(v == symbol for _, v in spin.get("forced", [])) >= 3)


def geometry(code):
    """Can one downward nudge make a paying line regardless of the new cell?"""
    wins, _ = rules.evaluate(code)
    if wins:
        return False
    for k in (1, 2, 3):
        def pays(s):
            lines, _ = rules.evaluate(rules.nudge(code, k, 1, False, s))
            return any(i <= 5 or i == 5 + k for i in lines)
        if all(pays(s) for s in SYMBOLS + "J"):
            return True
    return False


def line(r):
    accepted = [x for x in r["spins"] if x["ok"]]
    plain = [x for x in accepted if x.get("double") and not x.get("armedHammer") and not x.get("forced")]
    first = accepted[0] if accepted else {}
    before = r["openRoster"]
    cheap = [u for u in before if u.get("symbol") in tuple(SYMBOLS) and u.get("level") == 1
             and u.get("grade") in ("normal", "advanced")]
    seal = bool(first.get("bloodline"))
    # This describes the arrival roster only. A viable donor is not necessarily expendable.
    alt = (seal and not fixed(first) and sum(not u.get("follower") for u in before) >= 2
           and any(u["symbol"] != r.get("target", "W") for u in cheap))
    rare = [x for x in r["steps"] if x.get("reason") == "reserve"
            and x["victim"]["grade"] in ("rare", "legendary", "prism")]
    blank = [x for x in accepted if not rules.evaluate(x["stages"][0]["code"])[0]]
    assisted = [x for x in blank if any(z["members"] and z["phase"] in ("blast", "nudge")
                                      for z in x["stages"])]
    roles = list(r.get("roles", []))
    field = list(r["field"])
    actors = {u["id"]: u for u in r["fighters"]}
    who = next((u["id"] for u in roles if u["role"] == "carry"), None)
    hero = next((u for u in field if u["id"] == who), {})
    actor = actors.get(who, {})
    actions = r.get("shop", {}).get("actions", [])
    dormant = [a for a in actions if a.get("id") in GEAR and not any(covers(a["id"], u) for u in field)]
    paid = [u for u in field if not u.get("follower")]
    positions = [(p["x"], p["y"]) for p in roles if p["role"] != "follower"]
    lost = sum(not actors[u["id"]]["result"]["alive"] for u in paid)
    return dict(wave=r["wave"], victory=bool(r["event"]["victory"]), hp=r["close"]["hp"],
                hit=any(t["after"] < t["before"] for t in r["hpChanges"]),
                paid=len(paid), fallen=lost, warn=bool(paid and 2 * lost >= len(paid)), hero=who,
                symbol=hero.get("symbol"), grade=hero.get("grade"), level=hero.get("level"), rank=hero.get("rank"),
                owner=hero.get("owner"), hp_start=actor.get("maxhp"), atk=actor.get("dmg"),
                period=actor.get("atkPeriod"), damage=actor.get("result", {}).get("_battleDamageDealt"),
                alive=actor.get("result", {}).get("alive"),
                equipment=" ".join(f"{x['id']}/{x['level']}" for x in r["equipment"]),
                held=" ".join(r["held"]), alternative_ids=" ".join(str(x["id"]) for x in cheap
                    if alt and x["symbol"] != r.get("target", "W")),
                unmatched=" ".join(a["id"] for a in dormant), spins=len(accepted),
                empty=sum(not x["joined"] for x in accepted), members=sum(len(x["joined"]) for x in accepted),
                blast=sum(bool(x.get("blast")) for x in accepted), nudge=sum(bool(x.get("reel")) for x in accepted),
                assisted_blanks=len(assisted), nudge_geometry=int(any(geometry(x["stages"][0]["code"]) for x in blank)),
                seal_open=int(seal), seal_first=int(bool(fixed(first))), seal_any=int(any(fixed(x) for x in accepted)),
                alternative=int(alt), unbacked=len(plain), unbacked_empty=sum(not x["joined"] for x in plain),
                unmatched_spend=sum(a["start"] - a["left"] for a in dormant), rare_reserve=len(rare),
                overlap=len(positions) - len(set(positions)))


def summarize(rows, horizon):
    stop = min(horizon, LIMIT)
    def first(key):
        return next((r["wave"] for r in rows if r[key]), None)
    failure = next((r["wave"] for r in rows if r["hit"] or not r["victory"]), None)
    warn = next((r["wave"] for r in rows if r["warn"] and r["victory"]
                 and r["wave"] < (failure or stop + 1)), None)
    return dict(observed=len(rows), goal=stop, perfect=len(rows) == stop and failure is None,
                first_problem=failure, prior_warning=warn, first_hit=first("hit"),
                **{k: sum(r[k] for r in rows) for k in COLUMNS})


def collect(folder: Path):
    starts, waves, groups = [], [], defaultdict(list)
    for row in observations(folder):
        value, n = row["value"], row["run"]
        if row["kind"] == "begin":
            info = dict(archive=folder.name, run=n, **value["config"])
            starts.append(info)
        elif row["kind"] == "wave" and value["wave"] <= LIMIT:
            require(n == info["run"] and value["wave"] == 1 + len(groups[n]), "Opening continuity")
            detail = line(value)
            groups[n].append(detail)
            waves.append(dict(**info, **detail))
    return [dict(**s, **summarize(groups[s["run"]], s["waves"])) for s in starts], waves


def build(root: Path, folders, write_csv):
    starts, waves = [], []
    for folder in folders:
        a, b = collect(folder)
        starts.extend(a)
        waves.extend(b)
    write_csv(root / "opening_starts.csv", starts)
    write_csv(root / "opening_waves.csv", waves)
    return starts
