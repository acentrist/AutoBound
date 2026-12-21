"""Measure the Phantom to Seraph transition using verified earned runs."""
from __future__ import annotations

import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from autobound.campaign.expedition import (
    admitted_field,
    arr,
    crest,
    encounter,
    slot_count,
)
from autobound.campaign.expedition_ledger import slots
from autobound.campaign.expedition_store import verify_inputs
from autobound.catalog.build import catalog_for
from autobound.core.records import load, packed, parse_line, require
from autobound.mechanics import rules
from autobound.reports.recruitment import markers


def signature(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False,
                             ensure_ascii=False).encode("utf-8")).hexdigest()


def first_event(rows, key):
    return next((r["wave"] for r in rows if r[key]), None)


def fighter(units, owner):
    return next((x for x in units if x.get("owner") == owner), {})


def eligible(units):
    """The explicit comparison requires both promoted owners, without an aura downgrade."""
    a, h = fighter(units, "A09"), fighter(units, "W09")
    if not a or not h or a["level"] < 95 or crest(a, "overlord") == 0:
        return False
    m = crest(a, "majesty")
    return m > 0 and m + 1 >= crest(h, "majesty")


def transfer_preview(units, grades):
    """Immediate, individual level effect only. This makes no assumption about the next battle."""
    if not eligible(units):
        return None
    a, h = fighter(units, "A09"), fighter(units, "W09")
    held = h["imprints"]
    m = crest(a, "majesty")
    require(h["grade"] == a["grade"] == "prism" and grades["majesty"] == "prism",
            "Unsupported handoff grades")
    extra = next((int(x["value"]) for x in h["traits"] if x["id"] == "12"), 0)
    gain = rules.absorb_gain(h["level"], [x["level"] for x in held], extra,
                             h["grade"] if m == 5 else None, held_grades=[grades[x["id"]] for x in held])
    before = rules.growth(a["level"]-1)
    after = rules.growth(a["level"]-1+gain)
    return dict(victim=h["id"], receiver=a["id"], victim_level=h["level"], receiver_level=a["level"],
                gain=gain, freed=slots(h), majesty=m, updated=min(5,m+1),
                attack=after["atk"]/before["atk"]-1, rate=after["aspd"]/before["aspd"]-1)


def fingerprint(row, fork=False):
    """Only gameplay before the decision enters the fork key. Wall timing is always excluded."""
    if not fork:
        return signature({k: v for k, v in row.items() if k != "timing"})
    d = row["transition"]
    prefix = {k: row[k] for k in ("open", "wave", "openRoster", "board", "stones", "contract", "shop",
              "decision", "target", "redeem", "hands", "spins", "sealOpen", "sealAfterStones") if k in row}
    prefix["steps"] = arr(row["steps"])[:d["step"]]
    prefix["calls"] = {k: row["calls"][k] for k in ("open", "shop", "spins")}
    prefix["before"] = {k: v for k, v in d.items() if k != "arm"}
    return signature(prefix)


def verify_fork(row, arm):
    d = row["transition"]
    units = d["roster"]
    a, h = fighter(units, "A09"), fighter(units, "W09")
    require(arm and d["arm"] == arm and eligible(units), "Ineligible transfer")
    require((d["receiver"], d["victim"]) == (a["id"], h["id"]), "Changed transfer identities")
    require(d["before"]["slots"] == slot_count(units) <= 8, "Forced displacement")
    require(d["equipment"] == row["equipment"] and d["held"] == row["held"], "Unmatched inventory")
    steps = arr(row["steps"])
    require(0 <= d["step"] <= len(steps), "Missing pre-transfer steps")
    after = steps[d["step"]:]
    if arm == "keep":
        require(not after and units == row["field"], "Keep decision changed roster")
    else:
        require(after and after[0]["kind"] == "intake" and after[0].get("reason") == "handoff",
                "No transfer receipt")
        require(after[0]["before"] == a and after[0]["victim"] == h, "Different transfer")
        require(all(x["kind"] != "intake" for x in after[1:]), "Unexpected follow-up transfer")
        remaining = fighter(row["field"], "A09")
        require(remaining.get("id") == a["id"] and all(x["id"] != h["id"] for x in row["field"]),
                "Wrong successor")
        require(crest(remaining, "majesty") >= max(crest(h, "majesty"), crest(a, "majesty")), "Weaker Majesty")


