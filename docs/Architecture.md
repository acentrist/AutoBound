# Architecture and verification

[Player guide](Player.md) · [Screen actions](Watch.md) · [Documentation index](README.md)

AutoBound separates decisions from game input. The Lua policy chooses an action from the current field, offers and budget. The running player checks the screen, issues one action and waits for the resulting state. The research tools can apply the policy to recorded observations without opening the game.

## From checkout to game

1. [AutoBound.cmd](../AutoBound.cmd) starts [Watch.ps1](../scripts/Watch.ps1) with PowerShell 7.2 or newer. [Player.ps1](../scripts/Player.ps1) finds the Steam library and compiles the C# runtime in memory. Playing requires no Python or .NET SDK.
2. [Player.cs](../runtime/Player.cs) reads the [tracked inputs](../runtime/inputs.json), verifies the sources and assembles one Lua chunk. [Lua.cs](../runtime/Lua.cs) checks it with Slotbound's LuaJIT. `-AssembleOnly` stops here.
3. [Session.ps1](../scripts/Session.ps1) locks the installation across checkouts. The launcher verifies [Lovely](../scripts/Lovely.ps1), starts the cleanup worker, temporarily installs the loader and launches Slotbound through Steam.
4. [The frame loop](../lua/adapters/Watch/90_loop.lua) handles operator input, observed results and the next screen action. [The session](../lua/adapters/Watch/01_session.lua) sends tagged events to [Console.ps1](../scripts/Console.ps1) through a local named pipe. Disconnecting releases control.
5. The launcher or [cleanup worker](../scripts/Cleanup.ps1) removes the temporary files after Slotbound exits. Both check the loader's [file identity](../runtime/LoaderFile.cs) and digest before removal.

## Where to make a change

- **Team priorities** — Start with [objectives](../lua/policy/Menus/05_objectives.lua). The [intake modules](../lua/policy/Intake) assign roles, choose missing marks and select donors and recipients. See the [lineup](policy/Lineup.md) and [roster tests](../tests/watch/test_prism.py).
- **Offers and purchases** — Edit the [menu rules](../lua/policy/Menus) or the [catalog compiler](../autobound/policy/menus.py). For generated data, run `python -m autobound menus --write` and inspect the changed tables. [Menu tests](../tests/policy/test_menus.py) cover legal hands and tie breakers.
- **Stage rules and opening state** — [Stage 1](../autobound/policy/stage1.py) defines geometry and machine limits. [The player profile](../autobound/watch/profile.py) defines starting resources, slots and Nudge observation limits.
- **Screen behavior** — [Routes](../autobound/watch/controls.py) map actions to screens. [Watch](../lua/adapters/Watch) dispatches and checks the result. Keep waits and input handling here. [Workflow tests](../tests/watch/test_workflows.py) exercise delayed results and changed targets.
- **Launch options** — Keep [Watch.ps1](../scripts/Watch.ps1), [Player.cs](../runtime/Player.cs) and [offline assembly](../autobound/watch/assemble.py) aligned. In the assembly manifest, `speed` is 1 for normal play, a positive integer above 1 for a fixed target or `null` for maximum speed. The [player tests](../tests/checks/test_player.py) compare launch modes and exercise the console with a temporary Steam library.

### Adding a Lua source

Use a unique `Group/filename.lua` key. [The workspace index](../autobound/workspace.py) maps keys to files. Add live sources to [the assembly order](../autobound/watch/assemble.py) or the shared [menu list](../autobound/policy/menus.py). The [input generator](../autobound/watch/player_inputs.py) and Python assembler share `SOURCES`. [Scene tests](../tests/watch/test_scene.py) check the order and detect missing modules.

### Adding a developer command

Register a module with a `__main__` entry point in [cli.py](../autobound/cli.py). Use `python -m autobound <command>` from the root. [ab.py](../ab.py) also supports capture scripts that run from a different working directory.

## Local checks

Run these from the repository root. Development uses Python 3.11 or newer. The Lua and launcher checks need the installed game files on Windows.

After editing a player input, regenerate the manifest and commit both `runtime/inputs.json` and `runtime/inputs.sha256` with the source changes.

```powershell
python -m autobound player-inputs --write
python -m autobound player-inputs
```

For a quick check of the player, run the relevant tests and compile a launch without starting Steam or installing a DLL.

```powershell
python -m unittest -q tests.checks.test_docs tests.checks.test_layout tests.checks.test_player tests.policy.test_menus tests.watch.test_scene
.\AutoBound.cmd -AssembleOnly -Speed -Resume
```

For a broader check, verify the bundled evidence and compile the scheduled programs in a new directory.

```powershell
python -m autobound check-release --require-lua --require-perfect
pwsh -NoProfile -File .\scripts\Test-Assembly.ps1
```

Use `--with-mechanics` only with a [full local capture](Catalog.md#working-with-a-full-mechanics-capture). The [catalog guide](Catalog.md#reproduce-the-included-strategy-evidence) also covers replaying the five strategy studies.

## Game updates

[Installation.cs](../runtime/Installation.cs) checks the Steam app, library, build and file hashes. On the catalog build all four files must match. A newer build may change `Slotbound.dat` if Steam has finished updating it, the data header matches and all three executable files are unchanged. The launcher warns and continues with screen and transaction checks.

The [Python assembler](../autobound/watch/assemble.py) and reproducible captures require a reviewed build. Use the [catalog refresh procedure](Catalog.md#refresh-after-an-update) to evaluate a new build.

## Research captures

[Capture.ps1](../scripts/Capture.ps1) handles the Steam installation and process lifetime. The [capture builder](../autobound/capture/assemble_capture.py) validates the schedule and the [collector](../autobound/capture/collector.py) stages Lua in a new directory. [Preflight](../autobound/checks/expedition_preflight.py) checks the resulting files before a launch. See [offline capture checks](Catalog.md#check-a-capture-without-launching-slotbound).

[Policy layers](../autobound/policy/program.py) define the order shared by practice and simulation. Practice excludes detached battlefield adapters. Expedition hooks apply to copies of the two Lab sources in the new workspace. The [capture tests](../tests/checks/test_capture_build.py) compare generated programs with recorded study hashes.

## Replaying older results

- [Expedition](Expedition.md) uses a detached battlefield inside Slotbound. The [simulator](../lua/simulator) supplies observations and actions. The game resolves combat.
- [Practice](Practice.md) uses game callbacks. [The visible player](Watch.md) also checks the screen and input state.
- [Policy replay](../autobound/policy/policy_replay.py) recomputes decisions in a separate LuaJIT state. [Campaign checks](../autobound/campaign) reconcile resources and wave outcomes. [Reports](../autobound/reports) summarize the resulting evidence.

The [study configurations](../config) and [archives](../output) depend on specific source bytes and assembly order. Preserve those inputs when editing live behavior. [Provenance checks](../autobound/strategy/provenance.py) recognize only the [recorded analyzer relocations](../config/analyzer_migration.json). Use a separate live module for changes that should leave a recorded study reproducible.
