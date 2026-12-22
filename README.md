# AutoBound

AutoBound automates one Stage 1 Endless run in the Windows Steam version of Slotbound. It picks core rate-ups and Stones, buys and rerolls items, spins the reels, and manages recruitment, promotions, awakenings, imprints and formation.

The strategy builds around Phantom early, then develops Seraph and a team of followers and support archers.

## Run

Install [PowerShell 7.2+](https://aka.ms/powershell) and check the [required unlocks](docs/Player.md#before-you-start). Start Steam and close Slotbound.

```powershell
git clone https://github.com/acentrist/AutoBound.git
cd AutoBound
.\AutoBound.cmd
```

**AutoBound.cmd** starts a new run and can replace your Stage 1 Endless save. Double-click **Resume.cmd** to continue that save. The first launch downloads [Lovely](https://github.com/ethangreen-dev/lovely-injector). AutoBound starts Slotbound through Steam.

Press **F8** to take control. AutoBound stops on defeat. Keep the console open until you close the game. [Player guide](docs/Player.md)

## Develop

Use Python 3.11+ for data generation and tests. After editing the Lua sources or decision tables, refresh the player inputs and run the checks from the repository root.

```powershell
python -m autobound player-inputs --write
python -m unittest discover -s tests -t . -q
```

[Architecture](docs/Architecture.md) · [Updating game data](docs/Catalog.md) · [Documentation](docs/README.md)
