# AutoBound · Slotbound Stage 1 Endless

AutoBound plays **one private run** in the Windows Steam version of Slotbound. It uses the game's screens and native battle speed. It keeps checkpoints in this checkout, leaves normal saves alone and disables achievements and leaderboard submissions. Defeat ends the session.

## Clone and run

Use an account with access to the private repository. You need Git, Python 3.11+, PowerShell 7.2+ and Steam build **27477013**. Check the [required profile and unlocks](docs/Player.md#before-you-start) first.

```powershell
git clone https://github.com/acentrist/AutoBound.git
cd AutoBound
.\AutoBound.cmd -AssembleOnly -Waves 3
```

The last command is an optional offline check. It verifies the installation and compiles the driver without opening the game. There is no packaging step or Python dependency installation. Keep the tracked `output/` data in place.

Start Steam and close Slotbound. The first play session downloads a verified copy of Lovely. The launcher stages its loader for one session and removes it after the game exits. [Why the player uses Lovely](docs/Architecture.md#running-from-a-checkout)

| Goal | From the checkout root |
|---|---|
| Start a fresh run | [AutoBound.cmd](AutoBound.cmd) |
| Continue from the last confirmed checkpoint | [Resume.cmd](Resume.cmd) |
| Stop after the third wave | `.\AutoBound.cmd -Waves 3` |
| Stop safely during play | Press **F8** in Slotbound and wait for cleanup. |

Hover to inspect a unit. You can change the native 1×, 2× or 3× battle speed. Other manual gameplay input is ignored. Each launch writes to a new directory under `runs/`. That directory stays on your machine. [Player guide](docs/Player.md) · [Reports and troubleshooting](docs/Watch.md#local-diagnostics)

## Updating

After the session closes, use `git pull --ff-only` in the same checkout. A different Slotbound build requires a [catalog review](docs/Catalog.md). A new clone has no private checkpoints. Use [an explicit run directory](docs/Player.md#stop-and-resume) to continue from another checkout.

## What has been verified

Two simulated starts reached W1000 at 7 HP. Endurance 6101 reached W1400 before the operator stopped during W1401. Simulation used the installed combat engine with supplied research and a private draw generator. An earlier visible player won W1–151. A later resume test won W58–65 from a W57 checkpoint. **A continuous W1000 on the current visible player remains unverified.**

[Project status](docs/Plan.md) · [Evidence by run](output/stage1-27477013/expeditions/Results.md) · [Architecture and tests](docs/Architecture.md) · [Documentation index](docs/README.md)