def action_failure(row):
    """Observable bottlenecks only. A rejected extra spin can be intentional."""
    plan = row.get("decision", {})
    bet = plan.get("bet", 1)
    draws = arr(row["spins"])
    if len(draws) < bet:
        return "bet_not_reached"
    spin = draws[bet-1]
    if not spin["ok"]:
        return "bet_declined"
    if not spin.get("hammer"):
        return "no_hammer_on_bet"
    if not spin.get("double"):
        return "no_double_on_bet"
    if not any(u["grade"] == "prism" and u["symbol"] == plan.get("target") for u in spin["joined"]):
        return "no_target_prism"
    return None


def gate_record(r, births):
    """A one-enemy gate lets us compare the damage hook with an independent denominator."""
    battle = r["combat"]
    foes = arr(battle["foes"])
    if len(foes) != 1 or not foes[0].get("boss"):
        return None
    foe = foes[0]
    hp = foe["hp"]
    require(hp > 0, "Missing boss health")
    followers = [u for u in admitted_field(r) if u.get("follower")]
    dates = [births[x["id"]] for x in followers]
    require(all(w < r["wave"] for w in dates), "Gate recruits must predate entry")
    fighters = r["fighters"]
    units = list(fighters.values()) if isinstance(fighters, dict) else fighters
    active = {u["id"]:u for u in units}
    damage = {k:v["clipped"] for k,v in battle["damage"].items()}
    total = sum(damage.values())
    d = damage.get("follower", 0)
    paid = battle["taken"].get("paid", {})
    hits = battle["taken"].get("follower", {})
    lock = foe.get("lock")
    return dict(wave=r["wave"], win=r["event"]["victory"], hp=r["final"]["hp"],
                enemy=foe["kind"], tribes=" ".join(r["hosts"]), max_hp=hp, enemy_attack=foe["dmg"],
                entry=len(followers), ids=" ".join(str(x["id"]) for x in followers),
                joined=" ".join(map(str, dates)), stale=r["wave"]-min(dates) if dates else None,
                fresh=r["wave"]-max(dates) if dates else None,
                follower_attack=sum(active[u["id"]]["dmg"] for u in followers),
                follower_damage=d, logged=total, other=total-damage.get("paid",0)-d,
                fraction=d/total if total else None, logged_to_hp=total/hp, followers_to_hp=d/hp,
                first_seen=foe["first"], first_lock=lock, after_lock_gap=foe["exposed"] if lock else None,
                checks=battle["checks"], misses=battle["miss"], casts=battle["casts"],
                paid_hits=paid.get("count",0), paid_first=paid.get("first"),
                follower_hits=hits.get("count",0), follower_first=hits.get("first"),
                ticks=r["ticks"], duration=r["event"]["duration"], wall=r["timing"]["combat"],
                end_multiplier=rules.overtime(r["wave"],r["event"]["duration"])["mul"])


def survival(row):
    """Attribute recorded deaths to the deployed identities, before any next-wave revival."""
    deployed = {u["id"]:u for u in row["field"]}
    fighters = row["fighters"]
    active = list(fighters.values()) if isinstance(fighters, dict) else fighters
    events = Counter()
    for f in active:
        unit = deployed[f["id"]]
        role = {"W09":"hero", "A09":"seraph"}.get(unit.get("owner"),
                 "follower" if unit.get("follower") else "other_paid")
        result = f["result"]
        deaths = result.get("_battleDeaths", 0)
        events[role] += deaths
        if deaths and result.get("alive"):
            events[role+"_standing"] += 1
    roles = ("hero","seraph","other_paid","follower")
    return {**{k+"_deaths":events[k] for k in roles},
            "hero_standing":events["hero_standing"], "seraph_standing":events["seraph_standing"],
            "death_difference":row["event"]["allyDeaths"]-sum(events[k] for k in roles)}


