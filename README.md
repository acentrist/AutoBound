# AutoBound

AutoBound plays one Stage 1 Endless run in Slotbound on Windows. It picks cores, shops, spins, trains the team and runs each battle until defeat or manual takeover.

## Run

- Install [PowerShell 7.2+](https://aka.ms/powershell) and check the [required unlocks](docs/Player.md#before-you-start).
- Start Steam and close Slotbound.

```powershell
git clone https://github.com/acentrist/AutoBound.git
cd AutoBound
.\AutoBound.cmd
```

| Command | Controls | Existing save | Empty slot |
|---|---|---|---|
| `.\AutoBound.cmd` | Fast | Wait for Yes / No | Start W1 |
| `.\AutoBound.cmd -Normal` | Normal | Wait for Yes / No | Start W1 |
| `.\AutoBound.cmd -Resume` | Fast | Resume | Stop |
| `.\AutoBound.cmd -Normal -Resume` | Normal | Resume | Stop |

- **Yes** replaces the save and starts W1. **No** keeps the save and returns control to you.
- `-Fast` (default) uses quick inputs. `-Normal` shows the cursor. Both use the in-game 1×–3× battle speed.
- For leaderboard runs, omit `-Speed`. The old `-Speed 100` setting can end in [Not ranked](docs/Speed.md#leaderboard-results).
- `-Resume` requires a compatible Stage 1 Endless save. [Record the last few waves](docs/Player.md#record-the-last-few-waves).

## Controls

- **F8** — Take manual control.
- **F9** — Resume automation in the same game.
- **Ctrl+C** or **Q** in the terminal — End automation and leave Slotbound open.

## Develop

Use Python 3.11+ for development. [Player guide](docs/Player.md) · [Architecture](docs/Architecture.md) · [Game data](docs/Catalog.md) · [Equipment](docs/Equipment.md) · [Timing](docs/Speed.md#late-wave-timing)

```powershell
python -m autobound player-inputs --write
python -m unittest discover -s tests -t . -q
```
