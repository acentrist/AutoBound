# AutoBound

AutoBound automates **Stage 1 Endless** in Slotbound. It spins the reels, chooses cores, and buys items, then upgrades and deploys your team for each battle. It stops on defeat.

## Quick start

- Windows with [PowerShell 7.2 or later](https://aka.ms/powershell)
- Slotbound installed through Steam with everything unlocked

Clone the repository once in PowerShell.

```powershell
git clone https://github.com/acentrist/AutoBound.git
Set-Location AutoBound
```

Keep Steam running. If Slotbound is open, exit it first. AutoBound launches the game through Steam and loads Lovely automatically.

Run these commands from the `AutoBound` folder. Keep the terminal open to monitor progress.

### Start at wave 1

```powershell
.\AutoBound.cmd -Speed
```

- If prompted, choose **Yes** to replace your save or **No** to cancel.
- Stone purchases spend Originite from your profile. Add `-SkipStand` to skip them.

### Continue a saved run

```powershell
.\AutoBound.cmd -Speed -Resume
```

If there’s no compatible save, AutoBound stops.

### Speed

- `-Speed` runs as fast as the PC allows while keeping the game visible.
- `-Speed 100` targets 100×. Replace `100` with another positive integer to set a different target.
- Omit `-Speed` to show the cursor and use the in-game 1×–3× speed.

## Controls

- **F8** in Slotbound pauses automation and gives you control.
- **F9** resumes automation in the same session.
- **Q** or **Ctrl+C** in the terminal stops AutoBound and leaves Slotbound open.

## Development

Read [Architecture and verification](docs/Architecture.md), then find the relevant guide in the [documentation index](docs/README.md).
