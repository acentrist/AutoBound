"""Measure when late training changes imprints, and what levels still buy."""
from __future__ import annotations

from statistics import median

from autobound.core.records import require


def marks(unit):
    return sorted((m["id"], m["level"]) for m in unit.get("imprints", ()))


def measure(record, row):
    """Use actual transfers and the active fighter observed at battle entry."""
    require(record["wave"] == row["wave"], "Training rows out of order")
    owner = row.get("seraph")
    bodies = [x for x in record["fighters"] if owner is not None and x["id"] == owner]
    require(len(bodies) == int(owner is not None), "Ambiguous Seraph at admission")
    actor = bodies[0] if bodies else {}
    training = [x for x in record["steps"] if x["kind"] == "intake"]
    changed = total = seraph = 0
    for step in training:
        a, b = step["before"], step["after"]
        gain = b["level"]-a["level"]
        require(a["id"] == b["id"] and gain >= 0, "Invalid transfer history")
        changed += marks(a) != marks(b)
        total += gain
        if a["id"] == owner:
            seraph += gain
    hp = sum(x["hp"] for x in record.get("combat", {}).get("foes", ()))
    return dict(intakes=len(training), changed=changed, levels=total, leader_gain=seraph,
                sampled_hp=hp,
                period=actor.get("atkPeriod"), max_hp=actor.get("maxhp"))


class Training:
    """Join the second read of the selected archive to already checked combat rows."""
    def __init__(self, rows):
        self.rows = rows
        self.values = []

    def observe(self, stream):
        for record in stream:
            i = len(self.values)
            require(i < len(self.rows), "Excess training record")
            self.values.append(measure(record, self.rows[i]))
            yield record
        require(len(self.values) == len(self.rows), "Incomplete training log")

    def windows(self):
        require(len(self.values) == len(self.rows), "Incomplete training log")
        return [self.group(start, start+100) for start in range(0, len(self.rows), 100)]

    def group(self, start, stop):
        rows, inputs = self.rows[start:stop], self.values[start:stop]
        require(rows and len(rows) == len(inputs), "Missing training inputs")
        require(rows[0]["wave"] == start+1 and rows[-1]["wave"] == start+len(rows),
                "Non-contiguous training data")
        gates = [x for x in rows if x["encounter"] == "gatekeeper" and x["win"] and x["observed"]]
        ordinary = [(x, y["sampled_hp"]) for x, y in zip(rows, inputs) if x["encounter"] == "ordinary"
                    and x["win"] and x["observed"] and x["damage"] and y["sampled_hp"] > 0]
        field = [x["fraction"] for x, _ in ordinary]
        coverage = [x["damage"]/hp for x, hp in ordinary]
        actual = [x["follower_damage"]/hp for x, hp in ordinary]
        latest = gates[-1] if gates else None
        last = rows[-1]
        return dict(start=start+1, end=last["wave"], waves=len(rows),
                    spins=sum(x["spins"] for x in rows),
                    intakes=sum(x["intakes"] for x in inputs),
                    changes=sum(x["changed"] for x in inputs),
                    levels=sum(x["levels"] for x in inputs),
                    seraph_gain=sum(x["leader_gain"] for x in inputs),
                    seraph_id=last["seraph"], seraph_level=last["seraph_level"],
                    period=inputs[-1]["period"], max_hp=inputs[-1]["max_hp"],
                    seraph_kills=sum(x["seraph_kills"] for x in rows),
                    persistent=sum(x["persistent"] for x in rows),
                    replacements=sum(x["turnover"] for x in rows),
                    ordinary_samples=len(field), ordinary_median=median(field) if field else None,
                    recorded_to_hp=median(coverage) if coverage else None,
                    follower_to_hp=median(actual) if actual else None,
                    gate=latest["wave"] if latest else None, gate_share=latest["fraction"] if latest else None,
                    gate_duration=latest["duration"] if latest else None,
                    hp_lost=sum(x["lost"] for x in rows), shields=sum(x["shield"] for x in rows),
                    wins=sum(x["win"] for x in rows))

    def tail(self):
        start = max((i+1 for i, item in enumerate(self.values) if item["changed"]), default=0)
        if not start or start == len(self.values):
            return None
        return self.group(start, len(self.rows))


def present(windows, tail, table):
    def share(x):
        return f"{100*x:.4f}%" if x is not None else None

    lines = ["", "## What later training changed", "",
             "These windows follow the same uninterrupted start. A transfer counts as an imprint change "
             "when a mark or its level changes on the recipient. An automatic conversion at the cap can "
             "still give levels. The period column shows Seraph's observed attack interval at the last "
             "admission in each window, before any change during combat.", ""]
    lines.extend(table(["Waves", "Spins", "Transfers", "Imprint changes", "Seraph LV", "Period (s)",
                        "New follower IDs at exit", "Ordinary share", "Logged / HP", "Latest gate", "Gate share"],
                       [[f"{x['start']}–{x['end']}", x["spins"], x["intakes"], x["changes"], x["seraph_level"],
                         f"{x['period']:.5f}" if x["period"] else None, x["persistent"],
                         share(x["ordinary_median"]), share(x["recorded_to_hp"]),
                         x["gate"], share(x["gate_share"])] for x in windows]))
    lines += ["", "Damage is clipped at remaining target HP. Ordinary share is the median fraction of "
              "logged damage from followers on ordinary wins with positive recorded damage. Logged / HP "
              "compares all recorded damage with the sum of observed enemy maximum HP on those waves. "
              "For example, a finishing effect can leave part of the HP loss outside the hit log. "
              "No actor is credited with the difference. The gate column uses the last won "
              "gatekeeper in that window. New IDs count followers present at exit but absent before "
              "admission. [All windows](training.csv) include level gains, kills, turnover, HP and shields."]
    if tail:
        lines += ["", f"The last recorded imprint change was at W{tail['start']-1}. From W{tail['start']} "
                  f"through W{tail['end']}, {tail['intakes']:,} more transfers gave {tail['levels']:,} levels "
                  f"across all recipients, including {tail['seraph_gain']:,} on the admitted Seraph. "
                  "These observations do not establish survival or recruitment rates with fewer spins."]
    return lines
