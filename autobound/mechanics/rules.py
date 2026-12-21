"""Numeric and discrete rules independently checked against the Slotbound Lua queries.

These model isolated queries on Stage 1. They do not simulate the full game.
No runtime dependency outside Python's standard library.
"""
from __future__ import annotations

from itertools import permutations
from math import fsum, perm, prod, sqrt


def growth(absorbs: int) -> dict[str, float]:
    """Input to getAbsorbLvMultipliers is a count, distinct from a unit's level."""
    n = max(absorbs, 0)
    full = min(n, 29)
    general = full + max(n - 29, 0) * 0.5
    speed = full + min(max(n - 29, 0), 170) * 0.5 + max(n - 199, 0) * 0.1
    return dict(hp=1 + 0.015 * general, atk=1 + 0.010 * general, aspd=1 + 0.005 * speed)


def power(hp: float, attack: float, rate: float) -> dict[str, float]:
    """Attack rate in actions per second. Only nonnegative inputs were measured."""
    if min(hp, attack, rate) < 0:
        raise ValueError("Negative stat outside measured domain")
    effective_rate = rate / (1 + 0.08 * rate)
    dps = attack * effective_rate
    h, a, r = hp / 70, attack / 9, effective_rate / 1.5
    return dict(h=h, a=a, r=r, dps=dps, simple=sqrt(hp * dps),
                power=100 * h**0.6 * a**0.7 * r**1.1)


