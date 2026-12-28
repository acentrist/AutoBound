"""Compile the player offline or inspect a historical journal. Start the game with AutoBound.cmd."""
import argparse
import json
from pathlib import Path

from autobound.core.records import require, write, write_csv
from autobound.watch.assemble import DEFAULT_GAME, assemble
from autobound.watch.performance import Performance
from autobound.watch.receipts import audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--assemble", type=Path, help="Prepare a new run folder without opening the game")
    mode.add_argument("--verify", type=Path, help="Verify a completed input session")
    mode.add_argument("--progress", type=Path, help="Check a historical or interrupted journal without writing files")
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--waves", type=int, default=0, help="Final wave number. 0 continues until defeat or a stop request")
    controls = parser.add_mutually_exclusive_group()
    controls.add_argument("--speed", type=int, help="Target a game clock multiplier from 1 to 1000")
    controls.add_argument("--normal", action="store_true", help="Show the cursor and use the in-game clock")
    parser.add_argument("--resume", action="store_true", help="Load the Stage 1 Endless save instead of starting a new run")
    parser.add_argument("--skip-stand", action="store_true", help="Skip the opening Stone purchase")
    args = parser.parse_args()
    if args.assemble:
        info = assemble(args.game, args.assemble, args.waves, speed=args.speed, normal=args.normal,
                        resume=args.resume, skip_stand=args.skip_stand)
        print(f"Verified build {info['options']['build']} and compiled the input driver.")
    else:
        require(not (args.waves or args.normal or args.speed is not None or args.resume or args.skip_stand),
                "Launch settings do not apply to replay")
        if args.progress:
            print(json.dumps(audit(args.progress, progress=True), ensure_ascii=True, indent=2))
            return
        waves, formation = [], []
        timing = Performance()
        report = audit(args.verify, waves, formation, performance=timing)
        timing.export(args.verify, report)
        write(args.verify / "session.json", report)
        if waves:
            write_csv(args.verify / "waves.csv", waves)
        if formation:
            write_csv(args.verify / "formation.csv", formation)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        if report["reason"] == "blocked":
            raise SystemExit(2)


if __name__ == "__main__":
    main()
