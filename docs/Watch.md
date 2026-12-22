# Watch a private Stage 1 run

Open [AutoBound.cmd](../AutoBound.cmd) for a fresh session or [Resume.cmd](../Resume.cmd) to continue from a private checkpoint. Watch plays through the game's own screens. You control battle speed. The session has no leaderboard submission. The [practice](Practice.md) and [expedition](Expedition.md) results use separate drivers.

## Start and stop

1. Use the Windows Steam installation of Slotbound build 27477013. Start Steam and close Slotbound. Leave the reviewed Nudge profile active with Stage 1 Endless and Prism unlocked. The opening expects 550 Gold, 2 Essence, 7 base HP, 8 paid slots and two free core redraws.
2. Open [AutoBound.cmd](../AutoBound.cmd) in the extracted folder. Keep the console open while the game runs. The first launch needs an internet connection to obtain the pinned Lovely 0.10.0 archive. PowerShell 7.2+ and Python 3.11+ must be on PATH.
3. Watch the normal game window. The console displays wave, HP, confirmed action count, elapsed time and current task. It also reports rate-ups, purchases, promotions, awakenings and door rewards. You can switch between 1×, 2× and 3× during battle. Press **F8** in the game to stop. Leave the console open until cleanup finishes.

The default plays one run until a defeat, a stop request or an unrecognized state. Game over records `defeat`, closes Slotbound and ends the launcher after cleanup and a final key press. It cannot start a second run. To stop after a short session instead, use PowerShell from the project directory.

```powershell
.\AutoBound.cmd -Waves 3
```

The launcher checks the game files and rejects an unknown build, an existing loader or an active game. It installs its own temporary winmm.dll and removes it after Slotbound exits. It checks the location and content before removal. If the console or machine was forcibly closed, inspect any existing loader before the next launch. Do not overwrite an unrelated mod.

## Private checkpoints

After a nonterminal battle returns to preparation, the game constructs a Stage 1 Endless slot in memory. AutoBound writes it under the current run's `mods` directory, renames the completed file and records its size and SHA-256 in the journal. Only then does it remove the previous checkpoint from **this launch**. The source run used by Resume stays intact. A save from W41 opens the preparation for W42. Random draws after resuming can change.

| What happened | What can be recovered |
|---|---|
| F8 during preparation or battle | The latest confirmed wave boundary. Unfinished actions and combat are discarded. |
| The game closed before the launcher wrote the final report | A completed checkpoint can still be loaded from the journal. A partial last line and uncommitted temporary files do not count. |
| A process was killed | Killing does not make a new save. Check loader cleanup and keep the run folder. Only a valid, already committed checkpoint can be used. |
| Defeat, no first settlement, an older journal without a slot, a changed build or corrupt data | The launcher refuses that continuation and will not silently start a different run. |

`Resume.cmd` selects the most recently written checkpoint under this installation's `runs/watch-*`. To choose a particular session, give the directory that contains `manifest.json`. The wave limit is absolute. After W3, the following command plays through W5.

```powershell
.\AutoBound.cmd -Resume "D:\AutoBound\runs\watch-example" -Waves 5
```

The visible route is Play, Endless, Stage 1, then the save control. A resume bypasses new-game rate-ups and the initial Stone stand. AutoBound checks the saved slot, roster order, unit levels, classes, marks, awakening choices, carried locks, paid equipment, equipped cores, board, map seed, HP, shield and currency before issuing a field command. Character IDs remain stable. Only locks recorded as owned by the selected checkpoint can be released. Each session gets its own report. `resumed_after` is the earlier boundary, `completed_here` and `observed_wins` cover the new segment, and `waves` is the last closed wave number.

In an interrupted run, journal recording failed during the third spin of W41. A separate launch opened the last committed W40 slot with seven characters, eight cores and an unresolved door. It won W41–45 at 7 HP and wrote a W45 checkpoint. Replaying preparation can change the offers and combat sequence.

