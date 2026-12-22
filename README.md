# AutoBound

Plays one Stage 1 Endless run in Slotbound on Windows, from core selection and shopping to spins, upgrades and formation.

## Run

- Install [PowerShell 7.2+](https://aka.ms/powershell) and check the [required unlocks](docs/Player.md#before-you-start).
- Start Steam and close Slotbound.

```powershell
git clone https://github.com/acentrist/AutoBound.git
cd AutoBound
.\AutoBound.cmd
```

- **AutoBound.cmd** starts a new run. Click **Yes** to replace an existing save or **No** to cancel.
- **Resume.cmd** loads your Stage 1 Endless save.

## Controls

- **F8** — Pause automation and play manually.
- **F9** — Resume automation in the same game.
- **Ctrl+C** or **Q** in the terminal — End automation and leave Slotbound open.

## Develop

Use Python 3.11+ for development. [Player guide](docs/Player.md) · [Architecture](docs/Architecture.md) · [Game data](docs/Catalog.md)

```powershell
python -m autobound player-inputs --write
python -m unittest discover -s tests -t . -q
```
