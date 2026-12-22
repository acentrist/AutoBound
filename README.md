# AutoBound · Slotbound Stage 1 Endless

AutoBound plays Stage 1 Endless in the Windows Steam version of Slotbound. It also includes the English catalog, decision rules and experiments used to develop the strategy. It leaves the game's language setting alone.

## Run it

Start Steam, close Slotbound and open [AutoBound.cmd](AutoBound.cmd) to start fresh or [Resume.cmd](Resume.cmd) to load your latest private checkpoint. Use the matching game build 27477013 with Stage 1 Endless and Nudge unlocked, PowerShell 7.2+ and Python 3.11+. See the [player guide](docs/Player.md) for first launch and [Watch](docs/Watch.md) for controls, results and troubleshooting.

Watch the game window and the console. AutoBound uses the game's active controller targets, selects up to two core rate-ups, checks the Stone stand and opens the shop before purchasing. Hover over a unit to inspect it. The launcher ignores manual game commands such as spins, purchases and drags. You can still choose 1×, 2× or 3× during battle. Press **F8** in Slotbound to stop. Keep the console open until cleanup finishes. Use `AutoBound.cmd -Waves 3` for a short run.

The [on-screen pointer](docs/Watch.md#following-the-pointer) follows AutoBound's selections. Move your mouse to inspect a character. Use `AutoBound.cmd -NoPointer` to hide this effect. After play, open `session.json`, `waves.csv` and `formation.csv` in the printed run folder. These show confirmed actions, battle outcomes and where each unit actually entered combat. See [local diagnostics](docs/Watch.md#local-diagnostics) for an interrupted run.

**One private run per launch.** The launcher leaves the ordinary save alone and disables achievements and leaderboard submissions. Game over closes Slotbound and ends the session. There is no automatic retry. Keep the whole `runs/watch-*` directory. Each completed nonterminal wave creates a private checkpoint. F8 keeps the last confirmed one. For a specific folder use `.\AutoBound.cmd -Resume "D:\AutoBound\runs\watch-..."` with its actual path. A defeated session cannot resume.

AutoBound confirms one donor, recipient and imprint choice per transfer. A separate check protects the main Phantom, Seraph and retained teammates from donation. See [the timing measurements](docs/Absorption.md) for absorption and shopping. The player skips known shop stock when the policy wants neither a purchase nor a redraw.

## Getting started

Use Python 3.11+ from this directory. All Python tools use the standard library. The additional decision replay uses the installed copy of Slotbound's LuaJIT library. Open the [catalog guide](docs/Catalog.md) for the export and update procedure, the [development guide](docs/Architecture.md) for layout and testing, or the [plan](docs/Plan.md) for the evidence and limits of each milestone.

```powershell
python -B -X utf8 -m autobound --help
python -B -X utf8 -m autobound browse --find Seraph
python -B -X utf8 -m autobound browse owner:A09 imprint:blind core:26
python -B -X utf8 -m autobound check-release --require-lua --require-perfect
```

The verifier works offline. The scripts under `scripts/` contain the separate Steam capture tools.

## Evidence

**Two simulated starts won every battle through W1000 at 7 base HP.** Hammer 947 took 4 h 20 min 04 s. Endurance 6101 took 3 h 49 min 44 s to reach the same point and continued to W1400 at 7 HP. The operator stopped the run during W1401. The [continuous run results](output/stage1-27477013/expeditions/Results.md) cover the full team, costs, gate times and other starts. These runs used the installed game's combat engine, synthetic research and a private draw generator. See [Watch](docs/Watch.md) for separate visible play results.

The [expedition guide](docs/Expedition.md) describes the handlers and limitations. The [status experiments](docs/Effects.md) compare Poison, burn, bleed, Ruin, crowd control and damage multipliers on real recruits. The [opening diagnosis](docs/OpeningAudit.md) and [evaluation protocol](docs/Evaluation.md) cover early losses and the Phantom transfer. See [speed measurements](docs/Speed.md) before changing the clock. Use `python -B -X utf8 -m autobound check-release --require-lua --require-perfect` for the offline audit with the matching game library.

The earlier [strategy guide](docs/Strategy.md) covers supplied formations, control timing, follower recruitment, target jackpots and overtime. The [opening study](docs/Opening.md) traces two W90 starts and a six-archer training budget. The [donor guide](docs/Materials.md) explains Golden Lever. The [English index](output/build-27477013-a7026c71322c/index_en.json) covers game definitions. See [the mechanics notes](docs/Mechanics.md) for experiments and [the manifest](output/build-27477013-a7026c71322c/manifest.json) for provenance.

The [Vanguard guide](docs/Vanguard.md) covers all 155 measured character forms, restricted two-donor promotion search, the fixed-resource calculator and the short roster refresh. Use this to inspect a field or refresh after an update.

The [finite menu guide](docs/Menus.md) explains awakening and class choices, all 48 cores, 42 shop items, 15 Stones, eight hosts and legal Nudge directions. Compare a visible board or archived decisions without running the game.

The [practice guide](docs/Practice.md) covers the local game adapter, temporary loader, transaction journal and save isolation. On the active Nudge profile the callback driver won W1–151 at 7 HP and settled 3,908 requests. These sessions use the active machine and unlocks. All results remain separate from verified expeditions and native input tests.
