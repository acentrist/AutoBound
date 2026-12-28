# Stage 1 roster decisions

**Vanguard** is the experimental opening policy. It reuses the production game handlers in a detached Stage 1 expedition. Its ranking is a hypothesis. The W1 expedition and the separately supplied battles test whether a particular decision actually helps.

## Inspect a decision

Use the path to a captured run directory or a compressed expedition in [the start index](../../output/stage1-27477013/expeditions/attempts.csv). Run IDs are 1-based within each archive. The library must match the installed build. These commands run entirely offline.

```powershell
python -B -m autobound vanguard $archive --run 2 --wave 10 --output field.json --transfers choices.csv
python -B -m autobound projection $archive --run 2 --waves 10 --output supply.json
python -B -m autobound roster-replay $archive
python -B -m autobound policy-replay $archive
```

* `autobound/policy/vanguard.py` asks what Vanguard would do immediately before combat on a recorded field. It uses the actual bodies, their chosen branches and imprints, gear, owned cores and the previous settlement. The action gives the victim, receiver, current and next levels, exact transfer components, possible promotions and a possible next donor. A two-step plan issues only the first request. A replacement grant, a locked class or a new trait triggers a fresh assessment.
* `autobound/policy/projection.py` starts at W1 with the **same incoming grants** as the referenced attempt through at most W25. It holds the gear, core hands and spending opportunities fixed. It retains the actual spawn traits and stone starting levels, assumes open class offers and omits new promotion traits and awakenings. Add `--observed-pressure` to use earlier recorded warnings. Each projected wave checks identity conservation and the eight-slot budget. These outputs answer a resource question only. A changed action in the game can change every subsequent grant.
* `autobound/policy/roster_replay.py` checks actual absorption receipts across policies. It also tests the promotion graph and duplicate handling on all ordered form pairs. `autobound/policy/policy_replay.py` independently repeats the eligible policy decisions using observations in time order. The standalone LuaJIT state fails on a call to `math.random`. The archived game tape still determines what is available.

## How many choices matter?

The [form table](../../output/stage1-27477013/roster/forms.csv) contains 31 base families, 62 selected intermediate forms and 62 final forms. Each of the 155 forms keeps its family's donor signature. [The donor table](../../output/stage1-27477013/roster/donors.csv) factors 24,025 ordered pairs into 4,805 rows, with the five possible source forms named on each row. Levels, held marks, slots, traits and other units are resolved at decision time. Two bodies of the same form can interact. A single body cannot absorb itself.

With eight bodies there are at most 56 directed transfers at one decision. The game can temporarily exceed eight bodies during preparation, and traits can affect the slot cost. The policy compares holding, one intake, and first steps of two-intake promotions. It searches the second donor only if both can plausibly cross a real threshold. Overflow must be reduced before the next spin or entry. Each actual transfer consumes one body. These rules bound the work without enumerating possible future drops.

The optional CSV lists every mechanically available prompt for two distinct paid actors, even if the policy wants to preserve the donor. An empty slot, an upgrade, or the sixth copy each has one automatic response. A new mark on a full recipient can be converted or placed into any occupied slot. A five-slot recipient therefore has at most six responses. The opening planner scores each of these before comparing the next action with holding. The late controller retains its targeted recipes. The CSV includes a selection flag, the removed mark, each component of the level gain and the reachable class codes. A held field has no selected row. A projected promotion can still depend on the offered branches.

## What the policy measures

1. [Transfer arithmetic](../../lua/policy/Roster/10_transfer.lua) adds 1, the donor level divided by 3 rounded down, Lunchbox and the level plus rarity allowance of every held mark. Convert adds a separate amount based on the donor's own grade. A duplicate raises a mark once through level 5. A sixth copy converts. Only the donor's signature can become a new mark. Its other marks contribute levels. The game resolves the displayed prompt, then the adapter rereads the resulting roster.
2. [Character evaluation](../../lua/policy/Roster/20_field.lua) uses actual form stats and skill references. For example, Crescent Queen is Cavalry with reach 160 and Primitive Mage has reach 50. The planner scores projected protection, attack, sustain, disruption, factions, gear and marks. The ranking estimates are unitless. They cover selected mechanics. They do not predict pathing, full skill interactions, per-intake HP rounding or the probability of a win.
3. [Allocation](../../lua/policy/Roster/30_plan.lua) retains one promising future protector while it can improve on the front line. A cheap LV1 Normal or Advanced reserve can feed Bloodline Seal. Under pressure the policy may use that reserve to reach a promotion. Prism W, A and D have priority for the Phantom, Seraph and Overlord roles. Most new candidates compete for training or conversion. Committed branches constrain the projection. When Phantom reaches LV28, the earlier Hammer policy takes over. Keep a temporary partner below LV235 if the late team would have no controller or Seraph.
4. [Other prompts](../../lua/policy/Roster/35_choices.lua) account for the previous result. A defeat, a base loss or at least half of paid actors down at settlement triggers pressure. A revived actor who is standing at settlement does not count. Hire for the current front and back line. Buy class gear for eligible current users. Save three Essence during the initial search for Hammer except for Decoy Dummy and selected defensive purchases under pressure. X2 needs the additional 200 Gold and either a usable Hammer or the intended pending Seal symbol. Neither guarantees a win.
5. [The game adapter](../../lua/simulator/Roster/40_adapter.lua) selects Nudge, prioritizes Hammer and Seal, and hands accepted requests to the same game as the earlier Blast campaigns. It keeps the frozen experiments separate. Comparing results across the full policies cannot isolate a single change.