def metrics(row):
    units, log = row["field"], row.get("combat", {})
    hero, a = fighter(units, "W09"), fighter(units, "A09")
    damage = {k: v["clipped"] for k, v in log.get("damage", {}).items()}
    paid = log.get("taken", {}).get("paid", {})
    foes = log.get("foes", [])
    locks = [x["lock"] for x in foes if "lock" in x]
    source = [x for x in foes if x.get("kind") == paid.get("source")]
    first_control = min(locks, default=None)
    follower_damage = damage.get("follower", 0)
    total_damage = sum(damage.values())
    recruits = [u for u in log.get("followers", []) if not u["initial"]]
    prev = {u["id"] for u in row["field"] if u.get("follower")}
    final = {u["id"] for u in row["finalRoster"] if u.get("follower")}
    ss = row["timing"]
    hammer = next((s for s in row["spins"] if "hammer" in s), None)
    board = hammer["stages"][0]["code"] if hammer else ""
    real = set(board) - {"J"}
    target = row.get("target", "W")
    first = hammer["stages"][0] if hammer else {}
    awards = [u for u in first.get("members", []) if u.get("forcedStep")]
    earned = [x for x in first.get("members", []) if x["grade"] == "prism" and x["symbol"] == target]
    if hammer:
        require(first["award"] == (len(real) <= 1), "Hammer board and jackpot claim disagree")
        if first["award"] and real:
            require(len(awards) == hammer["mods"]["rewardMul"] and
                    all(u["grade"] == "prism" and u["symbol"] in real for u in awards),
                    "Wrong number or type of guaranteed Prism receipts")
    candidates = arr(row["steps"]) + [None]
    fork = row.get("transition", {})
    receipt = candidates[fork.get("step", -1)] if fork.get("arm") == "absorb" else None
    return dict(wave=row["wave"], source=row["source"], encounter=encounter(row["wave"]),
                win=row["event"]["victory"], hp=row["final"]["hp"], decision=bool(fork),
                eligible=eligible(fork.get("roster", units)), level_gain=(
                    receipt["after"]["level"] - receipt["before"]["level"] if receipt else 0),
                lost=sum(max(0, h["before"]-h["after"]) for h in row["hpChanges"]),
                shield=row["shieldAfter"] and not row["shield"],
                hero=hero.get("id"), hero_level=hero.get("level"), seraph=a.get("id"),
                seraph_level=a.get("level"), overlord=crest(a, "overlord"), deaths=row["event"]["allyDeaths"],
                **survival(row), **markers(row),
                hero_kills=log.get("kills", {}).get(str(hero.get("id")), 0),
                seraph_kills=log.get("kills", {}).get(str(a.get("id")), 0),
                support=sum(u.get("owner") == "A03" for u in units),
                blind=sum(crest(u, "blind") == 5 for u in units),
                earthquake=sum(crest(u, "earthquake") > 0 for u in units),
                followers=len(final), recruits=len(recruits), persistent=len(final - prev),
                turnover=len(prev) == len(final) == 4 and prev != final,
                follower_damage=follower_damage, damage=total_damage, fraction=follower_damage / (total_damage or 1),
                majority=2*follower_damage > total_damage, paid_hits=paid.get("count", 0),
                first_paid_hit=paid.get("first"), attacker=paid.get("source"), first_control=first_control,
                before_control=bool(paid and first_control and paid["first"] < first_control),
                before_attacker_control=bool(paid and source and all(paid["first"] < x.get("lock", row["ticks"]+1)
                                                                 for x in source)),
                gap=sum(x["exposed"] for x in foes), casts=log.get("casts"), observed="combat" in row,
                hammer=bool(hammer), target=target, task=row.get("decision", {}).get("task"),
                correct=bool(hammer and hammer["hammer"]["intent"] == board),
                jackpot=bool(hammer and len(real) <= 1), target_jackpot=real == {target},
                target_pair=real == {target} and len(earned) >= 2, target_prisms=len(earned),
                guaranteed_prisms=len(awards), double=bool(hammer and hammer["mods"]["rewardMul"] == 2),
                blockage=action_failure(row), spins=sum(spin["ok"] for spin in row["spins"]),
                duration=row["event"]["duration"], ticks=row["ticks"],
                prepare=ss["prepare"], spin=ss["spin"], combat=ss["combat"], settle=ss["settle"],
                memory=ss.get("memoryKB", 0))


