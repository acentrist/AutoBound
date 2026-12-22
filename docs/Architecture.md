# Architecture and verification

The local repository targets Slotbound Stage 1 Endless on Windows. Run the commands here from the checkout root. The Python tools need Python 3.11 or newer. Integration checks use PowerShell 7.2+, Git, the installed game files and the game's LuaJIT library. A running Steam client is needed only for a real launch.

## Running from a checkout

[AutoBound.cmd](../AutoBound.cmd) and [Resume.cmd](../Resume.cmd) start [Watch.ps1](../scripts/Watch.ps1). [Player.ps1](../scripts/Player.ps1) loads the C# sources using PowerShell's built-in `Add-Type` compiler. No Python, .NET SDK, package restore or prebuilt AutoBound binary is required for play.

1. [Player](../runtime/Player.cs) reads the tracked [inputs](../runtime/inputs.json), checks the roster, Lua sources and patch, and compiles the program with the installed [LuaJIT library](../runtime/Lua.cs). `-AssembleOnly` ends here.
2. [Lovely](../scripts/Lovely.ps1) loads the adapter at startup. The launcher checks the archive and DLL, refuses an existing loader and stages the DLL for one session. The adapter needs access to screen controls, roster identities, the in-memory save and input handlers. The policy only receives data.
3. After exit, the launcher checks ownership and the DLL digest before cleanup. [Journal](../runtime/Journal.cs) validates the recorded actions and [checkpoint](../runtime/Checkpoint.cs). [Reports](../runtime/Reports.cs) writes timing, wave and formation tables and the session summary. See [recovery](Watch.md#start-and-stop) after an interruption.

### Game updates

[Installation](../runtime/Installation.cs) reads the Steam app ID, directory and build. On the catalog build all four game files must match. A newer build can proceed with a warning if `Slotbound.exe`, `love.dll` and `lua51.dll` still match. Changed `Slotbound.dat` requires a completed Steam installation and the known data header. This is an initial compatibility check. The [isolation guard](../lua/adapters/Watch/01_guard.lua) and the control, transaction and restore checks remain active.

The manifest records the installed build and file hashes separately from the catalog version. Each new checkpoint uses the installed build. Resume checks the source checkpoint against its original manifest. A changed data file requires a forward update, then [the restore adapter](../lua/adapters/Watch/07_continuation.lua) must reproduce the saved field before play. Developer captures and reference replay still require a reviewed catalog.

### Player inputs

[The generator](../autobound/watch/player_inputs.py) exports the reviewed source order, labels, controls, settings and file hashes. Run `python -m autobound player-inputs --write` after editing those inputs. Commit both files under `runtime/inputs.*` with the source change. Run `python -m autobound player-inputs` to check for drift. The Python tools provide independent reference assembly and journal validation for tests.

### Where to change a value

| Change | Source | Check |
|---|---|---|
| Core priorities, temporary picks, Stone stand order or item priorities | [Menu compiler](../autobound/policy/menus.py) uses catalog keys and checks their identities. | Run `python -m autobound menus --write` and review the generated Lua and CSV changes. |
| Field bounds, placement tolerance, reel length, stable stops, core and item capacities or costs | [Stage 1 rules](../autobound/policy/stage1.py) | Regenerate menus for changes to the exported tables. Check the spacing, Hammer and receipt tests. |
| Starting profile, paid slots, controller version or minimum Nudge observation | [Watch profile](../autobound/watch/profile.py) | Check fresh and resumed sessions. A profile change requires a new review. |
| Screen and delivery method | [Controller routes](../autobound/watch/controls.py) | The same route is compiled into Lua. The verifier independently checks the target, sequence, balances and effect. Historical hold actions are read-only. |
| Pointer travel, frame limits or reveal waits | [Dispatcher](../lua/adapters/Watch/02_events.lua) | Check delayed, missing and stale receipts. A timeout must never repeat a purchase. |

Keep a strategy threshold next to the rule it controls. Keep UI pacing in the adapter. A loader version change goes through the shared archive and DLL pins. Historical simulation inputs retain their recorded values.

## What runs a battle

The accelerated expedition is an AutoBound test harness inside the installed game. AutoBound supplies the isolated run, player decisions and timing. Slotbound supplies the battlefield object, actors, abilities, enemies, combat updates and wave outcomes.

For example, [the private session](../lua/capture/Lab/98_journey.lua) creates a Stage 1 battlefield. Each battle tick advances its study clock and calls the game's `b:update(dt)`. The [wave loop](../lua/capture/Lab/98_series.lua) passes `1/60` and records the game's wave-end event and resulting payouts. The [expedition observer](../lua/simulator/Expedition/00_driver.lua) records what changed. It can call the next update without waiting for the next display frame. The reported speed is simulated encounter time divided by elapsed wall time.

| Execution path | Where actions come from | What the result establishes |
|---|---|---|
| [Expedition](Expedition.md) | A detached run inside Slotbound uses supplied research, a draw label, game handlers, direct placement and controlled selection. | The chosen decisions and the installed combat engine produced that particular path. Animation delays and physical clicks are outside this test. |
| [Practice](Practice.md) | The game loads the active profile. A driver dispatches callbacks and can set up interactions directly. | The observed transactions and battles settled with those unlocks. A blocked mouse click can still go undetected. |
| [Watch](Watch.md) | The adapter resolves controls from the current screen and calls the native controller or roster selection methods during preparation. Speed is read-only. | The game displayed the menus and settled the recorded actions and battles at normal render timing. |
| [Replay](../autobound/policy/policy_replay.py) | A separate LuaJIT state recomputes decisions from archived inputs. Python checks the ledger. | Replay checks consistency without running a second battle. It cannot determine whether another draw would win. |

Every live path keeps saves and score reporting isolated. Internal observations can include the current reel strips. The checkout uses the installed game files.

### Following a visible transaction

The [draw hook](../lua/adapters/Watch/90_loop.lua) observes the current state. It then settles the previous operation or asks the active screen for a new one. Only one operation can be outstanding. The [controller dispatcher](../lua/adapters/Watch/02_events.lua) checks the active section, current control and action-specific preconditions on a later frame. Purchases need a visible shop offer. Roster moves have separate lift, overlap and drop steps. The game's controller bridge can translate a rendered target into its internal press and release handlers. The launcher generates no OS pointer input.

The player checks [delivery frames](../runtime/Actions.cs), [menu outcomes](../runtime/Menus.cs), [reels](../runtime/Reels.cs), [transfers](../runtime/Transfers.cs) and [battle entry](../runtime/Formation.cs). The following Python tools provide a second implementation for comparison. The [screen audit](../autobound/watch/controls.py) checks the observed route and control ID and specifies the expected steps. [PendingAction](../autobound/watch/dispatch.py) matches those steps to one request and requires a later frame for each step and its receipt. [Receipt checks](../autobound/watch/input_checks.py) validate spending, replacements and other effects. [Lineup reconstruction](../autobound/watch/lineup.py) checks the actor IDs at admission and compares placement with actual combat entry. [Journal verification](../autobound/watch/receipts.py) rejects overlapping requests, combat input and mismatched results. Reading an incomplete journal with `--progress` never creates a completed session report.

The [turn driver](../lua/adapters/Watch/60_turn.lua) decides which screen can act next. Each adapter waits for the game to confirm its own operation.

| Operation | Responsible adapter |
|---|---|
| Use Stones or open a Merc Contract before shopping | [Preparation](../lua/adapters/Watch/35_preparation.lua) |
| Arm cores, check spin costs, stop Hammer reels and wait for counters | [Spins](../lua/adapters/Watch/40_spins.lua) |
| Resolve a Nudge or Torch reroll and detect late changes after a skipped assist | [Nudge](../lua/adapters/Watch/42_nudge.lua) |
| Confirm recruitment, promotion and awakening cards | [Classes](../lua/adapters/Watch/46_classes.lua) |
| Lift a unit, check contact with its recipient and release or cancel the drag | [Drag](../lua/adapters/Watch/47_drag.lua) |
| Verify one absorption at a time and place the final lineup | [Roster](../lua/adapters/Watch/50_roster.lua) |

If a third sprite blocks the selected recipient before release, the [spacing adapter](../lua/adapters/Watch/48_separate.lua) can cancel the drag and move the recipient once. The audit requires the original transfer intent on the next lift. The [lock adapter](../lua/adapters/Watch/45_protection.lua) can release a donor already protected by an older private save. No new locks are created. The [legacy reader](../runtime/LegacyGroup.cs) and [reference verifier](../autobound/watch/hold_checks.py) keep read-only checks for historical groups so old checkpoints remain usable. [Timing](../autobound/watch/performance.py) reports confirmed transactions and transfer times by effect.

The [private save guard](../lua/adapters/Watch/01_guard.lua) preserves the native in-memory checkpoint constructor before muting the game's automatic save functions. After settlement the [writer](../lua/adapters/Watch/06_checkpoint.lua) stores the native slot and an independent field observation. It distinguishes numeric and string table indices and commits the file before the receipt. The [reader](../autobound/watch/checkpoints.py) checks the immutable source files, save receipt, native schema and recorded locks in concert with the journal audit. It emits only data literals to a separate launch. The [restore adapter](../lua/adapters/Watch/07_continuation.lua) must match the fresh field observation before reusing IDs and lock permissions. The private slot is never installed as a normal save.

The [player input filter](../lua/adapters/Watch/04_input.lua) sits at `love.handlers` after the native loop is initialized. It leaves mouse motion, resize, focus and quit alone. Controller calls from the adapter use the game's own handlers downstream of this boundary. Speed is the only permitted player action in combat. A mouse release requires a matching button press, a matching active wave and the same visible speed control. F8 sets a stop flag even if the key has been released by the next draw. The [event tests](../tests/watch/test_observer.py) cover the speed button, a controller input, stray releases and crossing screens. The [scene fixture](../tests/watch/test_scene.py) adds conflicting player commands to each frame of a two-wave session.

## Follow one decision

1. [Extract the tables](Catalog.md) into a new build directory. Review changed identities, hooks, costs, eligibility and effects. The [build check](../autobound/catalog/build.py) ties the observations to the four installed binaries.
2. Compile the [roster](../autobound/policy/roster_index.py) from reviewed class and donor measurements and the [awakening order](../autobound/policy/finite_choices.py) from the reviewed effects. The Lua decisions receive simple values for the observed hand, paid roster, equipment and budget.
3. Keep shared decisions in [lua/policy](../lua/policy). The [simulator](../lua/simulator) and [practice adapter](../lua/adapters/Practice) supply observations and dispatch requests in their own environments. The accepted outcome determines the next observation.
4. An expedition records its initial state, ordered action receipts, combat and final envelope. [Campaign validation](../autobound/campaign) reconstructs resource changes, paid occupancy, follower IDs, battle time and the W1000 milestone. [Offline policy replay](../autobound/policy/policy_replay.py) recomputes choices from measured inputs in a new LuaJIT state.
5. [Reports](../autobound/reports) aggregate validated archives. A supplied battle, a callback diagnostic and a continuous start each have their own evidence. A prefix can be inspected during a live run.

## Where changes belong

| Directory | Responsibility |
|---|---|
| [runtime](../runtime) | Player assembly, installation checks, resume, verification and reports |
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

Clone the repository into a new directory, including the tracked data under `output/`. Keep `runs/` local. The [checkout tests](../tests/checks/test_checkout.py) also exercise the CLI from a different working directory.

```powershell
.\AutoBound.cmd -AssembleOnly -Waves 3
```

This checks the installed build and compiles the visible driver without opening Steam, downloading Lovely or installing a loader. The run folder contains the generated Lua and manifest. To test continuation, pass `-Resume` and the full path of a previously verified private run. The launcher writes the new assembly into a separate directory.
