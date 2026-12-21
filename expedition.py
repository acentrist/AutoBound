"""Verify and summarize a detached Stage 1 expedition from its original files."""
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import analyze
import budget
import formations
import journey
import measure
import road
import rules
from settlement import shift
from journey import arr
from transactions import interest
from expedition_ledger import compacted_bounty, follower_history, preparation, slot_count

HERE = Path(__file__).resolve().parent
TIMERS = ("prepare", "spin", "combat", "settle")
GAME_FILES = ("Slotbound.dat", "Slotbound.exe", "love.dll", "lua51.dll")


def catalog_for(files, source=None):
    """Require a known build and reconcile the live export with its labeled catalog."""
    for path in (HERE / "output").glob(f"build-{files['build']}-*"):
        manifest = parse_line((path / "manifest.json").read_text(encoding="utf-8"))
        if all(files[k] == manifest["files"].get(k) for k in GAME_FILES):
            require(manifest["app_id"] == 4459590 and manifest["stage"] == 1 and
                    str(manifest["steam_build"]) == str(files["build"]), "Unexpected game catalog")
            if source is not None:
                live = analyze.normalize(*analyze.parse(source))
                for k, table in live.items():
                    stored = parse_line((path / (k + ".json")).read_text(encoding="utf-8"))
                    if k == "module_tables":
                        # The runtime packs one named parameter into this secondary index.
                        # Preserve the exact export and check every named array in awakenings.
                        for obj in (stored, table):
                            obj["src.game.awakening"].pop("valuesV10", None)
                    require(table == stored, "Catalog drift in " + k + ". Refresh the game data.")
                return {k: v for k, v in live.items() if k != "module_tables"}
            return {k: parse_line((path / (k + ".json")).read_text(encoding="utf-8"))
                    for k in ("cores", "items_stage1", "constants", "signature_queries", "stones",
                              "quests", "awakening_owners", "hosts")}
    raise ValueError("No matching game catalog. Run Capture.ps1 to refresh the build first.")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_line(line):
    return json.loads(line, object_pairs_hook=measure.unique, parse_float=measure.finite,
                      parse_constant=measure.reject)


def read_lines(path, *, tail=False):
    with path.open(encoding="utf-8") as file:
        for line in file:
            if not line.endswith("\n"):
                require(tail, "Incomplete last record in " + path.name)
                return
            yield parse_line(line)


def without_followers(units):
    return {u["id"]: u for u in units if not u.get("follower")}


def admit_units(field, wave, ids):
    """The game retires boss followers on their recorded departure wave."""
    active = []
    for u in field:
        if u.get("follower") and u.get("boss") and u.get("leaves") == wave:
            require(wave % 10 == 0 and u["tier"] == "boss", "Unexpected follower expiration")
            continue
        active.append(u)
    require(arr(ids) == [x["id"] for x in active], "Roster at admission differs")
    return active


def admitted_field(row):
    """Check the post-entry identities separately from the preparation order."""
    if "entryIds" not in row:
        return row["field"]
    active = admit_units(row["field"], row["wave"], row["entryIds"])
    retired = {x["id"] for x in row["field"]} - {x["id"] for x in active}
    require(not retired.intersection(x["id"] for x in row["finalRoster"]), "Expired follower returned")
    return active


def encounter(w):
    if w >= 100 and w % 50 == 0:
        return "gatekeeper"
    if w % 10 == 0:
        return "boss"
    return "judgement" if w % 5 == 0 else "ordinary"


def crest(u, name):
    return next((x["level"] for x in u.get("imprints", []) if x["id"] == name), 0)


@lru_cache(maxsize=2048)
def reel_position(tick, speed, acceleration, period):
    return shift(tick, speed, acceleration, period)


