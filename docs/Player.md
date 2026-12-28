# Player guide

Use [Quick start](../README.md) for installation. AutoBound plays one Stage 1 Endless run with Nudge. It assumes all upgrades are unlocked and uses your Slotbound save and Steam profile.

## Starting a run

From the checkout root, run this command to start at W1.

```powershell
.\AutoBound.cmd -Speed
```

- If Slotbound asks to replace a save, AutoBound waits for your click. **Yes** starts over. **No** cancels and gives you manual control.
- A new run can spend Originite on the opening Stone stand. Add `-SkipStand` to skip this purchase.
- To load a save, add `-Resume`. AutoBound checks the Stage 1 Endless save, skips the opening purchases and stops if the save is missing or incompatible. It never falls back to a new run.

## Choosing a pace

- **Maximum** — Use `-Speed` alone to run as fast as possible between draws. Add `-Resume` to continue a saved run.
- **Fixed target** — Use `-Speed 100` for 100× or supply another positive integer, such as `-Speed 10000`. A higher target only helps when the PC has time for more updates.
- **Normal** — Omit `-Speed` or use `-Speed 1` to show the cursor and use the selected 1×, 2× or 3× battle speed. Moving your mouse temporarily restores the regular cursor. The Windows pointer stays under your control.

Accelerated play skips cursor animation. The terminal shows the actual battle speed, which can drop in crowded fights. Acceleration can change outcomes. Ranking is not guaranteed. You can hover to inspect units and use the in-game speed controls in all modes.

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

The terminal reports real preparation time, battle time and how long combat took on your clock. `enemy HP` combines the living enemies, so summons can raise it. When one boss remains, track `boss HP` for that target.

**Possible stall** is a warning. AutoBound keeps playing. After 420 battle seconds, it watches for 300 seconds without followers and less than 0.01 percentage points of HP change. It tracks the lone boss if present, otherwise each living enemy. To inspect the field, press **F8**.

## Troubleshooting

- **Already running** — Close Slotbound first. The launcher needs to load Lovely when the game starts. Only one session can use the installation.
- **A different loader is already installed** — Check the existing `winmm.dll`. AutoBound removes its own temporary loader after the game closes and can recover an interrupted launch. It leaves an unrecognized loader in place.
- **Not ready for** — A control never became available. **No receipt for** — AutoBound issued the action and could not confirm its result. Check the game before repeating a purchase or transfer. See [screen actions](Watch.md).
- **No safe donor** — Inspect locks and paid slots. AutoBound preserves locks. If it hands you control, make room and press **F9**.

## Updates

Close Slotbound and run `git pull --ff-only` in the checkout. A newer Steam build can proceed with a warning when the executable files and data format still match. Changed executables, an unfamiliar data format or modified files on the catalog build require a [compatibility review](Architecture.md#game-updates).
