# AutoBound player guide

AutoBound plays one Stage 1 Endless run on Windows. Slotbound handles saves, achievements and leaderboard submissions. Stone purchases spend Originite from your game profile.

## Before you start

- Install PowerShell 7.2 or newer and make sure `pwsh.exe` is on PATH. Playing requires no Python, .NET SDK or build step.
- Unlock Stage 1 Endless, Nudge and Prism. The strategy expects 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
- Keep the checkout together. Start Steam and close Slotbound. AutoBound launches the game through Steam so Lovely can load at startup. The launcher leaves existing games and mod loaders alone.

## Play

1. Double-click **AutoBound.cmd** for a new run or **Resume.cmd** to load a save. The first launch downloads and checks Lovely 0.10.0.
   If Slotbound asks to replace your save, click **Yes** to start over or **No** to cancel. There is no time limit and no need to press F8.
2. Leave the terminal open. It shows wave, HP, purchases, lineup and elapsed time. At settlement, `prep` is real preparation time. A battle reading of `500s in 6.25s (80x)` means 500 seconds on the battle clock took 6.25 real seconds.
3. Hover to inspect a character or item. The in-game 1×, 2× and 3× controls remain available.

The default speed target is 100×. AutoBound runs multiple game updates between draws. Crowds, summons and gaps in enemy control can reduce the rate. Larger steps can change random draws and battle outcomes. Use `-Speed 1` for the game's own timing. See [battle speed](Speed.md) for measurements.

## Stop and resume

- **F8** suspends automation and acceleration. Slotbound keeps running and accepts manual input.
- **F9** resumes AutoBound in the same game. Finish any drag or selection first. If the console asks you to wait, press F9 again when the field is ready.
- **Ctrl+C** or **Q** in the terminal ends automation and leaves Slotbound open. Closing the terminal also ends automation. Use F8 if you want to resume with F9.
- Defeat, reaching the wave limit or a failed action check ends automation. AutoBound never starts a second run.

Close Slotbound when ready. AutoBound removes its temporary loader after the game exits, even if the terminal has already closed. If cleanup was interrupted, the next launch checks and removes its own leftover file. Other loaders are left in place.

Slotbound decides when to save. F8 does not force a save. **Resume.cmd** selects the Stage 1 Endless save in the game menu. It requires a Nudge run. If the slot is missing or incompatible, automation stops. The launcher leaves older AutoBound checkpoints in `runs/` untouched and cannot resume them.

### If a battle stops progressing

The terminal shows living followers, living enemies and the combined HP of those enemies as a percentage of their combined maximum. A kill or a new spawn can change the percentage.

**Possible stall** means no followers were seen and each remaining enemy's HP changed by less than 0.01 percentage points across samples for at least 300 battle seconds after the first 420. AutoBound keeps playing. To retry, press **F8**, return to the main menu without retiring, close Slotbound and run `.\Resume.cmd`. The latest game save determines where you resume. Enemy groups can change on reload.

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
| `.\AutoBound.cmd -Speed 1` | Run using the selected in-game speed. |
| `.\Resume.cmd -Speed 50` | Resume with a 50× target. The range is 1–1000. |
| `.\AutoBound.cmd -Waves 3` | Start at W1 and return control after W3. |
| `.\AutoBound.cmd -Waves 1 -SkipStand` | Start a new run and play W1 without buying a Stone with Originite. This can still replace your save. |
| `.\Resume.cmd -Waves 10` | Continue through W10. The limit is the final wave number across all launches. |

## Updates

Close the game and run `git pull --ff-only` in your checkout.

AutoBound checks the installed game against catalog build 27477013. It warns and continues on a newer Steam build when the executable and engine libraries match and the data file retains its header. This check cannot predict changes to rules or menus. A failed save, screen or action check stops play. Resume checks the field against the selected save before making any purchases or transfers.

Changed executable files, an unfamiliar data format or modified files on the catalog build stop the launcher before it starts Slotbound. Check for a Steam update in progress, verify the game files and check for AutoBound updates. Developers can [refresh the catalog](Catalog.md).
