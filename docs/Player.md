# Player guide

See [Quick start](../README.md#quick-start) for installation. AutoBound plays one Stage 1 Endless run with Nudge. It assumes all upgrades are unlocked and uses your Slotbound save and Steam profile.

## Starting a run

Run the following commands from the `AutoBound` folder.

```powershell
.\AutoBound.cmd -Speed
```

- Without `-Resume`, AutoBound automatically replaces your Stage 1 Endless save.
- A new run can spend Originite on the opening Stone stand. Add `-SkipStand` to skip this purchase.
- To load a save, add `-Resume`. AutoBound checks the Stage 1 Endless save, skips the opening purchases and stops if the save is missing or incompatible. It never falls back to a new run.

## Choosing a pace

- **Accelerated** — Use `-Speed` to run the game as fast as your PC allows.
- **Normal** — Omit `-Speed` to show the cursor and use the selected 1×, 2× or 3× battle speed. Moving your mouse temporarily restores the regular cursor. The Windows pointer stays under your control.

Accelerated play skips cursor animation. The terminal shows the actual battle speed, which can drop in crowded fights. Acceleration can change outcomes. Ranking is not guaranteed. You can hover to inspect units and use the in-game speed controls in all modes.

In both modes, `Training complete | Deploying without spins` means the team is ready to fight. AutoBound skips optional spins and absorptions for that wave. It [checks the team](policy/Lineup.md#when-training-pauses) again every wave and resumes training for the W1001 lineup change.

## Stop and resume

- Press **F8** in Slotbound to take control. Acceleration stops, the game keeps running, and Slotbound still decides when to save.
- Press **F9** to resume automation in that session. Finish any drag or choice first. If the console asks you to wait, retry once the screen settles.
- Press **Q** or **Ctrl+C** in the terminal to end automation and leave the game open. Closing the terminal also ends automation.
- Defeat, the requested wave limit or a failed action check ends the session. AutoBound never starts another run automatically.

### Record the last few waves

1. Run `.\AutoBound.cmd -Speed -Waves 1597`. Add `-Resume` if you already have a save. The limit is the final wave number, so both commands stop after clearing W1597.
2. Return to the main menu without retiring. Check the saved wave and close Slotbound.
3. Start recording and run `.\AutoBound.cmd -Resume`.

`-Waves` accepts 1 through 9999. Omit it or use `0` to play without a limit. A save already past the limit stops the launch.

## If a battle stops progressing

The terminal reports preparation time, battle time and elapsed real time. Summons can raise the combined `enemy HP`. When one boss is alive, check these readings instead.

- `boss HP` tracks that boss alone. `boss Blind` shows how many battle seconds of Blind remain.
- `followers` counts living recruits. If AutoBound identified the Seraph with Overlord at battle entry, `recruiter alive` or `recruiter down` shows its current state. The Seraph level at the end of the line is its entry level.

Each line is a snapshot. Brief gaps in Blind can occur between updates.

**Possible stall** is a warning. AutoBound keeps playing. After 420 battle seconds, it watches for 300 seconds without followers and less than 0.01 percentage points of HP change. It tracks the lone boss if present, otherwise each living enemy. To inspect the field, press **F8**.

## Troubleshooting

- **Already running** — Close Slotbound first. The launcher needs to load Lovely when the game starts. Only one session can use the installation.
- **A different loader is already installed** — Check the existing `winmm.dll`. AutoBound removes its own temporary loader after the game closes and can recover an interrupted launch. It leaves an unrecognized loader in place.
- **Not ready for** — A control never became available. **No receipt for** — AutoBound issued the action and could not confirm its result. Check the game before repeating a purchase or transfer. See [screen actions](Watch.md).
- **No safe donor** — Inspect locks and paid slots. AutoBound preserves locks. If it hands you control, make room and press **F9**.

## Updates

Close Slotbound and run `git pull --ff-only` from the `AutoBound` folder. A newer Steam build can proceed with a warning when the executable files and data format still match. Changed executables, an unfamiliar data format or modified files on the catalog build require a [compatibility review](Architecture.md#game-updates).