def audit_hammer(c, key, spin):
    h = spin["hammer"]
    c.fields("hammer", key, spin, dict(armedHammer=True, ok=True))
    c.check("hammer", key + "/active", spin["mods"]["hammerFate"], True)
    for k in ("stops", "strips", "actual"):
        require(len(h[k]) == 3, f"Expected three reels in {key}/{k}")
    intended = [""] * 9
    for i, (stop, strip, actual) in enumerate(zip(h["stops"], h["strips"], h["actual"])):
        col = f"{key}/reel{i+1}"
        require(type(stop) is int and 1 <= stop <= 64, "Invalid planned position " + col)
        require(len(strip) == actual["period"] == 64 and set(strip) <= set("WASMDHJ"), "Invalid strip " + col)
        require(type(actual["tick"]) is int and 0 <= actual["tick"] <= 600, "Invalid stop tick " + col)
        p = reel_position(actual["tick"], actual["speed"], actual["accel"], actual["period"])
        c.fields("hammer", col, actual, dict(pos=p["position"], stop=p["stop"], shift=p["shift"]))
        c.check("hammer", col + "/requested", stop, actual["stop"])
        intended[i::3] = (strip * 2)[stop - 1:stop + 2]
    c.check("hammer", key + "/intent", h["intent"], "".join(intended))
    wins, _ = rules.evaluate(h["intent"])
    c.check("hammer", key + "/lines", h["lines"], sum(x == h["symbol"] for x in wins.values()))
    # The raw strips can change while rotating. Actual receipts must match
    # the settled board regardless of whether the plan's prediction held.
    stage = spin["stages"][0]
    paid, _ = rules.evaluate(stage["code"])
    for j, call in enumerate(stage["calls"]):
        c.check("hammer", f"{key}/receipt{j}", call["sym"], paid.get(call["line"]))


def bet_details(r, default=1):
    """Use the paid or declined draw at the decision, never a later lucky spin."""
    plan = r.get("decision", {})
    n = plan.get("bet", default)
    target = r.get("target", "W")
    spin = r["spins"][n-1] if len(r["spins"]) >= n else {}
    fixed = sum(cell[1] == target for cell in spin.get("forced", []))
    marked = spin.get("spore") == target
    doubled = spin.get("mods", {}).get("rewardMul") == 2
    first = ("declined" if not spin.get("ok") else "seal" if fixed < 3 else
             "single" if not doubled else "unmarked" if not marked else "funded")
    return dict(target=target, task=plan.get("task"), draw=n, donor=r.get("redeem"),
                fixed=fixed, marked=marked, doubled=doubled, preparation=first,
                prism=sum(u["symbol"] == target and u["grade"] == "prism" for u in spin.get("joined", [])))


def first_difference(reference, wave):
    if wave["wave"] > len(reference):
        return ["missing reference wave"]
    old = reference[wave["wave"] - 1]
    return [k for k, value in old.items() if value != wave.get(k)]


def follow_roster(c, key, r, known, catalog):
    units = without_followers(r["openRoster"])
    for origin, u in road.acquired(r):
        c.check("receipts", f"{key}/{origin}/{u['id']}", u["id"] in known, False)
        known.add(u["id"])
        units[u["id"]] = u
    journey.validate_steps(c, key, arr(r["steps"]), catalog)
    for step in r["steps"]:
        uid = step["before"]["id"]
        c.check("intake", key + "/identity", units.get(uid), step["before"])
        if step["kind"] == "intake":
            victim = step["victim"]
            c.check("intake", key + "/different", victim["id"] != uid, True)
            c.check("intake", key + "/consume", units.pop(victim["id"], None), victim)
        units[uid] = step["after"]
    c.check("roster", key + "/deployed", without_followers(r["field"]), units)
    c.check("roster", key + "/return", without_followers(r["finalRoster"]), units)
    c.check("roster", key + "/unique", len({u["id"] for u in r["field"]}), len(r["field"]))
    for point, bodies in (("open", "openRoster"), ("pre", "field"), ("final", "finalRoster")):
        c.fields("roster", key + "/" + point, r[point], dict(slots=slot_count(r[bodies]), count=len(r[bodies])))
        c.check("roster", key + "/" + point + "/unique", len({u["id"] for u in r[bodies]}), len(r[bodies]))
    if "roles" in r:
        c.check("roster", key + "/roles", [u["id"] for u in r["roles"]], [u["id"] for u in r["field"]])
        for u in r["roles"]:
            xy = [u["x"], u["y"]]
            c.check("roster", key + "/bounds", xy, formations.clamp(xy))
    actors = r["fighters"]
    admitted = admitted_field(r)
    c.check("roster", key + "/bodies", len(actors), len(admitted))
    for i, u in enumerate(arr(actors)):
        member = admitted[i]
        fields = dict(id=member["id"], follower=member.get("follower"))
        if not member.get("follower"):
            fields.update(sym=member["symbol"], grade=member["grade"], rank=member["rank"], absorbLV=member["level"])
        elif "entryIds" in r:
            fields["sym"] = "ENEMY_" + member["kind"]
        c.fields("roster", f"{key}/actor{i}", u, fields)
    c.check("roster", key + "/actors", r["actors"], len(actors) + len(r["guests"]))
    c.check("roster", key + "/decoy", sum(bool(x.get("isDecoyDummy")) for x in r["guests"]),
            int(any(x["id"] == "51" for x in r["equipment"])))
    for u in r.get("combat", {}).get("followers", []):
        uid = u["id"]
        c.check("followers", key + "/identity", uid in known, u["initial"])
        known.add(uid)
    for u in r["finalRoster"]:
        c.check("roster", key + "/source", u["id"] in known, True)
    c.check("followers", key + "/capacity", len(r["finalRoster"]) - len(units) <= 4, True)


