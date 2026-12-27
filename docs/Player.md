# AutoBound player guide

AutoBound plays one Stage 1 Endless run on Windows. Slotbound handles saves, achievements and leaderboard submissions. Stone purchases spend Originite from your game profile.

## Before you start

- Install PowerShell 7.2 or newer and make sure `pwsh.exe` is on PATH. Playing requires no Python, .NET SDK or build step.
- Unlock Stage 1 Endless, Nudge and Prism. The strategy expects 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
- Keep the checkout together. Start Steam and close Slotbound. AutoBound launches the game through Steam so Lovely can load at startup. The launcher leaves existing games and mod loaders alone.

## Play

1. Run **AutoBound.cmd** to start at W1. If a save exists, click **Yes** to replace it or **No** to cancel and take control. Use **AutoBound.cmd -Resume** to load a save. The first launch downloads and checks Lovely 0.10.0.
2. Leave the terminal open. It shows wave, HP, purchases, lineup and elapsed time. At settlement, `prep` is real preparation time. A reading of `28s in 10s (2.8x)` means 28 battle seconds took 10 real seconds.
3. Hover to inspect a character or item. The in-game 1×, 2× and 3× controls remain available.

Both launchers use the game clock. **Fast** (default) acts as soon as controls are ready and uses direct game actions where available. **Normal** shows the cursor moving between controls.

For a leaderboard run, omit `-Speed` from the start. Both control modes have recorded a new public best on the original game clock. The experimental `-Speed 100` option accelerates the game clock. The [accelerated runs](Speed.md#leaderboard-results) ended **Not ranked**. Resuming at normal speed has not been shown to change that outcome.

### Record the last few waves

1. Run `.\AutoBound.cmd -Fast -Waves 1597` for a new run or `.\AutoBound.cmd -Resume -Waves 1597` for an existing save. Both return control after W1597.
2. Return to the main menu without retiring. Check the saved wave and close Slotbound normally.
3. Start recording and run `.\AutoBound.cmd -Normal -Resume` to continue at the selected in-game speed.

In Normal mode, moving your mouse restores the regular cursor for two seconds. AutoBound never moves your Windows pointer.

## Stop and resume

- **F8** suspends automation and acceleration. Slotbound keeps running and accepts manual input.
- **F9** resumes AutoBound in the same game. Finish any drag or selection first. If the console asks you to wait, press F9 again when the field is ready.
- **Ctrl+C** or **Q** in the terminal ends automation and leaves Slotbound open. Closing the terminal also ends automation. Use F8 if you want to resume with F9.
- Defeat, reaching the wave limit or a failed action check ends automation. AutoBound never starts a second run.

Close Slotbound when ready. AutoBound removes its temporary loader after the game exits, even if the terminal has already closed. If cleanup was interrupted, the next launch checks and removes its own leftover file. Other loaders are left in place.

Slotbound decides when to save. F8 does not force a save. **Resume.cmd** is shorthand for **AutoBound.cmd -Resume**. It requires a Stage 1 Endless save with Nudge. If the save is missing or incompatible, automation stops. The launcher leaves older AutoBound checkpoints in `runs/` untouched and cannot resume them.

### If a battle stops progressing

The terminal shows living followers, living enemies and their combined `enemy HP`. A kill or a new spawn can change that percentage. When one boss is alive, `boss HP` shows its own remaining health and the boss name. Both readings exclude detached souls.

**Possible stall** appears after at least 300 battle seconds with no followers and less than 0.01 percentage points of HP change across samples. Monitoring starts at 420 battle seconds. With one boss, the warning tracks that boss even as summons arrive or die. Otherwise it tracks each living enemy. AutoBound keeps playing. To retry, press **F8**, return to the main menu without retiring, close Slotbound and run `.\Resume.cmd`. The latest game save determines where you resume. Enemy groups can change on reload.

## Absorption and shopping

AutoBound selects one donor at a time. It keeps Phantom and the Seraph with the strongest Overlord imprint. Up to six additional Seraphs supply Blind and Earthquake. After W1000 two [Engineers](Menus.md#two-engineers-after-w1000) can take support slots to strengthen battle items. When several Prism warriors arrive together, it keeps the trained one first and uses combat value to break level ties.

AutoBound skips locked donors and leaves every lock in place. If the roster is over capacity and no safe donor remains, it gives you control. Free enough slots or unlock a spare, then press **F9**.

You can hover during a transfer. AutoBound checks both units and the imprint before confirming, then verifies the level, marks and removal. A mismatch stops play.

Until all eight target cores are equipped, AutoBound keeps 12 Essence for cores and skips paid shop redraws. It buys and upgrades only the [eight selected items](Equipment.md). It checks stock, sold slots, the budget, discounts and redraws before opening the store. It stays on the field when a known current offer needs no action. It opens the store to check uncertain stock and for every purchase or redraw.

If the game leaves a Nudge button enabled and unused after a click, AutoBound can skip that optional assist for the rest of the wave. It verifies the control, board, counters, team and balances first. It never tries a second click to force a shift.

## Options

Run these commands in PowerShell from the repository root.

| Command | Result |
|---|---|
| `.\AutoBound.cmd -Fast -Resume` | Continue a save with quick inputs at the selected game speed. |
| `.\AutoBound.cmd -Normal -Resume` | Continue with visible controls and the selected game speed. |
| `.\Resume.cmd -Normal` | Same as `.\AutoBound.cmd -Normal -Resume`. |
| `.\AutoBound.cmd -Speed 100` | Start an accelerated experiment. Targets range from 2 to 1000. |
| `.\AutoBound.cmd -Waves 3` | Start at W1 and return control after W3. Confirm before replacing an existing save. |
| `.\AutoBound.cmd -SkipStand` | Skip the Stone stand on a fresh start. Resuming always skips the stand. |
| `.\Resume.cmd -Waves 10` | Continue through W10. The limit is the final wave number across all launches. |

## Updates

Close the game and run `git pull --ff-only` in your checkout.

AutoBound checks the installed game against catalog build 27477013. It warns and continues on a newer Steam build when the executable and engine libraries match and the data file retains its header. This check cannot predict changes to rules or menus. A failed save, screen or action check stops play. Resume checks the field against the selected save before making any purchases or transfers.

Changed executable files, an unfamiliar data format or modified files on the catalog build stop the launcher before it starts Slotbound. Check for a Steam update in progress, verify the game files and check for AutoBound updates. Developers can [refresh the catalog](Catalog.md).
