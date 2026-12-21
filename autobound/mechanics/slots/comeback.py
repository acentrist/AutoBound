"""Comeback Lever, fixed cell order and Essence at reveal vs delivery."""
from collections import Counter
from itertools import combinations, product

from autobound.mechanics import rules
from autobound.mechanics.slots.study import interval

CODES = ("WASMDHAWM", "WWAAMWHDW", "WWAAWWWAA", "WWWWAWAWA", "WWWWWAAWA", "WWWWWWAWA", "WWWWWWWAA",
         "WWWWWWWWA", "WWWWWWWAW", "WWWWWWWWW", "WJJJJJJJJ", "JJJJJJJJJ", "WAWASMWHD", "WAWMWASWD",
         "WASMDHAJM", "WWAWJSMHD", "WWAJSMHJD", "WJAJSMHDJ", "WWAWSWMJH")
ACTIONS = ("cash", "free", "poor", "bloodline", "joker", "both")


def board(code):
    if not isinstance(code, str) or len(code) != 9 or set(code)-set("WASMDHJ"):
        raise ValueError("Invalid Stage 1 grid")
    return code


def apply_cells(code, cells):
    """Use the actual ordered coordinates, expressed as one-based row-major offsets."""
    grid, seen = list(board(code)), set()
    for i, sym in cells:
        if type(i) is not int or not 1 <= i <= 9 or i in seen or sym not in set("WASMDHJ"):
            raise ValueError("Unexpected fixed cell")
        seen.add(i)
        grid[i-1] = sym
    return "".join(grid)


def reveal_income(code, lines, echo_ready):
    """Only the initial revealed draw. Jackpot credit is paid separately."""
    if not 0 <= lines <= 8:
        raise ValueError("Unexpected number of lines")
    if lines:
        return 2 * int(lines >= 5)
    repeated = max(Counter(board(code).replace("J", "")).values(), default=0)
    return int(bool(echo_ready) and repeated >= 4)


def survival(code, target="W", joker=False):
    """Enumerate every distinct Bloodline layout for one known generated board.

    All placements are counted once. This is conditional sensitivity to fixed
    positions and does not assume that the game chooses layouts uniformly.
    """
    board(code)
    if target not in set("WASMDH"):
        raise ValueError("Bloodline needs an ordinary target")
    positions = tuple(range(1, 10))
    wins = totals = jackpots = lines = 0
    for fixed in combinations(positions, 3):
        for wild in (set(positions)-set(fixed)) if joker else (None,):
            changes = [(k, target) for k in fixed]
            if wild:
                changes.append((wild, "J"))
            after = apply_cells(code, changes)
            pay, jackpot = rules.evaluate(after)
            totals += 1
            wins += bool(pay)
            lines += len(pay)
            jackpots += jackpot
    return dict(layouts=totals, wins=wins, blanks=totals-wins, lines=lines, jackpots=jackpots)


def summary(records):
    # Do not pool the repeated four-seed wave/profile boundary controls.
    selected = [(i, row) for i, row in enumerate(records) if row["wave"]==41 and row["mode"]=="full"]
    out = {}
    for action in ACTIONS:
        for pending in (False, True):
            sample = [(i, r) for i, r in selected if r["kind"]==action and r["pending"]==pending]
            completed = [(i, r) for i, r in sample if r["allowed"]]
            generated = sum(bool(rules.evaluate(r["generated"])[0]) for _, r in completed)
            success = sum(bool(r["lines"]) for _, r in completed)
            erased = [i for i, r in completed if not r["lines"] and rules.evaluate(r["generated"])[0]]
            bonus = sum(r["count"] for _, r in completed)
            key = action + ("/pending" if pending else "/ordinary")
            out[key] = dict(action=action, pending=pending, n=len(sample), admitted=len(completed),
                            paid=sum(r["paid"] for _, r in completed), initial_wins=generated,
                            wins=interval(success, len(completed)) if completed else None,
                            erased=len(erased), first_erased=erased[0] if erased else None,
                            received=bonus, retained=sum(r["remaining"] for _, r in sample))
    return out


