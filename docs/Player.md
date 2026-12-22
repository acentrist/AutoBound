# AutoBound player guide

Run a private Stage 1 Endless session in Slotbound on Windows. The game uses its ordinary animation and combat timing. Your profile is read at launch. The session does not save progress, unlock achievements or submit a leaderboard score.

## Before you start

- Use Steam build 27477013, Python 3.11 or newer and PowerShell 7.2 or newer. Make sure `python.exe` and `pwsh.exe` are on PATH.
- Unlock Stage 1 Endless, Nudge and Prism. The reviewed opening has 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
- Extract the entire ZIP to a writable directory. Start Steam and close Slotbound. The launcher leaves an existing game or mod loader alone.

## Play

1. Double-click **AutoBound.cmd**. The first launch downloads the pinned Lovely 0.10.0 release and checks its digest. Keep the console open until cleanup finishes.
2. Watch the game window and the console. AutoBound chooses the rate-ups, checks the Stone stand, shops, spins and manages the roster. The console shows the current wave, base HP, confirmed actions and elapsed time.
3. Move the mouse to inspect characters or items. The guide uses Slotbound's own cursor image and yields for two seconds after movement. You can use the battle speed button or shortcut to choose 1×, 2× or 3×. Other gameplay commands, including drag, spin and purchase, are ignored.
4. Press **F8** in the game to stop. Wait for the console to confirm removal of the temporary loader and verification of the journal. The next ordinary Steam launch uses normal controls.

## Options

From PowerShell in the extracted AutoBound folder, use `.\AutoBound.cmd -Waves 3` for three waves or `.\AutoBound.cmd -NoPointer` to hide the moving guide. Both options can be combined. Without a wave limit, AutoBound continues until stopped, defeated or unable to confirm the next action.

## Results

The console prints the local run folder under `runs`. Read `session.json` for the outcome, `waves.csv` for timing, HP and victories, and `formation.csv` for placements, levels and imprints. A blocked run stops before repeating an uncertain transaction. See `mods/blocked.json` when present. Keep the run folder for diagnosis.

If a session is interrupted, check the console for a cleanup warning. Never overwrite a pre-existing loader. A different Steam build needs a fresh catalog review. The full development checkout contains the capture tools and tests.