def money(c, key, r, pending):
    # Keep payments at the time they occur. No estimate of a future payout
    # counts toward a wager, shop transaction or transfer.
    start, pre, enter, end, close = (r[k] for k in ("open", "pre", "start", "settle", "close"))
    event = r["event"]
    draws = [x for x in r["spins"] if x["ok"]]
    receipts = draws + [x for x in r["stones"] if x["used"]]
    transfers = [t for t in r["steps"] if t["kind"] == "intake"]
    hire = int("member" in r.get("contract", {}))
    shop = r.get("shop", {})

    def total(field, award):
        return (start[field] + sum(x["after"][field] - x["before"][field] for x in receipts)
                + sum(x[award] for x in transfers))

    gold = total("coins", "gold") - hire * 200
    essence = total("jungsu", "gain") + shop.get("final", 0) - shop.get("initial", 0)
    c.fields("payments", key + "/prepare", pre, dict(coins=gold, jungsu=essence, hp=start["hp"],
             spinCount=start["spinCount"] + len(draws), mode="spin", finished=r["wave"] - 1,
             count=len(r["field"])))
    c.fields("payments", key + "/entry", enter, dict(coins=gold + interest(gold), jungsu=essence + pending,
             mode="battle", finished=r["wave"], count=len(admitted_field(r)), slots=pre["slots"], hp=pre["hp"]))
    c.fields("payments", key + "/settle", end, dict(coins=enter["coins"] + sum(r["income"]), jungsu=enter["jungsu"]))
    c.check("payments", key + "/events", [a["amount"] for a in r["credits"]], arr(r["income"]))
    bounties = {u["id"]: int(t["value"]) for u in r["field"] for t in u.get("traits", []) if t["id"] == "31"}
    attributions = []
    for i, award in enumerate(r["credits"]):
        if "creditActors" in r:
            owner = r["creditActors"][i]["actor"]
        else:
            owner = award.get("owner")
        if "creditActors" not in r and owner not in bounties:
            match = compacted_bounty(r, award, bounties)
            if match:
                attributions.append(match)
                owner = match["owner"]
        c.check("payments", key + "/bounty", award["amount"], bounties.get(owner))
    paid = budget.settlement(r["wave"], event["victory"], event["duration"], event["allyDeaths"],
                             r.get("loot", 0), 5, 150, close["terminal"])
    c.check("payments", key + "/battle", r["payments"], [*arr(r["income"]), paid["reward"], paid["grant"]])
    c.fields("payments", key + "/close", close, dict(coins=end["coins"] + paid["total"],
             jungsu=end["jungsu"] + paid["essence"], terminal=close["hp"] <= 0,
             mode="spin", finished=r["wave"], count=len(r["finalRoster"]), spinCost=100,
             spinsLeft=6, paidSpinsInWave=0, spinsInWave=0))
    return attributions


def endurance_door(wave, units, cards, hosts):
    """Recompute the offer with the catalog's distinct host bonuses."""
    from fractions import Fraction
    dual = sum(u.get("symbol") == "A" and u["grade"] in {"advanced", "rare"}
               and min(crest(u, "earthquake"), crest(u, "blind")) > 0 for u in units)
    followers = sum(bool(u.get("follower")) for u in units)
    level = max((crest(u, "overlord") for u in units if u.get("owner") == "A09"), default=0)
    if wave < 150 or dual < 4 or followers < 4 or level < 3:
        return 1 + min(range(len(cards)), key=lambda i: ("core", "gold", "essence", "fate").index(cards[i]["reward"]))

    def factor(card, attr):
        return 1 + sum(Fraction(str(hosts[k]["parameters"].get(attr, 0))) for k in {card["body"], card["gear"]})

    valid = [(i, factor(c, "hp"), factor(c, "atk")) for i, c in enumerate(cards, 1) if c["reward"] != "fate"]
    baseline = min(a for _, _, a in valid)
    return min(valid, key=lambda item: item[1] / (baseline + item[2]))[0]


