# Catalog, snapshots and replay

Run commands from the repository root. Use an isolated, new output folder for each new capture.

## Browse the included dump

Use `browse` without Steam, SQLite or a mechanics capture. The command checks the digest of the raw stream, normalizes the 27 tables again and compares their contents to the stored JSON. It prints UTF-8 JSON to standard output. A bare invocation lists the namespaces and counts.

```powershell
python -B -X utf8 -m autobound browse --find Seraph
python -B -X utf8 -m autobound browse owner:A09 awakening:A09 form:A/prism/3.1.1
python -B -X utf8 -m autobound browse symbol:D/prism imprint:overlord imprint:blind
python -B -X utf8 -m autobound browse core:26 item:32 trait:32 stone:04 host:blood wave:0750
python -B -X utf8 -m autobound browse --catalog .\output\build-27477013-a7026c71322c --find Phantom
```

Search the exact keys returned by `--find`. For example, `owner:A09` is Seraph and `awakening:A09` is Heavy Shot. Each record has its own definition and directed links. A link names its source, so a measured form's donation can be distinguished from a title lookup. All 63 items have records, with `stage1` indicating the 42 eligible items.

For the reviewed catalog, `form` records come from measured promotions. The `policy` section shows the reviewed owner priorities and menu rules separately from the game definitions. Entries such as links to an unlock node do not imply a player has unlocked it. Point `--catalog` at another build directory to inspect it before review. That mode leaves out these promotion measurements and decisions. It never reads a live profile.

The included snapshot records the original writer digest from commit `055663b`. Commit `446b909` made output line endings explicit. The command compares normalized values and retains the original manifest.

## Reproduce the included strategy evidence

The [five-study package](../output/stage1-27477013/outlook-27477013-de8b9ce659d5/guide.md) includes compressed inputs, matching catalogs, JSON, CSV and local reports. Run from the project root with Python 3.11 or newer. No game launch or third-party Python package is needed.

```powershell
python -B -X utf8 -m autobound outlook .\output\stage1-27477013 --verify
python -B -X utf8 -m autobound priorities .\output\stage1-27477013 --verify
python -B -X utf8 -m autobound materials --replay .\output\stage1-27477013\materials-27477013-435d2457afbb
python -B -X utf8 -m autobound supply --replay .\output\stage1-27477013\supply-27477013-58d826179c22
python -B -X utf8 -m unittest -q tests.strategy.test_balance tests.strategy.test_materials tests.strategy.test_supply
```

