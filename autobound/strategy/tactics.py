"""Check Stage 1 stun timers, funded target payouts and one bootstrap wave."""

import csv
from collections import Counter
from math import isclose, sqrt
from statistics import median

from autobound.catalog.analyze import require
from autobound.strategy import balance

DERIVED = {"training", "waves", "pulses", "funding", "requirements", "audit"}


def interval(k, n):
    """Wilson interval (95%). Illustrative, assumes independent Bernoulli outcomes."""
    require(n > 0 and 0 <= k <= n, "Bad event counts")
    z = 1.959963984540054
    p = k / n
    v = z * z / n
    mid = (p + v / 2) / (1 + v)
    delta = z * sqrt(p * (1 - p) / n + v / (4 * n)) / (1 + v)
    return [max(0.0, mid - delta), min(1.0, mid + delta)]


def funded(key, q):
    machine, symbol = key.split("/")
    cfg = q["config"]
    n = cfg["trials"]
    require(
        n > 0
        and cfg["machine"] == machine
        and cfg["target"] == symbol
        and cfg["funded"]
        and cfg["double"]
        and cfg["second"] == (machine == "blast")
        and len(set(cfg["ids"])) == len(cfg["ids"]) == 8,
        "Wrong attempt inputs",
    )
    require(not q["flags"], f"Invalid payout checks {key} {q['flags']}")
    active, other = q["active"], q["other"]
    require(
        active["trials"] == q["applied"] == q["blasts"]
        and active["trials"] + other["trials"] == n == sum(q["money"].values()),
        "Dropped attempt",
    )
    phases = Counter()
    guaranteed = natural = 0
    for receipt, count in q["receipts"].items():
        stage, forced, target, grants = receipt.split("/")
        require(2 == int(forced) <= int(target) <= int(grants) and count > 0, "Bad X2 receipt")
        phases[stage] += count
        guaranteed += count * int(forced)
        natural += count * (int(target) - int(forced))
    wins = active["total"] + other["total"]
    require(
        wins == phases.total()
        and guaranteed == 2 * wins
        and all(phases[phase] == active[phase] + other[phase] for phase in phases),
        "Missing payout",
    )
    cost = 0
    for k, count in q["money"].items():
        grant, cash, base, extra, left, _, _, _ = map(int, k.split("/"))
        require(
            grant == 500 and cash == left + base + extra and extra == 200 and left >= 0, "Unbalanced spin"
        )
        cost += count * (grant - left)
    price = cost / n
    return {
        "machine": machine,
        "symbol": symbol,
        "ids": cfg["ids"],
        "trials": n,
        "marked": q["applied"],
        "marked_success": active["total"],
        "unmarked_success": other["total"],
        "guaranteed": guaranteed,
        "natural_extra": natural,
        "successes": wins,
        "rate": wins / n,
        "wilson95": interval(wins, n),
        "gold": price,
        "forced_per_1000_gold": 1000 * guaranteed / cost,
        "stages": dict(phases),
        "w40_setup_gold": 0 if cfg["second"] else 200,
    }


def timings(q):
    events = balance.array(q["pulses"])
    require(
        events
        and q["ticks"] == 3600
        and 0 <= q["stopped"] <= q["ticks"]
        and q["level"] == q["imprint"]["level"],
        "Bad pulse trial",
    )
    intervals = []
    ready = {}
    for e in events:
        k = e["owner"]
        require(
            1 <= k <= q["count"] and 0 < e["tick"] <= q["ticks"] and e["clock"] >= ready.get(k, 0),
            "Trigger before ready",
        )
        ready[k] = e["ready"]
        intervals.append(e["ready"] - e["clock"])
    return {
        "wave": q["wave"],
        "kind": q["witness"]["kind"],
        "level": q["level"],
        "remote": q["remote"],
        "casters": q["count"],
        "seconds": q["elapsed"],
        "chance": q["imprint"]["stats"]["chance"],
        "duration": sorted({e["duration"] for e in events}),
        "cooldown": median(intervals),
        "cooldown_consistent": all(isclose(x, median(intervals)) for x in intervals),
        "first": events[0]["tick"],
        "applications": len(events),
        "overlap": sum(e["current"] > 0 for e in events),
        "frozen": sum(e["freeze"] > 0 for e in events),
        "stopped": q["stopped"],
        "peak": q["peak"],
        "gaps": q["gap"],
        "ticks": q["ticks"],
        "additive": all(isclose(e["current"] + e["duration"], e["after"]) for e in events),
    }


def requirements(team, rows):
    out = {}
    for machine in ("nudge", "blast"):
        fields = {}
        for r in rows:
            if r["machine"] != machine:
                continue
            k = r["symbol"]
            count = team["pairs"][k]
            steps = count / r["rate"] if r["rate"] else None
            fields[k] = {
                "pairs": count,
                "attempts": steps,
                "w41_gold": None if steps is None else steps * r["gold"],
            }
        full = all(v["attempts"] is not None for v in fields.values())
        out[machine] = {
            "by_symbol": fields,
            "attempts": sum(v["attempts"] for v in fields.values()) if full else None,
            "w41_gold": sum(v["w41_gold"] for v in fields.values()) if full else None,
        }
    return out