def horizon(policy):
    """Earlier policy schedules keep their original limits and assembly."""
    if policy == "endurance":
        return 9999
    return 90 if policy == "verify" else 1000


def milestone(rows, failed, goal=1000):
    """Evaluate the closed prefix only, independent of any later battle."""
    if failed or len(rows) < goal:
        return False, False, False
    boundary = rows[goal - 1]
    if not boundary["victory"] or boundary["hp"] <= 0:
        return False, False, False
    return True, boundary["clean"], all(x["victory"] for x in rows[:goal])


class Review:
    def __init__(self, index, begin, catalog, reference=None):
        self.index = index
        self.catalog = catalog
        self.begin = begin
        self.config = begin["config"]
        self.c = measure.Checks()
        self.ref = reference
        self.divergence = None
        self.rng = None
        self.known = set()
        self.balance = (begin["cores"], 0, 2)
        self.stock = None
        self.board = None
        self.shield = None
        self.items = []
        self.last = begin["initial"]
        self.roster = {}
        self.first = {}
        self.materials = Counter()
        self.time = Counter()
        self.totals = Counter()
        self.bounty_shifts = []
        self.rows = []
        self.first_hit = None
        self.signal = None
        self.sources = set()
        self.windows = Counter()
        self.stops = Counter()
        self.c.fields("setup", "initial", self.last, dict(coins=550, jungsu=2, hp=7, slots=0, count=0,
                      finished=0, spinCount=0, terminal=False, mode="spin", coreFreeRerollsRemaining=2,
                      paidSpinsInWave=0, spinsInWave=0, spinCost=100, spinsLeft=6, coreSelectionsMade=0,
                      freeSpinCredits=0, wait=4))
        self.c.fields("setup", "profile", begin, dict(map=44, mode="full", difficulty=3, cores=["10"], limit=8,
                      geometry=formations.FIELD))
        self.c.fields("setup", "options", begin["options"], {"from": None, "control": None,
                      "firstHand": None, "waves": self.config["waves"]})
        self.c.check("setup", "bounds", 1 <= self.config["waves"] <= horizon(self.config["policy"]), True)
        self.c.check("setup", "machine", begin["machine"], begin["options"].get("machine", "nudge"))
        self.c.check("setup", "favorites", begin["choices"],
                     {catalog["cores"][k]["key"]: True for k in begin["options"]["boost"]})

    def check_source(self, w, source):
        if w <= 30:
            return source == w
        if w % 10 == 0:
            return source == (30 if encounter(w) == "gatekeeper" else 10 * (1 + (w // 10 - 1) % 3))
        if w % 10 == 1:
            self.sources.clear()
        if source in self.sources or (source == 25) != (w % 10 == 5):
            return False
        self.sources.add(source)
        return source in range(21, 30)

    def wave(self, r):
        c = self.c
        w = len(self.rows) + 1
        key = f"{self.index}/W{w}"
        require(r["wave"] == w <= self.config["waves"] and not self.last["terminal"], "Invalid wave order " + key)
        if self.ref is not None and self.divergence is None:
            fields = first_difference(self.ref["rows"], r)
            if fields:
                self.divergence = dict(wave=w, fields=fields)
        c.check("continuity", key + "/open", r["open"], self.last)
        c.check("continuity", key + "/units", r["openRoster"], self.roster)
        if self.board is not None:
            c.check("continuity", key + "/quests", r["board"], self.board)
            c.check("health", key + "/shield", r["shield"], self.shield)
        self.board, self.shield = r["closing"], r["shieldAfter"]
        c.fields("continuity", key + "/admission", r, dict(can=True, armed=True, entered=True))
        c.check("continuity", key + "/space", r["pre"]["slots"] <= self.begin["limit"], True)
        c.check("continuity", key + "/duration", 0 < r["ticks"] <= self.begin["options"]["battleLimit"], True)
        c.check("continuity", key + "/event", r["event"]["waveId"], w)
        c.check("continuity", key + "/schedule", self.check_source(w, r["source"]), True)
        c.fields("continuity", key + "/stage", r, dict(geometry=self.begin["geometry"],
                 admitted=self.begin["geometry"]["rect"]))
        seconds = r["event"]["duration"]
        # Wipe cleanup can advance remaining enemies faster than the fixed update clock.
        c.check("continuity", key + "/seconds", math.isfinite(seconds) and seconds > 0, True)
        c.check("continuity", key + "/draw-clock", all(isinstance(t, int) and t >= 0 for t in r["calls"].values()), True)
        counts = [r["calls"][k] for k in ("open", "shop", "spins", "ready", "battle", "refresh", "close")
                  if k in r["calls"]]
        c.check("continuity", key + "/draw-order", counts, sorted(counts))
        c.check("continuity", key + "/timers", all(math.isfinite(r["timing"][k]) and
                r["timing"][k] >= 0 for k in TIMERS), True)
        c.check("continuity", key + "/next", r["final"], r.get("door", {}).get("final", r["close"]))
        c.check("continuity", key + "/after", r.get("after"), None if r["close"]["terminal"] else r["final"])
        c.check("door", key + "/due", "door" in r, bool(w >= 40 and w % 10 == 0 and r["event"]["victory"]))
        if self.rng is not None:
            c.check("continuity", key + "/draws", r["calls"]["open"], self.rng)
        self.rng = r["calls"].get("close", r["calls"]["battle"])
        hp = self.last["hp"]
        tick = 0
        for change in r["hpChanges"]:
            c.fields("health", key, change, dict(before=hp, wave=w))
            c.check("health", key + "/order", tick <= change["tick"] <= r["ticks"], True)
            tick = change["tick"]
            if change["after"] < hp and self.first_hit is None:
                self.first_hit = change
            hp = change["after"]
        c.check("health", key + "/hp", hp, r["final"]["hp"])
        c.check("health", key + "/settlement", r["settle"]["hp"], hp)
        c.check("health", key + "/boundary", r["close"]["hp"], hp)
        if r["event"]["victory"]:
            c.check("health", key + "/recovery", hp, min(7, self.last["hp"] + int(w % 5 == 0)))
        else:
            c.check("health", key + "/breach", hp <= self.last["hp"], True)
        if w % 5 == 0 and not r["event"]["victory"]:
            c.check("health", key + "/sudden-death", r["final"]["terminal"], True)
        held, counter, free = self.balance
        preparation(c, key, r, self.begin["limit"], held)
        if "member" in r.get("contract", {}):
            held = arr(r["contract"]["post"]["cores"])
        d = dict(opts=self.begin["options"], limit=self.begin["limit"], machine=self.begin["machine"])
        self.balance = road.validate_hands(c, key, d, self.catalog["cores"], "countdown", r["hands"],
                                           (held, counter, free), None)
        c.check("inventory", key, self.balance[0], arr(r["held"]))
        c.fields("inventory", key, r["pre"], dict(coreSelectionsMade=self.balance[1],
                 coreFreeRerollsRemaining=self.balance[2]))
        self.stock, self.items = road.validate_shop(c, key, r, self.catalog, self.stock, self.items)
        pending = road.validate_draws(c, key, r, d, self.catalog, held)
        stopped = 0
        for i, spin in enumerate(r["spins"], 1):
            if not spin["ok"]:
                continue
            c.check("hammer", f"{key}/{i}/action", "hammer" in spin, bool(spin["mods"].get("hammerFate")))
            if "hammer" in spin:
                stopped += 1
                audit_hammer(c, f"{key}/{i}", spin)
                actual = spin["stages"][0]["code"]
                ordinary = set(actual) - {"J"}
                self.stops.update(plays=1, matched=int(actual == spin["hammer"]["intent"]),
                                  jackpot=int(len(ordinary) <= 1), target=int(ordinary == {r["target"]}))
        c.check("hammer", key + "/limit", stopped <= 1, True)
        follow_roster(c, key, r, self.known, self.catalog)
        changes = follower_history(c, key, r)
        if changes["at_cap"]:
            self.first.setdefault("replacement_at_cap", w)
            self.totals["cap_changes"] += 1
        self.bounty_shifts.extend(money(c, key, r, pending))
        if "door" in r:
            door = r["door"]
            c.check("door", key + "/before", door["before"], r["close"])
            if self.config["policy"] == "endurance":
                pos = endurance_door(w, r["finalRoster"], door["cards"], self.catalog["hosts"])
                c.check("door", key + "/host", door["pos"], pos)
                d["expected_reward"] = door["cards"][pos-1]["reward"]
            road.validate_door(c, key, door, self.balance, d, self.catalog["cores"])
            self.balance = arr(door["held"]), door["final"]["coreSelectionsMade"], door["final"]["coreFreeRerollsRemaining"]
        self.last, self.roster = r["final"], r["finalRoster"]
        self.record(r, changes)

    def record(self, r, changes):
        w, e = r["wave"], r["event"]
        self.totals.update(wins=int(e["victory"]), spins=sum(x["ok"] for x in r["spins"]),
                           ticks=r["ticks"], simulated=e["duration"])
        self.time.update({k: r["timing"][k] for k in TIMERS})
        for _, unit in road.acquired(r):
            tag = unit["grade"] + "_" + unit["symbol"]
            self.materials[tag] += 1
            self.first.setdefault(tag, w)
        for unit in r["field"]:
            if "owner" in unit:
                self.first.setdefault(unit["owner"], w)
        log = r.get("combat", {})
        damage = {k: v["clipped"] for k, v in log.get("damage", {}).items()}
        share = damage.get("follower", 0) / (sum(damage.values()) or 1)
        recruits = len(changes["new"])
        for role, values in log.get("damage", {}).items():
            self.c.check("damage", f"{w}/{role}", 0 <= values["clipped"] <= values["raw"] and values["count"] > 0, True)
        if "26" in r["held"] or "26" in r.get("door", {}).get("held", []):
            self.first.setdefault("hammer", w)
        if r["shieldAfter"] and not r["shield"]:
            self.first.setdefault("shield", w)
        if recruits:
            self.first.setdefault("recruit", w)
            self.totals["recruits"] += recruits
        if share > 0.5 and w >= 100 and w % 50 == 0:
            self.first.setdefault("follower_gate", w)
        if share > 0.5:
            self.first.setdefault("majority", w)
        if not e["victory"]:
            self.first.setdefault("loss", w)
        fighters = without_followers(r["field"]).values()
        seraph = next((u for u in fighters if u.get("owner") == "A09"), {})
        hero = next((u for u in fighters if u.get("owner") == "W09"), {})
        bet = bet_details(r, self.begin["options"].get("consumeAt", 1))
        self.windows[bet["target"] + "/" + bet["preparation"]] += 1
        hp_lost = sum(max(0, x["before"]-x["after"]) for x in r["hpChanges"])
        self.totals["hp_lost"] += hp_lost
        self.totals["losses"] += int(not e["victory"])
        self.totals["ally_deaths"] += e["allyDeaths"]
        levels = {u["owner"]: u["level"] for u in fighters if "owner" in u}
        self.rows.append(dict(run=self.index, wave=w, victory=e["victory"], hp=r["final"]["hp"],
                         clean=self.first_hit is None, gold=r["final"]["coins"], essence=r["final"]["jungsu"],
                         encounter=encounter(w), lost=hp_lost, deaths=e["allyDeaths"], **bet,
                         shield=r["shieldAfter"] and not r["shield"], slots=r["pre"]["slots"],
                         phantom=levels.get("W09"), seraph=levels.get("A09"),
                         phantom_id=hero.get("id"), seraph_id=seraph.get("id"),
                         phantom_kills=log.get("kills", {}).get(str(hero.get("id")), 0),
                         seraph_majesty=crest(seraph, "majesty"),
                         overlord=crest(seraph, "overlord"), majesty=max((crest(u, "majesty") for u in fighters), default=0),
                         earthquake=sum(crest(u, "earthquake") > 0 for u in fighters),
                         blind=sum(crest(u, "blind") == 5 for u in fighters),
                         exposed=sum(f.get("exposed", 0) for f in log.get("foes", [])),
                         paid_hits=log.get("taken", {}).get("paid", {}).get("count", 0),
                         seraph_kills=log.get("kills", {}).get(str(seraph.get("id")), 0),
                         hammer=next((x["stages"][0]["code"] for x in r["spins"] if "hammer" in x), None),
                         elves=sum(u.get("owner") == "A03" for u in fighters),
                         followers=sum(bool(u.get("follower")) for u in self.roster),
                         follower_ids=" ".join(str(u["id"]) for u in self.roster if u.get("follower")),
                         at_cap=changes["at_cap"], turnover=len(changes["added"]),
                         follower_damage=damage.get("follower", 0), paid_damage=damage.get("paid", 0),
                         other_damage=sum(v for k, v in damage.items() if k not in ("follower", "paid")),
                         combat_trace="combat" in r, memory_kb=r["timing"].get("memoryKB"),
                         recruited=recruits, follower_share=share, ticks=r["ticks"], duration=e["duration"],
                         **{k: r["timing"][k] for k in TIMERS}))

    def result(self, final, partial=None):
        w = len(self.rows)
        unresolved = "error" in final
        if partial:
            require(unresolved and partial.get("partial") and partial["wave"] == w+1, "Bad partial wave")
            if self.first_hit is None:
                self.first_hit = next((x for x in partial["hpChanges"] if x["after"] < x["before"]), None)
        self.c.fields("end", "result", final, dict(waves=w, firstHit=self.first_hit, config=self.config))
        self.c.check("end", "notification", self.signal, self.first_hit)
        if w:
            self.c.fields("end", "result", final, dict(hp=self.last["hp"], terminal=self.last["terminal"],
                          victory=self.rows[-1]["victory"]))
        if not unresolved:
            self.c.fields("end", "result", final, dict(randomCalls=self.rng))
            self.c.check("end", "horizon", w == self.config["waves"] or self.last["terminal"], True)
        review = self.c.report()
        if self.bounty_shifts:
            review["compacted_bounties"] = self.bounty_shifts
        clear, clean, won = milestone(self.rows, review["failed"])
        if self.config["waves"] <= 1000 and (unresolved or final.get("terminal")):
            clear = clean = won = False
        outcome = ("unresolved" if unresolved else "invalid" if review["failed"] else "defeat" if final["terminal"]
                   else "clear" if clear else "horizon")
        return dict(**final, outcome=outcome, continuous_clear=clear, clean_clear=clean,
                    windows=dict(self.windows), hammer=dict(self.stops), all_waves_won=won,
                    first=self.first, materials=dict(self.materials), timing=dict(self.time), totals=dict(self.totals),
                    comparison=(self.divergence or "matched") if self.ref else None, audit=review)


def check_credit_actors(row, expected):
    """Bind each coin event to both the admitted actor and the live unit."""
    require(("creditActors" in row) == expected, "Missing or unexpected credit observer")
    if not expected:
        return
    observed = arr(row["creditActors"])
    require(len(observed) == len(row["credits"]), "Wrong credit actor count")
    tick = 0
    for note, award in zip(observed, row["credits"]):
        i = note.get("slot")
        require(type(i) is int and 1 <= i <= len(row["entryIds"]), "Invalid live slot")
        uid = note.get("actor")
        require(uid in row["entryIds"] and uid == note.get("live"), "Credit actor differs from live unit")
        require(row["entryIds"][i-1] == award.get("owner") and note["amount"] == award["amount"],
                "Credit differs from original event")
        require(type(note["tick"]) is int and max(1, tick) <= note["tick"] <= row["ticks"],
                "Credit outside battle")
        tick = note["tick"]


def fixed_clock(row, *, instrumented=False, credit_actors=False):
    """On this build wins advance by .95/60 per update. Wipe cleanup can accelerate losses."""
    require("probe" not in row["timing"], "Exploratory clock in a campaign")
    require(("entryIds" in row) == instrumented, "Missing or unexpected roster at admission")
    check_credit_actors(row, credit_actors)
    if instrumented:
        import battle_clock
        return battle_clock.validate(row)
    require("ledger" not in row["timing"], "Unexpected clock ledger")
    if row["event"]["victory"]:
        expected = row["ticks"] * .95 / 60
        require(math.isclose(row["event"]["duration"], expected, rel_tol=1e-9, abs_tol=1e-7),
                f"Battle clock drift on W{row['wave']}")


def review_stream(folder, observe_clock):
    """Parse a whole capture. Only inspect() can create an expedition report."""
    stage = Path(folder) / "capture"
    mods = stage / "mods"
    files = parse_line((stage / "files.json").read_text(encoding="utf-8"))
    require(files["study"] == "expedition" and "clock" not in files and "Sprint/clock.lua" not in files,
            "Wrong source")
    require(files["combined.lua"] == digest(mods / "Catalog" / "observe.lua"), "Driver changed")
    meta, results, done = read_lines(mods / "results.jsonl")
    require([meta["name"], results["name"], done["name"]] == ["meta", "expedition", "done"], "Wrong suite")
    require(meta["data"]["catalog_sha256"] == digest(mods / "tables.tsv"), "Catalog changed")
    require(done["data"]["count"] == 1 and meta["data"]["stage"] == 1, "Incomplete capture")
    catalog = catalog_for(files, mods / "tables.tsv")
    reference = active = partial = None
    summaries, waves = [], []
    path = mods / "waves.jsonl"
    stamp = 0
    for event in read_lines(path):
        kind, value, index = event["kind"], event["value"], event["run"]
        require(index == len(summaries) + 1, "Run index mismatch")
        require(stamp <= event["at"] and math.isfinite(event["at"]), "Nonmonotonic wall clock")
        stamp = event["at"]
        require(active is not None or kind in ("begin", "reference", "end"), "Missing initial state")
        require(partial is None or kind == "end", "Continued after abort")
        if kind == "reference":
            require(active is None and reference is None, "Misplaced reference")
            reference = value
        elif kind == "begin":
            require(active is None, "Overlapping runs")
            require((value["config"]["policy"] == "verify") == (reference is not None), "Reference mismatch")
            require(value["options"]["battleLimit"] == files["battle_limit"], "Changed battle limit")
            active = Review(index, value, catalog, reference)
        elif kind == "wave":
            observe_clock(index, value)
            active.wave(value)
        elif kind == "first_hit":
            require(active.signal is None and not active.first_hit and value["wave"] == len(active.rows)+1
                    and value["after"] < value["before"], "Out of order first HP loss")
            active.signal = value
        elif kind == "partial":
            partial = value
        elif kind == "end":
            require(value == results["data"][index - 1], "Final record mismatch")
            if active:
                summary = active.result(value, partial)
                waves.extend(active.rows)
            else:
                require("error" in value and value["waves"] == 0, "Result without initial state")
                summary = dict(**value, outcome="unresolved", continuous_clear=False, clean_clear=False,
                               all_waves_won=False, comparison=None, audit=measure.Checks().report())
            summaries.append(summary)
            reference = active = partial = None
            stamp = 0
        else:
            raise ValueError(f"Unresolved event {kind} in run {index}: {results['data'][index - 1].get('error')}")
    spec = ",".join(f"{x['config']['policy']}:{x['config']['label']}:{x['config']['waves']}" for x in summaries)
    aborted = any(r["outcome"] == "unresolved" for r in summaries)
    expected = files["spec"].split(",")
    require(active is None and reference is None and summaries and spec == ",".join(expected[:len(summaries)])
            and (aborted or len(expected) == len(summaries)) and len(summaries) == len(results["data"]), "Incomplete panel")
    report = dict(schema=2, build=files["build"], revision=files["revision"], not_started=expected[len(summaries):],
                  game=meta["data"], program=files["combined.lua"], stream=digest(path), runs=summaries)
    return report, waves, aborted


def inspect(folder, *, allow_unresolved=False, quiet=False):
    import battle_clock
    setup = parse_line((Path(folder)/"capture/files.json").read_text(encoding="utf8"))
    marked = battle_clock.control(setup)
    report, waves, aborted = review_stream(folder, lambda _, row: fixed_clock(
        row, instrumented=marked, credit_actors=battle_clock.CREDIT_SOURCE in setup))
    summaries = report["runs"]
    with (Path(folder) / "waves.csv").open("w", encoding="utf-8", newline="") as file:
        out = csv.DictWriter(file, fieldnames=list(waves[0]) if waves else ["run", "wave"], lineterminator="\n")
        out.writeheader()
        out.writerows(waves)
    (Path(folder) / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
                                              + "\n", encoding="utf-8", newline="\n")
    if not quiet:
        for r in summaries:
            print(r["config"], r["outcome"], r["waves"], "waves,", round(r["elapsed"], 2), "s, first hit",
                  r.get("firstHit"), "audit", r["audit"]["failed"], "/", r["audit"]["checks"],
                  "comparison", r["comparison"])
    require((allow_unresolved or not aborted) and not any(r["audit"]["failed"] for r in summaries),
            "See report.json for unresolved attempts or discrepancies")
    return report


if __name__ == "__main__":
    inspect(sys.argv[1])
