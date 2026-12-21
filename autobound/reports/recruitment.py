"""Trace the first recruitment order and the actual destinations of Legendary W."""

from itertools import groupby

from autobound.campaign.expedition import crest


def archer(u):
    return (
        u.get("symbol") == "A"
        and u.get("grade") in {"advanced", "rare"}
        and not u.get("follower")
    )


def markers(row):
    archers = [x for x in row["field"] if archer(x)]
    stamps = [
        x
        for x in row["steps"]
        if x.get("kind") == "intake" and x.get("tag") == "earthquake"
    ]
    return {
        "archers": len(archers),
        "stun_archers": sum(bool(crest(x, "earthquake")) for x in archers),
        "control_archers": sum(
            bool(crest(x, "earthquake") and crest(x, "blind")) for x in archers
        ),
        "stun_spent": len(stamps),
        "stun_to_archer": sum(archer(x["before"]) for x in stamps),
        "stun_to_seraph": sum(x["before"].get("owner") == "A09" for x in stamps),
        "stun_capped": sum(crest(x["before"], "earthquake") == 5 for x in stamps),
        "stun_new_archer": sum(
            archer(x["before"])
            and not crest(x["before"], "earthquake")
            and bool(crest(x["after"], "earthquake"))
            for x in stamps
        ),
    }


def row(path, limit=151):
    waves = path.rows[:limit]

    def first(fn):
        return next((x["wave"] for x in waves if fn(x)), None)

    # Count through recruitment, since preparation precedes that battle.
    w = first(lambda x: x["recruits"])
    perfect = len(waves) == 151 and all(x["win"] and not x["lost"] for x in waves)
    end = waves[-1] if waves else {}
    gap = next((name for name, met in (
        ("loss or damage", not any(not x["win"] or x["lost"] for x in waves)),
        ("incomplete", len(waves) == 151),
        ("Seraph", end.get("seraph")),
        ("Overlord", end.get("overlord")),
        ("recruit", w),
        ("four followers", end.get("followers") == 4),
        ("four dual archers", end.get("control_archers", 0) >= 4),
    ) if not met), None)
    before = waves[:w]
    groups = [
        (task, len(list(seq))) for task, seq in groupby(before, key=lambda x: x["task"])
    ]
    waiting = [x for x in before if x["task"] == "earthquake"]
    fields = (
        "stun_spent",
        "stun_to_archer",
        "stun_new_archer",
        "stun_to_seraph",
        "stun_capped",
    )
    return {
        "attempt": path.id,
        "policy": path.cfg["policy"],
        "label": path.cfg["label"],
        "goal": path.cfg["waves"],
        "through": len(waves),
        "perfect_151": perfect,
        "joint_151": perfect and end["followers"] == 4 and end["control_archers"] >= 4,
        "first_gap": gap,
        "battle_seconds": round(sum(x.get("duration", 0) for x in waves), 3),
        "combat_wall_seconds": round(sum(x.get("combat", 0) for x in waves), 3),
        "first_four_followers": first(lambda x: x["followers"] == 4),
        "first_joint_formation": first(lambda x: x["followers"] == 4 and x["control_archers"] >= 4),
        "first_problem": first(lambda x: not x["win"] or x["lost"]),
        "seraph": first(lambda x: x["seraph"]),
        "first_D_order": first(lambda x: x["target"] == "D"),
        "overlord": first(lambda x: x["overlord"]),
        "first_recruit": w,
        "four_archers_with_earthquake": first(lambda x: x["stun_archers"] >= 4),
        "four_archers_with_both": first(lambda x: x["control_archers"] >= 4),
        "end_dual_archers": waves[-1]["control_archers"] if waves else None,
        "end_followers": waves[-1]["followers"] if waves else None,
        "wait_for_earthquake": len(waiting),
        "longest_wait": max(
            (n for task, n in groups if task == "earthquake"), default=0
        ),
        "switches_before_recruit": max(0, len(groups) - 1),
        **{k: sum(x[k] for x in before) for k in fields},
    }


def panel(groups, table):
    lines = []
    for panel in groups:
        if panel["schedule"] not in {"opening", "vanguard", "pivot", "validation"}:
            continue
        for group in panel["groups"]:
            starts = group["attempts"]
            clean = [x for x in starts if x["clean"]]
            recruits = [x for x in clean if x["first_recruit"]]
            lines.append(
                [
                    group["policy"],
                    len(starts),
                    len(clean),
                    len(recruits),
                    sum(x["end_followers"] == 4 for x in recruits),
                    sum(x["end_dual_archers"] >= 4 for x in recruits),
                    sum(x["joint_151"] for x in clean),
                    sum(
                        x["wait_for_earthquake"]
                        for x in clean
                        if not x["first_recruit"]
                    ),
                    sum(x["stun_capped"] for x in clean if not x["first_recruit"]),
                ]
            )
    if not lines:
        return []
    return [
        "## Was the transition under way by W151?",
        "",
        (
            "Read across from clean W151 starts to those with at least one recruit. The two formation columns "
            "are separate counts within those recruiting starts at W151. Count Advanced or Rare archers who hold Blind and "
            "Earthquake. **Both at W151** requires both targets on the same clean start. "
            "The last two columns cover only the clean starts with **no recruit**. They total waves "
            "targeting Earthquake and Legendary W intakes to any holder who already had Earthquake 5."
        ),
        "",
        *table(
            [
                "Policy",
                "Started",
                "Clean",
                "Clean + recruit",
                "Four followers",
                "4+ archers with both",
                "Both at W151",
                "Waiting waves",
                "Capped intakes",
            ],
            lines,
        ),
        "",
        (
            "A capped transfer still adds levels. Waiting for a mark is different from spending a scarce donor "
            "on an already capped fighter. See [the allocation audit](recruitment.csv) for the first D order, "
            "Overlord, actual recruitment, recipients and remaining followers in each attempt. "
            "W151 cannot determine long-term survival."
        ),
        "",
    ]
