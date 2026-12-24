# Architecture and verification

The local repository targets Slotbound Stage 1 Endless on Windows. Run the commands here from the checkout root. The Python tools need Python 3.11 or newer. Integration checks use PowerShell 7.2+, Git, the installed game files and the game's LuaJIT library. A running Steam client is needed only for a real launch.

## Running from a checkout

[AutoBound.cmd](../AutoBound.cmd) and [Resume.cmd](../Resume.cmd) start [Watch.ps1](../scripts/Watch.ps1). [Player.ps1](../scripts/Player.ps1) loads the C# sources using PowerShell's built-in `Add-Type` compiler. No Python, .NET SDK, package restore or prebuilt AutoBound binary is required for play.

1. [Player](../runtime/Player.cs) reads the tracked [inputs](../runtime/inputs.json), checks the roster, Lua sources and patch, and compiles the program with the installed [LuaJIT library](../runtime/Lua.cs). `-AssembleOnly` ends here.
2. The launcher checks the [Lovely](../scripts/Lovely.ps1) archive and DLL. [Session.ps1](../scripts/Session.ps1) locks the installation across checkouts and records the temporary DLL's [Windows file ID](../runtime/LoaderFile.cs) before renaming it into place.
3. The [session adapter](../lua/adapters/Watch/01_session.lua) sends progress to the terminal over a named pipe. It checks the connection before each input and while waiting. A disconnect ends automation, releases held units, removes input filters and restores the game's render loop.
4. The launcher returns immediately when automation ends. A [cleanup process](../scripts/Cleanup.ps1) waits for the installation lock and game exit if the launcher exits first. Both paths verify ownership and the DLL digest before removal. A later launch can finish an interrupted cleanup.

### Game updates

[Installation](../runtime/Installation.cs) reads the Steam app ID, directory and build. On the catalog build all four game files must match. A newer build can proceed with a warning if `Slotbound.exe`, `love.dll` and `lua51.dll` still match. Changed `Slotbound.dat` requires a completed Steam installation and the known data header. The adapters still check controls, transactions and the selected save during play.

The offline assembly manifest records the installed build and file hashes separately from the catalog version. Developer captures and reference replay still require a reviewed catalog.

### Player inputs

[The generator](../autobound/watch/player_inputs.py) exports the reviewed source order, labels, controls, settings and file hashes. Run `python -m autobound player-inputs --write` after editing those inputs. Commit both files under `runtime/inputs.*` with the source change. Run `python -m autobound player-inputs` to check for drift. The Python tools provide independent reference assembly and journal validation for tests.

### Where to change a value

| Change | Source | Check |
|---|---|---|
| Core priorities, temporary picks, Stone stand order or item priorities | [Menu compiler](../autobound/policy/menus.py) uses catalog keys and checks their identities. | Run `python -m autobound menus --write` and review the generated Lua and CSV changes. |
| Field bounds, placement tolerance, reel length, stable stops, core and item capacities or costs | [Stage 1 rules](../autobound/policy/stage1.py) | Regenerate menus for changes to the exported tables. Check the spacing, Hammer and receipt tests. |
| Starting profile, paid slots, controller version or minimum Nudge observation | [Watch profile](../autobound/watch/profile.py) | Check fresh and resumed sessions. A profile change requires a new review. |
| Screen and delivery method | [Controller routes](../autobound/watch/controls.py) | The same route is compiled into Lua. The verifier independently checks the target, sequence, balances and effect. Historical hold actions are read-only. |
| Action readiness and reveal waits | [Dispatcher](../lua/adapters/Watch/02_events.lua) | Check delayed, missing and stale receipts. A timeout must never repeat a purchase. |

Keep a strategy threshold next to the rule it controls. Keep UI pacing in the adapter. A loader version change goes through the shared archive and DLL pins. Historical simulation inputs retain their recorded values.

## What runs a battle

The accelerated expedition is an AutoBound test harness inside the installed game. AutoBound supplies the isolated run, player decisions and timing. Slotbound supplies the battlefield object, actors, abilities, enemies, combat updates and wave outcomes.

For example, [the private session](../lua/capture/Lab/98_journey.lua) creates a Stage 1 battlefield. Each battle tick advances its study clock and calls the game's `b:update(dt)`. The [wave loop](../lua/capture/Lab/98_series.lua) passes `1/60` and records the game's wave-end event and resulting payouts. The [expedition observer](../lua/simulator/Expedition/00_driver.lua) records what changed. It can call the next update without waiting for the next display frame. The reported speed is simulated encounter time divided by elapsed wall time.

| Execution path | Where actions come from | What the result establishes |
|---|---|---|
| [Expedition](Expedition.md) | A detached run inside Slotbound uses supplied research, a draw label, game handlers, direct placement and controlled selection. | The chosen decisions and the installed combat engine produced that particular path. Animation delays and physical clicks are outside this test. |
| [Practice](Practice.md) | The game loads the active profile. A driver dispatches callbacks and can set up interactions directly. | The observed transactions and battles settled with those unlocks. A blocked mouse click can still go undetected. |
| [Watch](Watch.md) | The adapter resolves controls from the current screen and calls the native controller or roster selection methods during preparation. | The game displays the menus and settles each operation and battle. Fast and Normal use the original game clock by default. |
| [Replay](../autobound/policy/policy_replay.py) | A separate LuaJIT state recomputes decisions from archived inputs. Python checks the ledger. | Replay checks consistency without running a second battle. It cannot determine whether another draw would win. |

