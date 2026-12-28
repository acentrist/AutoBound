# AutoBound

AutoBound automates **Stage 1 Endless** in Slotbound. It spins the reels, selects cores, buys items, upgrades units, and sets your formation before each battle. It stops on defeat.

## Quick start

- Windows with [PowerShell 7.2 or later](https://aka.ms/powershell)
- A Slotbound profile with everything unlocked

AutoBound has been tested with **Slotbound 1.0.5** (build `27477013`). Compatibility with other versions is not guaranteed.

```powershell
git clone https://github.com/acentrist/AutoBound.git
cd AutoBound
```

Keep Steam running and close Slotbound. Run one of the commands below from the `AutoBound` folder. AutoBound launches Slotbound and loads Lovely automatically. Keep the terminal open to monitor progress.

- **New runs automatically replace your Stage 1 Endless save.** Add `-SkipStand` to skip the opening Stone purchase and keep your Originite.
- `-Resume` loads your saved run. If the save is missing or incompatible, AutoBound stops.

### Accelerated mode

`-Speed` runs the game as fast as your PC allows and skips cursor animation.

**New run**

```powershell
.\AutoBound.cmd -Speed
```

**Resume**

```powershell
.\AutoBound.cmd -Speed -Resume
```

### Normal mode

AutoBound shows the cursor and uses your selected in-game battle speed (1×, 2× or 3×).

**New run**

```powershell
.\AutoBound.cmd
```

**Resume**

```powershell
.\AutoBound.cmd -Resume
```

## Controls

- **F8** in Slotbound pauses automation and gives you control.
- **F9** resumes automation in the same session.
- **Q** or **Ctrl+C** in the terminal stops AutoBound and leaves Slotbound open.

## Development

Read [Architecture and verification](docs/Architecture.md), then find the relevant guide in the [documentation index](docs/README.md).
