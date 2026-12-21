"""Verify and summarize a detached Stage 1 expedition from its original files."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import budget
import journey
import measure
import road
from journey import arr
from transactions import interest

HERE = Path(__file__).resolve().parent
TIMERS = ("prepare", "spin", "combat", "settle")
GAME_FILES = ("Slotbound.dat", "Slotbound.exe", "love.dll", "lua51.dll")


def catalog_for(files):
    for path in (HERE / "output").glob(f"build-{files['build']}-*"):
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        if all(files[k] == manifest["files"].get(k) for k in GAME_FILES):
            return {k: json.loads((path / (k + ".json")).read_text(encoding="utf-8"))
                    for k in ("cores", "items_stage1", "constants", "signature_queries", "stones",
                              "quests", "awakening_owners")}
    raise ValueError("No matching game catalog. Run Capture.ps1 to refresh the build first.")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_lines(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def without_followers(units):
    return {u["id"]: u for u in units if not u.get("follower")}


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
             mode="battle", finished=r["wave"]))
    c.fields("payments", key + "/settle", end, dict(coins=enter["coins"] + sum(r["income"]), jungsu=enter["jungsu"]))
    c.check("payments", key + "/events", [a["amount"] for a in r["credits"]], arr(r["income"]))
    paid = budget.settlement(r["wave"], event["victory"], event["duration"], event["allyDeaths"],
                             r.get("loot", 0), 5, 150, close["terminal"])
    c.check("payments", key + "/battle", r["payments"], [*arr(r["income"]), paid["reward"], paid["grant"]])
    c.fields("payments", key + "/close", close, dict(coins=end["coins"] + paid["total"],
             jungsu=end["jungsu"] + paid["essence"], terminal=close["hp"] <= 0,
             mode="spin", finished=r["wave"], count=len(r["finalRoster"])))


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
        self.items = []
        self.last = begin["initial"]
        self.roster = {}
        self.first = {}
        self.materials = Counter()
        self.time = Counter()
        self.totals = Counter()
        self.rows = []
        self.first_hit = None
        self.c.fields("setup", "initial", self.last, dict(coins=550, jungsu=2, hp=7, slots=0, count=0,
                      finished=0, spinCount=0, terminal=False, mode="spin", coreFreeRerollsRemaining=2))
        self.c.fields("setup", "profile", begin, dict(map=44, mode="full", difficulty=3, cores=["10"], limit=8))
        self.c.fields("setup", "options", begin["options"], {"from": None, "control": None,
                      "firstHand": None, "waves": self.config["waves"]})

    def wave(self, r):
        c = self.c
        w = len(self.rows) + 1
        key = f"{self.index}/W{w}"
        require(r["wave"] == w and not self.last["terminal"], "Invalid wave order " + key)
        if self.ref is not None and self.divergence is None:
            fields = first_difference(self.ref["rows"], r)
            if fields:
                self.divergence = dict(wave=w, fields=fields)
        c.check("continuity", key + "/open", r["open"], self.last)
        c.check("continuity", key + "/units", r["openRoster"], self.roster)
        c.fields("continuity", key + "/admission", r, dict(can=True, armed=True, entered=True))
        c.check("continuity", key + "/space", r["pre"]["slots"] <= self.begin["limit"], True)
        c.check("continuity", key + "/duration", 0 < r["ticks"] <= self.begin["options"]["battleLimit"], True)
        c.check("continuity", key + "/event", r["event"]["waveId"], w)
        c.check("continuity", key + "/next", r["final"], r.get("door", {}).get("final", r["close"]))
        if self.rng is not None:
            c.check("continuity", key + "/draws", r["calls"]["open"], self.rng)
        self.rng = r["calls"].get("close", r["calls"]["battle"])
        hp = self.last["hp"]
        for change in r["hpChanges"]:
            c.fields("health", key, change, dict(before=hp, wave=w))
            if change["after"] < hp and self.first_hit is None:
                self.first_hit = change
            hp = change["after"]
        c.check("health", key + "/hp", hp, r["final"]["hp"])
        held, counter, free = self.balance
        if "member" in r.get("contract", {}):
            held = arr(r["contract"]["post"]["cores"])
        d = dict(opts=self.begin["options"], limit=self.begin["limit"], machine=self.begin["machine"])
        self.balance = road.validate_hands(c, key, d, self.catalog["cores"], "countdown", r["hands"],
                                           (held, counter, free), None)
        c.check("inventory", key, self.balance[0], arr(r["held"]))
        self.stock, self.items = road.validate_shop(c, key, r, self.catalog, self.stock, self.items)
        pending = road.validate_draws(c, key, r, d, self.catalog, held)
        follow_roster(c, key, r, self.known, self.catalog)
        money(c, key, r, pending)
        if "door" in r:
            door = r["door"]
            c.check("door", key + "/before", door["before"], r["close"])
            road.validate_door(c, key, door, self.balance, d, self.catalog["cores"])
            self.balance = arr(door["held"]), door["final"]["coreSelectionsMade"], door["final"]["coreFreeRerollsRemaining"]
        self.last, self.roster = r["final"], r["finalRoster"]
        self.record(r)

    def record(self, r):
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
        recruits = sum(not x["initial"] for x in log.get("followers", []))
        if recruits:
            self.first.setdefault("recruit", w)
            self.totals["recruits"] += recruits
        if share > 0.5 and w >= 100 and w % 50 == 0:
            self.first.setdefault("follower_gate", w)
        if not e["victory"]:
            self.first.setdefault("loss", w)
        fighters = without_followers(r["field"]).values()
        levels = {u["owner"]: u["level"] for u in fighters if "owner" in u}
        self.rows.append(dict(run=self.index, wave=w, victory=e["victory"], hp=r["final"]["hp"],
                         clean=self.first_hit is None, gold=r["final"]["coins"], essence=r["final"]["jungsu"],
                         target=r.get("target", "W"), phantom=levels.get("W09"), seraph=levels.get("A09"),
                         elves=sum(u.get("owner") == "A03" for u in fighters),
                         followers=sum(bool(u.get("follower")) for u in self.roster),
                         recruited=recruits, follower_share=share, ticks=r["ticks"], duration=e["duration"],
                         **{k: r["timing"][k] for k in TIMERS}))

    def result(self, final):
        w = len(self.rows)
        self.c.fields("end", "result", final, dict(waves=w, hp=self.last["hp"], firstHit=self.first_hit,
                      terminal=self.last["terminal"], config=self.config, randomCalls=self.rng,
                      victory=self.rows[-1]["victory"]))
        self.c.check("end", "horizon", w == self.config["waves"] or self.last["terminal"], True)
        review = self.c.report()
        clear = w == 1000 and final["victory"] and not final["terminal"] and not review["failed"]
        return dict(**final, continuous_clear=clear, clean_clear=clear and self.first_hit is None,
                    first=self.first, materials=dict(self.materials), timing=dict(self.time), totals=dict(self.totals),
                    comparison=(self.divergence or "matched") if self.ref else None, audit=review)


def inspect(folder):
    stage = Path(folder) / "capture"
    mods = stage / "mods"
    files = json.loads((stage / "files.json").read_text(encoding="utf-8"))
    require(files["combined.lua"] == digest(mods / "Catalog" / "observe.lua"), "Driver changed")
    meta, results, done = read_lines(mods / "results.jsonl")
    require([meta["name"], results["name"], done["name"]] == ["meta", "expedition", "done"], "Wrong suite")
    require(meta["data"]["catalog_sha256"] == digest(mods / "tables.tsv"), "Catalog changed")
    require(done["data"]["count"] == 1 and meta["data"]["stage"] == 1, "Incomplete capture")
    catalog = catalog_for(files)
    reference = active = None
    summaries, waves = [], []
    path = mods / "waves.jsonl"
    for event in read_lines(path):
        kind, value, index = event["kind"], event["value"], event["run"]
        require(index == len(summaries) + 1, "Run index mismatch")
        if kind == "reference":
            require(active is None and reference is None, "Misplaced reference")
            reference = value
        elif kind == "begin":
            require(active is None, "Overlapping runs")
            active = Review(index, value, catalog, reference)
        elif kind == "wave":
            active.wave(value)
        elif kind == "first_hit":
            require(active and not active.first_hit, "Out of order first HP loss")
        elif kind == "end":
            require(value == results["data"][index - 1], "Final record mismatch")
            require("error" not in value, value.get("error"))
            summary = active.result(value)
            summaries.append(summary)
            waves.extend(active.rows)
            reference = active = None
        else:
            raise ValueError(f"Unresolved event {kind} in run {index}: {results['data'][index - 1].get('error')}")
    spec = ",".join(f"{x['config']['policy']}:{x['config']['label']}:{x['config']['waves']}" for x in summaries)
    require(active is None and spec == files["spec"] and len(summaries) == len(results["data"]), "Incomplete panel")
    report = dict(schema=1, build=files["build"], revision=files["revision"],
                  game=meta["data"], program=files["combined.lua"], stream=digest(path), runs=summaries)
    with (Path(folder) / "waves.csv").open("w", encoding="utf-8", newline="") as file:
        out = csv.DictWriter(file, fieldnames=list(waves[0]))
        out.writeheader()
        out.writerows(waves)
    (Path(folder) / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in summaries:
        print(r["config"], r["waves"], "waves,", round(r["elapsed"], 2), "s, first hit", r.get("firstHit"),
              "audit", r["audit"]["failed"], "/", r["audit"]["checks"], "comparison", r["comparison"])
    require(not any(r["audit"]["failed"] for r in summaries), "See report.json for discrepancies")
    return report


if __name__ == "__main__":
    inspect(sys.argv[1])