def normalized(panels, catalog):
    require(
        set(panels["pulses"])
        == {"four", "frozen"} | {f"{w}/{lv}" for w in (581, 1000, 1005) for lv in (1, 5)},
        "Missing pulse arm",
    )
    require(
        set(panels["funding"]) == {f"{m}/{s}" for m in ("blast", "nudge") for s in "ADW"},
        "Missing funded attempts",
    )
    measured = {key: timings(q) for key, q in panels["pulses"].items()}
    team = balance.cost(panels["spread"], catalog)
    waves = balance.route_rows(panels["spread"])
    require(len(waves) == 1 and waves[0]["wave"] == 581 and not waves[0]["incoming"], "Wrong bootstrap")
    funding = [funded(k, v) for k, v in sorted(panels["funding"].items())]
    checks = {}
    for key, r in measured.items():
        checks[key + " duration"] = r["duration"] == ([1] if r["wave"] == 1000 else [2])
        checks[key + " cooldown"] = r["cooldown_consistent"] and isclose(
            r["cooldown"], 7 if r["level"] == 1 else 6
        )
        checks[key + " accumulation"] = r["additive"] and r["chance"] == 0.12
    checks["overlap"] = measured["frozen"]["overlap"] > 0 and measured["frozen"]["frozen"] > 0
    checks["spend"] = all(r["gold"] == (450 if r["machine"] == "blast" else 300) for r in funding)
    checks["recipe"] = team["prisms"] == 5 and team["supply"].get("W/legendary") == 7
    changes = [k for k, ok in checks.items() if not ok]
    return {
        "training": team,
        "waves": {"spread": waves},
        "pulses": measured,
        "funding": funding,
        "requirements": requirements(team, funding),
        "audit": {"checks": len(checks), "changed": len(changes), "review": changes},
    }


def table(path, rows):
    keys = [
        "machine",
        "symbol",
        "trials",
        "marked",
        "marked_success",
        "unmarked_success",
        "successes",
        "rate",
        "guaranteed",
        "natural_extra",
        "gold",
        "w40_setup_gold",
        "forced_per_1000_gold",
    ]
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def guide(meta, data):
    w = data["waves"]["spread"][0]
    t = data["training"]
    lines = [
        f"# Stage 1 tactics · Steam build {meta['steam_build']}",
        "",
        "## One bootstrap wave",
        "",
        (
            f"Supplied {t['grants']} rank-one units including {t['prisms']} Prisms and gear worth {t['list_price']} Essence. "
            f"W581 from zero followers, {w['outcome']} after {w['seconds']:.2f} battle seconds. "
            f"Base HP {w['entry']} → {w['hp']}. Ally hurts {w['hits']}. Followers retained {len(w['outgoing'])}. "
            "Training uses the game's transfers and promotions. Equipment and summons are granted. "
            "This is one wave, with no observation of prior or later waves."
        ),
        "",
        "## Earthquake",
        "",
        (
            "Controlled contact with supplied HP on allies. One remote witness at W581. Other waves measure the struck enemy. "
            "Gaps count updates without stun or time stop after the first pulse. Four and frozen have four L1 casters. "
            "Frozen also has three Timeless L5 sources."
        ),
        "",
        "| Test | Duration added (s) | Cooldown (s) | Pulses | During stop | Peak (s) | Gap updates |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for k, q in data["pulses"].items():
        lines.append(
            f"| {k} | {q['duration']} | {q['cooldown']:.2f} | {q['applications']} | {q['frozen']} | {q['peak']:.2f} | {q['gaps']} |"
        )
    lines.extend(
        [
            "",
            "## Paid target attempts",
            "",
            (
                "Each detached fixture supplies eight cores, access to the favorite, a donor and a W40 settlement with 500 gold. "
                "Nudge targets the first W41 spin after a separate 200-gold W40 setup. Blast targets the second W41 spin. "
                "Every board counts, even without a usable Blast. Each success delivered two guaranteed target Prisms. "
                "Other spin rewards do not count here. Machine plans differ in core set, assist and timing."
            ),
            "",
            "| Plan | Target | Marked | Pairs / attempts | Rate | W41 gold per attempt | Forced units / 1,000 W41 gold |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in data["funding"]:
        lines.append(
            f"| {r['machine']} | {r['symbol']} | {r['marked']} | {r['successes']} / {r['trials']} | "
            f"{r['rate']:.3%} | {r['gold']:.0f} | {r['forced_per_1000_gold']:.3f} |"
        )
    lines.extend(
        [
            "",
            (
                "The mark is an active Spore. The Wilson intervals in funding.json are indicative only. "
                "requirements.json divides required pairs by observed rates under repeated identical conditions. "
                "It omits other grants, changing cores and the cost of readying donors or the prior W40 setup. "
                "It cannot predict the wave when a team will be ready."
            ),
            "",
        ]
    )
    return "\n".join(lines)
