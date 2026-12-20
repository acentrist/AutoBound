# Slotbound · Stage 1 Endless

A build-specific catalog and repeatable data export for the Windows Steam edition. The reference snapshot comes from the game's own Lua tables and read-only queries during initialization. It contains no player history, game code, credentials, or third-party wiki records. The game language setting is unchanged.

**Start with [the English index](output/build-27477013-a7026c71322c/index_en.json)** for name lookup, [the mechanics notes](Mechanics.md) for verified examples and unresolved questions, or [the manifest](output/build-27477013-a7026c71322c/manifest.json) for provenance.

## What is here

The reference build is **27477013**, game **1.0.5**, Steam app **4459590**. The runtime reports LÖVE 11.5 and LuaJIT 2.1.1700008891. Two separate starts produced matching category records. Two values inside a runtime lookup table varied. [The comparison](repeatability.json) preserves both observations.

| Files under `output/build-27477013-a7026c71322c/` | Contents | Interpretation |
|---|---|---|
| [characters](output/build-27477013-a7026c71322c/characters.json), [character aliases](output/build-27477013-a7026c71322c/character_aliases.json) | 148 subclass stat records with English labels, HP, ATK, attack speed, distance and linked IDs | The stat registry is only one view of the roster. Missing keys do not establish a unit is absent. |
| [skills](output/build-27477013-a7026c71322c/skills.json), [traits](output/build-27477013-a7026c71322c/traits.json), [imprints](output/build-27477013-a7026c71322c/imprints.json) | 125 skills, 32 random options, 33 imprint definitions | Per-level parameters and runtime values are preserved where available. |
| [cores](output/build-27477013-a7026c71322c/cores.json), [machines](output/build-27477013-a7026c71322c/machines.json) | 48 cores with IDs, triggers and machine restrictions | Includes Nudge and Blast. The detailed tables retain names from the original locale. |
| [Stage 1 items](output/build-27477013-a7026c71322c/items_stage1.json), [all items](output/build-27477013-a7026c71322c/items_all.json) | 42 Stage 1 candidates out of 63 definitions | The filter uses the game's stage check. Unlocks, equipment and purchase state still affect availability. |
| [stones](output/build-27477013-a7026c71322c/stones.json), [quests](output/build-27477013-a7026c71322c/quests.json) | 15 stones and 68 quests | Use `probs`, `special` and `effect` when stone description text is empty. |
| [awakening owners](output/build-27477013-a7026c71322c/awakening_owners.json), [candidates](output/build-27477013-a7026c71322c/awakenings.json), [rules](output/build-27477013-a7026c71322c/awakening_rules.json) | 62 owner pools and 177 candidates | Owner IDs and candidate IDs occupy different namespaces. Resolve references by category. |
| [factions](output/build-27477013-a7026c71322c/factions.json), [signature queries](output/build-27477013-a7026c71322c/signature_queries.json), [relations](output/build-27477013-a7026c71322c/relations.json) | 10 factions, 31 symbol and rarity pairs, 1,141 relationships in total | Includes skill owners, signature query results, candidate pools and unlock links. |
| [Endless](output/build-27477013-a7026c71322c/endless.json), [waves](output/build-27477013-a7026c71322c/wave_queries.json), [hosts](output/build-27477013-a7026c71322c/hosts.json), [elites](output/build-27477013-a7026c71322c/elites.json) | 45 exported uppercase fields, 1,000 query rows, 8 hosts and 18 elite entries | These are results of function calls at startup. No battle was played. |
| [constants](output/build-27477013-a7026c71322c/constants.json), [upgrade labels](output/build-27477013-a7026c71322c/upgrade_labels.json), [unlock links](output/build-27477013-a7026c71322c/unlock_links.json) | Economy, growth, symbol weights, upgrade text and explicit unlock references | A label alone cannot establish whether a node is active. |
| [function index](output/build-27477013-a7026c71322c/function_index.json), [module tables](output/build-27477013-a7026c71322c/module_tables.json) | 22 selected gameplay modules | Functions have names and type markers only. Function bodies, closures and execution order are outside this export. |

