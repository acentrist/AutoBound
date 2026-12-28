"""Assemble and compile the player offline. Start the game with AutoBound.cmd."""
import argparse
from pathlib import Path

from autobound.watch.assemble import DEFAULT_GAME, assemble


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", required=True, type=Path, help="Write the player to a new folder")
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--waves", type=int, default=0, help="Final wave number. 0 continues until defeat or a stop request")
    parser.add_argument("--speed", nargs="?", type=int, default=1, const=None, metavar="MULTIPLIER",
                        help="Run at maximum speed or supply a positive multiplier. Omit for normal play.")
    parser.add_argument("--resume", action="store_true", help="Load the Stage 1 Endless save instead of starting a new run")
    parser.add_argument("--skip-stand", action="store_true", help="Skip the opening Stone purchase")
    args = parser.parse_args()
    if args.speed is not None and args.speed < 1:
        parser.error("--speed expects a positive whole number or no value")
    info = assemble(args.game, args.assemble, args.waves, speed=args.speed,
                    resume=args.resume, skip_stand=args.skip_stand)
    print(f"Verified build {info['options']['build']} and compiled the input driver.")


if __name__ == "__main__":
    main()