In a later test the packaged player continued from W57 with four followers, eight cores and seven items. It won W58–65, including a boss and Judgement, at 7 HP. It reached the chosen limit, saved W65 and exited. See the [delivery record](Plan.md#private-continuation) for the original stop, the different draw on resume and the checks on both sessions.

## Inspecting units during play

Move the pointer normally to see the game's tooltips and imprints. During this launch, [the input filter](../lua/adapters/Watch/04_input.lua) intercepts player commands in Slotbound before they reach the menus, reels, shop or roster. An accidental press cannot start a drag. A release over a new screen cannot confirm a choice. Play continues during inspection.

* In battle, use the displayed speed button or the game's assigned keyboard shortcut. The driver never sends a speed command. It checks the game's own button mask before passing a player click.
* **F8** requests a clean stop. Use this for a final session report. Normal window controls remain available. Closing the game directly may interrupt a transaction.
* Other gameplay keyboard, mouse button, wheel, touch and controller events are ignored. The filter is local to the game process and has no effect on other applications or later ordinary launches. It keeps aggregate counts only. It does not log physical keys or pointer locations.

### Following the pointer

During preparation, the pointer follows the selected controls. It moves from the donor to the recipient for an absorption and stays at the last target between actions. A short gold ring marks activation. AutoBound uses only Slotbound's loaded cursor image, aligned by its hotspot. Some frames have a cursor on a canvas, others draw it directly to the window, and some omit it. While guiding, AutoBound defers draws of that exact image and draws it once over the finished frame. If the image is unavailable the game draws normally. Windows cursor movement and simulated mouse input are never needed.

Move your mouse to inspect an item or a character. The visual guide yields to you for two seconds after the last movement. Hover and tooltips continue to follow the physical mouse. The guide stays off in battle. Launch with `AutoBound.cmd -NoPointer` to disable it for a session.

The [renderer](../lua/adapters/Watch/05_pointer.lua) maps the current control's focus point into the game viewport. It skips a missing or out-of-bounds point and leaves the controller timing alone. The `pointer` section in `mods/result.json` counts targets, unavailable points by action and rendering errors. Frame counts distinguish a deferred cursor draw (`native`) from a draw when Slotbound omitted the pointer (`sprite`). Both use the same image. The pointer diagnostics store no mouse positions.

## How the session works

The [driver](../lua/adapters/Watch) runs after a normal game draw. It reads the active controller context, locates enabled targets and checks them again on a later frame. It dispatches the game's named actions or activates a rendered control through the controller bridge. A few controls need a game-local point, such as a right-click on an inventory icon or a selected reel cell. It never moves your Windows cursor or queues simulated LÖVE mouse events.

| Screen | What you should see | What confirms the operation |
|---|---|---|
| Title and stage | Play, Endless, Stage 1, difficulty, machine selection | The destination control appears after each transition. A glimpse of the previous page during the slide does not count. |
| Machine | The available rate-up slots favor Hammer of Fate and Bloodline Seal. Correct active favorites stay in place. | The game includes the chosen keys in its starting rate-ups. A higher chance still permits a miss. |
| Stone stand | The best affordable reviewed Stone is reserved before Nudge starts. | The purchased Stone and Originite balance must agree on entry. In the observed opening Sanctum Stone cost 225 Originite, leaving 367 of 592. The first Stone spin cost no Gold. |
| Preparation | Claim eligible Stones, hire early and visit the shop for purchases, redraws or uncertain stock. | Purchases require the displayed item, its new level and the expected Essence balance. AutoBound returns to the field before a spin. |
| Reels | Activate eligible manual cores, choose a visible symbol, spin, stop Hammer reels when armed and evaluate Nudge. | The game reports the charge, counters, individual stops and resulting board. A Stone spin spends its credit separately. |
| Roster | Select a donor, lift it, overlap the recipient, drop it and use the imprint dialog. Place the retained fighters. | The preview must match both units, signature and slot capacity. The receipt must match the donor removal, level and every resulting mark. |
| Battle | The native battle runs with the player's chosen speed. | The driver observes the admitted actors, HP, shield and wave result. It sends no battle controls and never sets or restores speed. |

Each operation requires a receipt before the next one. If a single absorption grants several awakenings, the driver waits for each available hand, even when the field briefly reappears between them. An unexpected screen, changed hand or unverified payment stops play. The driver does not repeat a purchase on timeout. Stopping while holding a unit returns it to its original position and clears the hold.

The [shop check](../lua/adapters/Watch/30_menus.lua) uses the settled battlefield wave ID `w` and the [deal rules](Mechanics.md). It can decline a complete three-card page at cycle `floor(w/2)` from the field. It recomputes the decision from equipment, available slots, discounts, currency, sold positions and the current redraw state. A manual reroll can replace the cards without changing the cycle. The driver caches no decisions across visits. Every purchase or redraw requires the actual shop, a fresh decision there and a receipt.

The ordinary field delay and initial guide movement are now 80 ms. A drag uses 60 ms for each subsequent step. The imprint control has 95 ms from its first visible frame. Every command still resolves the current control before activation. A slow draw advances at most 40 ms of an input wait. The driver leaves the game's own reveal, settlement and combat timers alone.

Nudge uses the enabled on-screen column button. A previous shortcut passed the eligibility check at W78 without starting a shift. A successful shift requires the game's used-wave marker and unchanged spin counters. A toolbar can slide in after a private save loads. An equipped core must be on screen and in its original slot at delivery.

At W58 the first column showed three matching symbols. The click left Nudge available, without the used-wave marker or an observed shift. A still picture alone cannot distinguish a refusal from a shift that drew the same symbol. Watch checks that the game continues to offer the same column, with no use marker, animation, pending payout or change to the board, balances, credits, roster count or spin counters. These conditions must hold from delivery through at least 12 frames and 1.5 seconds. It compares the members and equipment again before skipping the assist for this wave. A transient change rules out skipping. Any later use marker or unexpected Nudge animation stops play.

The session and timing reports distinguish `nudge_unused` from a completed shift. The wave table counts successful shifts only. The driver sends no second Nudge for that wave. This exception applies only to an optional assist. Purchases and transfers still require their exact receipts.

A Nudge can trigger Witch's Torch. The driver observes the shifted board and the protected cells before the reroll, then checks the final board. The selected reel must shift in the requested direction, the other reels must initially stay in place and all protected cells must survive the reroll. The wave spin index, total spins and paid spins must stay unchanged. A second Nudge is never sent to recover a lost receipt.

The strategy uses internal observations, including the circular reel strips, with the [current decision rules](Menus.md). It does not depend on OCR. It excludes the callback-based practice and simulation modules. The dedicated process reads the existing profile at startup and isolates subsequent game filesystem activity. Profile writes, automatic saves, achievements and score reporting stay disabled. Watch stores private files in the launcher's run directory.

## Formation and absorption

The [opening formation](../lua/policy/Roster/30_plan.lua) groups units by their measured attack style. The strongest front-line candidate starts at x=394 and the first ranged candidate at x=304. Both can share y=209. In a recorded W1, cavalry entered at (394, 209) and the archer at (304, 209), a separation of 90 game units. This is a starting formation. Movement during combat belongs to the game.

The roster driver identifies units by their live game objects. The game first checks for contact between the sprites. If the donor and recipient do not touch at the same anchor, AutoBound tries small offsets with the held donor and allows time for a landing animation. It then tests nearby points on the recipient's mask with the game's target picker. Before dropping it verifies the chosen recipient again. An ambiguous preview cannot authorize a transfer. No donor is consumed by directly invoking the effect.

A lifted unit leaves the controller's selectable list. If the last fighter is being placed, the list can be empty until the drop. AutoBound requires the original field, its ready control, the same single actor and an active drag to continue. The initial selection still requires a visible target.

On a crowded field the game can select a third unit between overlap and release. After five misses, if the sprites touch and the picker identifies a third unit, AutoBound [returns the donor](../lua/adapters/Watch/48_separate.lua) to its original position without dropping it. It verifies the roster, marks, locks and balances, turns absorption off and moves the intended recipient into an open space. After landing, the game must allow the same donor, recipient and imprint choice. The normal formation is applied before battle. A changed field, a second failed selection or an unconfirmed drop stops play.

The journal records the returned drag with a `return` delivery and `returned=true`. The temporary placement has `role=separate`. The return adds no transfer or level. Only the final confirmed pair contributes to individual absorption time. All work, including any repositioning, counts toward preparation time.

The driver selects exactly one donor on every transfer, even when the game offers a group action. The [donor check](../lua/adapters/Watch/45_protection.lua) runs after ranking and before enabling absorption, releasing an old lock or lifting a unit. It rejects the opening's protected Prism candidates and apprentice, the main Phantom and Seraph, and retained late defenders and support. A retained Seal donor needs an explicit request for its own ID. A temporary opening carry can still be traded for a stronger team. Protection follows current assignments, so spare copies of the same class remain usable.

The driver validates both live objects, IDs, roster count and donor lock before each drag step. It checks the same pair, signature and slot capacity again at confirmation. A stale or reversed preview stops play. A new launch never locks a unit. When an older checkpoint owns the lock on the chosen donor, the adapter opens its panel and confirms the badge, release and unchanged roster. A missing badge or an external lock stops the action.

See [the paired timing study](Absorption.md) for the measured cost of both approaches. In a current session, the absorption section of the session report counts individual transfers and their duration. The timing report separates conversion, insertion, replacement and upgrade.

### Placement spacing

In the original simulation Seraph and a support archer can stand five virtual pixels apart. A follower can be ten pixels from Phantom. The input driver keeps the original assignments and [separates the targets](../lua/policy/Formation/10_spacing.lua) before a drag. Starting with the front line, it compares positions on a two-pixel grid within 15 pixels of the original target. It first seeks 18 pixels of clearance to previously assigned positions, then minimizes squared displacement plus squared shortfalls to the remaining targets. With no clear position it uses the largest available gap. Identical coordinates use role and roster ID to break ties.

The offline check included W1–1000 from Hammer 947 and Endurance 6101, W1–151 from ten VanguardPivot starts and W1–151 from the callback practice journal. Of those 3,661 formations, 3,332 had a pair closer than 18 pixels, including 21 with identical positions. All 39,198 proposed positions stayed within 12.17 pixels of their references, each pair was at least 18 pixels apart and reversing the input kept the target for each ID. The [fixture](../tests/watch/test_spacing.py) includes an exact overlap and the full late formation. This spacing helps distinguish individual units. It cannot prove sprite visibility or predict victory.

## Local diagnostics

The run folder is printed at launch and defaults to `runs/watch-*`. `mods/progress.txt` contains progress, `mods/watch.jsonl` records requests and receipts, `mods/result.json` records the stop and `session.json` is the separate Python audit. Create `mods/stop.txt` in that run's folder for a second stop method. A five-minute display stall triggers a stop request. The launcher leaves unrelated processes alone.

If a menu appears stuck, check the latest console line. A `blocked` result means the driver deliberately stopped. When available, `mods/blocked.json` lists the last screen, enabled controls and pending action. **Not ready for** means the driver was still waiting to deliver a control. **No receipt for** means the game has already received the action. An exit without a result is an interruption. The read-only `--progress` command checks the last complete journal events after an interruption or during play. An `unsealed` report cannot certify a completed session.

The game keeps `watch.jsonl` and `progress.txt` open and flushes every entry. Read them with `--progress` or a reader that allows concurrent writes. In PowerShell use `[IO.File]::Open($path, 'Open', 'Read', 'ReadWrite')` and dispose the stream after reading. A viewer that requests exclusive access may have to wait until the run ends. If a write fails, Watch exits without repeating the last action and tries to leave `mods/interrupted.json`. Check available disk space before resuming. The journal selects the last committed checkpoint even if a newer file was renamed just before the interruption.

```powershell
pwsh -NoProfile -File .\scripts\Watch.ps1 -AssembleOnly -Waves 3
python -B -X utf8 -m unittest discover -s tests/watch -q
$runFolder = (Get-ChildItem .\runs -Directory -Filter 'watch-*' |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'mods\watch.jsonl') } |
    Sort-Object CreationTime -Descending | Select-Object -First 1).FullName
python -B -X utf8 -m autobound watch --progress $runFolder
# After the game has written mods/result.json
python -B -X utf8 -m autobound watch --verify $runFolder
```

Use `-LovelyZip` to provide a local copy of the pinned archive. `-GameDir` and `-SteamExe` support nondefault locations. `-RunDir` must name a new directory. Developer switches `-InspectTitle` and `-TraceLayout` record private rendered frames and layout information locally. Inspection exits at the title without game input. The normal launcher does not collect these images. Keep local diagnostics out of shared packages.

During battle, the console shows paid slots, Phantom and Seraph levels, Overlord level, followers and archers with both Blind and Earthquake. The admission count excludes any retiring boss follower. If several Seraphs are present, Overlord refers to the highest-level Seraph, with roster order breaking ties. A zero level indicates that the final class is absent.

Special waves have a label in the console and an `encounter` field in the report. Waves ending in 5 are Judgement. Waves ending in 0 have a boss. Gatekeepers start at W100 and recur every 50 waves. In the [breach tests](Mechanics.md#entry-progress-and-defeat), a breach on a multiple of five took the base to zero HP.

After the session, `waves.csv` contains one row per closed battle, with the formation at admission, remaining currency at entry, counts of purchases, spins and transfers, native speed and observed results. Actions on the title screen and in an unfinished wave are excluded from these rows. The journal keeps those actions.

### Reading a long run

The `--progress` command shows the target wave (zero means no limit), the last admitted lineup, the current battle and speed when known, and any pending action. A pending action can be waiting for delivery or for the game to acknowledge it. The separate `display` entry gives the latest complete console line and how recently the file changed. It can refresh during a long fight with no new transactions. A fresh line indicates that frames are being drawn. A win still requires a matching result packet.

Both `--progress` and `session.json` report wall time under `timing`. The opening ends when the empty or restored field is confirmed. Only completed waves contribute to the totals for preparation, combat and their sum (`closed_s`). The next wave starts at the previous settlement. Selection screens, spins, payouts and transitions are included in preparation.

In `waves.csv`, `preparation_seconds` plus battle time (`seconds`) gives `total_seconds`, within rounding. The game's internal encounter duration appears separately in `game_seconds` if the wave result contains it. `lost_fighters` counts admitted player units observed dead at settlement. Followers are excluded.

`formation.csv` contains one row per admitted unit, including an unfinished battle. Filter by `wave` or `unit_id` to inspect the English character name, level, rank, awakening count, role, symbol, grade and final class ID. The `slots` column gives imprint capacity. The `imprints` column lists the equipped marks and their levels in slot order. A donor signature only appears if actually equipped. Followers have their own kind and leave player-only fields blank.

The `target` columns give the proposed position after spacing, `placed` gives the settled position before battle and `entry` gives the first observed combat position. `displacement` and `entry_shift` are distances between those successive readings. Expired followers are absent.

A closed battle records the observed base HP and shield use. The disabled achievement handler can receive a wave result from the game. The audit counts only a packet with the matching wave number and a Boolean victory field in `observed_wins` or `observed_losses`. `without_result` counts closures without that evidence, even at full HP. The driver never requests a settlement. The `native_speeds` column records observations in order, such as `3x > 2x > 1x`. A missing indicator leaves the speed unknown. The session continues at the speed chosen in the game.