def block(rows):
    if not rows:
        return None
    total = Counter()
    for row in rows:
        total.update({k: row[k] for k in (
            "win", "lost", "shield", "deaths", "hero_deaths", "seraph_deaths", "other_paid_deaths",
            "follower_deaths", "hero_standing", "seraph_standing", "death_difference",
            "hero_kills", "seraph_kills", "recruits", "persistent", "turnover",
            "follower_damage", "damage", "majority", "paid_hits", "before_control", "before_attacker_control",
            "gap", "duration", "ticks", "prepare", "spin", "combat", "settle", "hammer", "correct", "jackpot",
            "target_jackpot", "target_pair", "target_prisms", "guaranteed_prisms", "double", "spins", "observed")})
    total["follower_damage"] = round(total["follower_damage"], 3)
    total["damage"] = round(total["damage"], 3)
    return dict(start=rows[0]["wave"], end=rows[-1]["wave"], count=len(rows), hp=rows[-1]["hp"],
                first_hit=first_event(rows, "lost"), last_recruit=first_event(reversed(rows), "recruits"),
                fraction=total["follower_damage"] / (total["damage"] or 1), peak_kb=max(r["memory"] for r in rows),
                **total)


class PathAudit:
    """Accumulate small summaries. Raw waves stay in the original compressed log."""

    def __init__(self, archive, report, index, begin, grades):
        self.id = archive + "/" + str(index)
        self.run = report["runs"][index-1]
        self.program = report["program"]
        self.cfg = self.run["config"]
        self.arm = {"keep": "keep", "absorb": "absorb", "seekkeep": "keep",
                    "seekabsorb": "absorb"}.get(self.cfg["policy"])
        self.root = signature(dict(build=report["build"], profile={k: v for k, v in begin.items() if k != "config"},
                                   label=self.cfg["label"], waves=self.cfg["waves"]))
        self.rows, self.trace = [], [self.root]
        self.times, self.partial_wave = [], None
        self.grades, self.previews = grades, []
        self.births, self.gate_log = {}, []
        self.fork = None
        self.breakpoint = None
        self.owner = None

    def append(self, r):
        w = r["wave"]
        require(w == len(self.rows)+1, "Noncontiguous history")
        if "transition" in r:
            require(self.fork is None, "Duplicate fork")
            verify_fork(r, self.arm)
            self.fork = w
            self.breakpoint = fingerprint(r, True)
            if self.arm == "absorb":
                self.owner = r["transition"]["receiver"]
        elif self.arm and self.fork is None:
            require(not eligible(r["field"]), "Skipped eligible decision")
        if self.owner:
            require(fighter(r["field"], "A09").get("id") == self.owner, "Lost the designated successor")
        if self.arm:
            self.trace.append(fingerprint(r))
        row = metrics(r)
        if row["observed"]:
            if row["encounter"] == "gatekeeper":
                gate = gate_record(r, self.births)
                if gate:
                    self.gate_log.append(gate)
            for x in r["combat"]["followers"]:
                if not x["initial"]:
                    require(x["id"] not in self.births, "Reused follower identity")
                    self.births[x["id"]] = w
        if row["eligible"]:
            raw = r.get("transition", {}).get("roster", r["field"])
            preview = transfer_preview(raw, self.grades)
            if row["decision"] and self.arm == "absorb":
                require(row["level_gain"] == preview["gain"], "Transfer level change disagrees with preview")
            if not self.previews or row["encounter"] == "gatekeeper" or row["decision"]:
                self.previews.append(dict(wave=w, transferred=bool(row["level_gain"]), **preview))
        self.rows.append(row)

    def summary(self):
        require(len(self.rows) == self.run["waves"], "Missing waves")
        first = dict(self.run.get("first", {}))
        for tag, key in (("eligible", "eligible"), ("decision", "decision"), ("majority", "majority")):
            first[tag] = first_event(self.rows, key)
        gates = [r for r in self.rows if r["encounter"] == "gatekeeper"]
        if "follower_gate" in first:
            after = next((r for r in self.rows if r["wave"] == first["follower_gate"]+1), {})
            first["following_wave_won"] = after.get("win")
        return dict(id=self.id, program=self.program, config=self.cfg, status=self.run["outcome"],
                    continuous=self.run["continuous_clear"], clean=self.run["clean_clear"],
                    all_won=self.run["all_waves_won"], elapsed=self.run["elapsed"],
                    write=self.run.get("writeTime"), first=first, totals=block(self.rows),
                    after_recruit=block(self.rows[first["recruit"]-1:]) if first.get("recruit") else None,
                    gates=gates, previews=self.previews, gate_log=self.gate_log,
                    blocks=[block(self.rows[i:i+50]) for i in range(0,len(self.rows),50)],
                    bottlenecks={k:next(r["wave"] for r in self.rows if r["blockage"]==k)
                                 for k in sorted({r["blockage"] for r in self.rows if r["blockage"]})})