The visible player leaves saves, achievements and leaderboard processing to Slotbound. The practice and expedition tools retain their isolation. Internal observations can include the current reel strips. The checkout uses the installed game files.

### Following a visible transaction

The [draw hook](../lua/adapters/Watch/90_loop.lua) observes the current state. It then settles the previous operation or asks the active screen for a new one. Only one operation can be outstanding. The [controller dispatcher](../lua/adapters/Watch/02_events.lua) checks the active section, control and action-specific preconditions before dispatch. Purchases need a visible shop offer. Roster moves have separate lift, overlap and drop steps. The game's controller bridge can translate a rendered target into its internal press and release handlers. The launcher generates no OS pointer input.

The [player tests](../tests/checks/test_player.py) run the assembled Lua against a deterministic screen fixture. They check handler identity, normal and resumed entry, single-run termination and control handoff. The launcher test connects LuaJIT to a real named pipe while simulating Steam and the game process.

The [historical fixtures](../tests/watch/replay.py) exercise receipt checks with the same decision and screen modules. Their file writers, profile isolation and private slot restoration live under `tests/`. The [journal verifier](../autobound/watch/receipts.py) remains available for archived sessions through `python -m autobound watch --progress` and `--verify`. The player does not load any of those modules.

Input pacing and the game clock are independent. `Watch.fast` enables direct actions and removes cursor delays. Fast and Normal both pass through the original `love.update` and its time step. When resuming, the dispatcher rechecks the selected save on the next frame before opening it.

