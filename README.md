# AutoBound · Slotbound Stage 1 Endless

This local project measures the installed Windows Steam game. Its inputs are Lua table exports, queries and controlled tests on detached Stage 1 objects. The captured streams contain no player history, executable game functions or third-party wiki records. The game language setting is unchanged.

## Getting started

Use Python 3.11+ from this directory. All Python tools use the standard library. The additional decision replay uses the installed copy of Slotbound's LuaJIT library. Open the [catalog guide](docs/Catalog.md) for the export and update procedure, the [development guide](docs/Architecture.md) for layout and testing, or the [plan](docs/Plan.md) for the remaining work.

```powershell
python -B -X utf8 -m autobound --help
python -B -X utf8 -m autobound browse --find Seraph
python -B -X utf8 -m autobound browse owner:A09 imprint:blind core:26
python -B -X utf8 -m autobound check-release --require-lua --require-perfect
```

The verifier works offline. The scripts under `scripts/` contain the separate Steam capture tools.

## Evidence

**One verified W1–1000 route won every battle at 7 base HP.** The [continuous run results](output/stage1-27477013/expeditions/Results.md) show the costs, full team, gate times and other attempts. Hammer 947 used a synthetic research profile, a local draw generator and the three current reel strips. It took 4 h 20 min. This demonstrates one route in the installed game's private simulation. No score was submitted.

The [expedition guide](docs/Expedition.md) describes the handlers and limitations. The [status experiments](docs/Effects.md) compare Poison, burn, bleed, Ruin, crowd control and damage multipliers on real recruits. The [opening diagnosis](docs/OpeningAudit.md) and [evaluation protocol](docs/Evaluation.md) cover early losses and the Phantom transfer. See [speed measurements](docs/Speed.md) before changing the clock. Use `python -B -X utf8 -m autobound check-release --require-lua --require-perfect` for the offline audit with the matching game library.

The earlier [strategy guide](docs/Strategy.md) covers supplied formations, control timing, follower recruitment, target jackpots and overtime. The [opening study](docs/Opening.md) traces two W90 starts and a six-archer training budget. The [donor guide](docs/Materials.md) explains Golden Lever. The [English index](output/build-27477013-a7026c71322c/index_en.json) covers game definitions. See [the mechanics notes](docs/Mechanics.md) for experiments and [the manifest](output/build-27477013-a7026c71322c/manifest.json) for provenance.

The [Vanguard guide](docs/Vanguard.md) covers all 155 measured character forms, restricted two-donor promotion search, the fixed-resource calculator and the short roster refresh. Use this to inspect a field or refresh after an update.

The [finite menu guide](docs/Menus.md) explains awakening and class choices, all 48 cores, 42 shop items, 15 Stones, eight hosts and legal Nudge directions. Compare a visible board or archived decisions without running the game.

The [practice guide](docs/Practice.md) covers the local game adapter, temporary loader, transaction journal and save isolation. On the active Nudge profile the callback driver won W1–151 at 7 HP and settled 3,908 requests. These sessions use the active machine and unlocks. All results remain separate from verified expeditions and native input tests.
