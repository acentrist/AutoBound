"""Reconcile a fixed input clock with individual pauses measured during combat."""

import math

from autobound.core.records import digest
from autobound.workspace import source_file

INPUT = 1 / 60
ADVANCE = .95 / 60
SOURCE = "Clock/10_receipts.lua"
CREDIT_SOURCE = "Endurance/30_credits.lua"


def require(condition, message):
    if not condition:
        raise ValueError("Battle ledger: " + message)


def same(a, b):
    return math.isclose(a, b, abs_tol=1e-8, rel_tol=1e-10)


def control(files):
    """A legacy program cannot opt in by adding a clock field to a single wave."""

    marked = SOURCE in files
    policies = {s.split(":", 1)[0] for s in files.get("spec", "").split(",")}
    require(marked == bool(policies & {"vanguardpivot", "endurance"}), "unexpected timing source")
    if CREDIT_SOURCE in files:
        require(policies == {"endurance"} and files[CREDIT_SOURCE] == digest(source_file(CREDIT_SOURCE)),
                "unexpected credit observer")
    if marked:
        require(len(policies) == 1 and files.get("study") == "expedition",
                "mixed policies")
        if "endurance" in policies:
            from autobound.policy.policy_replay import LONG_POLICY
            for name in (*LONG_POLICY, "Endurance/20_adapter.lua"):
                require(files.get(name) == digest(source_file(name)), "changed long-run adapter")
        require(files[SOURCE] == digest(source_file(SOURCE)), "changed fixed-step observer")
        require("clock" not in files and not any(k.startswith(("Sprint/", "Tempo/")) for k in files),
                "experimental clock")
    return marked


def pause(block, size):
    frames = block.get("frames")
    require(isinstance(frames, list) and len(frames) == size, "missing pause samples")
    last = None
    for sample in frames:
        start, end = sample["before"], sample["after"]
        require(start > 0 and (last is None or same(last, start)), "unexplained stop")
        require(same(end, max(0, start-INPUT)), "pause timer did not count down")
        last = end
    require(same(last, 0), "incomplete pause")


def validate(row):
    """Require one original input per step and an explanation for each exception."""
    c = row["timing"].get("ledger")
    require(isinstance(c, dict), "missing ledger")
    require(c["input"] == INPUT and c["entry"] == 0 and c["ticks"] == row["ticks"] > 0,
            "input or initial state changed")
    require(0 <= c["maxError"] < 1e-9 and type(c["ordinary"]) is int,
            "unmeasured clock deviation")
    victory = row["event"]["victory"]
    position = normal = stopped = extra = 0
    elapsed = 0.0
    intervals = c["exceptions"]
    require(isinstance(intervals, list) or intervals == {}, "invalid intervals")
    for event in intervals:
        first, last = event["first"], event["last"]
        require(type(first) is int and type(last) is int and position < first <= last <= c["ticks"],
                "exception out of order")
        count = first-position-1
        normal += count
        elapsed += count * ADVANCE
        require(same(event["clock"], elapsed), "missing ordinary update")
        position = last
        size = last-first+1
        dt = event["dt"]
        if dt == 0:
            pause(event, size)
            stopped += size
        else:
            require(not victory and math.isfinite(dt) and dt > ADVANCE and "frames" not in event,
                    "unexpected speed change")
            extra += size
            elapsed += dt * size
    normal += c["ticks"]-position
    elapsed += (c["ticks"]-position) * ADVANCE
    require(normal == c["ordinary"] and normal+stopped+extra == c["ticks"], "step count differs")
    require(c["exit"] == row["event"]["duration"] and same(c["exit"], elapsed), "duration differs")
    return stopped