Only `-Speed` above 1 enables the [experimental clock](../lua/adapters/Watch/80_clock.lua). It wraps `love.update`, limits wall time per batch and samples enemy control after each step. A temporary speed getter can apply during one late battle update. A prompt, pause or manual takeover discards accumulated time. Reel and roster receipts can resolve inside a batch. This changes the [time recorded by Slotbound](Speed.md#leaderboard-results).

The [turn driver](../lua/adapters/Watch/60_turn.lua) decides which screen can act next. Each adapter waits for the game to confirm its own operation.

| Operation | Responsible adapter |
|---|---|
| Use Stones or open a Merc Contract before shopping | [Preparation](../lua/adapters/Watch/35_preparation.lua) |
| Arm cores, check spin costs, stop Hammer reels and wait for counters | [Spins](../lua/adapters/Watch/40_spins.lua) |
| Resolve a Nudge or Torch reroll and detect late changes after a skipped assist | [Nudge](../lua/adapters/Watch/42_nudge.lua) |
| Confirm recruitment, promotion and awakening cards | [Classes](../lua/adapters/Watch/46_classes.lua) |
| Lift a unit, check contact with its recipient and release or cancel the drag | [Drag](../lua/adapters/Watch/47_drag.lua) |
| Verify one absorption at a time and place the final lineup | [Roster](../lua/adapters/Watch/50_roster.lua) |

If a third sprite blocks the selected recipient before release, the [spacing adapter](../lua/adapters/Watch/48_separate.lua) can cancel the drag and move the recipient once. The next lift must match the original transfer. The [donor check](../lua/adapters/Watch/45_protection.lua) protects retained team members. Existing locks stay in place.

The [resume adapter](../lua/adapters/Watch/07_resume.lua) observes the Stage 1 Endless slot through the main menu. It selects the game's save control and checks the resulting field before play. [Battle settlement](../lua/adapters/Watch/60_turn.lua) reads the battlefield directly, including HP, shield use, casualties and game over.

The [input filter](../lua/adapters/Watch/04_input.lua) sits at `love.handlers`. It passes pointer motion, window events, the battle speed control and clicks on the active save confirmation. The [manual controls](../lua/adapters/Watch/08_manual.lua) release any held unit and discard pending input on F8. F9 reads the current menu or battlefield and rebuilds the plan. The [player tests](../tests/checks/test_player.py) cover confirmation, handoff and purchases during manual play.

## Follow one decision

1. [Extract the tables](Catalog.md) into a new build directory. Review changed identities, hooks, costs, eligibility and effects. The [build check](../autobound/catalog/build.py) ties the observations to the four installed binaries.
2. Compile the [roster](../autobound/policy/roster_index.py) from reviewed class and donor measurements and the [awakening order](../autobound/policy/finite_choices.py) from the reviewed effects. The Lua decisions receive simple values for the observed hand, paid roster, equipment and budget.
3. Keep shared decisions in [lua/policy](../lua/policy). The [simulator](../lua/simulator) and [practice adapter](../lua/adapters/Practice) supply observations and dispatch requests in their own environments. The accepted outcome determines the next observation.
4. An expedition records its initial state, ordered action receipts, combat and final envelope. [Campaign validation](../autobound/campaign) reconstructs resource changes, paid occupancy, follower IDs, battle time and the W1000 milestone. [Offline policy replay](../autobound/policy/policy_replay.py) recomputes choices from measured inputs in a new LuaJIT state.
5. [Reports](../autobound/reports) aggregate validated archives. A supplied battle, a callback diagnostic and a continuous start each have their own evidence. A prefix can be inspected during a live run.

## Where changes belong

| Directory | Responsibility |
|---|---|
| [runtime](../runtime) | Player assembly, installation checks and Lua compilation |
| [autobound/core](../autobound/core) | Checked LuaJIT states, data literals, strict JSON parsing, stable files and counters for failed observations |
| [autobound/catalog](../autobound/catalog) | Table normalization, build matching, data export, SQLite and snapshot replay |
| [autobound/mechanics](../autobound/mechanics) | Independent battle, roster, economy, reel and cross-wave rule checks |
| [autobound/policy](../autobound/policy) | Data compilation, decision replay, state inspection and projections |
| [autobound/campaign](../autobound/campaign) | Continuous expedition accounting, fixed clock and archives |
| [autobound/studies](../autobound/studies) | Supplied and isolated experiments, including practice |
| [autobound/strategy](../autobound/strategy) | The five original strategy studies, economic comparisons and forecasts |
| [autobound/checks](../autobound/checks) | Reject incompatible assemblies, recheck evidence and rebuild reports |
| [lua/capture](../lua/capture) | Catalog and Lab observers retained for historical builds |
| [lua/policy](../lua/policy) | Decision functions and generated orders shared across execution modes |
| [lua/simulator](../lua/simulator) | Detached game objects, controlled inputs and instrumentation |
| [lua/studies](../lua/studies) | Focused experiments with supplied states |
| [lua/adapters](../lua/adapters) | Dispatch and observe actions during an installed game session |
| [autobound/watch](../autobound/watch) | Generate player inputs and independently check assembly and recorded actions |
| [lua/verification](../lua/verification) | Decisions checked in a separate LuaJIT process or state |
| [config](../config) | Fixed study schedules, verified source identities and migration records |
| [scripts](../scripts), [sql](../sql), [tests](../tests) | Windows integration, example queries and tests grouped by feature |
| [output](../output) | Pinned observations, compact archives, derived tables and reports |

### Adding a command

Add a module with a normal `if __name__ == "__main__"` entry point. Register the module in [cli.py](../autobound/cli.py). Use `python -m autobound <command>` from the root. The developer capture script calls [ab.py](../ab.py) through its absolute path and preserves the caller's working directory for output paths. Both paths use the same dispatcher.

### Adding Lua code

A manifest records stable names such as `Roster/10_transfer.lua`. The [workspace index](../autobound/workspace.py) resolves those keys to the grouped source files and supplies the same map to PowerShell. Duplicate or unknown keys are errors. Group names and file names determine the order within a compiled collection. The simulator patch applies only to a staging copy of the Lab. Preserve the exact bytes and order of any scheduled or archived program. Add a separate overlay when a change should affect future starts only.

### Reproducing source fingerprints

The original [catalog writer](../autobound/catalog/analyze.py) and all recorded Lua sources retain their exact bytes. The package move changed Python imports. Each of the 18 affected strategy analyzers has an [explicit digest pair](../config/analyzer_migration.json) that links the source in commit `345cfbb` with the relocated version. [Replay](../autobound/strategy/provenance.py) permits that exact translation for historical metadata. Any other code change, differing data, changed catalog or output hash still fails. New exports retain the current analyzer hashes. The compressed original observations and published strategy snapshots remain unchanged.

## Local checks

```powershell
python -B -X utf8 -m autobound --help
python -B -X utf8 -m unittest -q tests.policy.test_finite_choices tests.campaign.test_battle_clock tests.checks.test_layout
python -B -X utf8 -m autobound check-release --require-lua --require-perfect
pwsh -NoProfile -File .\scripts\Test-Assembly.ps1
```

The last command assembles the four fixed panels plus Endurance, practice, the roster probe and [Watch](Watch.md) in a fresh directory. It checks signatures, syntax and the pinned bytes where available. It never stages the loader or starts Steam. The default suite uses the bundled evidence. Add `--with-mechanics` for the [full catalog and database checks](Catalog.md#working-with-a-full-mechanics-capture). See the [five-study replay](Catalog.md#reproduce-the-included-strategy-evidence) for the older strategy reports.

Run [a private expedition](Expedition.md#make-another-private-capture) or [a practice check](Practice.md#run-locally) only with Slotbound closed. Give each session a new destination. Keep diagnostic files and the temporary loader outside the published evidence.

## Checking the launcher from a clone

Clone the repository into a new directory, including the tracked data under `output/`. The [checkout tests](../tests/checks/test_checkout.py) also exercise the CLI from a different working directory.

```powershell
.\AutoBound.cmd -AssembleOnly -Waves 3
```

This checks the installed build and compiles the visible driver without opening Steam, downloading Lovely or installing a loader. The output folder contains the generated Lua, Lovely patch and manifest. The player starts a new run by default. Add `-Resume` to load an existing Stage 1 Endless save.
