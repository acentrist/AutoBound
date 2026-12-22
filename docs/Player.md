# AutoBound player guide

AutoBound plays one Stage 1 Endless run on Windows. Slotbound handles saves, achievements and leaderboard submissions. Stone purchases spend Originite from your game profile.

## Before you start

- Install PowerShell 7.2 or newer and make sure `pwsh.exe` is on PATH. Playing requires no Python, .NET SDK or build step.
- Unlock Stage 1 Endless, Nudge and Prism. The strategy expects 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
- Keep the checkout together. Start Steam and close Slotbound. AutoBound launches the game through Steam so Lovely can load at startup. The launcher leaves existing games and mod loaders alone.

## Play

1. Double-click **AutoBound.cmd** for a new run or **Resume.cmd** to load a save. The first launch downloads and checks Lovely 0.10.0.
   If Slotbound asks to replace your save, click **Yes** to start over or **No** to cancel. AutoBound waits for you to choose. You do not need to press F8.
2. Keep the terminal open while AutoBound plays. It shows the wave, HP, purchases, formation and elapsed time. AutoBound keeps no separate saves or play reports.
3. Move the mouse to inspect a character or item. The guide yields for two seconds after movement. Use the game's button or shortcut to select 1×, 2× or 3× in battle. Other gameplay commands are ignored during automation.

## Stop and resume

- **F8** pauses AutoBound. Slotbound keeps running and accepts manual input.
- **F9** resumes AutoBound in the same game. Finish any drag or selection first. If the console asks you to wait, press F9 again when the field is ready.
- **Ctrl+C** or **Q** in the terminal ends automation and leaves Slotbound open. Closing the terminal also ends automation. Use F8 if you want to resume with F9.
- Defeat, reaching the wave limit or a failed action check ends automation. AutoBound never starts a second run.

Close Slotbound when ready. AutoBound removes its temporary loader after the game exits, even if the terminal has already closed. If cleanup was interrupted, the next launch checks and removes its own leftover file. Other loaders are left in place.

Slotbound decides when to save. F8 does not force a save. **Resume.cmd** selects the Stage 1 Endless save in the game menu. It requires a Nudge run. If the slot is missing or incompatible, automation stops. The launcher leaves older AutoBound checkpoints in `runs/` untouched and cannot resume them.

## Absorption and shopping

AutoBound selects one donor at a time. The main Phantom and Seraph can receive a transfer. A separate check blocks using either one as the donor. The same check protects units the strategy currently keeps for defense and support. An early stand-in or a spare copy can still be used for training.

You can hover over the team during a transfer. A click or drag from your mouse cannot confirm it. AutoBound checks both characters and the imprint again before it accepts the dialog, then verifies the level gain, marks and removal. A mismatch stops play. There is no need to lock the team by hand. AutoBound leaves existing locks in place and stops if the selected donor is locked.

The player also checks the current shop stock, sold slots, budget, discounts and redraws before opening the store. It stays on the field when a known current offer needs no action. It opens the store to check uncertain stock and for every purchase or redraw.

If the game leaves a Nudge button enabled and unused after a click, AutoBound can skip that optional assist for the rest of the wave. It verifies the control, board, counters, team and balances first. It never tries a second click to force a shift.

## Options

Run these commands in PowerShell from the repository root.

| Command | Result |
|---|---|
| `.\AutoBound.cmd -Waves 3` | Start at W1 and return control after W3. |
| `.\AutoBound.cmd -Waves 1 -SkipStand` | Start a new run and play W1 without buying a Stone with Originite. This can still replace your save. |
| `.\Resume.cmd -Waves 10` | Continue through W10. The limit is the final wave number across all launches. |
| `.\AutoBound.cmd -NoPointer` | Hide the moving guide. |

## Updates

Close the game and run `git pull --ff-only` in your checkout.

AutoBound checks the installed game against catalog build 27477013. It warns and continues on a newer Steam build when the executable and engine libraries match and the data file retains its header. This check cannot predict changes to rules or menus. A failed save, screen or action check stops play. Resume checks the field against the selected save before making any purchases or transfers.

Changed executable files, an unfamiliar data format or modified files on the catalog build stop the launcher before it starts Slotbound. Check for a Steam update in progress, verify the game files and check for AutoBound updates. Developers can [refresh the catalog](Catalog.md).
