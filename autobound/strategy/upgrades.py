"""Follow individual recruited units through two actual imprint upgrades."""

import csv
from math import isclose

from autobound.catalog.analyze import require
from autobound.strategy import balance

DERIVED = {"training", "cohorts", "transfers", "audit"}


def levels(d):
    return {v["id"]: v["level"] for v in d["imprints"]}


def normalized(q, catalog):
    require(set(q) == {"control", "increase"}, "Missing upgrade control")
    training = balance.cost(q["control"], catalog)
    rows, transfers, checks = [], [], {}
    for arm in ("control", "increase"):
        run = q[arm]
        active = arm == "increase"
        require(
            run["apply"] == active
            and training == balance.cost(run, catalog)
            and len(run["contacts"]) == 3
            and len(run["grants"]) == 2 * active,
            "Bad upgrade inputs",
        )
        existing = {}
        previous = None
        for idx, event in enumerate(run["contacts"]):
            wave = 1197 + idx
            receipt = event["after"]
            require(
                event["wave"] == wave
                and event["ready"]
                and event["seed"] == 414 + idx
                and receipt["paid"] == training["paid"],
                "Unexpected contact",
            )
            state = receipt["shadows"]
            require(len(state) == idx + 1 and existing.keys() <= state.keys(), "Lost cohort")
            level = 3 + (idx if active else 0)
            rank = levels(receipt["main"])
            require(
                rank["overlord"] == level and rank["majesty"] == level - 2, "Unexpected active imprints"
            )
            if previous:
                require(receipt["main"] == previous, "Owner changed between grants")
            for k, old in existing.items():
                live = event["entry"][str(old["index"])]
                require(
                    live["isShadowMinion"] and live["kind"] == old["kind"], "Missing shadow at admission"
                )
                checks[f"{arm} W{wave} held {k}"] = state[k] == old and (
                    isclose(live["dmg"], old["stats"]["atk"]) and live["maxhp"] == old["stats"]["hp"]
                )
            (key,) = state.keys() - existing.keys()
            new = state[key]
            base = new["base"]["atk"]
            multiplier = catalog["imprints"]["overlord"]["levels"][level - 1]["stats"]["pwrMul"]
            require(
                base == event["enemy"]["_baseDmg"] and new["kind"] == event["enemy"]["kind"],
                "Wrong enemy attack source",
            )
            rows.append(
                {
                    "arm": arm,
                    "wave": wave,
                    "level": level,
                    "new_id": key,
                    "kind": new["kind"],
                    "base": base,
                    "multiplier": multiplier,
                    "attack": new["stats"]["atk"],
                    "hp": new["stats"]["hp"],
                    "trait": new.get("trait"),
                    "kept": len(existing),
                }
            )
            # Traits can modify the displayed values after the follower bonus.
            if new.get("trait") not in {"01", "28"}:
                checks[f"{arm} W{wave} new attack"] = abs(new["stats"]["atk"] - base * multiplier) <= 1
            existing = state
            previous = receipt["main"]
            if active and idx < 2:
                for k, sym, sig in (("duelist", "D", "overlord"), ("warrior", "W", "majesty")):
                    action = run["grants"][idx][k]
                    step = action["steps"][0]
                    after = action["after"]["main"]
                    require(
                        step["before"] == previous
                        and step["tag"] == sig
                        and step["victim"]["symbol"] == sym
                        and step["victim"]["grade"] == "prism"
                        and step["action"] == "upgradeLevel"
                        and levels(after)[sig] == levels(previous)[sig] + 1,
                        "Unexplained upgrade",
                    )
                    checks[f"After W{wave} {sig}"] = action["after"]["shadows"] == existing
                    transfers.append(
                        {
                            "after_wave": wave,
                            "symbol": sym,
                            "signature": sig,
                            "level": levels(after)[sig],
                            "receiver_level": after["level"],
                            "choices": after["chosen"],
                        }
                    )
                    previous = after
    changes = [k for k, ok in checks.items() if not ok]
    return {
        "training": training,
        "cohorts": rows,
        "transfers": transfers,
        "audit": {"checks": len(checks), "changed": len(changes), "review": changes},
    }


def table(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def guide(meta, d):
    lines = [
        f"# Overlord upgrades · Steam build {meta['steam_build']}",
        "",
        (
            "Forced recruitment contacts with one target at 1 HP. Between contacts, the increase arm "
            "receives a Prism Duelist and Warrior through ordinary transfers. The first pair is available "
            "from the surplus of four targeted X2 jackpots. The second pair is extra. "
            "Each new contact checks the identity, attack and max HP of older shadows at entry. "
            "Differences in random traits can alter new recruits across arms. Read audit.json for the "
            "within-unit comparisons. These contacts are excluded from wave results."
        ),
        "",
        "| Arm | Source | Overlord | Previous followers | Base attack | New attack | Trait |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for e in d["cohorts"]:
        lines.append(
            f"| {e['arm']} | {e['wave']} | {e['level']} | {e['kept']} | {e['base']:,} | "
            f"{e['attack']:,} | {e['trait']} |"
        )
    return "\n".join(lines + ["", "See transfers.json for the level changes and choices.", ""])