## Refresh after an update

Use PowerShell 7.2+ and Python 3.11+ on Windows. Steam must be running and Slotbound closed. Run from the folder containing this README.

```powershell
pwsh -NoProfile -File .\Capture.ps1
```

This command fetches the pinned [Lovely v0.10.0 Windows archive](https://github.com/ethangreen-dev/lovely-injector/releases/tag/v0.10.0) and checks both its SHA-256 and that of the extracted DLL. To use an existing copy, pass `-LovelyZip 'D:\Downloads\lovely-x86_64-pc-windows-msvc.zip'`. The packaged scripts contain no DLL. Alternate Steam libraries can use `-GameDir` and `-SteamExe`.

The script refuses to replace an existing `winmm.dll` or interrupt a running game. It needs write access to the installed game's directory. Each run uses a fresh temporary mod directory, launches the game once through Steam, waits for an atomic snapshot, asks that test instance to close, then removes its own verified loader. It writes a new build folder and leaves the game closed. The scratch path printed at launch contains diagnostics. If startup fails, check `mods/status.txt` and `mods/lovely/log` under the printed path. A still-running process or a changed DLL can prevent removal. Follow the warning and check the file hash against the pinned digest in `Capture.ps1` before removing anything.

The patch starts from the LÖVE 11.5 boot sequence. It schedules one read after initialization and restores the original timer callback before collection. A direct text patch on this game's `main.lua` failed in testing because the runtime supplied LuaJIT bytecode. The working configuration targets the engine's text boot script. The export does not modify the game archive, read process memory, or automate player actions.

## Reprocess without launching the game

```powershell
python -B -X utf8 .\test_snapshot.py
python -B -X utf8 .\analyze.py .\output\build-27477013-a7026c71322c\raw\tables.tsv --build 27477013 --out .\reprocessed
```

The parser reads a typed, escaped TSV graph as data. It never evaluates input. The header declares a format version, LÖVE and LuaJIT. Rows describe module roots, table references and fields. A final row carries the table and field counts. Percent escapes preserve control characters and literal percent signs. Shared table references and numeric keys live in the raw file. JSON converts dense numeric tables to arrays, sparse tables to objects, empty tables to objects, and non-finite numbers to tagged values. Object keys such as `"01"` retain their leading zeros. Function markers are inert.

The output path contains the Steam build ID and the first twelve hex digits of the raw SHA-256. Table order can change between launches. Compare the normalized records rather than the raw bytes. The previous snapshot defaults to the most recently written manifest in the same output folder. Set `-Previous` on Capture or `--previous` on the parser to select an explicit snapshot directory. An existing identical result is checked in place. Use a separate `--out` when changing the parser.

## Review every new build

1. Inspect `manifest.json` for version, source hashes, changed counts, warnings and missing labels. Required categories and wave queries must parse before a snapshot is published. Unknown fields in the selected modules remain available in the raw graph.
2. Inspect `changes.json`. A null previous snapshot means a baseline. `files` records additions, removals and changes with paths. `runtime_observations` records a changed awakening lookup when both values match different arrays from the same unchanged parameter group. Keep these cases under review.
3. If the LÖVE boot anchor or module names change, inspect the temporary log and current module inventory. Update the small adapter in `Catalog/` first. Do not turn missing records into a new empty baseline.
4. Recheck behavior at thresholds and combinations listed in [Mechanics.md](Mechanics.md). Changes to a function body can leave every exported table unchanged.

**Scope.** This project collects and compares data. It does not start an Endless run, interact with leaderboard services or implement a player bot. Steam's [Subscriber Agreement, section 4](https://store.steampowered.com/subscriber_agreement/?l=english#4) addresses automation. Keep leaderboard use separate from local analysis.
