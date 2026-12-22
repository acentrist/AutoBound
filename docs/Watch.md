# Watch a private Stage 1 run

**Calibration in progress.** The new driver has passed offline checks. Verify actual control geometry and purchases on the reviewed build before relying on it. The [practice](Practice.md) and [expedition](Expedition.md) results use separate drivers.

## Start and stop

1. Use the Windows Steam installation of Slotbound build 27477013. Start Steam and close Slotbound. Leave the reviewed Nudge profile active with Stage 1 Endless and Prism unlocked. The opening expects 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
2. Open [AutoBound.cmd](../AutoBound.cmd) in the extracted folder. Keep the console open while the game runs. The first launch needs an internet connection to obtain the pinned Lovely 0.10.0 archive. PowerShell 7.2+ and Python 3.11+ must be on PATH.
3. Watch the normal game window. The console displays wave, HP, action count, elapsed time and current task. You can switch between 1×, 2× and 3× during battle. Leave preparation and menu inputs to AutoBound. Hold **F8** in the game to stop. Leave the console open until cleanup finishes.

The default continues until a defeat, a stop request or an unrecognized state. To stop after a short session instead, use PowerShell from the project directory.

```powershell
.\AutoBound.cmd -Waves 3
```

The launcher checks the game files and rejects an unknown build, an existing loader or an active game. It installs its own temporary winmm.dll and removes it after Slotbound exits. It checks the location and content before removal. If the console or machine was forcibly closed, inspect any existing loader before the next launch. Do not overwrite an unrelated mod.

## What the session does

The [driver](../lua/adapters/Watch) observes the normal render loop and sends mouse movements, button presses and releases through the LÖVE event queue. A decision must receive an acknowledgment before the next input. An uncertain purchase or changed dialog stops play. A stop during a drag sends a release. Speed remains under your control from startup. The driver never requests a speed change, restores a previous value or sends a new action during battle. Game timing, draws and research are left unchanged.

The strategy uses internal observations, including the circular reel strips, with the [current decision rules](Menus.md). It does not depend on OCR. It excludes the callback-based practice and simulation modules. The dedicated process reads the existing profile at startup, isolates subsequent filesystem activity and suppresses persistent saves, checkpoints, achievements and score reporting. This is an unranked test session. There is no continuation save.

## Formation and input

In the original simulation Seraph and a support archer can stand five virtual pixels apart. A follower can be ten pixels from Phantom. The input driver keeps the original assignments and [separates the targets](../lua/policy/Formation/10_spacing.lua) before a drag. Starting with the front line, it compares positions on a two-pixel grid within 15 pixels of the original target. It first seeks 18 pixels of clearance to previously assigned positions, then minimizes squared displacement plus squared shortfalls to the remaining targets. With no clear position it uses the largest available gap. Identical coordinates use role and roster ID to break ties.

The offline check included W1–1000 from Hammer 947 and Endurance 6101, W1–151 from ten VanguardPivot starts and W1–151 from the callback practice journal. Of those 3,661 formations, 3,332 had a pair closer than 18 pixels, including 21 with identical positions. All 39,198 proposed positions stayed within 12.17 pixels of their references, each pair was at least 18 pixels apart and reversing the input kept the target for each ID. The [fixture](../tests/watch/test_spacing.py) includes an exact overlap and the full late formation. The threshold is a choice for mouse input. Neither the width of a sprite nor a battle outcome follows from this spacing check.

## Local diagnostics

The run folder is printed at launch and defaults to `runs/watch-*`. `mods/progress.txt` contains progress, `mods/watch.jsonl` records requests and receipts, `mods/result.json` records the stop and `session.json` is the separate Python audit. Create `mods/stop.txt` in that run's folder for a second stop method. A five-minute display stall triggers a stop request. The launcher leaves unrelated processes alone.

```powershell
pwsh -NoProfile -File .\scripts\Watch.ps1 -AssembleOnly -Waves 3
python -B -X utf8 -m unittest discover -s tests/watch -q
python -B -X utf8 -m autobound watch --verify $runFolder
```

Use `-LovelyZip` to provide a local copy of the pinned archive. `-GameDir` and `-SteamExe` support nondefault locations. `-RunDir` must name a new directory. Developer switches `-InspectTitle` and `-TraceLayout` record private rendered frames and layout information locally. Inspection exits at the title without game input. The normal launcher does not collect these images. Keep local diagnostics out of shared packages.

During battle, the console shows paid slots, Phantom and Seraph levels, Overlord level, followers and archers with both Blind and Earthquake. The admission count excludes any retiring boss follower. If several Seraphs are present, Overlord refers to the highest-level Seraph, with roster order breaking ties. A zero level indicates that the final class is absent.

After the session, `waves.csv` contains one row per closed battle, with the formation at admission, remaining currency at entry, counts of purchases, spins and transfers, native speed and observed results. Actions on the title screen and in an unfinished wave are excluded from these rows. The journal keeps those actions.

A closed battle records the observed base HP and shield use. The disabled achievement handler can receive a wave result from the game. The audit counts only a packet with the matching wave number and a Boolean victory field in `observed_wins` or `observed_losses`. `without_result` counts closures without that evidence, even at full HP. The driver never requests a settlement. The `native_speeds` column records observations in order, such as `3x > 2x > 1x`. A missing indicator leaves the speed unknown. The session continues at the speed chosen in the game.
