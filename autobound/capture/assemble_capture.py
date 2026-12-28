"""Compile a research session into a new folder without installing a loader or starting Slotbound."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from autobound.capture.collector import FIXTURES, GROUPS, Collector
from autobound.catalog.build import GAME_FILES
from autobound.checks.expedition_preflight import catalog_guard, check
from autobound.core.records import digest, require
from autobound.policy.program import FIXED_POLICIES
from autobound.workspace import PROJECT

CATALOG = {"catalog", "mechanics", "strategy", "openings", "tactics", "gatekeeper", "upgrades", "materials"}
STUDIES = CATALOG | set(GROUPS) | set(FIXTURES) | {"expedition", "sprint", "atlas", "practice"}
DEFAULT_RUN = "focus:137:90"
DEFAULT_TEMPO = "get:1,get:1,native:2,native:3,get:3,get:8,step:3,step:8,step:12,profile:1"
RATE = r":[0-9]+(?:\.[0-9]+)?"
CLOCK = r"(?:get|step|native|jit)" + RATE
TEMPO = r"(?:get|step|native|profile|jit)" + RATE
RUN = r"[a-z][a-z0-9]*:[0-9]{1,9}:[0-9]{1,4}"


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path, help="New capture directory")
    parser.add_argument("--game", type=Path, required=True, help="Installed Slotbound directory")
    parser.add_argument("--build", required=True, help="Steam build number")
    parser.add_argument("--study", choices=sorted(STUDIES), default="catalog")
    parser.add_argument("--run-spec")
    parser.add_argument("--battle-limit", type=int)
    parser.add_argument("--battle-clock")
    parser.add_argument("--practice-waves", type=int)
    parser.add_argument("--practice-steps", type=int)
    parser.add_argument("--practice-policy", type=str.lower, choices=FIXED_POLICIES)
    parser.add_argument("--tempo-spec")
    parser.add_argument("--tempo-wave", type=int)
    return parser


def schedule(args):
    """Return manifest options and select the single policy overlay used by the run."""
    kind = args.study
    require(kind in STUDIES, "Unknown study")
    require(re.fullmatch("[0-9]+", args.build), "Invalid Steam build")
    if kind != "practice":
        require(all(x is None for x in (args.practice_waves, args.practice_steps, args.practice_policy)),
                "Practice settings require -Study practice")
    if kind != "tempo":
        require(args.tempo_spec is None and args.tempo_wave is None, "Timing settings require -Study tempo")
    if kind not in ("expedition", "sprint"):
        require(args.run_spec is None, "Run schedules require an expedition or sprint")
    require((kind == "sprint") == (args.battle_clock is not None), "Only a sprint requires a battle clock")
    if kind in CATALOG:
        require(args.battle_limit is None, "Catalog studies have no battle limit setting")
        return {}, None

    settings = {}
    overlay = None
    if kind == "practice":
        waves = 0 if args.practice_waves is None else args.practice_waves
        steps = 1 if args.practice_steps is None else args.practice_steps
        require(0 <= waves <= 9999 and 1 <= steps <= 120, "Invalid practice bounds")
        settings.update(waves=waves, steps=steps, policy=args.practice_policy or "pivot")
    elif kind == "tempo":
        spec = DEFAULT_TEMPO if args.tempo_spec is None else args.tempo_spec
        wave = 581 if args.tempo_wave is None else args.tempo_wave
        require(1 <= wave <= 1000 and all(re.fullmatch(TEMPO, s) for s in spec.split(",")), "Invalid tempo")
        settings.update(spec=spec, wave=wave)
    elif kind in ("expedition", "sprint"):
        spec = DEFAULT_RUN if args.run_spec is None else args.run_spec
        runs = spec.split(",")
        require(all(re.fullmatch(RUN, entry) for entry in runs), "Invalid run schedule")
        policies = {entry.split(":")[0] for entry in runs}
        if policies.intersection(FIXED_POLICIES):
            require(kind == "expedition" and len(policies) == 1, "Use a separate fixed-clock expedition")
            overlay = next(iter(policies))
        settings["spec"] = spec
        if kind == "sprint":
            require(re.fullmatch(CLOCK, args.battle_clock), "Invalid sprint clock")
            settings["clock"] = args.battle_clock

    limit = args.battle_limit
    if limit is None:
        limit = 600_000 if overlay == "endurance" else 108_000
    require(1 <= limit <= 1_000_000, "Invalid battle limit")
    settings["battle_limit"] = limit
    return settings, overlay


def assemble(args):
    settings, overlay = schedule(args)
    stage = args.stage.resolve()
    game = args.game.resolve(strict=True)
    require(not stage.is_relative_to(game), "Use a separate capture directory")
    stage.mkdir(parents=True, exist_ok=False)
    # Keep the established files.json ordering, with the game executable first.
    names = sorted(GAME_FILES, key=lambda name: name != "Slotbound.exe")
    files = {name: digest(game / name) for name in names}
    if args.study not in CATALOG:
        revision = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=PROJECT,
                                  capture_output=True, text=True)
        files.update(revision=revision.stdout.strip() or "unversioned", study=args.study, build=args.build)
        files.update(settings)
    Collector(stage, files).assemble(args.study, settings.get("spec", DEFAULT_RUN), overlay)
    (stage / "files.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf8", newline="\r\n")
    if args.study in CATALOG:
        catalog_guard(files, stage)
        print("Verified catalog launch guard and program.")
    else:
        check(stage, game / "lua51.dll")


def main():
    parser = options()
    try:
        assemble(parser.parse_args())
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