def blast_predict(code, rise, row, extra, mirror, default="H"):
    """Survivors keep vertical order. A revealed symbol is nearest them."""
    if len(code) != 9 or row not in (None, 1, 2, 3):
        raise ValueError("Need a 3 by 3 board and an optional row")
    cells = {i for i, sym in enumerate(code)
             if sym != "J" and (i//3+1 == row if row else sym == "W")}
    if 1 <= extra <= 9 and code[extra-1] != "J":
        cells.add(extra-1)
    focus = code[(row-1)*3:row*3].replace("J", "")[0] if row else "W"
    targets = {f"{i//3+1}:{i%3+1}": True for i in cells}
    board = ["?"]*9
    for col in range(3):
        locked = [code[i] for i in range(col, 9, 3) if i not in cells]
        incoming = [default]*(3-len(locked))
        if incoming and str(col+1) in mirror:
            incoming[0 if rise else -1] = mirror[str(col+1)]
        board[col::3] = locked+incoming if rise else incoming+locked
    return "".join(board), targets, focus


def overtime(wave, seconds, *, endless=True, battle=True):
    """Input is the in-battle accumulator, measured in game seconds."""
    applies = bool(endless and battle and wave > 30)
    elapsed = max(0, seconds-60) if applies else 0
    multiplier = min(1e9, 1.06**min(356, elapsed))
    return dict(app=applies, active=elapsed > 0, elapsed=elapsed, mul=multiplier,
                heal=.5 if elapsed > 0 else 1., unramped=100/multiplier)


def progress(current, capacity):
    """Count registered spawns. Include fully depleted enemies until the list resets."""
    if len(current) != len(capacity) or any(x <= 0 for x in capacity):
        raise ValueError("Require a positive max HP per spawn")
    if not current:
        return 0
    damage = fsum(max(0, m-max(0, hp)) for hp, m in zip(current, capacity))
    return min(99, int(100*damage/fsum(capacity)))


def threat(w, kinds, enemies):
    """Threat preview uses baseline definitions before Endless stat scaling."""
    units = [enemies[k] for k in kinds]
    boss = w % 10 == 0
    judge = w % 10 == 5
    return dict(waveId=w, kind="boss" if boss else "judgement" if judge else "wave",
                skillMul=1.4 if boss else 1.2 if judge else 1, missing=0,
                nextJ=10*((w+5)//10)+5, nextS=5*(w//5+1),
                hpSum=sum(v["maxhp"] for v in units),
                dpsSum=fsum(v["dmg"]/v["atkPeriod"] for v in units),
                totalPwr=fsum(v["powerPreview"] for v in units))


def wave(w: int, tribes: list[str], endless: dict) -> dict:
    """Conditional on actual wave tribes. Selection of doors is outside the formula."""
    if not isinstance(w, int) or w < 1:
        raise ValueError("Expected a positive integer wave")
    if len(tribes) != len(set(tribes)):
        raise ValueError("Pass the distinct wave tribes returned by waveTribes")
    traits = [endless["TRIBE_TRAITS"][name] for name in tribes]

    def bonus(key):
        return sum(t.get(key, 0) for t in traits)

    n = max(0, w - 30)
    ease = 1 - min(10, n) * 0.005
    weight = 1.0 if w == 30 else 1 + min(20, max(w - 20, 0)) * 0.035
    hp = 1.036**n * ease * (1 + bonus("hp"))
    attack = 1.018**n * ease * (1 + bonus("atk"))
    gate = w >= 100 and w % 50 == 0
    boss_source = 30 if gate else 10 * (1 + (w // 10 - 1) % 3)
    boss = w > 30 and w % 10 == 0
    boss_weight = 3.6 / endless["BOSS_MEASURED"][0][str(boss_source)] if boss else 1.0
    income = 6 * (w // 5) if w <= 30 else 20 * (1 + bonus("originite"))
    return dict(
        door=w >= 40 and w % 10 == 0, gatekeeper=gate, depth=max(0, (w - 31) // 10),
        eliteCount=sum(w >= v for v in (41, 61, 91, 131)),
        eliteKinds=1 + sum(w >= v for v in (81, 121, 161)),
        bossStep=sum(w >= v for v in (100, 130, 160, 190, 220, 250, 300)),
        bossWeight=boss_weight, weight=weight, enemyHp=weight * hp, enemyAttack=weight * attack,
        strengthHp=hp, strengthAttack=attack * (1 + bonus("aspd")),
        strength=sqrt(hp * attack * (1 + bonus("aspd"))),
        poison=1.036 ** -max(w - 150, 0), originite=income, originiteBonus=bonus("originite"),
    )


def depth(d: int) -> dict:
    index = max(d, 1)
    return dict(first=31 + 10 * index, last=40 + 10 * index, gold=900 + 300 * index,
                essence=6 + 2 * index, picks=1 + int(d >= 5), ease=1 - 0.005 * min(10, d))


LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 4, 8),
         (2, 4, 6), (0, 3, 6), (1, 4, 7), (2, 5, 8))


def evaluate(grid) -> tuple[dict[int, str], bool]:
    """Flat row-major input. Return one-based line numbers and the grid jackpot flag."""
    if len(grid) != 9:
        raise ValueError("Expected nine cells")
    wins = {}
    for i, cells in enumerate(LINES, 1):
        symbols = {grid[k] for k in cells} - {"J", "Joker"}
        if len(symbols) <= 1:
            wins[i] = next(iter(symbols), "Joker")
    return wins, len(set(grid) - {"J", "Joker"}) <= 1


def nudge(grid: str, col: int, direction: int, cycle: bool, incoming="S") -> str:
    """One-based column. Positive motion is down."""
    if col not in (1, 2, 3) or direction not in (-1, 1):
        raise ValueError("Invalid column or direction")
    cells = list(grid)
    old = cells[col-1::3]
    if direction == 1:
        new = [old[-1] if cycle else incoming, *old[:-1]]
    else:
        new = [*old[1:], old[0] if cycle else incoming]
    cells[col-1::3] = new
    return "".join(cells)


def blast(grid: str, target: str, rise: bool, incoming="S") -> str:
    """Plain same-symbol removal, stable compaction and a constant refill."""
    # planBlast accepts a forced target even if the UI cannot select it.
    if len(target) != 1:
        raise ValueError("Expected one symbol")
    cells = list(grid)
    for col in range(3):
        keep = [s for s in cells[col::3] if s != target]
        fill = [incoming] * (3 - len(keep))
        cells[col::3] = keep + fill if rise else fill + keep
    return "".join(cells)


def correction(w: int, spin: int, losses: int, *, won=False, permanent=0, early_used=False) -> float:
    """Eligible Endless correction roll before checking for a legal replacement."""
    if min(losses, permanent) < 0 or spin < 1:
        raise ValueError("Expected nonnegative counters and a positive index")
    if w < 2:
        return 0
    if w == 2:
        rule = (0, 0, 0, 0.25, 0.60, 1)[min(losses, 5)]
    elif w == 3:
        rule = (0, 0, 0, 0, 0.20, 0.55, 1)[min(losses, 6)]
    else:
        rule = (0, 0, 0, 0, 0.15, 0.30, 0.50, 0.75, 1)[min(losses, 8)]
    if w in (2, 3) and (early_used or permanent >= w):
        rule = 0
    by_round = 0.7 if w <= 5 else 0.2 if w == 7 else 0.45
    return max(rule, by_round if spin >= 3 and not won else 0)


def shape_mass(weights, joker, counts, wild):
    """Label mass of one canonical board with the given multiset of counts."""
    if sum(counts)+wild != 9 or len(counts) > 6 or any(n <= 0 for n in counts):
        raise ValueError("Invalid nine-cell partition")
    p = [v*(1-joker) for v in weights.values()]
    return joker**wild * fsum(prod(v**n for v, n in zip(assignment, counts))
                              for assignment in permutations(p, len(counts)))


def distribution(patterns: dict, weights: dict[str, float], joker: float = 0) -> dict:
    """Exact partition sum under an independent, identically distributed cell model.

    For one canonical board with k distinct ordinary symbols, every ordered
    injection of k different symbol labels contributes exactly once. Equal
    multiplicities must still be assigned in every order. Joker has its own mass.
    """
    if not 0 <= joker <= 1 or len(weights) != 6 or min(weights.values()) < 0:
        raise ValueError("Expected six symbol weights and a valid Joker probability")
    if abs(fsum(weights.values()) - 1) > 1e-12:
        raise ValueError("Ordinary weights must be normalized")
    lines = [0.0] * 9
    jackpot = 0.0
    boards = 0
    for shape in patterns["shapes"].values():
        counts = list(shape["counts"])
        if sum(counts) + shape["wild"] != 9 or len(shape["lines"]) != 9:
            raise ValueError("Invalid partition")
        mass = shape_mass(weights, joker, counts, shape["wild"])
        boards += sum(shape["lines"]) * perm(6, len(counts))
        for i, n in enumerate(shape["lines"]):
            lines[i] += mass * n
        jackpot += mass * shape["jackpots"]
    return dict(joker=joker, represented_boards=boards, lines=lines, jackpot=jackpot,
                any_win=fsum(lines[1:]), expected_lines=fsum(i * n for i, n in enumerate(lines)))

CONVERT = {"normal": 1, "advanced": 2, "rare": 3, "special": 3, "legendary": 5, "prism": 8}
BASE_GRADE = {"normal": 0.8, "advanced": 0.15, "rare": 0.045, "legendary": 0.004, "prism": 0.001}
SYMBOLS = ("W", "A", "S", "M", "H", "D")


def after_absorb(stats, start_level, end_level):
    """Use one rounding operation per accepted transfer. Levels are one-based."""
    from math import floor
    if end_level < start_level or start_level < 1:
        raise ValueError("Absorption levels must be positive and nondecreasing")
    a, b = growth(start_level - 1), growth(end_level - 1)
    now = {k: stats[k] * (b[k] / a[k]) for k in ("hp", "atk", "aspd")}
    now["hp"] = floor(now["hp"] + 0.5)
    return now


BULK_ORDER = ("normal", "advanced", "special", "rare", "legendary", "prism")


def bulk_order(units, selected=0):
    """Unit 1 is the receiving actor. Inputs are the tested synthetic positions."""
    a = units[0]
    def key(i):
        u = units[i-1]
        d = (u["x"]-a["x"])**2+(u["y"]-a["y"])**2
        return BULK_ORDER.index(u["grade"]), u["rank"], i != selected, d, u["index"]
    return sorted((i for i, u in enumerate(units, 1) if i != 1 and not u["absorbLocked"]), key=key)


def bulk_schedule(n, dt=1/60):
    """Fixed clock for the held action, excluding cancellation."""
    if not 0 < dt <= .28 or n < 0:
        raise ValueError("Use a nonnegative count and a time step up to 0.28 seconds")
    tick, step, wait = 0, .5, .45
    for i in range(1, n+1):
        while wait > 0:
            tick += 1
            wait -= dt
        wait += step
        step = max(.28, step*.92)
        yield dict(tick=tick, hold=dict(taken=i, wait=wait, step=step))


# Fixed extra levels for imprints the donor already holds. Conversion
# of the offered signature is a separate event with a different table.
INHERITED = dict(normal=0, advanced=1, rare=2, special=2, legendary=3, prism=4)


def inherit_value(held_levels=(), held_grades=None):
    levels = tuple(held_levels)
    grades = ("normal",)*len(levels) if held_grades is None else tuple(held_grades)
    if (len(grades) != len(levels) or len(levels) > 5 or
            any(type(n) is not int or not 1 <= n <= 5 for n in levels) or
            any(g not in INHERITED for g in grades)):
        raise ValueError("Invalid held imprints")
    return sum(levels) + sum(INHERITED[g] for g in grades)


def absorb_gain(level, held_levels=(), lunchbox=0, converted_grade=None, *, held_grades=None):
    """Net LV gain. Unspecified prior imprints are Normal. Include a conversion only once."""
    if (type(level) is not int or level < 1 or type(lunchbox) is not int or not 0 <= lunchbox <= 5
            or converted_grade is not None and converted_grade not in CONVERT):
        raise ValueError("Out-of-domain donor")
    inherited = inherit_value(held_levels, held_grades)
    return 1 + level // 3 + inherited + lunchbox + (CONVERT[converted_grade] if converted_grade else 0)


def payout(grid, line_mask=255, reverse=False):
    """A fresh jackpot claim with a specified subset of lines in the payout sequence."""
    wins, jackpot = evaluate(grid)
    parts = [(i, v) for i, v in wins.items() if line_mask & 2**(i-1)]
    if reverse:
        parts.reverse()
    award = jackpot and any(i <= 5 for i, v in parts)
    eligible = [n for n, (i, v) in enumerate(parts, 1) if v != "Joker"]
    return dict(award=award, prism=eligible[-1] if award and eligible else None)


def projected(weights, favorite=None, banned=None):
    """Apply Old Crown's percentage-point increase and optional ordinary-symbol exclusion."""
    out = dict(weights)
    if favorite in out:
        rest = 1 - out[favorite]
        if rest < 0.05:
            raise ValueError("Not enough mass for Old Crown")
        out = {s: p+0.05 if s == favorite else p*(rest-0.05)/rest for s, p in out.items()}
    if banned in out:
        out[banned] = 0
    mass = fsum(out.values())
    return {s: p / mass for s, p in out.items()}


def prepared_weights(weights, favorite=None, banned=None, spore=None, joker=0):
    """Ordinary weights while prepareSpin is active. Multiply by (1-joker) for a free cell."""
    before = projected(weights, favorite)
    if spore is not None:
        if spore not in before or not 0 <= joker < 1:
            raise ValueError("Expected an ordinary Spore symbol and a valid Joker chance")
        target = 0.40 / (1-joker) + 0.05*(spore == favorite)
        if target > 1 or before[spore] >= 1:
            raise ValueError("Spore target cannot be normalized")
        scale = (1-target)/(1-before[spore])
        before = {s: target if s == spore else p*scale for s, p in before.items()}
    return projected(before, banned=banned)


def gear_level(base, cap, kind, battle, training, peddler=False):
    """For a Stage 1 item with a defined gear level. Return effective level, granted levels and purchase cap."""
    if kind not in {"BATTLE", "TRAINING"} or not 1 <= base <= cap+1:
        raise ValueError("Unknown gear class or input level")
    steps = int(battle if kind == "BATTLE" else training)
    bonus = 0 if peddler else max(0, min(steps, cap+1-base))
    return dict(effective=base+bonus, bonus=bonus, maxed=base >= cap)


def core_delta(ids, spin):
    """Modifier differences during a six-paid-spin W41 fixture after a W absorption."""
    result = {}
    chance = 0.015 * ("13" in ids) + 0.02 * ("22" in ids)
    if chance:
        result["jokerChance"] = chance
    if spin == 1:
        if "11" in ids:
            result["priceDiscount"] = 0.5
        if "15" in ids:
            result.update(fixed=3, forced=["W"]*3)
        if "19" in ids:
            result["jokers"] = 1
    if spin % 5 == 0 and "23" in ids:
        result["golden"] = True
    if spin % 6 == 0 and "14" in ids:
        result["jokers"] = 1
    return result


def quest_field(quest, machine, field, value):
    """Only one input varies from a passing reference. This is not event dispatch."""
    c = quest["conditions"]
    bounds = {"units": ("units_min", 1), "rank1": ("rank1", 0), "rank2": ("rank2", 0),
              "coins": ("gold", 0), "familyCount": ("families", 0), "maxSame": ("same", 0),
              "hp": ("hp", 0), "recruits": ("recruits", 0)}
    if field in bounds:
        key, default = bounds[field]
        return value >= c.get(key, default)
    if field == "evenLV":
        return not c.get("odd") or value == 0
    if field == "top":
        return not c.get("relay") or bool(value)
    if field == "tiers":
        return value >= len(c.get("synergy", []))
    if field == "deaths":
        return value <= c.get("deaths", 10)
    zero = c.get("zero", [])
    if isinstance(zero, str):
        zero = [zero]
    return field not in [machine if s == "nudge" else s for s in zero] or value == 0


def grade_boost(rare_count, legendary_count, full, rare, tier, base=None):
    """Return effective rarity probabilities and active milestones before a spawn."""
    if min(rare_count, legendary_count) < 0 or tier not in range(4):
        raise ValueError("Invalid pity counter or research tier")
    p = dict(BASE_GRADE if base is None else base)
    r_start = 20 if full and rare else None
    l_start = 90-10*tier if full and tier else None
    r = min(0.4-p["rare"], max(rare_count-r_start+1, 0)*0.02) if r_start else 0
    l = max(legendary_count-l_start+1, 0)*0.005 if l_start else 0
    pool = p["normal"]+p["advanced"]
    if r+l > pool:
        scale = pool/(r+l)
        r, l = r*scale, l*scale
    delta = r+l
    p["advanced"] = max(0, p["advanced"]-max(0, delta-p["normal"]))
    p["normal"] = max(0, p["normal"]-delta)
    p["rare"] += r
    p["legendary"] += l
    return p, r_start, l_start


def shop_weights(wave: int):
    """I.weightsForWave on positive Stage 1 wave indices."""
    if wave < 1:
        raise ValueError("Use a positive wave")
    band = sum(wave >= n for n in (5, 11, 15, 21))
    values = [(85, 15, 0, 0), (70, 25, 5, 0), (62, 30, 8, 0), (52, 36, 11, 1), (45, 40, 13, 2)]
    return dict(zip("CURL", values[band]))


def correction_candidates(grid: str, weights: dict[str, float], protected=()) -> list[dict]:
    """One-based cells. A replacement must produce exactly one winning line."""
    if evaluate(grid)[0]:
        return []
    result = []
    for line, cells in enumerate(LINES, 1):
        for k in cells:
            if k+1 in protected:
                continue
            match = {grid[j] for j in cells if j != k}
            if len(match) != 1 or "J" in match:
                continue
            sym = next(iter(match))
            after = grid[:k]+sym+grid[k+1:]
            if len(evaluate(after)[0]) == 1:
                p = weights[sym]
                result.append(dict(line=line, cell=k+1, symbol=sym, after=after, weight=p/(1-p)))
    total = fsum(row["weight"] for row in result)
    for row in result:
        row["chance"] = row["weight"]/total
    return result