## Finite prompts in Endurance

The later [decision overlay](../../lua/policy/Endurance/15_prompts.lua) uses the same visible hand, observed roster and catalog in expeditions, practice and replay. It has no random generator. The sequence of hands and battle outcomes can still change. A ranking expresses an effect preference. Its coverage test says nothing about optimality.

* [Awakening order](../../output/stage1-27477013/roster/awakening_order.csv) contains 699 legal owner and effect pairs across all 62 endpoints and 177 effects. Read down an owner's rows and accept the first available ID. High Elf favors Long Reach, Range Pressure and Extra Volley. Phantom favors Crowd Guard, Front Guard and Gathered Afterimages. Seraph favors range, then Return Ward and Hymn of the Living. Heavy Shot sacrifices attack speed and goes last on these archers. The generator checks the catalog and its effects before emitting [Lua data](../../lua/policy/Endurance/05_orders.lua). An unknown effect or owner fails closed.
* Two-way class offers preserve the path to Phantom, Seraph and High Elf when open. On other branches prefer lower occupancy if seven slots are used or W40 has started. Otherwise compare each branch with the existing field model. When the branch is fixed, compare only legal traits. Heavyweight can help a temporary front line when space is available. It costs an extra body after the line fills. Concentration reduces occupancy to zero. Rapid Strikes is especially valuable for attack-triggered marks. Locked cards are excluded.
* The six starting symbols have separate front and reserve preferences. All 32 trait IDs have explicit weights. Stone 04 selects by grade, then by symbol within each grade. W leads Legendary for Earthquake. W, A and D lead Prism. A leads Advanced and Rare. The policy reads only grade and symbol on this Stone. Equivalent offers use the first matching physical button.
* The shop now uses stable item IDs to break ties and converts the decision back to the displayed position. Core offers already have a fixed priority order, a budget for rerolls, a minimum improvement to replace an occupied slot and a skip decision. No fixed table can reveal a future hand.

Run `python -B -m autobound finite-choices` after reviewing a changed catalog. Run `python -B -m unittest tests.policy.test_finite_choices` to rebuild both outputs and exercise 11,473 three-card subsets in all six orders, all two-way class forks, ordered trait pairs and the 31 Stone families. These tests include structural combinations that the game may never draw. Applying only the new awakening ranking to the 100 observed offers on 5201–5210 would change 25 selections, including 12 on Templar. The original outcomes remain attributed to Vanguard with Pivot.

## Development examples

These calculations use the first two early defeats and the third start of the original six-start Hammer panel. They are development examples and should stay outside any new evaluation.

| Question | Calculation |
|---|---|
| Can the W9 Elf Soldier get to LV14? | At LV10, convert Normal S #12 for +2, then Normal A #7 for +2. Iron Cavalry #11 remains. |
| Can the recorded W10 deployment improve with one action? | Convert Normal A #13 into Elf Soldier #6 at LV12. This reaches Elf Knight at LV14 while leaving A #7 for Seal. The supplied promotion experiment uses A #7 instead, so it tests the promotion mechanism with a different retained archer. |
| What if decisions start at W1 of the W10 supply? | With the same 14 grants and 11 intakes, the projection chooses High Elf Cavalry #11 at W7 and reaches LV17 by W10. |
| Must the original Duelist retire by W20? | The same 50 grants can produce General #1 at LV27 and Templar #29 at LV33 by W20, including the Templar promotion at W14. The field also retains Outlaw Cavalry #18. This is a different allocation from the supplied partner and retirement cases. |
| What if Prism W arrives during the opening? | On the third supply trace, Templar #8 reaches rank three at W7. Phantom #71 consumes #8 during a W19 capacity decision and reaches LV50 that wave. Outlaw Cavalry #4 remains available as a partner. |
| How many choices does the W114 field offer? | Eight paid fighters, 56 directed pairs, 146 possible prompt results. Keeping the field is a separate decision. The Seraph intake of Phantom has one automatic outcome because Majesty is already LV5. |

## Refresh after a game update

```powershell
.\scripts\Refresh.ps1 -LovelyZip $lovely
```

Use the pinned Lovely 0.10.0 archive. If absent, `.\scripts\Capture.ps1` can fetch and verify it. Use a clean, closed game and running Steam. A compatible catalog is reused after checking the four game binaries. A new build first needs its own catalog. The isolated `atlas` study calls the roster picker and the promotion tree probe without a campaign. It writes the raw evidence, CSV tables, a JSON book and `comparison.json` under the versioned experiments directory. The original roster and decision code remain unchanged. Inspect new branches, imprints, class IDs, changed thresholds and skill links before enabling a new build. A structural mismatch stops the analysis and leaves the inputs for inspection.

The [opening diagnosis](../research/OpeningAudit.md), [timing protocol](../research/Speed.md) and [continuous campaign definition](../Expedition.md) describe the separate outcome checks.
