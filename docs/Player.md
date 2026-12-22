# AutoBound player guide

Run a private Stage 1 Endless session in Slotbound on Windows. The game uses its ordinary animation and combat timing. AutoBound reads your profile at launch and saves its own progress under `runs`. It leaves your normal save alone and disables achievements and leaderboard submissions.

## Before you start

- Use Steam build 27477013, Python 3.11 or newer and PowerShell 7.2 or newer. Make sure `python.exe` and `pwsh.exe` are on PATH.
- Unlock Stage 1 Endless, Nudge and Prism. The reviewed opening has 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
- Clone the private repository into a writable folder. Keep the tracked `output` directory with the code. Start Steam and close Slotbound. The launcher leaves an existing game or mod loader alone.

## Play

1. Double-click **AutoBound.cmd** to start fresh or **Resume.cmd** to continue the latest private run. The first launch downloads the pinned Lovely 0.10.0 release and checks its digest. Keep the console open until cleanup finishes.
2. Watch the game window and the console. AutoBound chooses the rate-ups, checks the Stone stand, shops, spins and manages the roster. The console shows the current wave, base HP, confirmed actions and elapsed time.
3. Move the mouse to inspect characters or items. The guide uses Slotbound's own cursor image and yields for two seconds after movement. You can use the battle speed button or shortcut to choose 1×, 2× or 3×. Other gameplay commands, including drag, spin and purchase, are ignored.
4. Press **F8** in the game to stop. Wait for the console to confirm removal of the temporary loader and verification of the journal. The next ordinary Steam launch uses normal controls.

## Stop and resume

The console prints **Private checkpoint saved after W…** when a wave has closed and the private save is on disk. If you stop during W42 after the W41 message, you will start again with W42 preparation. The game can make different random choices on a replay. F8 does not preserve a half-finished spin, purchase or battle.

Keep the whole run folder, including `manifest.json` and `mods`. **Resume.cmd** looks under this copy of AutoBound's `runs\watch-*` folders. It opens the Stage 1 save control and compares the restored field with the previous observation before playing. Each launch gets a new folder. To select an older folder or one stored elsewhere, run `.\AutoBound.cmd -Resume "D:\AutoBound\runs\watch-..."` with its actual path.

You need at least one confirmed checkpoint on the same supported game build. Earlier releases with only a journal, damaged data and defeated sessions cannot resume. A failed resume never starts a fresh run. Closing the game or killing a process cannot create a new checkpoint. If the launcher was interrupted, confirm that the temporary loader was removed before opening the game again.

## Absorption and shopping

AutoBound selects one donor at a time. The main Phantom and Seraph can receive a transfer. A separate check blocks using either one as the donor. The same check protects units the strategy currently keeps for defense and support. An early stand-in or a spare copy can still be used for training.

You can hover over the team during a transfer. A click or drag from your mouse cannot confirm it. AutoBound checks both characters and the imprint again before it accepts the dialog, then verifies the level gain, marks and removal. A mismatch stops play. There is no need to lock the team by hand. AutoBound only releases locks that it placed in an older private session and restored from that save.

The player also checks the current shop stock, sold slots, budget, discounts and redraws before opening the store. It stays on the field when a known current offer needs no action. It opens the store to check uncertain stock and for every purchase or redraw.

If the game leaves a Nudge button enabled and unused after a click, AutoBound can skip that optional assist for the rest of the wave. It verifies the control, board, counters, team and balances first. The report counts this as `nudge_unused`. It never tries a second click to force a shift.

## Options

Run these commands in PowerShell from the repository root.

| Command | Result |
|---|---|
| `.\AutoBound.cmd -Waves 3` | Start at W1 and close after W3. |
| `.\Resume.cmd -Waves 10` | Continue through W10. The limit is the final wave number across all launches. |
| `.\AutoBound.cmd -NoPointer` | Hide the moving guide. |

Without a wave limit, AutoBound plays one run until stopped, defeated or unable to confirm the next action. On game over it records `defeat`, quits Slotbound and removes the temporary loader. The console waits for a key to close. AutoBound never starts another run or retries a defeated one automatically.

## Results

The console prints the local run folder. Read `session.json` for the outcome, `waves.csv` for timing, HP and victories, and `formation.csv` for placements, levels and imprints. A resumed report records `resumed_after` and `completed_here`. Win counts and tables cover only this launch. A blocked run stops before repeating an uncertain transaction. See `mods/blocked.json` when present. Keep the run folder for diagnosis.

`timing.json` shows how long each type of action took, how many shop visits required no purchase or reroll, and how often current stock was skipped. The transfers section separates conversion, insertion, replacement and upgrade. Each duration runs from the drag request to the confirmed result. The median and 95th percentile are in seconds.

If a session is interrupted, check the console for a cleanup warning. Never overwrite a pre-existing loader. A different Steam build needs a fresh catalog review. See the [update guide](Catalog.md) for the capture tools and tests.