def validate(c, data):
    rows = data["draw_income"]
    configs = list(product(("base", "full"), (False, True), (False, True), CODES))
    c.check("draw_income", "panel", [(r["mode"], r["free"], r["echo"], r["code"]) for r in rows], configs)
    for i, row in enumerate(rows):
        before = 2 if row["mode"]=="full" else 0
        code = row["code"]
        lines, jackpot = rules.evaluate(code)
        c.check("draw_income", i, len(row["steps"]), 2)
        for j, s in enumerate(row["steps"]):
            reveal = before + reveal_income(code, len(lines), row["echo"] and not j)
            end = reveal + 2*jackpot
            c.fields("draw_income", f"{i}/{j}", s, dict(before=before, grid=code, paid=not row["free"],
                     revealed=reveal, settled=end, lines=len(lines), jackpot=jackpot))
            before = end

    rows = data["lever_test"]
    inputs = [(w, mode, k, p, n) for w in (1, 5, 41) for mode in ("base", "full")
              for k in ACTIONS for p in (False, True)
              for n in range(1, 513 if w==41 and mode=="full" else 5)]
    actual = [(r["wave"], r["mode"], r["kind"], r["pending"], r["seed"]) for r in rows]
    c.check("lever", "design", actual==inputs, True)
    for i, r in enumerate(rows):
        k, p = r["kind"], r["pending"]
        allowed = k!="poor"
        c.fields("lever", i, r, dict(price=100, allowed=allowed, remaining=p and not allowed,
                 armed=p if allowed else None, paid=(k!="free") if allowed else None,
                 special=p if allowed and k!="free" else None))
        if not allowed:
            c.check("lever", f"{i}/refused", any(t in r for t in ("code", "generated", "fixed", "count")), False)
            continue
        fixed = ["W"]*3 if k in ("bloodline", "both") else []
        if k in ("joker", "both"):
            fixed.append("J")
        c.check("lever", f"{i}/targets", [v[1] for v in r["fixed"]], fixed)
        prepared = apply_cells(r["generated"], r["fixed"])
        wins = len(rules.evaluate(prepared)[0])
        c.fields("lever", i, r, dict(prepared=prepared, code=prepared, lines=wins, count=wins))
        if p:
            c.check("lever", f"{i}/first", bool(rules.evaluate(r["generated"])[0]), True)
            if k not in ("bloodline", "both"):
                c.check("lever", f"{i}/last", wins>0, True)
    for name, rec in data["lever_rates"].items():
        c.check("lever", name+"/size", rec["n"], 512)
        if rec["pending"]:
            c.check("lever", name+"/initial", rec["initial_wins"], rec["admitted"])
            c.check("lever", name+"/retained", rec["retained"], rec["n"]-rec["admitted"])
            c.check("lever", name+"/erased", rec["erased"], rec["admitted"]-(rec["wins"] or {}).get("count", 0))


ECHO_CODES = ("DSWSDWSHS", "WASMDHAWM", "WWAAMWHDW", "WWWAMDHAS", "WAWASMWHD", "WAWMWASWD")
LAST_CODES = ("DHAMAHHHH", "WWAAMWHDW", "WASMDHAWM")


def echo_ready(code):
    """An initial blank with four ordinary copies. Joker does not supply a missing copy."""
    lines, _ = rules.evaluate(board(code))
    return not lines and reveal_income(code, 0, True) == 1


def delayed_echo(code, paid, assisted, selected, used=False):
    """An outstanding paid blank can still be settled after a hand grants Echo Mirror."""
    return int(paid and not assisted and selected and not used and echo_ready(code))


def echo_design():
    for col, kind, free, ending, code, second in product(
            range(-1, 4), ("never", "immediate", "late"), (True, False), ("cash", "free", "entry", "poor"),
            ECHO_CODES, LAST_CODES):
        if col == 0 and (ending in {"cash", "free"} or second == LAST_CODES[0]) or (
                col != 0 and ending in {"cash", "entry"} and second == LAST_CODES[0]):
            yield col, kind, free, ending, code, second


def validate_echo(c, rows):
    fields = ("col", "kind", "free", "ending", "code", "last")
    c.check("echo_late", "design", list(echo_design()) == [tuple(r[k] for k in fields) for r in rows], True)
    for i, r in enumerate(rows):
        col, kind, free, ending, code, last = [r[k] for k in fields]
        now = kind == "immediate"
        balance = 2 + int(now and echo_ready(code))
        c.fields("echo_late", i, r, dict(selected=balance, check=balance))
        c.fields("echo_late", f"{i}/first", r["first"], dict(
            draw=code, before=2, admit=2, shown=balance, after=balance, lines=len(rules.evaluate(code)[0]), start=True))
        if col:
            can = col > 0 or code.count(r["target"]) >= 2
            c.check("echo_late", f"{i}/enabled", r.get("ready"), can)
            c.check("echo_late", f"{i}/used", "reel" in r, can)
        if r.get("used"):
            c.fields("echo_late", f"{i}/reel", r["reel"], dict(initial=balance, after=balance))
        late = delayed_echo(code, not free, r.get("used"), kind == "late")
        allowed = ending != "poor"
        if ending != "entry":
            b = r["second"]
            admit = balance + late*allowed
            c.fields("echo_late", f"{i}/second", b, dict(start=allowed, before=balance, admit=admit))
            if allowed:
                balance = admit + int(kind != "never" and admit == 2 and echo_ready(last))
                c.fields("echo_late", f"{i}/reveal", b, dict(draw=last, lines=len(rules.evaluate(last)[0]),
                         shown=balance, after=balance))
        c.check("echo_late", f"{i}/final", r["final"], balance)
        if ending in {"entry", "poor"}:
            c.fields("echo_late", f"{i}/entry", r, dict(enter=True, battle=balance+late))