def contrast(a, b):
    """Compare histories through preparation. Matching labels alone are insufficient."""
    require(a.arm and b.arm and a.cfg["label"] == b.cfg["label"], "Unrelated arms")
    pair = dict(left=a.id, right=b.id, policy=[a.arm, b.arm], label=a.cfg["label"], matched=False)
    if a.root != b.root or a.program != b.program:
        return dict(pair, status="configuration")
    end = min(a.fork or len(a.rows)+1, b.fork or len(b.rows)+1)
    mismatch = next((w for w in range(1,end) if a.trace[w] != b.trace[w]), None)
    if mismatch:
        return dict(pair, status="prefix_mismatch", first_difference=mismatch)
    if not a.fork or not b.fork:
        return dict(pair, status="not_eligible", reached=[a.fork,b.fork])
    if a.fork != b.fork or a.breakpoint != b.breakpoint:
        return dict(pair, status="decision_mismatch", first_difference=end)
    through = max(100, ((end+49)//50)*50) + 1
    follow = [block(x.rows[end-1:through]) for x in (a,b)]
    repeated = a.arm == b.arm
    same = a.trace == b.trace if repeated else None
    return dict(pair, matched=True, status="repeat" if repeated else "matched", wave=end,
                observation_end=through, through_gate=[len(x.rows)>=through for x in (a,b)],
                same_outcome=same, outcome=follow)


def attempts(archive):
    archive = Path(archive)
    meta = load(archive / "manifest.json")
    verify_inputs(archive, meta)
    report = load(archive / "report.json")
    with gzip.open(archive / packed("files.json"), "rt", encoding="utf-8") as f:
        signatures = catalog_for(parse_line(f.read()))["signature_queries"]
    grades = {tag: g for series in signatures.values() for g, tag in series.items()}
    active = None
    with gzip.open(archive / packed("mods/waves.jsonl"), "rt", encoding="utf-8") as stream:
        for line in stream:
            require(line.endswith("\n"), "Incomplete record")
            event = parse_line(line)
            if event["kind"] == "begin":
                active = PathAudit(archive.name, report, event["run"], event["value"], grades)
            elif event["kind"] == "wave":
                active.append(event["value"])
                active.times.append(event["at"])
            elif event["kind"] == "partial":
                active.partial_wave = event["value"]["wave"]
            elif event["kind"] == "end":
                if active is None:
                    require("error" in event["value"], "Missing begin")
                    active = PathAudit(archive.name, report, event["run"], {}, grades)
                yield active
                active = None
        require(active is None, "Unresolved stream")
