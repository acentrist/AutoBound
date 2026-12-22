"""Run one AutoBound tool from the source checkout."""
import argparse
import json
import runpy
import sys

from autobound.workspace import OUTPUT, PROJECT, lua_sources

# Keep the command surface explicit. Journal paths never select executable modules.
TOOLS = {
    "watch": "watch",
    "checks": "check_release expedition_preflight package_watch",
    "catalog": "browse analyze measure compare database query replay report review",
    "policy": "roster_index finite_choices menus reels vanguard projection policy_replay roster_replay",
    "campaign": "expedition expedition_store",
    "reports": "campaign_report",
    "strategy": "stage_strategy outlook priorities materials supply hammer_odds",
    "studies": "atlas clock_review counterplay effects openingcase pauses practice pulses relaycase sprint synergy tempo",
}
PLAYER = (PROJECT / "WatchPackage.json").is_file()
if PLAYER:
    TOOLS = {"watch": "watch"}
COMMANDS = {name: f"autobound.{group}.{name}" for group, names in TOOLS.items() for name in names.split()}


def main():
    example = "Example\n  " + ("AutoBound.cmd -Waves 3" if PLAYER else
                              "python -m autobound check-release --require-lua --require-perfect")
    groups = ("  watch    Assemble, check progress or verify a session" if PLAYER else
              "\n".join(f"  {k:10} {v.replace('_','-')}" for k, v in TOOLS.items()))
    parser = argparse.ArgumentParser(
        prog="autobound", description="AutoBound player tools." if PLAYER else __doc__,
        usage="%(prog)s <command> [options]",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"Available commands\n{groups}\n\n{example}\nUse <command> --help for its options.",
    )
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        parser.print_help()
        return
    key = sys.argv[1].replace("-", "_")
    if key == "lua_sources" and len(sys.argv) == 2:
        print(json.dumps(lua_sources(), ensure_ascii=True))
        return
    if key not in COMMANDS:
        parser.error(f"Unknown command {sys.argv[1]!r}. Use --help for available commands.")
    args = sys.argv[2:]
    # Keep the catalog writer byte-identical to the verified build.
    if key == "analyze" and not any(x == "--out" or x.startswith("--out=") for x in args):
        args += ["--out", str(OUTPUT)]
    sys.argv = [key.replace("_", "-"), *args]
    runpy.run_module(COMMANDS[key], run_name="__main__")
