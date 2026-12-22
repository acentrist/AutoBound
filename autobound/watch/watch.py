"""Prepare or verify a visible Slotbound session. Start the game with AutoBound.cmd."""
import argparse
import json
from pathlib import Path

from autobound.core.records import require, write, write_csv
from autobound.watch import checkpoints
from autobound.watch.assemble import BUILD, DEFAULT_GAME, assemble
from autobound.watch.performance import Performance
from autobound.watch.receipts import audit
from autobound.workspace import PROJECT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--assemble", type=Path, help="Prepare a new run folder without opening the game")
    mode.add_argument("--verify", type=Path, help="Verify a completed input session")
    mode.add_argument("--progress", type=Path, help="Check a running or interrupted journal without writing files")
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--waves", type=int, default=0, help="Final wave number. 0 continues until defeat or a stop request")
    parser.add_argument("--resume", metavar="RUN", help="Earlier private run folder or latest")
    parser.add_argument("--trace", action="store_true", help="Save local layout diagnostics and game frames")
    parser.add_argument("--no-pointer", action="store_true", help="Hide the automatic pointer during visible play")
    parser.add_argument("--no-bulk", action="store_true", help="Use only individual absorption controls")
    parser.add_argument("--inspect", action="store_true", help="Observe the title only, without inputs")
    args = parser.parse_args()
    if args.assemble:
        source = None
        if args.resume:
            try:
                require(not args.inspect, "Cannot inspect and resume together")
                folder = checkpoints.latest(PROJECT / "runs") if args.resume == "latest" else Path(args.resume)
                report = audit(folder, progress=True)
                source = checkpoints.continuation(folder, report, BUILD, args.waves)
            except (KeyError, OSError, TypeError, ValueError) as exc:
                parser.error(f"Cannot resume this session. {exc}")
            print(f"Continuing after W{source['ref']['after']} from {folder}")
        info = assemble(args.game, args.assemble, args.waves, args.trace, args.inspect,
                        pointer=not args.no_pointer, bulk=not args.no_bulk, continuation=source)
        print(f"Verified build {info['options']['build']} and compiled the input driver.")
    else:
        require(not (args.inspect or args.trace or args.waves or args.no_pointer or args.no_bulk or args.resume),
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