The [decision calculations](../output/stage1-27477013/priorities-dedef3c36b1c.json) link follower IDs to boss damage and estimate upgrade thresholds, host choices and conditional wait times. To refresh a single study, use `pwsh -NoProfile -File .\scripts\Capture.ps1 -Study tactics -OutDir .\output\new-set` with a fresh destination. The five names are `strategy`, `openings`, `tactics`, `gatekeeper` and `upgrades`. See [the update procedure](research/Strategy.md#reproduce-and-update) before collecting a new set.

The optional [materials study](research/Materials.md#check-another-board-offline) uses a separate pair of payout panels. Pass `-Study materials` to collect these panels on a new build. Its archived reference came from an earlier two-panel wrapper. The current capture command has been checked for assembly and syntax offline. A live capture using this new switch remains unverified.

The [W1 receipt analysis](research/Opening.md#evidence-and-refresh) has its own earlier recording on the same build. It can also read a verified full mechanics snapshot when one is already present. The included W1 recording has two labels per policy. It cannot satisfy checks for all sixteen.

## Working with a full mechanics capture

The commands for the complete query library, SQLite export, reporting and full replay use an accepted `mechanics-*` folder and its matching build catalog. Ordinary test discovery and the visible launcher run without that pair.

The [standard checks](../tests/checks/test_capture_suite.py) match the 231 Lua measurement registrations to the parser, including duplicate and missing names. They also build the SQLite schema in memory, resolve all views and run the example queries in read-only mode. These checks use empty tables. They cannot verify measured values or the number of rows collected.

The [optional integration suite](../tests/full_capture) contains 11 checks of the raw measurements, normalized evidence and source fingerprints, plus 39 checks of the SQLite index, queries and reports. Use these after collecting a new full export. The checks require the matching collection scripts and a passing capture audit. An older or incomplete export cannot certify the updated collector.

```powershell
$env:AUTOBOUND_MECHANICS = (Resolve-Path '.\output\mechanics-<build>-<digest>').Path
python -B -X utf8 -m autobound check-release --with-mechanics
```

If the newest accepted local export in `output` matches this checkout, omit the environment variable.

### Explore the measurements

From the repository root use Python 3.11 or later. The analysis uses only the standard library. A local full capture includes two immutable input streams, normalized JSON categories, an English Markdown guide and a SQLite index. Keep the matching `build-*` and `mechanics-*` folders next to each other. Every main index entry contains a definition, typed links and paths to supporting measurements. Core, item and owner IDs have separate namespaces.

```powershell
python -B -X utf8 -m autobound query counts
python -B -X utf8 -m autobound query coverage
python -B -X utf8 -m autobound query coverage flagged/item
python -B -X utf8 -m autobound query coverage imprint/fortify --details
python -B -X utf8 -m autobound query coverage form/A/prism/3.1.1
python -B -X utf8 -m autobound query jackpot
python -B -X utf8 -m autobound query jackpot reference/fresh --details
python -B -X utf8 -m autobound query jackpot tornGold/both --details
python -B -X utf8 -m autobound query jackpot 04,07,12,13,14,15,19,22/note/A/S
python -B -X utf8 -m autobound query golden WJWWWWWWW/5/2/0/0/1 --details
python -B -X utf8 -m autobound query hammer assisted/137/18
python -B -X utf8 -m autobound query training A09/444444/2632 --details
python -B -X utf8 -m autobound query allocation
python -B -X utf8 -m autobound query journey frequencyW --details
python -B -X utf8 -m autobound query journey
python -B -X utf8 -m autobound query journey reference --details
python -B -X utf8 -m autobound query journey mixed/137
python -B -X utf8 -m autobound query journey control/611/40 --details
python -B -X utf8 -m autobound query growth mixed
python -B -X utf8 -m autobound query groups --details
python -B -X utf8 -m autobound query rarity W1/majesty/31/40 --details
python -B -X utf8 -m autobound query trio 150/5/10
python -B -X utf8 -m autobound query trio share/100
python -B -X utf8 -m autobound query trio share500/100 --details
python -B -X utf8 -m autobound query trio anchor-06/150 --details
python -B -X utf8 -m autobound query lever HWSMMSSAS/W
python -B -X utf8 -m autobound query lever bloodline --details
python -B -X utf8 -m autobound query carry prepare
python -B -X utf8 -m autobound query carry volley --details
python -B -X utf8 -m autobound query search "Bloodline"
python -B -X utf8 -m autobound query core 15
python -B -X utf8 -m autobound query offer 15,27 --rate-up 15 27 --guarantees 2 --free 2
python -B -X utf8 -m autobound query offer 22 --order 8 --held 04 07 12 15 19 27 14 --essence 6
python -B -X utf8 -m autobound query offer 15 --base-pool
python -B -X utf8 -m autobound query bundle 04,07,12,14,15,27,41,45 --machine blast --guarantees 2 --rate-up 14 15
python -B -X utf8 -m autobound query shop 01,11 --wave 21 --held 02 03 --essence 3
python -B -X utf8 -m autobound query form W09
python -B -X utf8 -m autobound query traits W10/22 --highest
python -B -X utf8 -m autobound query traits W09/06,32,21
python -B -X utf8 -m autobound query traits W10/22 --no-room --details
python -B -X utf8 -m autobound query traits A10 --base-pool
python -B -X utf8 -m autobound query route W09/rare --details
python -B -X utf8 -m autobound query research 3/3/3/3
python -B -X utf8 -m autobound query door 80
python -B -X utf8 -m autobound query response D01/D06 --details
python -B -X utf8 -m autobound query response A20
python -B -X utf8 -m autobound query rain 3/false/6/released --details
python -B -X utf8 -m autobound query funded torchReverse
python -B -X utf8 -m autobound query funded hotClock --details
python -B -X utf8 -m autobound query session torchReverse
python -B -X utf8 -m autobound query session hotSecond
python -B -X utf8 -m autobound query quest C19 --details
python -B -X utf8 -m autobound query panel 41/S --fixed C01 B02 --held S04
python -B -X utf8 -m autobound query panel 41/S --fixed C01 B02 --seen S04 --details
python -B -X utf8 -m autobound query redeem 21/fate --details
python -B -X utf8 -m autobound query redeem 04/pick2
python -B -X utf8 -m autobound query wave 100 --details
python -B -X utf8 -m autobound database
python -B -X utf8 -m autobound report
```

Use [the SQL examples](../sql/examples.sql) with the generated database. `autobound/catalog/query.py` checks the hash of every file it opens. `autobound/catalog/database.py`, `autobound/catalog/report.py`, `autobound/catalog/compare.py` and `autobound/catalog/replay.py` also verify the pair of streams and all normalized data files. Use `--snapshot .\output\mechanics-…` to select an explicit snapshot with the query, database, report and replay programs. Without it they use the newest accepted pair.

* Start with `journey_summary` for the Stage 1 sample from W1, then `journey_opportunity` for one planned target position per wave. Look up the underlying transfer, actual board and each delivery phase in `journey_transfer`, `journey_board` and `journey_stage`. The `reference` priorities reconstruct one possible eight-core example. The policies carry missing cards, shop costs, refused actions and HP losses forward. The 32 policies use 16 starts each. Observation ends on defeat or at the W90 boundary. The granted team and empty team have their own controls.
* Use `growth policy/seed/actor` to inspect a Prism from receipt to the end of observation. `groups policy/seed/wave/draw` budgets the available donors jointly when several Prisms arrive together. Both commands accept shorter prefixes or no argument. Read `prism_payout`, `prism_material`, `prism_deployment` and `prism_group` for the underlying accounting. A supply ceiling is an optimistic limit given the observed stream.
* `allocation_summary` compares the observed imprint assignments, three forward rules and an offline optimum for a fixed set of donors. Use `journey_training` for the separate policies that change the actual next action. Check `journey_by_panel` for both groups of seed labels and `field_layout` for the tested battlefield.
* `jackpot` compares 924 eight-core subsets at four counter alignments. The direct draw assumes the needed donor and ability to pay. Check `direct_jackpot`, `jackpot_mask` and `jackpot_grant` for prepared settings and payment. Use the separate funded test for assists and the W1 test for acquisition.
* `golden` starts from a known grid. Supply the final golden position, line multiplier, Rare counter, Legendary counter and Grin flag. `hammer` can display the marks that align at a tested stop schedule. Use `golden_draw`, `golden_unit` and `hammer_stop` for the observations.
* `training` evaluates six manual levels in ID order from 31 to 36, with 0 for absent and 4 for Gear. The optional final digits are trait IDs. Check `manual_case`, `watchtower`, `bloom_delivery`, `golem`, `shield_step`, `support_event` and `undead_reinforcement` for individual effects.
* Use `grade_summary`, `grade_battle` and `grade_donor` to compare a fifth imprint on a supplied Prism at fixed branch, wave and level. The Legendary treatment changes the class and abilities too. Use `skill_evidence` to distinguish runtime skill fields from combat signals. The separate `carry` and `lever` commands test the next draw and the effects of overwriting a generated win.
* Use `trait_pool`, `trait_chance`, `trait_sample` and `trait_path` for promotion draws. `traits W10/22,32` requires both traits on one body in `target.can_finish`. The individual columns refer to one target at a time. The grade and class branch are fixed and both promotions are assumed. `--highest` requires the last variant of every requested trait. `--base-pool` disables research and `--no-room` excludes Heavyweight.
* Use `core_window`, `core_offer`, `offer_sample`, `bundle_odds` and `shop_offer` for availability. `offer` and `shop` compute the chance of seeing one or more of the requested IDs in a deal. They assume all upgrades unlocked unless `--locked` or `--base-pool` restricts core eligibility. Supply already capped item IDs with `shop --held`. `bundle` instead requires a specified set from the first selections, starting empty. Its redraw tokens are shared across those selections.
* Use `funded_session`, `funded_charge`, `funded_price` and `funded_grant` for the 500-gold W41 setups. Each detected target jackpot completes the payout to a test roster. The charges include X2. Prior setup costs in W40 are recorded separately.
* Use `spin_session` and `session_rates.json` for comparisons with the installed spin and settlement callbacks. The reconstructed eight-core configuration labeled `reference` is one candidate. A matched donor and sufficient gold are provided inputs. Compare spin number, Torn Note alignment, bet and target before interpreting a percentage.
* Use `setup` and `opening_model` for component tests. They include hypothetical cases such as a carried Blast before the first spin. The game blocked this action during callback testing.
* Use `awakening_coverage`, `awakening_change`, `rain_pair` and `rain_arrow` for the Stage 1 first-choice comparisons. The `response` command accepts a candidate ID or an owner/candidate pair. `rain` compares targets and impacts on Focused Barrage by nearby enemy count, knockback immunity, spacing and motion.
* Use `quest_panel`, `quest_refresh`, `stand_offer`, `stand_payment`, `stone_use` and `stone_actor` for the quest and reward sequence. `panel` lists conditional counts on an empty roster. Use `--details` to enumerate the compatible triples. `redeem` with no ID lists all stones and their eligibility in the stand tests.
* Use `prism`, `imprint_sources`, `aura_pair`, `revival_chain` and `awakening_screen` for the full final forms, imprint stacking rules, returns and conditional combat observations. The branch identity and its donor signature describe different properties.

## What is here

The reference build is **27477013**, game **1.0.5**, Steam app **4459590**. The runtime reports LÖVE 11.5 and LuaJIT 2.1.1700008891. Two separate starts produced matching category records. Two values inside a runtime lookup table varied. [The comparison](../config/repeatability.json) preserves both observations.

| Files under `output/build-27477013-a7026c71322c/` | Contents | Interpretation |
|---|---|---|
| [characters](../output/build-27477013-a7026c71322c/characters.json), [character aliases](../output/build-27477013-a7026c71322c/character_aliases.json) | 148 subclass stat records with English labels, HP, ATK, attack speed, distance and linked IDs | The stat registry is only one view of the roster. Missing keys do not establish a unit is absent. |
| [skills](../output/build-27477013-a7026c71322c/skills.json), [traits](../output/build-27477013-a7026c71322c/traits.json), [imprints](../output/build-27477013-a7026c71322c/imprints.json) | 125 skills, 32 random options, 33 imprint definitions | Per-level parameters and runtime values are preserved where available. |
| [cores](../output/build-27477013-a7026c71322c/cores.json), [machines](../output/build-27477013-a7026c71322c/machines.json) | 48 cores with IDs, triggers and machine restrictions | Includes Nudge and Blast. The detailed tables retain names from the original locale. |
| [Stage 1 items](../output/build-27477013-a7026c71322c/items_stage1.json), [all items](../output/build-27477013-a7026c71322c/items_all.json) | 42 Stage 1 candidates out of 63 definitions | The filter uses the game's stage check. Unlocks, equipment and purchase state still affect availability. |
| [stones](../output/build-27477013-a7026c71322c/stones.json), [quests](../output/build-27477013-a7026c71322c/quests.json) | 15 stones and 68 quests | Use `probs`, `special` and `effect` when stone description text is empty. |
| [awakening owners](../output/build-27477013-a7026c71322c/awakening_owners.json), [candidates](../output/build-27477013-a7026c71322c/awakenings.json), [rules](../output/build-27477013-a7026c71322c/awakening_rules.json) | 62 owner pools and 177 candidates | Owner IDs and candidate IDs occupy different namespaces. Resolve references by category. |
| [factions](../output/build-27477013-a7026c71322c/factions.json), [signature queries](../output/build-27477013-a7026c71322c/signature_queries.json), [relations](../output/build-27477013-a7026c71322c/relations.json) | 10 factions, 31 symbol and rarity pairs, 1,141 relationships in total | Includes skill owners, signature query results, candidate pools and unlock links. |
| [Endless](../output/build-27477013-a7026c71322c/endless.json), [waves](../output/build-27477013-a7026c71322c/wave_queries.json), [hosts](../output/build-27477013-a7026c71322c/hosts.json), [elites](../output/build-27477013-a7026c71322c/elites.json) | 45 exported uppercase fields, 1,000 query rows, 8 hosts and 18 elite entries | These are results of function calls at startup. No battle was played. |
| [constants](../output/build-27477013-a7026c71322c/constants.json), [upgrade labels](../output/build-27477013-a7026c71322c/upgrade_labels.json), [unlock links](../output/build-27477013-a7026c71322c/unlock_links.json) | Economy, growth, symbol weights, upgrade text and explicit unlock references | A label alone cannot establish whether a node is active. |
| [function index](../output/build-27477013-a7026c71322c/function_index.json), [module tables](../output/build-27477013-a7026c71322c/module_tables.json) | 22 selected gameplay modules | Functions have names and type markers only. Function bodies, closures and execution order are outside this export. |

## Check a capture without launching Slotbound

```powershell
$dest = Join-Path $env:TEMP ("AutoBound-Check-" + [guid]::NewGuid())
.\scripts\Capture.ps1 -AssembleOnly -WithMechanics -OutDir $dest
```

The [builder](../autobound/capture/assemble_capture.py) checks the chosen options and writes the program, patch and source hashes under `$dest\capture`. Use a fresh destination. Omit `-WithMechanics` for the catalog alone, or replace it with `-Study` and a study name. The offline check reads the installed game files and leaves the game directory untouched.

## Refresh after an update

Use PowerShell 7.2+ and Python 3.11+ on Windows. Steam must be running and Slotbound closed. Start in the project root.

```powershell
# Full Stage 1 capture including timed battles and probability samples
pwsh -NoProfile -File .\scripts\Capture.ps1 -WithMechanics

# Faster alternative for a catalog-only snapshot
pwsh -NoProfile -File .\scripts\Capture.ps1
```

Allow several hours for a full capture. The default in-game timeout is eleven hours. Set `-TimeoutSeconds` to change it. The temporary game instance can stop repainting while it handles a synchronous test. Watch `mods/status.txt` under the printed capture workspace. The catalog finishes before the lab tests. Each finished sequence is flushed to the temporary stream. Both streams must be complete for an accepted mechanics snapshot. Interrupted sequences remain diagnostic data under a separate `review-*` folder. Full capture requires a title screen without an active run loaded into its Lua modules.

To explicitly compare against the latest accepted pair in this checkout, save the path before launching the test.

```powershell
$old = python -B -X utf8 -c "from autobound.catalog.query import newest; print(newest())"
if ($LASTEXITCODE) { throw 'An accepted full mechanics capture is required for comparison' }
$name = (Get-Content -Raw -LiteralPath (Join-Path $old 'manifest.json') | ConvertFrom-Json).catalog
pwsh -NoProfile -File .\scripts\Capture.ps1 -WithMechanics -Previous (Join-Path .\output $name) -PreviousMechanics $old
```

This command fetches the pinned [Lovely v0.10.0 Windows archive](https://github.com/ethangreen-dev/lovely-injector/releases/tag/v0.10.0) and checks both its SHA-256 and that of the extracted DLL. To use an existing copy, pass `-LovelyZip 'D:\Downloads\lovely-x86_64-pc-windows-msvc.zip'`. The packaged scripts contain no DLL. Alternate Steam libraries can use `-GameDir` and `-SteamExe`.

The mechanics tests run synchronously at the title screen. Leave the game alone until the process exits. They use private battlefields, local test callbacks and temporary in-memory substitutions. [The suite runner](../lua/capture/Lab/99_run.lua) disables dispatch to the Endless defeat recorder, achievement events and run reporting for the duration of the probes and gives the enemy decorators an empty discovery store. It restores the handlers on return or a caught Lua error. Normal Steam startup and shutdown still take place. The project does not inspect the player's save or verify the behavior of unrelated Steam services.

The script refuses to replace an existing `winmm.dll` or interrupt a running game. It needs write access to the installed game's directory. Each run uses a fresh temporary mod directory, launches the game once through Steam, waits for an atomic snapshot, asks that test instance to close, then removes its own verified loader. It writes a new build folder and leaves the game closed. The scratch path printed at launch contains diagnostics. If startup fails, check `mods/status.txt` and `mods/lovely/log` under the printed path. A still-running process or a changed DLL can prevent removal. Follow the warning and check the file hash against [the pinned Lovely digest](../scripts/Lovely.ps1) before removing anything.

The patch starts from the LÖVE 11.5 boot sequence. It schedules one collection after initialization and restores the original timer callback before collection. A direct text patch on this game's `main.lua` failed in testing because the runtime supplied LuaJIT bytecode. The working configuration targets the engine's text boot script. Catalog mode reads game definitions and query results. Lab mode also calls running Lua functions against declared inputs, including temporarily substituting callback environments and module-local state. The original game archive is unchanged. There is no UI driver.

## Reprocess without launching the game

```powershell
python -B -X utf8 -m unittest discover -s tests -t .
python -B -X utf8 -m autobound replay --out .\reprocessed
# To parse only the first historical table capture
python -B -X utf8 -m autobound analyze .\output\build-27477013-a7026c71322c\raw\tables.tsv --build 27477013 --out .\reprocessed
```

Replay verifies the collector, every Lua test, all input hashes and the analysis source revision. It regenerates the JSON from the original compressed measurements. Change reports depend on the selected predecessor, so an offline replay checks the canonical data and manifests independently of those reports. Set `AUTOBOUND_MECHANICS` to test an explicit accepted folder with the matching source revision. After code changes use a new capture and output location to retain history.

New catalog launches suppress normal title writes before the game loop starts. The source template remains `lovely.toml`. The manifest also records the guard source under `boot_guard` and the assembled manifest under `staged_lovely`. Preflight requires both for new captures. Historical replay accepts the original template-only format. The comparison tool reports a launch change when comparing across that boundary.

The parser reads a typed, escaped TSV graph as data. It never evaluates input. The header declares a format version, LÖVE and LuaJIT. Rows describe module roots, table references and fields. A final row carries the table and field counts. Percent escapes preserve control characters and literal percent signs. Shared table references and numeric keys live in the raw file. JSON converts dense numeric tables to arrays, sparse tables to objects, empty tables to objects, and non-finite numbers to tagged values. Object keys such as `"01"` retain their leading zeros. Function markers are inert.

The output path contains the Steam build ID and the first twelve hex digits of the raw SHA-256. Table order can change between launches. Compare the normalized records rather than the raw bytes. The previous snapshot defaults to the most recently written manifest in the same output folder. Set `-Previous` on Capture or `--previous` on the parser to select an explicit snapshot directory. An existing identical result is checked in place. Use a separate `--out` when changing the parser.

## Review every new build

1. Inspect `manifest.json` for version, source hashes, changed counts, warnings and missing labels. Required categories and wave queries must parse before a snapshot is published. Unknown fields in the selected modules remain available in the raw graph.
2. Inspect `changes.json`. A null previous snapshot means a baseline. `files` records additions, removals and changes with paths. `runtime_observations` records a changed awakening lookup when both values match different arrays from the same unchanged parameter group. Keep these cases under review.
3. If the LÖVE boot anchor or module names change, inspect the temporary log and current module inventory. Update the small adapter in `Catalog/` first. Do not turn missing records into a new empty baseline.
4. Recheck behavior at thresholds and combinations listed in [the mechanics guide](mechanics/README.md). Changes to a function body can leave every exported table unchanged.
5. For a full run, inspect `audit.json` and the mechanics `changes.json`. Review `review-*/review.json` if parsing or validation failed. A raw export that failed those checks stays unverified. When both input pairs used the same lab, the explicit comparison also reports changes in step proportions, sample sizes and adjusted intervals. Changes in a sampled row alone are expected across launches.

**Scope.** The private driver plays detached Endless runs through the installed game handlers. Player progression, achievements and leaderboard submission stay outside those experiments. Steam's [Subscriber Agreement, section 4](https://store.steampowered.com/subscriber_agreement/?l=english#4) addresses automation. Keep leaderboard use separate from local analysis.
